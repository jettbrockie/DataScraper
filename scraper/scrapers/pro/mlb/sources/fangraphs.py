"""
FanGraphs player data fetcher.
Retrieves advanced hitting/pitching metrics (wRC+, FIP, xFIP, WAR).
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

SEARCH_URL = "https://www.fangraphs.com/players.aspx"


def _safe_float(val) -> Optional[float]:
    try:
        return float(str(val).replace(",", "").replace("%", ""))
    except (TypeError, ValueError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch FanGraphs advanced stats for a player. Returns partial mlbStats dict.
    Falls back to empty dict on any network/parse error.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)
    try:
        # FanGraphs search
        params = {"search": name}
        resp = await client.get(SEARCH_URL, params=params)
        if resp.status_code != 200:
            return {}

        soup = BeautifulSoup(resp.text, "lxml")
        # Find the first player link in search results
        player_link = soup.select_one("a[href*='/statss.aspx?playerid=']")
        if not player_link:
            return {}

        player_url = "https://www.fangraphs.com" + player_link["href"]
        stats_resp = await client.get(player_url)
        if stats_resp.status_code != 200:
            return {}

        return _parse_stats_page(BeautifulSoup(stats_resp.text, "lxml"))
    except Exception as exc:
        logger.debug("[fangraphs] %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()


def _parse_stats_page(soup: BeautifulSoup) -> dict:
    stats: dict = {}

    # Try to find the main stats table — FanGraphs uses data tables with specific IDs
    table = (
        soup.find("table", id=re.compile(r"SeasonStats", re.I))
        or soup.find("table", class_=re.compile(r"rgMasterTable", re.I))
    )
    if not table:
        return {}

    rows = table.select("tbody tr")
    if not rows:
        return {}

    # Take the most recent season row
    last_row = rows[-1]
    cells = [td.get_text(strip=True) for td in last_row.find_all("td")]

    headers_row = table.select_one("thead tr")
    if not headers_row:
        return {}
    headers = [th.get_text(strip=True).lower() for th in headers_row.find_all("th")]

    row_dict: dict = {}
    for h, c in zip(headers, cells):
        row_dict[h] = c

    mlb_stats: dict = {
        "wrcPlus": _safe_float(row_dict.get("wrc+")),
        "war": _safe_float(row_dict.get("war")),
        "obp": _safe_float(row_dict.get("obp")),
        "slg": _safe_float(row_dict.get("slg")),
        "ops": _safe_float(row_dict.get("ops")),
        "woba": _safe_float(row_dict.get("woba")),
        "iso": _safe_float(row_dict.get("iso")),
        "babip": _safe_float(row_dict.get("babip")),
        "fip": _safe_float(row_dict.get("fip")),
        "xfip": _safe_float(row_dict.get("xfip")),
        "era": _safe_float(row_dict.get("era")),
        "strikeoutsPer9": _safe_float(row_dict.get("k/9")),
        "walksPer9": _safe_float(row_dict.get("bb/9")),
        "whip": _safe_float(row_dict.get("whip")),
    }

    # Remove None-only keys from stats so merge works correctly
    mlb_stats = {k: v for k, v in mlb_stats.items() if v is not None}

    if mlb_stats:
        stats["mlbStats"] = mlb_stats

    return stats
