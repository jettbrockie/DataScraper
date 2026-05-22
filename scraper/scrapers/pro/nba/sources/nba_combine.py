"""
NBA Combine data source.
Fetches anthropometric and athletic measurements from the NBA combine
via NBA Stats API or Basketball-Reference.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

NBA_COMBINE_STATS_URL = (
    "https://stats.nba.com/stats/draftcombinestats"
    "?LeagueID=00&SeasonYear={season}"
)
NBA_COMBINE_MEASUREMENTS_URL = (
    "https://stats.nba.com/stats/draftcombineplayeranthro"
    "?LeagueID=00&SeasonYear={season}"
)

_NBA_STATS_HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Referer": "https://www.nba.com/",
    "Accept": "application/json, text/plain, */*",
    "x-nba-stats-origin": "stats",
    "x-nba-stats-token": "true",
}

# Years to search (most recent N years)
_SEARCH_YEARS = list(range(2024, 2014, -1))  # 2024 back to 2015


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_json(url: str, client: httpx.AsyncClient) -> dict:
    resp = await client.get(url, headers=_NBA_STATS_HEADERS)
    resp.raise_for_status()
    return resp.json()


def _safe_float(val) -> Optional[float]:
    try:
        return float(str(val).strip()) if val is not None and str(val).strip() else None
    except (ValueError, TypeError):
        return None


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z ]", "", name.lower().strip())


def _find_player_in_result_set(result_set: dict, name_norm: str) -> Optional[dict]:
    """Search an NBA Stats API result set for a player by name."""
    headers = result_set.get("headers") or []
    rows = result_set.get("rowSet") or []
    if not headers or not rows:
        return None

    # Find name column index
    name_cols = [i for i, h in enumerate(headers) if "name" in h.lower() or "player" in h.lower()]
    if not name_cols:
        return None

    for row in rows:
        for col_idx in name_cols:
            if col_idx < len(row):
                row_name = _normalize_name(str(row[col_idx]))
                if row_name == name_norm or all(part in row_name for part in name_norm.split()):
                    return dict(zip(headers, row))
    return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NBA Combine measurements for a player.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with wingspan, standingReach, handLength, laneAgility, shuttleRun,
        or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    name_norm = _normalize_name(name)
    result: dict = {}

    try:
        for season_year in _SEARCH_YEARS:
            season_str = f"{season_year - 1}-{str(season_year)[-2:]}"  # e.g. "2023-24"

            # Anthropometric measurements
            anthro_url = NBA_COMBINE_MEASUREMENTS_URL.format(season=season_str)
            try:
                anthro_data = await _get_json(anthro_url, client)
                result_sets = anthro_data.get("resultSets") or []
                for rs in result_sets:
                    player_row = _find_player_in_result_set(rs, name_norm)
                    if player_row:
                        result["wingspan"] = _safe_float(player_row.get("WINGSPAN") or player_row.get("Wingspan"))
                        result["standingReach"] = _safe_float(player_row.get("STANDING_REACH") or player_row.get("Standing Reach"))
                        result["handLength"] = _safe_float(player_row.get("HAND_LENGTH") or player_row.get("Hand Length"))
                        result["handWidth"] = _safe_float(player_row.get("HAND_WIDTH") or player_row.get("Hand Width"))
                        result["bodyFatPct"] = _safe_float(player_row.get("BODY_FAT_PCT") or player_row.get("Body Fat %"))
                        result["heightNoShoes"] = _safe_float(player_row.get("HEIGHT_WO_SHOES") or player_row.get("Height w/o Shoes"))
                        result["weight"] = _safe_float(player_row.get("WEIGHT") or player_row.get("Weight"))
                        result["combineYear"] = season_year
                        break
                if result:
                    break
            except Exception as exc:
                logger.debug("[nba_combine] Anthro fetch failed for season %s: %s", season_str, exc)
                continue

        if result:
            # Fetch agility/athleticism measurements
            for season_year in _SEARCH_YEARS:
                season_str = f"{season_year - 1}-{str(season_year)[-2:]}"
                stats_url = NBA_COMBINE_STATS_URL.format(season=season_str)
                try:
                    stats_data = await _get_json(stats_url, client)
                    result_sets = stats_data.get("resultSets") or []
                    for rs in result_sets:
                        player_row = _find_player_in_result_set(rs, name_norm)
                        if player_row:
                            result["laneAgility"] = _safe_float(
                                player_row.get("LANE_AGILITY_TIME") or player_row.get("Lane Agility")
                            )
                            result["shuttleRun"] = _safe_float(
                                player_row.get("MODIFIED_LANE_AGILITY_TIME") or player_row.get("Shuttle Run")
                            )
                            result["threeQuarterCourtSprint"] = _safe_float(
                                player_row.get("THREE_QUARTER_SPRINT") or player_row.get("3/4 Sprint")
                            )
                            result["standingVertical"] = _safe_float(
                                player_row.get("STANDING_VERTICAL_LEAP") or player_row.get("Standing Vertical")
                            )
                            result["maxVertical"] = _safe_float(
                                player_row.get("MAX_VERTICAL_LEAP") or player_row.get("Max Vertical")
                            )
                            result["benchPress"] = _safe_float(
                                player_row.get("BENCH_PRESS") or player_row.get("Bench Press")
                            )
                            break
                    if any(v is not None for v in [result.get("laneAgility"), result.get("shuttleRun")]):
                        break
                except Exception as exc:
                    logger.debug("[nba_combine] Stats fetch failed for season %s: %s", season_str, exc)

        if not result:
            logger.warning("[nba_combine] No combine data found for %s", name)
            return {}

        result["source"] = "nba_combine"
        logger.info("[nba_combine] Found combine data for %s", name)
        return result

    except Exception as exc:
        logger.warning("[nba_combine] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
