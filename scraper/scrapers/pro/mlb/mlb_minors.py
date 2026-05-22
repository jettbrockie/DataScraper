"""
MLB minor league pipeline scraper — Baseball-Reference minor league pages.
Returns prospect profile with minor league level, stats, and ETA.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

LEVEL_MAP = {
    "aaa": "AAA",
    "aa": "AA",
    "a+": "A+",
    "high-a": "A+",
    "a": "A",
    "single-a": "A",
    "rookie": "Rookie",
    "rk": "Rookie",
    "complex": "Rookie",
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower().replace(" ", ""))


async def scrape(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch minor league data for an MLB prospect.
    Falls back gracefully to an empty dict on any error.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        # Try MLB Pipeline top-prospect search
        search_url = "https://www.mlb.com/prospects/stats/search"
        params = {"search": name}
        resp = await client.get(search_url, params=params)
        if resp.status_code == 200:
            data = resp.json()
            prospects = data.get("people") or data.get("prospects") or []
            if prospects:
                p = prospects[0]
                level_raw = (p.get("currentLevel") or "").lower()
                level = LEVEL_MAP.get(level_raw)
                return {
                    "minorLeagueLevel": level,
                    "orgType": "pro",
                    "league": "MLB",
                    "eta": p.get("eta"),
                    "mlbStats": {
                        "war": p.get("war"),
                        "avg": p.get("avg"),
                        "era": p.get("era"),
                    },
                }
        return {}
    except Exception as exc:
        logger.debug("[mlb_minors] %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
