"""
ESPN NFL player data source.
Fetches player bio and recent season stats from ESPN's NFL player search.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

ESPN_SEARCH_URL = "https://www.espn.com/nfl/players?search={query}"
ESPN_PLAYER_API = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/athletes?limit=10&search={query}"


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


async def _fetch_via_api(name: str, client: httpx.AsyncClient) -> dict:
    """Use ESPN's undocumented athlete search API."""
    url = ESPN_PLAYER_API.format(query=quote_plus(name))
    try:
        data = await _get_json(url, client)
    except Exception as exc:
        logger.warning("[espn_nfl] API search failed: %s", exc)
        return {}

    athletes = data.get("athletes") or data.get("items") or []
    if not athletes:
        return {}

    # Find best name match
    name_lower = name.lower()
    best = None
    for athlete in athletes:
        full_name = (athlete.get("fullName") or athlete.get("displayName") or "").lower()
        if all(part in full_name for part in name_lower.split()):
            best = athlete
            break
    if not best:
        best = athletes[0]

    result: dict = {}
    result["name"] = best.get("fullName") or best.get("displayName")
    result["position"] = (best.get("position") or {}).get("abbreviation")
    result["currentTeam"] = (best.get("team") or {}).get("displayName")
    result["age"] = best.get("age")
    result["experience"] = best.get("experience", {}).get("years")
    result["college"] = (best.get("college") or {}).get("name")

    bio = best.get("displayHeight") or ""
    if bio:
        result["height"] = bio
    weight_raw = best.get("displayWeight") or ""
    if weight_raw:
        m = re.search(r"(\d{2,3})", weight_raw)
        if m:
            result["weight"] = int(m.group(1))

    # Fetch stats from ESPN athlete stats endpoint
    athlete_id = best.get("id")
    if athlete_id:
        stats_url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/athletes/{athlete_id}/stats"
        try:
            stats_data = await _get_json(stats_url, client)
            nfl_stats = _parse_espn_stats(stats_data)
            if nfl_stats:
                result["nflStats"] = nfl_stats
        except Exception as exc:
            logger.warning("[espn_nfl] Stats fetch failed for athlete %s: %s", athlete_id, exc)

    return result


def _parse_espn_stats(data: dict) -> dict:
    """Parse ESPN athlete stats API response into nflStats dict."""
    stats: dict = {}
    splits = data.get("splitCategories") or []
    for split in splits:
        # Look for season totals or career
        labels = split.get("displayNames") or split.get("labels") or []
        values = split.get("stats") or []
        for label, value in zip(labels, values):
            label_lower = label.lower()
            try:
                val_f = float(str(value).replace(",", ""))
            except (ValueError, TypeError):
                continue
            if "passing yard" in label_lower:
                stats["passingYards"] = int(val_f)
            elif "passing td" in label_lower or "pass td" in label_lower:
                stats["passingTouchdowns"] = int(val_f)
            elif "interception" in label_lower and "pass" not in label_lower:
                stats["interceptions"] = int(val_f)
            elif "completion" in label_lower and "%" in label_lower:
                stats["completionPct"] = val_f
            elif "passer rating" in label_lower or "qbr" in label_lower:
                stats["passerRating"] = val_f
            elif "rushing yard" in label_lower:
                stats["rushingYards"] = int(val_f)
            elif "rushing td" in label_lower:
                stats["rushingTouchdowns"] = int(val_f)
            elif "yard per carry" in label_lower or "ypc" in label_lower:
                stats["yardsPerCarry"] = val_f
            elif "reception" in label_lower and "yard" not in label_lower:
                stats["receptions"] = int(val_f)
            elif "receiving yard" in label_lower:
                stats["receivingYards"] = int(val_f)
            elif "receiving td" in label_lower:
                stats["receivingTouchdowns"] = int(val_f)
            elif "tackle" in label_lower:
                stats["tackles"] = int(val_f)
            elif "sack" in label_lower:
                stats["sacks"] = val_f
            elif "game" in label_lower and "play" in label_lower:
                stats["gamesPlayed"] = int(val_f)
    return stats


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NFL player data from ESPN.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with bio and nflStats, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        result = await _fetch_via_api(name, client)
        if result:
            result["source"] = "espn_nfl"
            logger.info("[espn_nfl] Scraped %s via API", name)
            return result

        # HTML fallback
        search_url = ESPN_SEARCH_URL.format(query=quote_plus(name))
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[espn_nfl] HTTP %s for %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[espn_nfl] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result = {}
        name_lower = name.lower()

        # Find player row
        for row in soup.select("tr.Table__TR"):
            row_text = row.get_text(" ", strip=True)
            if all(part in row_text.lower() for part in name_lower.split()):
                cells = row.select("td")
                if len(cells) >= 1:
                    link = cells[0].select_one("a")
                    if link:
                        result["name"] = link.get_text(strip=True)
                if len(cells) >= 2:
                    result["position"] = cells[1].get_text(strip=True)
                if len(cells) >= 3:
                    result["currentTeam"] = cells[2].get_text(strip=True)
                break

        if result:
            result["source"] = "espn_nfl"
        logger.info("[espn_nfl] Scraped %s via HTML", name)
        return result

    except Exception as exc:
        logger.warning("[espn_nfl] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
