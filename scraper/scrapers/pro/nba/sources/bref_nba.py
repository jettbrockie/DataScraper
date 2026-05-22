"""
Basketball-Reference (bref_nba) NBA data source.
Searches for a player and parses their career stats including advanced metrics.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.basketball-reference.com/search/search.fcgi?search={query}"
BREF_BASE = "https://www.basketball-reference.com"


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
    Fetch NBA player data from Basketball-Reference.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with nbaStats including per-game and advanced,
        or {} on failure.
    """
    search_url = SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[bref_nba] HTTP %s for search %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[bref_nba] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")

        # Check if we were redirected to a player page
        player_soup = soup
        if not soup.select_one("#per_game, #advanced"):
            # Follow first search result
            result_link = soup.select_one(
                ".search-item-name a[href*='/players/'], .nba a[href*='/players/']"
            )
            if result_link:
                href = result_link.get("href", "")
                player_url = (BREF_BASE + href) if href.startswith("/") else href
                try:
                    player_html = await _get_html(player_url, client)
                    player_soup = BeautifulSoup(player_html, "lxml")
                except Exception as exc:
                    logger.warning("[bref_nba] Player page failed for %s: %s", name, exc)
                    return {}
            else:
                logger.warning("[bref_nba] No search result for %s", name)
                return {}

        result: dict = {}

        # --- Bio from #meta ---
        meta = player_soup.select_one("#meta")
        if meta:
            h1 = meta.select_one("h1[itemprop='name'], h1")
            if h1:
                result["name"] = h1.get_text(strip=True)

            for p in meta.select("p"):
                text = p.get_text(" ", strip=True)
                lower = text.lower()
                if re.search(r"\d['\-]\d{1,2}", text):
                    m = re.search(r"(\d)['\-](\d{1,2})", text)
                    if m:
                        result["height"] = f"{m.group(1)}'{m.group(2)}\""
                if re.search(r"\d{2,3}\s*lb", lower):
                    m = re.search(r"(\d{2,3})\s*lb", lower)
                    if m:
                        result["weight"] = int(m.group(1))
                if "position" in lower:
                    m = re.search(r"position[:\s]+([A-Za-z,/ ]+)", text, re.I)
                    if m:
                        result["position"] = m.group(1).strip()
                if "team" in lower:
                    team_link = p.select_one("a[href*='/teams/']")
                    if team_link:
                        result["currentTeam"] = team_link.get_text(strip=True)
                if "college" in lower:
                    college_link = p.select_one("a")
                    if college_link:
                        result["college"] = college_link.get_text(strip=True)

        # --- Per-Game Stats (table#per_game) ---
        nba_stats: dict = {}

        per_game_table = player_soup.select_one("#per_game")
        if per_game_table:
            rows = per_game_table.select("tbody tr:not(.thead, .partial_table)")
            # Get career row or last season
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]

            if career_row:
                def _td(stat_id: str) -> str:
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""

                nba_stats["ppg"] = _safe_float(_td("pts_per_g"))
                nba_stats["rpg"] = _safe_float(_td("trb_per_g"))
                nba_stats["apg"] = _safe_float(_td("ast_per_g"))
                nba_stats["spg"] = _safe_float(_td("stl_per_g"))
                nba_stats["bpg"] = _safe_float(_td("blk_per_g"))
                nba_stats["topg"] = _safe_float(_td("tov_per_g"))
                nba_stats["fgPct"] = _safe_float(_td("fg_pct"))
                nba_stats["threePPct"] = _safe_float(_td("fg3_pct"))
                nba_stats["ftPct"] = _safe_float(_td("ft_pct"))
                nba_stats["minutesPerGame"] = _safe_float(_td("mp_per_g"))
                nba_stats["gamesPlayed"] = _safe_int(_td("g"))

                # Season label
                season_el = career_row.select_one("[data-stat='season']")
                if season_el:
                    nba_stats["season"] = season_el.get_text(strip=True)

        # --- Advanced Stats (table#advanced) ---
        advanced_table = player_soup.select_one("#advanced")
        if advanced_table:
            rows = advanced_table.select("tbody tr:not(.thead, .partial_table)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]

            if career_row:
                def _td(stat_id: str) -> str:
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""

                nba_stats["per"] = _safe_float(_td("per"))
                nba_stats["tsPercent"] = _safe_float(_td("ts_pct"))
                nba_stats["usagePct"] = _safe_float(_td("usg_pct"))
                nba_stats["winShares"] = _safe_float(_td("ws"))
                nba_stats["vorp"] = _safe_float(_td("vorp"))
                nba_stats["bpm"] = _safe_float(_td("bpm"))
                nba_stats["obpm"] = _safe_float(_td("obpm"))
                nba_stats["dbpm"] = _safe_float(_td("dbpm"))

        if nba_stats:
            result["nbaStats"] = nba_stats
            result["source"] = "bref_nba"

        logger.info("[bref_nba] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[bref_nba] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
