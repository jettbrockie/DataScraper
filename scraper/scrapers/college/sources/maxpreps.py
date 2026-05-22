"""
MaxPreps prospect data source.
Searches for athletes by name and returns high school and stats data.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.maxpreps.com/search/?q={query}&type=athletes"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_prospect(
    name: str,
    sport: str,
    position: Optional[str] = None,
    gradYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch athlete data from MaxPreps search.

    Parameters
    ----------
    name : str
        Athlete full name.
    sport : str
        Sport (football, basketball, baseball).
    position : str, optional
        Position filter.
    gradYear : int, optional
        Grad year filter.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with high school and stats, or {} on failure.
    """
    url = SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        html = await _get_html(url, client)
    except httpx.HTTPStatusError as exc:
        logger.warning("[maxpreps] HTTP %s for %s", exc.response.status_code, url)
        return {}
    except Exception as exc:
        logger.warning("[maxpreps] Failed to fetch %s: %s", url, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()

    try:
        soup = BeautifulSoup(html, "lxml")
        result: dict = {}

        # Try to locate first athlete result card
        athlete_card = soup.select_one(
            ".athlete-result, .search-result.athlete, [class*='athlete-card'], [class*='player-result']"
        )
        target = athlete_card if athlete_card else soup

        # Name confirmation
        name_el = target.select_one(
            ".athlete-name, .player-name, [class*='name'] a, h2 a, h3 a"
        )
        if name_el:
            result["name"] = name_el.get_text(strip=True)

        # High school
        school_el = target.select_one(
            ".school-name, [class*='school'] a, [class*='team-name'], .org-name"
        )
        if school_el:
            result["highSchool"] = school_el.get_text(strip=True)

        # City / State
        location_el = target.select_one(".location, [class*='location'], [class*='city-state']")
        if location_el:
            location_text = location_el.get_text(strip=True)
            parts = [p.strip() for p in location_text.split(",")]
            if len(parts) >= 2:
                result["highSchoolCity"] = parts[0]
                result["highSchoolState"] = parts[1]
            elif len(parts) == 1:
                result["highSchoolState"] = parts[0]

        # Grad year from text
        grad_el = target.select_one("[class*='grad'], [class*='class-year'], [class*='year']")
        if grad_el:
            m = re.search(r"(20\d{2})", grad_el.get_text(strip=True))
            if m:
                result["gradYear"] = int(m.group(1))

        # Position
        pos_el = target.select_one("[class*='position'], .pos")
        if pos_el:
            result["position"] = pos_el.get_text(strip=True)

        # Sport-specific stats (best effort from the profile page preview)
        stats_els = target.select(".stat-value, [class*='stat'] [class*='value']")
        stats_labels = target.select(".stat-label, [class*='stat'] [class*='label']")
        if stats_els and stats_labels:
            stats: dict = {}
            for label_el, value_el in zip(stats_labels, stats_els):
                label = label_el.get_text(strip=True).lower().replace(" ", "_").replace("/", "_per_")
                raw_val = value_el.get_text(strip=True)
                try:
                    stats[label] = float(raw_val)
                except ValueError:
                    stats[label] = raw_val
            if stats:
                result["maxPrepsStats"] = stats

        # Fallback highlight video URL
        video_el = target.select_one("a[href*='video'], a[href*='highlight']")
        if video_el:
            result["highlightUrl"] = video_el.get("href", "")

        if result:
            result["source"] = "maxpreps"
        if "gradYear" not in result and gradYear:
            result["gradYear"] = gradYear

        logger.info("[maxpreps] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[maxpreps] Parse error for %s: %s", name, exc)
        return {}
