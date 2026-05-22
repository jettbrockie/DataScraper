"""
NCSA (Next College Student Athlete) prospect data source.
Fetches prospect profile including highlight video URL, position, and grad year.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

NCSA_SEARCH_URL = "https://www.ncsasports.org/recruiting/search?name={query}&sport={sport}"

_SPORT_MAP = {
    "football": "football",
    "basketball": "mens-basketball",
    "baseball": "baseball",
    "softball": "softball",
    "soccer": "mens-soccer",
    "lacrosse": "mens-lacrosse",
}


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_prospect(
    name: str,
    sport: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch prospect data from NCSA.

    Parameters
    ----------
    name : str
        Prospect full name.
    sport : str
        Sport slug (football, basketball, baseball, etc.).
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with name, position, gradYear, highlightUrl, or {} on failure.
    """
    ncsa_sport = _SPORT_MAP.get(sport, sport)
    url = NCSA_SEARCH_URL.format(query=quote_plus(name), sport=ncsa_sport)

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[ncsa] HTTP %s for %s", exc.response.status_code, url)
            return {}
        except Exception as exc:
            logger.warning("[ncsa] Failed to fetch %s: %s", url, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {}

        name_lower = name.lower()

        # Look for athlete cards in search results
        athlete_cards = soup.select(
            "[class*='athlete-card'], [class*='prospect-card'], [class*='player-card'], [class*='result-card']"
        )

        target = None
        for card in athlete_cards:
            card_text = card.get_text(" ", strip=True).lower()
            if all(part in card_text for part in name_lower.split()):
                target = card
                break

        if target is None and athlete_cards:
            target = athlete_cards[0]  # take first result as best guess

        if target is None:
            target = soup  # fallback to full page

        # Name
        name_el = target.select_one(
            "[class*='name'] a, [class*='athlete-name'], h2 a, h3 a, h4 a"
        )
        if name_el:
            result["name"] = name_el.get_text(strip=True)

        # Position
        pos_el = target.select_one("[class*='position'], [class*='pos']")
        if pos_el:
            result["position"] = pos_el.get_text(strip=True)

        # Grad year
        grad_el = target.select_one("[class*='grad'], [class*='class-year'], [class*='year']")
        if grad_el:
            m = re.search(r"(20\d{2})", grad_el.get_text(strip=True))
            if m:
                result["gradYear"] = int(m.group(1))

        # Highlight video URL - NCSA profiles often have Hudl or direct video links
        video_el = target.select_one("a[href*='hudl'], a[href*='video'], a[href*='highlight'], [class*='video'] a")
        if video_el:
            result["highlightUrl"] = video_el.get("href", "")

        # GPA / academics
        gpa_el = target.select_one("[class*='gpa'], [class*='academic']")
        if gpa_el:
            gpa_text = gpa_el.get_text(strip=True)
            m = re.search(r"(\d\.\d{1,2})", gpa_text)
            if m:
                result["gpa"] = float(m.group(1))

        # High school name
        school_el = target.select_one("[class*='school'], [class*='team-name'], [class*='hs-name']")
        if school_el:
            result["highSchool"] = school_el.get_text(strip=True)

        # Location
        loc_el = target.select_one("[class*='location'], [class*='city']")
        if loc_el:
            loc_text = loc_el.get_text(strip=True)
            parts = [p.strip() for p in loc_text.split(",")]
            if len(parts) >= 2:
                result["highSchoolCity"] = parts[0]
                result["highSchoolState"] = parts[1]

        if result:
            result["source"] = "ncsa"

        logger.info("[ncsa] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[ncsa] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
