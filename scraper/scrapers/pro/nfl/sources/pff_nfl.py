"""
PFF (Pro Football Focus) NFL data source.
PFF data is behind a paywall; this module returns mock data with a warning
when the API is not accessible, and logs accordingly.
In production, replace the mock path with your PFF API credentials.
"""
import logging
import os
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

PFF_API_KEY = os.getenv("PFF_API_KEY", "")
PFF_API_BASE = "https://api.pff.com/v1"
PFF_PLAYER_SEARCH = f"{PFF_API_BASE}/players/search"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(2))
async def _get_json(url: str, headers: dict, client: httpx.AsyncClient) -> dict:
    resp = await client.get(url, headers=headers)
    resp.raise_for_status()
    return resp.json()


def _mock_data(name: str) -> dict:
    """Return a realistic mock PFF grade dict with a source=mock flag."""
    logger.warning(
        "[pff_nfl] PFF API not accessible (no PFF_API_KEY configured). "
        "Returning mock data for %s. Set PFF_API_KEY env var for live data.",
        name,
    )
    return {
        "pffGrade": None,
        "coverageGrade": None,
        "passRushGrade": None,
        "runDefenseGrade": None,
        "offensiveGrade": None,
        "source": "mock",
        "pffMockReason": "PFF API key not configured",
    }


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch PFF grade data for an NFL player.

    Requires a valid PFF_API_KEY environment variable. If not set,
    returns a mock dict with source='mock' and logs a warning.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with pffGrade, coverageGrade, and related fields,
        or mock dict if PFF is not accessible.
    """
    if not PFF_API_KEY:
        return _mock_data(name)

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    headers = {
        "Authorization": f"Bearer {PFF_API_KEY}",
        "Accept": "application/json",
    }

    try:
        # Search for player
        try:
            search_data = await _get_json(
                f"{PFF_PLAYER_SEARCH}?name={quote_plus(name)}",
                headers,
                client,
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                logger.warning("[pff_nfl] PFF auth failed (HTTP %s). Returning mock.", exc.response.status_code)
                return _mock_data(name)
            logger.warning("[pff_nfl] HTTP %s for %s", exc.response.status_code, name)
            return {}
        except Exception as exc:
            logger.warning("[pff_nfl] Search failed for %s: %s — returning mock", name, exc)
            return _mock_data(name)

        players = search_data.get("players") or search_data.get("data") or []
        if not players:
            logger.warning("[pff_nfl] No PFF player found for %s", name)
            return {}

        name_lower = name.lower()
        player = None
        for p in players:
            full = (p.get("full_name") or p.get("name") or "").lower()
            if all(part in full for part in name_lower.split()):
                player = p
                break
        if not player:
            player = players[0]

        player_id = player.get("player_id") or player.get("id")
        if not player_id:
            return {}

        # Fetch grades
        try:
            grades_data = await _get_json(
                f"{PFF_API_BASE}/players/{player_id}/grades",
                headers,
                client,
            )
        except Exception as exc:
            logger.warning("[pff_nfl] Grades fetch failed for %s: %s", name, exc)
            return _mock_data(name)

        result: dict = {}
        grades = grades_data.get("grades") or grades_data.get("data") or {}
        if isinstance(grades, list) and grades:
            grades = grades[0]

        if isinstance(grades, dict):
            result["pffGrade"] = grades.get("overall") or grades.get("grade")
            result["coverageGrade"] = grades.get("coverage")
            result["passRushGrade"] = grades.get("pass_rush")
            result["runDefenseGrade"] = grades.get("run_defense")
            result["offensiveGrade"] = grades.get("offense")
            result["source"] = "pff_nfl"
            result["season"] = grades.get("season")

        logger.info("[pff_nfl] Scraped PFF grades for %s", name)
        return result

    except Exception as exc:
        logger.warning("[pff_nfl] Unexpected error for %s: %s — returning mock", name, exc)
        return _mock_data(name)
    finally:
        if _own_client:
            await client.aclose()
