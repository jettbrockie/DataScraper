"""
ESPN MLB player data source — uses the ESPN unofficial JSON API.
"""
import logging
import re
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Accept": "application/json",
    "Origin": "https://www.espn.com",
    "Referer": "https://www.espn.com/mlb/",
}

ESPN_SEARCH_URL = "https://site.api.espn.com/apis/search/v2"
ESPN_ATHLETE_URL = "https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/athletes/{player_id}"


def _safe_float(val) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _safe_int(val) -> Optional[int]:
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch MLB player data from ESPN API.
    Returns partial Prospect dict or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        # Search for player
        resp = await client.get(
            ESPN_SEARCH_URL,
            params={"query": name, "sport": "baseball", "limit": 5},
        )
        if resp.status_code != 200:
            return {}

        data = resp.json()
        results = data.get("results") or []
        player_id = None

        for r in results:
            items = r.get("contents") or []
            for item in items:
                if item.get("type") == "athlete":
                    player_id = item.get("id")
                    break
            if player_id:
                break

        if not player_id:
            return {}

        athlete_resp = await client.get(
            ESPN_ATHLETE_URL.format(player_id=player_id)
        )
        if athlete_resp.status_code != 200:
            return {}

        athlete_data = athlete_resp.json()
        athlete = athlete_data.get("athlete") or {}

        result: dict = {
            "name": athlete.get("displayName") or name,
            "position": (athlete.get("position") or {}).get("abbreviation"),
            "currentTeam": ((athlete.get("team") or {}).get("displayName")),
            "height": athlete.get("displayHeight"),
            "weight": athlete.get("weight"),
            "age": athlete.get("age"),
            "jerseyNumber": athlete.get("jersey"),
            "imageUrl": ((athlete.get("headshot") or {}).get("href")),
        }

        # Remove None values
        result = {k: v for k, v in result.items() if v is not None}

        # Stats
        stats_raw = athlete.get("statistics") or {}
        splits = stats_raw.get("splits") or {}
        categories = splits.get("categories") or []

        mlb_stats: dict = {}
        for cat in categories:
            cat_name = cat.get("name", "").lower()
            stats = cat.get("stats") or []
            for stat in stats:
                sname = stat.get("name", "").lower()
                val = stat.get("value")
                if sname in ("avg", "battingaverage"):
                    mlb_stats["avg"] = _safe_float(val)
                elif sname in ("obp", "onbasepercentage"):
                    mlb_stats["obp"] = _safe_float(val)
                elif sname in ("slg", "sluggingpercentage"):
                    mlb_stats["slg"] = _safe_float(val)
                elif sname in ("ops",):
                    mlb_stats["ops"] = _safe_float(val)
                elif sname in ("hr", "homeruns"):
                    mlb_stats["homeRuns"] = _safe_int(val)
                elif sname in ("rbi",):
                    mlb_stats["rbi"] = _safe_int(val)
                elif sname in ("sb", "stolenbases"):
                    mlb_stats["stolenBases"] = _safe_int(val)
                elif sname in ("era",):
                    mlb_stats["era"] = _safe_float(val)
                elif sname in ("whip",):
                    mlb_stats["whip"] = _safe_float(val)
                elif sname in ("so", "strikeouts"):
                    mlb_stats["strikeouts"] = _safe_int(val)

        if mlb_stats:
            result["mlbStats"] = mlb_stats

        result["source"] = "espn_mlb"
        logger.info("[espn_mlb] Scraped %s", name)
        return result

    except Exception as exc:
        logger.debug("[espn_mlb] %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
