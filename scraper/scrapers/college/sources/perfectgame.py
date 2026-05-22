"""
PerfectGame prospect data source (baseball only).
Fetches pitcher velocity, scouting grades, and national ranking
from PerfectGame's player profile pages.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

BASE_SEARCH_URL = "https://www.perfectgame.org/Search/Players.aspx?FirstName={first}&LastName={last}"
PROFILE_URL = "https://www.perfectgame.org/Players/Playerprofile.aspx?ID={player_id}"


def _name_parts(name: str):
    parts = name.strip().split()
    first = parts[0] if parts else name
    last = " ".join(parts[1:]) if len(parts) > 1 else ""
    return first, last


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def _find_player_id(name: str, client: httpx.AsyncClient) -> Optional[str]:
    """Search PerfectGame for the player and return their profile ID."""
    first, last = _name_parts(name)
    url = BASE_SEARCH_URL.format(first=quote_plus(first), last=quote_plus(last))
    try:
        html = await _get_html(url, client)
    except Exception as exc:
        logger.warning("[perfectgame] Search failed for %s: %s", name, exc)
        return None

    soup = BeautifulSoup(html, "lxml")
    # PG search results contain links like /Players/Playerprofile.aspx?ID=12345
    link = soup.find("a", href=re.compile(r"Playerprofile\.aspx\?ID=(\d+)", re.I))
    if link:
        m = re.search(r"ID=(\d+)", link["href"])
        if m:
            return m.group(1)
    return None


async def fetch_prospect(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch baseball prospect data from PerfectGame.

    Parameters
    ----------
    name : str
        Prospect full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with PerfectGame-specific fields, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        player_id = await _find_player_id(name, client)
        if not player_id:
            logger.warning("[perfectgame] No player ID found for %s", name)
            return {}

        url = PROFILE_URL.format(player_id=player_id)
        try:
            html = await _get_html(url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[perfectgame] HTTP %s for %s", exc.response.status_code, url)
            return {}
        except Exception as exc:
            logger.warning("[perfectgame] Profile fetch failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {"rankingSource": "perfectgame", "perfectGamePlayerId": player_id}

        # PG ranking (national)
        rank_el = soup.select_one(
            "#PlayerRanking, [class*='ranking'], [id*='Rank'], [class*='natl-rank']"
        )
        if rank_el:
            raw = rank_el.get_text(strip=True).lstrip("#").replace(",", "")
            try:
                result["perfectGameRanking"] = int(raw)
                result["nationalRanking"] = int(raw)
            except ValueError:
                pass

        # Velocity (fastball)
        velo_el = soup.select_one(
            "[id*='Velocity'], [class*='velocity'], [class*='velo'], #Fastball"
        )
        if velo_el:
            raw = velo_el.get_text(strip=True)
            m = re.search(r"(\d{2,3}(?:\.\d)?)", raw)
            if m:
                result["velocity"] = float(m.group(1))

        # Also scan bio table for velocity
        if "velocity" not in result:
            for row in soup.select("table tr, .stat-row, [class*='bio-row']"):
                text = row.get_text(" ", strip=True).lower()
                if "velo" in text or "fastball" in text or "mph" in text:
                    m = re.search(r"(\d{2,3}(?:\.\d)?)\s*mph", text)
                    if m:
                        result["velocity"] = float(m.group(1))
                        break

        # Position
        pos_el = soup.select_one(
            "[id*='Position'], [class*='position'], #PlayerPosition"
        )
        if pos_el:
            result["position"] = pos_el.get_text(strip=True)

        # PG Grade (overall scouting grade, 20-80 scale or A+/A/A-)
        grade_el = soup.select_one(
            "[id*='Grade'], [class*='pg-grade'], [class*='overall-grade']"
        )
        if grade_el:
            result["pgCrosscheckerGrade"] = grade_el.get_text(strip=True)

        # Height / Weight
        for row in soup.select("table tr, .bio-item, [class*='vitals'] tr"):
            cells = row.select("td")
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True).lower()
                value = cells[1].get_text(strip=True)
                if "ht" in label or "height" in label:
                    result["height"] = value
                elif "wt" in label or "weight" in label:
                    m_wt = re.search(r"(\d{2,3})", value)
                    if m_wt:
                        result["weight"] = int(m_wt.group(1))
                elif "high school" in label or "school" == label:
                    result["highSchool"] = value
                elif "state" in label:
                    result["highSchoolState"] = value
                elif "class" in label or "grad" in label:
                    try:
                        result["gradYear"] = int(value)
                    except ValueError:
                        pass

        # ERA / WHIP for pitchers
        for row in soup.select("table tr"):
            cells = row.select("td, th")
            headers = [c.get_text(strip=True).lower() for c in cells]
            if "era" in headers:
                next_row = row.find_next_sibling("tr")
                if next_row:
                    stat_cells = next_row.select("td")
                    for h, sc in zip(headers, stat_cells):
                        try:
                            val = float(sc.get_text(strip=True))
                        except ValueError:
                            continue
                        if h == "era":
                            result["era"] = val
                        elif h == "whip":
                            result["whip"] = val

        logger.info("[perfectgame] Scraped %s (ID: %s)", name, player_id)
        return result

    except Exception as exc:
        logger.warning("[perfectgame] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
