"""
ESPN Transfer Portal data source.
Fetches transfer status, previous college, and eligibility remaining.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

ESPN_TRANSFER_URL = "https://www.espn.com/college-sports/transfers"
ESPN_SEARCH_URL = "https://www.espn.com/college-sports/transfers/search?q={query}&sport={sport}"

_SPORT_MAP = {
    "football": "football",
    "basketball": "mens-basketball",
    "baseball": "baseball",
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
    Fetch transfer portal data for a prospect from ESPN.

    Parameters
    ----------
    name : str
        Prospect full name.
    sport : str
        Sport slug (football, basketball, baseball).
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with name, previousCollege, transferPortalStatus, eligibilityRemaining,
        or {} on failure.
    """
    espn_sport = _SPORT_MAP.get(sport, sport)
    url = ESPN_SEARCH_URL.format(query=quote_plus(name), sport=espn_sport)

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        html = await _get_html(url, client)
    except httpx.HTTPStatusError as exc:
        logger.warning("[transferportal] HTTP %s for %s", exc.response.status_code, url)
        return {}
    except Exception as exc:
        logger.warning("[transferportal] Failed to fetch %s: %s", url, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()

    try:
        soup = BeautifulSoup(html, "lxml")
        result: dict = {}

        # Try ESPN transfer portal table / list structure
        # ESPN renders transfer portal data in tables or React-powered JSON
        # Look for player rows in the portal table
        rows = soup.select(
            "tr.transfer-row, [class*='transfer-player'], [class*='portal-player'], tr[class*='player']"
        )

        matched_row = None
        name_lower = name.lower()
        for row in rows:
            row_text = row.get_text(" ", strip=True).lower()
            if all(part in row_text for part in name_lower.split()):
                matched_row = row
                break

        if matched_row:
            cells = matched_row.select("td")
            if len(cells) >= 1:
                result["name"] = cells[0].get_text(strip=True)
            if len(cells) >= 2:
                result["previousCollege"] = cells[1].get_text(strip=True)
            if len(cells) >= 3:
                result["transferPortalStatus"] = cells[2].get_text(strip=True)
            if len(cells) >= 4:
                eligibility_raw = cells[3].get_text(strip=True)
                m = re.search(r"(\d+)", eligibility_raw)
                result["eligibilityRemaining"] = int(m.group(1)) if m else eligibility_raw

        # Try JSON embedded in page for Next.js / React
        script_tags = soup.find_all("script", type="application/json")
        for tag in script_tags:
            try:
                import json
                data = json.loads(tag.string or "{}")
                # Walk the data tree looking for player name
                players = _find_players_in_json(data, name_lower)
                if players:
                    p = players[0]
                    result["name"] = result.get("name") or p.get("fullName") or p.get("name")
                    result["previousCollege"] = result.get("previousCollege") or p.get("fromTeam") or p.get("previousSchool")
                    result["transferPortalStatus"] = result.get("transferPortalStatus") or p.get("status")
                    elig = p.get("eligibilityRemaining") or p.get("eligibility")
                    if elig and "eligibilityRemaining" not in result:
                        result["eligibilityRemaining"] = elig
                    break
            except Exception:
                continue

        if result:
            result["source"] = "espn_transfer_portal"

        logger.info("[transferportal] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[transferportal] Parse error for %s: %s", name, exc)
        return {}


def _find_players_in_json(data, name_lower: str) -> list:
    """Recursively search JSON structure for player entries matching the name."""
    found = []
    if isinstance(data, dict):
        # Check if this dict looks like a player record
        full_name = (data.get("fullName") or data.get("name") or "").lower()
        if full_name and all(part in full_name for part in name_lower.split()):
            found.append(data)
        for v in data.values():
            found.extend(_find_players_in_json(v, name_lower))
    elif isinstance(data, list):
        for item in data:
            found.extend(_find_players_in_json(item, name_lower))
    return found
