"""
PG Crosschecker prospect data source (baseball only).
PG Crosschecker provides independent scouting grades that complement
the main PerfectGame database. Grades are on a 20-80 scouting scale.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

# PG Crosschecker lives at pg-crosschecker.com (affiliated with PerfectGame)
BASE_SEARCH_URL = "https://www.pg-crosschecker.com/search?name={query}"
PLAYER_LIST_URL = "https://www.pg-crosschecker.com/players"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_prospect(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch baseball prospect data from PG Crosschecker.

    Parameters
    ----------
    name : str
        Prospect full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with PG Crosschecker scouting grades, or {} on failure.
    """
    url = BASE_SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[pgcrosschecker] HTTP %s for %s", exc.response.status_code, url)
            return {}
        except Exception as exc:
            logger.warning("[pgcrosschecker] Failed to fetch %s: %s", url, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {}

        # Find the player row matching the name
        name_lower = name.lower()
        player_link = None
        for link in soup.select("a[href*='player'], a[href*='prospect']"):
            if all(part in link.get_text(strip=True).lower() for part in name_lower.split()):
                player_link = link
                break

        if not player_link:
            # Try table rows
            for row in soup.select("tr"):
                if all(part in row.get_text(strip=True).lower() for part in name_lower.split()):
                    # Extract inline data from the row
                    cells = row.select("td")
                    result = _parse_row(cells, name)
                    break
        else:
            # Follow the link to get full profile
            player_url = player_link.get("href", "")
            if player_url and not player_url.startswith("http"):
                player_url = "https://www.pg-crosschecker.com" + player_url
            if player_url:
                try:
                    profile_html = await _get_html(player_url, client)
                    soup2 = BeautifulSoup(profile_html, "lxml")
                    result = _parse_profile(soup2, name)
                except Exception as exc:
                    logger.warning("[pgcrosschecker] Profile fetch error for %s: %s", name, exc)

        if result:
            result["rankingSource"] = "pgcrosschecker"

        logger.info("[pgcrosschecker] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[pgcrosschecker] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()


def _parse_row(cells: list, name: str) -> dict:
    """Parse inline data from a search result table row."""
    result: dict = {"name": name}
    if len(cells) >= 2:
        result["position"] = cells[1].get_text(strip=True)
    if len(cells) >= 3:
        grade_raw = cells[2].get_text(strip=True)
        result["pgCrosscheckerGrade"] = grade_raw
        # Try to extract velocity
        m = re.search(r"(\d{2,3}(?:\.\d)?)\s*(?:mph)?", grade_raw)
        if m:
            try:
                velo = float(m.group(1))
                if 50 <= velo <= 110:  # sanity check for MPH range
                    result["velocity"] = velo
            except ValueError:
                pass
    if len(cells) >= 4:
        school_raw = cells[3].get_text(strip=True)
        result["highSchool"] = school_raw
    if len(cells) >= 5:
        state_raw = cells[4].get_text(strip=True)
        result["highSchoolState"] = state_raw
    if len(cells) >= 6:
        try:
            result["gradYear"] = int(cells[5].get_text(strip=True))
        except ValueError:
            pass
    return result


def _parse_profile(soup: BeautifulSoup, name: str) -> dict:
    """Parse a PG Crosschecker player profile page."""
    result: dict = {"name": name}

    # Name
    name_el = soup.select_one("h1, [class*='name'], [class*='player-name']")
    if name_el:
        result["name"] = name_el.get_text(strip=True)

    # Position
    pos_el = soup.select_one("[class*='position'], [id*='position']")
    if pos_el:
        result["position"] = pos_el.get_text(strip=True)

    # Overall grade (20-80 scale or letter grade)
    grade_el = soup.select_one(
        "[class*='overall-grade'], [class*='pg-grade'], [id*='grade']"
    )
    if grade_el:
        result["pgCrosscheckerGrade"] = grade_el.get_text(strip=True)

    # Velocity
    for item in soup.select("[class*='stat'], [class*='tool'], tr"):
        text = item.get_text(" ", strip=True).lower()
        if "velo" in text or "fb" in text or "fastball" in text:
            m = re.search(r"(\d{2,3}(?:\.\d)?)", text)
            if m:
                try:
                    velo = float(m.group(1))
                    if 50 <= velo <= 110:
                        result["velocity"] = velo
                        break
                except ValueError:
                    pass

    # Scouting grades table (20-80 scale: hit, power, run, arm, field, etc.)
    scouting_grades: dict = {}
    for row in soup.select("table tr"):
        cells = row.select("td, th")
        if len(cells) >= 2:
            tool = cells[0].get_text(strip=True).lower()
            grade_raw = cells[1].get_text(strip=True)
            try:
                grade_val = int(grade_raw)
                if 20 <= grade_val <= 80:
                    scouting_grades[tool] = grade_val
            except ValueError:
                if grade_raw:
                    scouting_grades[tool] = grade_raw
    if scouting_grades:
        result["scoutingGrades"] = scouting_grades

    # Position notes (slot, arm side, handedness)
    notes_el = soup.select_one("[class*='notes'], [class*='scouting-notes'], [class*='comments']")
    if notes_el:
        result["positionNotes"] = notes_el.get_text(strip=True)

    # High school / state / class
    for row in soup.select("table tr, [class*='bio'] [class*='item']"):
        cells = row.select("td")
        if len(cells) >= 2:
            label = cells[0].get_text(strip=True).lower()
            value = cells[1].get_text(strip=True)
            if "school" in label:
                result["highSchool"] = value
            elif "state" in label:
                result["highSchoolState"] = value
            elif "class" in label or "grad" in label:
                try:
                    result["gradYear"] = int(value)
                except ValueError:
                    pass

    return result
