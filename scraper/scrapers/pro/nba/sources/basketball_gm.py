"""
Basketball-GM / real-GM advanced metrics supplement.
Fetches advanced analytics data to supplement Basketball-Reference stats.
Uses RealGM as the accessible data source for advanced NBA metrics.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

REALGM_SEARCH_URL = "https://basketball.realgm.com/search?q={query}"
REALGM_BASE = "https://basketball.realgm.com"


def _safe_float(val: str) -> Optional[float]:
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError, AttributeError):
        return None


def _safe_int(val: str) -> Optional[int]:
    try:
        return int(str(val).replace(",", "").strip())
    except (ValueError, TypeError, AttributeError):
        return None


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch advanced NBA metrics from RealGM for a player.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with advanced metrics supplement (plusMinus, efficiency,
        valuedContract fields), or {} on failure.
    """
    search_url = REALGM_SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[basketball_gm] HTTP %s for %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[basketball_gm] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {}
        name_lower = name.lower()

        # Find player link in search results
        player_url = None
        for link in soup.select("a[href*='/nba/players/']"):
            link_text = link.get_text(strip=True).lower()
            if all(part in link_text for part in name_lower.split()):
                href = link.get("href", "")
                player_url = (REALGM_BASE + href) if href.startswith("/") else href
                break

        if not player_url:
            logger.warning("[basketball_gm] No player link found for %s", name)
            return {}

        # Navigate to advanced stats page
        # RealGM player URL: /nba/players/view/playername/advanced-stats
        advanced_url = player_url.rstrip("/") + "/advanced-stats"
        try:
            adv_html = await _get_html(advanced_url, client)
        except Exception as exc:
            logger.warning("[basketball_gm] Advanced stats page failed for %s: %s", name, exc)
            return {}

        adv_soup = BeautifulSoup(adv_html, "lxml")

        # Parse advanced stats table
        adv_table = adv_soup.select_one("table.tablesaw, table#stats, table")
        if not adv_table:
            return {}

        # Get header row to map columns
        header_row = adv_table.select_one("thead tr")
        if not header_row:
            return {}
        headers = [th.get_text(strip=True).lower() for th in header_row.select("th, td")]

        # Get last data row (most recent season or career)
        data_rows = adv_table.select("tbody tr")
        career_row = None
        for row in reversed(data_rows):
            if "career" in row.get_text(strip=True).lower() or "total" in row.get_text(strip=True).lower():
                career_row = row
                break
        if not career_row and data_rows:
            career_row = data_rows[-1]

        if not career_row:
            return {}

        cells = career_row.select("td")
        stat_map = dict(zip(headers, [c.get_text(strip=True) for c in cells]))

        # Map known RealGM advanced column names to our fields
        column_mapping = {
            "per": ["per", "player efficiency rating"],
            "ts%": ["ts%", "true shooting %"],
            "usg%": ["usg%", "usage %", "usage rate"],
            "ws": ["ws", "win shares"],
            "ws/48": ["ws/48"],
            "vorp": ["vorp", "value over replacement"],
            "bpm": ["bpm", "box plus/minus"],
            "obpm": ["obpm", "offensive bpm"],
            "dbpm": ["dbpm", "defensive bpm"],
            "ortg": ["ortg", "offensive rating"],
            "drtg": ["drtg", "defensive rating"],
            "+/-": ["+/-", "plus/minus", "+/−"],
        }

        field_map = {
            "per": "per",
            "ts%": "tsPercent",
            "usg%": "usagePct",
            "ws": "winShares",
            "ws/48": "winSharesPer48",
            "vorp": "vorp",
            "bpm": "bpm",
            "obpm": "obpm",
            "dbpm": "dbpm",
            "ortg": "offensiveRating",
            "drtg": "defensiveRating",
            "+/-": "plusMinus",
        }

        advanced_stats: dict = {}
        for field_key, col_names in column_mapping.items():
            for col in col_names:
                if col in stat_map:
                    val = _safe_float(stat_map[col])
                    if val is not None:
                        advanced_stats[field_map[field_key]] = val
                    break

        if advanced_stats:
            # Merge into nbaStats
            result["nbaStats"] = advanced_stats
            result["source"] = "basketball_gm_realgm"

        logger.info("[basketball_gm] Scraped advanced stats for %s", name)
        return result

    except Exception as exc:
        logger.warning("[basketball_gm] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
