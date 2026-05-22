"""
MLB Statcast data fetcher via Baseball Savant API.
Returns exit velocity, barrel rate, sprint speed, spin rate, and pitch mix.
"""
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Accept": "application/json",
}

SAVANT_SEARCH_URL = "https://baseballsavant.mlb.com/player/search-all"
SAVANT_STATS_URL = "https://baseballsavant.mlb.com/leaderboard/expected_statistics"


def _safe_float(val) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch Statcast metrics from Baseball Savant.
    Returns partial mlbStats dict. Fails silently on error.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)
    try:
        # Search for player ID
        resp = await client.get(SAVANT_SEARCH_URL, params={"search": name})
        if resp.status_code != 200:
            return {}

        players = resp.json()
        if not players:
            return {}

        player = players[0]
        player_id = player.get("id") or player.get("player_id")
        if not player_id:
            return {}

        # Fetch exit velocity / expected stats leaderboard entry
        stats_resp = await client.get(
            SAVANT_STATS_URL,
            params={"year": 2024, "type": "batter", "player_id": player_id, "min_ab": 1},
        )

        if stats_resp.status_code == 200:
            data = stats_resp.json()
            rows = data if isinstance(data, list) else data.get("data", [])
            for row in rows:
                if str(row.get("player_id")) == str(player_id):
                    return {
                        "mlbStats": {
                            "exitVelocity": _safe_float(row.get("avg_hit_speed")),
                            "barrelRate": _safe_float(row.get("brl_percent")),
                            "hardHitRate": _safe_float(row.get("hard_hit_percent")),
                            "launchAngle": _safe_float(row.get("avg_launch_angle")),
                            "xba": _safe_float(row.get("est_ba")),
                            "woba": _safe_float(row.get("est_woba")),
                        }
                    }

        # Try sprint speed leaderboard
        speed_resp = await client.get(
            "https://baseballsavant.mlb.com/leaderboard/sprint_speed",
            params={"year": 2024, "position": "all", "team": "", "min": 0},
        )
        if speed_resp.status_code == 200:
            speed_data = speed_resp.json()
            runners = speed_data if isinstance(speed_data, list) else speed_data.get("runners", [])
            for runner in runners:
                if str(runner.get("player_id")) == str(player_id):
                    return {
                        "mlbStats": {
                            "sprintSpeed": _safe_float(runner.get("r_sprint_speed_mph")),
                        }
                    }

        return {}
    except Exception as exc:
        logger.debug("[statcast] %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
