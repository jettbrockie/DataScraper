"""
ESPN NBA player data source.
Fetches player bio and current season stats via ESPN's athlete API.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

ESPN_ATHLETE_API = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/athletes"
    "?limit=10&search={query}"
)
ESPN_PLAYER_PAGE = "https://www.espn.com/nba/players?search={query}"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_json(url: str, client: httpx.AsyncClient) -> dict:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.json()


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


def _safe_float(val) -> Optional[float]:
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _safe_int(val) -> Optional[int]:
    try:
        return int(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NBA player bio and stats from ESPN.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with bio and nbaStats, or {} on failure.
    """
    api_url = ESPN_ATHLETE_API.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        result: dict = {}

        # Try ESPN API first
        try:
            data = await _get_json(api_url, client)
            athletes = data.get("athletes") or data.get("items") or []
            name_lower = name.lower()
            best = None
            for athlete in athletes:
                full = (athlete.get("fullName") or athlete.get("displayName") or "").lower()
                if all(part in full for part in name_lower.split()):
                    best = athlete
                    break
            if not best and athletes:
                best = athletes[0]

            if best:
                result["name"] = best.get("fullName") or best.get("displayName")
                result["position"] = (best.get("position") or {}).get("abbreviation")
                result["currentTeam"] = (best.get("team") or {}).get("displayName")
                result["age"] = best.get("age")
                result["experience"] = (best.get("experience") or {}).get("years")
                result["college"] = (best.get("college") or {}).get("name")

                ht = best.get("displayHeight") or ""
                if ht:
                    result["height"] = ht
                wt = best.get("displayWeight") or ""
                if wt:
                    m = re.search(r"(\d{2,3})", wt)
                    if m:
                        result["weight"] = int(m.group(1))

                athlete_id = best.get("id")
                if athlete_id:
                    stats_url = (
                        f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
                        f"/athletes/{athlete_id}/stats"
                    )
                    try:
                        stats_data = await _get_json(stats_url, client)
                        nba_stats = _parse_espn_stats(stats_data)
                        if nba_stats:
                            result["nbaStats"] = nba_stats
                    except Exception as exc:
                        logger.warning("[espn_nba] Stats fetch failed for %s: %s", athlete_id, exc)
        except Exception as exc:
            logger.warning("[espn_nba] API call failed for %s: %s", name, exc)

        # HTML fallback if no result
        if not result:
            page_url = ESPN_PLAYER_PAGE.format(query=quote_plus(name))
            try:
                html = await _get_html(page_url, client)
                soup = BeautifulSoup(html, "lxml")
                name_lower = name.lower()
                for row in soup.select("tr.Table__TR"):
                    row_text = row.get_text(" ", strip=True)
                    if all(part in row_text.lower() for part in name_lower.split()):
                        cells = row.select("td")
                        if cells:
                            link = cells[0].select_one("a")
                            if link:
                                result["name"] = link.get_text(strip=True)
                        if len(cells) >= 2:
                            result["position"] = cells[1].get_text(strip=True)
                        if len(cells) >= 3:
                            result["currentTeam"] = cells[2].get_text(strip=True)
                        break
            except Exception as exc:
                logger.warning("[espn_nba] HTML fallback failed for %s: %s", name, exc)

        if result:
            result["source"] = "espn_nba"

        logger.info("[espn_nba] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[espn_nba] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()


def _parse_espn_stats(data: dict) -> dict:
    """Parse ESPN athlete stats API response into nbaStats dict."""
    stats: dict = {}
    for split in data.get("splitCategories") or []:
        labels = split.get("displayNames") or split.get("labels") or []
        values = split.get("stats") or []
        for label, value in zip(labels, values):
            lower = label.lower()
            try:
                val_f = float(str(value).replace(",", ""))
            except (ValueError, TypeError):
                continue
            if "point" in lower and "per game" in lower:
                stats["ppg"] = val_f
            elif "rebound" in lower and "per game" in lower:
                stats["rpg"] = val_f
            elif "assist" in lower and "per game" in lower:
                stats["apg"] = val_f
            elif "steal" in lower and "per game" in lower:
                stats["spg"] = val_f
            elif "block" in lower and "per game" in lower:
                stats["bpg"] = val_f
            elif "turnover" in lower and "per game" in lower:
                stats["topg"] = val_f
            elif "fg%" in lower or "field goal %" in lower:
                stats["fgPct"] = val_f
            elif "3p%" in lower or "three point %" in lower:
                stats["threePPct"] = val_f
            elif "ft%" in lower or "free throw %" in lower:
                stats["ftPct"] = val_f
            elif "game" in lower and "play" in lower:
                stats["gamesPlayed"] = int(val_f)
    return stats
