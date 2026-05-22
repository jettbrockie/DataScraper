"""
Baseball-Reference (bref_mlb) MLB data source.
Searches for a player and parses their career stats (batting, pitching, fielding).
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.baseball-reference.com/search/search.fcgi?search={query}"
BREF_BASE = "https://www.baseball-reference.com"


def _safe_float(val) -> Optional[float]:
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError, AttributeError):
        return None


def _safe_int(val) -> Optional[int]:
    try:
        return int(str(val).replace(",", "").strip())
    except (ValueError, TypeError, AttributeError):
        return None


@retry(wait=wait_exponential(min=3.5, max=14), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch MLB player data from Baseball-Reference.
    Returns partial Prospect dict with mlbStats, or {} on failure.
    """
    search_url = SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(search_url, client)
        except Exception as exc:
            logger.warning("[bref_mlb] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        player_soup = soup

        if not soup.select_one("#batting_standard, #pitching_standard"):
            result_link = soup.select_one(
                ".search-item-name a[href*='/players/'], .player a[href*='/players/']"
            )
            if result_link:
                href = result_link.get("href", "")
                player_url = (BREF_BASE + href) if href.startswith("/") else href
                try:
                    player_html = await _get_html(player_url, client)
                    player_soup = BeautifulSoup(player_html, "lxml")
                except Exception as exc:
                    logger.warning("[bref_mlb] Player page failed for %s: %s", name, exc)
                    return {}
            else:
                logger.warning("[bref_mlb] No search result for %s", name)
                return {}

        result: dict = {}

        # Bio from #meta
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
                if "bats" in lower:
                    m = re.search(r"bats[:\s]+([A-Za-z]+)", text, re.I)
                    if m:
                        result["bats"] = m.group(1).strip()
                if "throws" in lower:
                    m = re.search(r"throws[:\s]+([A-Za-z]+)", text, re.I)
                    if m:
                        result["throws"] = m.group(1).strip()

        mlb_stats: dict = {}

        # Batting stats
        bat_table = player_soup.select_one("#batting_standard")
        if bat_table:
            rows = bat_table.select("tbody tr:not(.thead, .partial_table)")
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
                mlb_stats["avg"] = _safe_float(_td("batting_avg"))
                mlb_stats["obp"] = _safe_float(_td("onbase_perc"))
                mlb_stats["slg"] = _safe_float(_td("slugging_perc"))
                mlb_stats["ops"] = _safe_float(_td("onbase_plus_slugging"))
                mlb_stats["opsPlus"] = _safe_int(_td("onbase_plus_slugging_plus"))
                mlb_stats["homeRuns"] = _safe_int(_td("HR"))
                mlb_stats["rbi"] = _safe_int(_td("RBI"))
                mlb_stats["stolenBases"] = _safe_int(_td("SB"))
                mlb_stats["gamesPlayed"] = _safe_int(_td("G"))

        # Pitching stats
        pitch_table = player_soup.select_one("#pitching_standard")
        if pitch_table:
            rows = pitch_table.select("tbody tr:not(.thead, .partial_table)")
            career_row = None
            for row in reversed(rows):
                if "career" in row.get_text(strip=True).lower():
                    career_row = row
                    break
            if not career_row and rows:
                career_row = rows[-1]
            if career_row:
                def _td_p(stat_id: str) -> str:
                    el = career_row.select_one(f"[data-stat='{stat_id}']")
                    return el.get_text(strip=True) if el else ""
                mlb_stats["era"] = _safe_float(_td_p("earned_run_avg"))
                mlb_stats["whip"] = _safe_float(_td_p("whip"))
                mlb_stats["era_plus"] = _safe_int(_td_p("earned_run_avg_plus"))
                mlb_stats["saves"] = _safe_int(_td_p("SV"))
                mlb_stats["inningsPitched"] = _safe_float(_td_p("IP"))
                mlb_stats["gamesStarted"] = _safe_int(_td_p("GS"))

        if mlb_stats:
            result["mlbStats"] = mlb_stats
            result["source"] = "bref_mlb"

        logger.info("[bref_mlb] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[bref_mlb] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
