"""
Pro-Football-Reference (pfref) data source.
Searches for a player and parses their career stats.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.pro-football-reference.com/search/search.fcgi?search={query}"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


def _parse_money(raw: str) -> Optional[float]:
    raw = raw.replace("$", "").replace(",", "").strip()
    m = re.search(r"[\d.]+", raw)
    return float(m.group()) if m else None


def _safe_float(val: str) -> Optional[float]:
    try:
        return float(val.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def _safe_int(val: str) -> Optional[int]:
    try:
        return int(val.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NFL player data from Pro-Football-Reference.

    Searches for the player, follows the first result link, and parses
    the player page for bio and career statistics.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with nflStats, or {} on failure.
    """
    search_url = SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        # Search for the player
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[pfref] HTTP %s for search %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[pfref] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")

        # If redirected directly to player page (exact match), parse immediately
        # Otherwise, follow first search result
        player_url = None
        if "/players/" in str(soup) and soup.select_one("#meta"):
            # Already on a player page
            pass
        else:
            # Find first player link in search results
            result_link = soup.select_one(
                ".search-item-name a[href*='/players/'], .results a[href*='/players/']"
            )
            if result_link:
                href = result_link.get("href", "")
                if href.startswith("/"):
                    player_url = "https://www.pro-football-reference.com" + href
                else:
                    player_url = href

                try:
                    html = await _get_html(player_url, client)
                    soup = BeautifulSoup(html, "lxml")
                except Exception as exc:
                    logger.warning("[pfref] Player page fetch failed for %s: %s", name, exc)
                    return {}
            else:
                logger.warning("[pfref] No search result found for %s", name)
                return {}

        result: dict = {}

        # --- Bio ---
        meta = soup.select_one("#meta")
        if meta:
            # Name
            h1 = meta.select_one("h1[itemprop='name'], h1")
            if h1:
                result["name"] = h1.get_text(strip=True)

            # Parse bio paragraphs
            for p in meta.select("p"):
                text = p.get_text(" ", strip=True)
                lower = text.lower()
                # Position
                if "position" in lower:
                    m = re.search(r"position[:\s]+([A-Z/]+)", text)
                    if m:
                        result["position"] = m.group(1)
                # Height / Weight
                if re.search(r"\d['\-]\d{1,2}", text):
                    m = re.match(r"(\d['\-]\d{1,2})", text.strip())
                    if m:
                        result["height"] = m.group(1).replace("-", "'") + '"'
                if re.search(r"\d{2,3}lb", text.replace(" ", "")):
                    m = re.search(r"(\d{2,3})\s*lb", text)
                    if m:
                        result["weight"] = int(m.group(1))
                # Current team
                team_link = p.select_one("a[href*='/teams/']")
                if team_link and "team" in lower:
                    result["currentTeam"] = team_link.get_text(strip=True)
                # College
                if "college" in lower or "drafted" in lower:
                    college_link = p.select_one("a[href*='college']")
                    if college_link:
                        result["college"] = college_link.get_text(strip=True)
                # Draft info
                draft_m = re.search(
                    r"drafted.*?(\d{4}).*?round\s+(\d+).*?pick\s+(\d+)", text, re.I
                )
                if draft_m:
                    result["draftYear"] = int(draft_m.group(1))
                    result["draftRound"] = int(draft_m.group(2))
                    result["draftPick"] = int(draft_m.group(3))

        # --- Stats ---
        nfl_stats: dict = {}

        # Passing stats (table id: passing, passing_advanced, etc.)
        passing_table = soup.select_one("#passing, table#passing")
        if passing_table:
            # Last data row (most recent season or career)
            rows = passing_table.select("tbody tr:not(.thead)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]
            if career_row:
                def _td(stat_id):
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""
                nfl_stats["passingYards"] = _safe_int(_td("pass_yds"))
                nfl_stats["passingTouchdowns"] = _safe_int(_td("pass_td"))
                nfl_stats["interceptions"] = _safe_int(_td("pass_int"))
                nfl_stats["completionPct"] = _safe_float(_td("pass_cmp_perc"))
                nfl_stats["passerRating"] = _safe_float(_td("pass_rating"))
                nfl_stats["gamesPlayed"] = _safe_int(_td("g"))
                nfl_stats["gamesStarted"] = _safe_int(_td("gs"))

        # Rushing stats
        rushing_table = soup.select_one("#rushing, table#rushing")
        if rushing_table:
            rows = rushing_table.select("tbody tr:not(.thead)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]
            if career_row:
                def _td(stat_id):
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""
                nfl_stats["rushingYards"] = _safe_int(_td("rush_yds"))
                nfl_stats["rushingTouchdowns"] = _safe_int(_td("rush_td"))
                ypc_raw = _td("rush_yds_per_att")
                nfl_stats["yardsPerCarry"] = _safe_float(ypc_raw)
                if not nfl_stats.get("gamesPlayed"):
                    nfl_stats["gamesPlayed"] = _safe_int(_td("g"))

        # Receiving stats
        receiving_table = soup.select_one("#receiving, table#receiving")
        if receiving_table:
            rows = receiving_table.select("tbody tr:not(.thead)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]
            if career_row:
                def _td(stat_id):
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""
                nfl_stats["receptions"] = _safe_int(_td("rec"))
                nfl_stats["receivingYards"] = _safe_int(_td("rec_yds"))
                nfl_stats["receivingTouchdowns"] = _safe_int(_td("rec_td"))
                nfl_stats["yardsPerReception"] = _safe_float(_td("rec_yds_per_rec"))

        # Defense stats
        defense_table = soup.select_one("#defense, table#defense")
        if defense_table:
            rows = defense_table.select("tbody tr:not(.thead)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]
            if career_row:
                def _td(stat_id):
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""
                nfl_stats["tackles"] = _safe_int(_td("tackles_total"))
                nfl_stats["sacks"] = _safe_float(_td("sacks"))
                nfl_stats["interceptionsDef"] = _safe_int(_td("def_int"))
                nfl_stats["forcedFumbles"] = _safe_int(_td("fumbles_forced"))
                nfl_stats["passesDefended"] = _safe_int(_td("pass_defended"))

        if nfl_stats:
            result["nflStats"] = nfl_stats
            result["source"] = "pfref"

        logger.info("[pfref] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[pfref] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
