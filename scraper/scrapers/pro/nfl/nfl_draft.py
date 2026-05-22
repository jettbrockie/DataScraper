"""
NFL draft data scraper.
Downloads the nflverse draft picks CSV from GitHub and looks up
the player by name to return draft year, round, and pick number.
"""
import asyncio
import csv
import io
import logging
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

NFLVERSE_DRAFT_CSV = (
    "https://github.com/nflverse/nflverse-data/releases/download/draft_picks/draft_picks.csv"
)

# In-memory cache so we only download the CSV once per process lifetime
_draft_cache: Optional[list] = None
_draft_cache_lock = asyncio.Lock()


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _download_csv(client: httpx.AsyncClient) -> str:
    resp = await client.get(NFLVERSE_DRAFT_CSV)
    resp.raise_for_status()
    return resp.text


async def _get_draft_data(client: httpx.AsyncClient) -> list:
    """Return draft pick rows, downloading CSV if not cached."""
    global _draft_cache
    async with _draft_cache_lock:
        if _draft_cache is not None:
            return _draft_cache
        try:
            csv_text = await _download_csv(client)
            reader = csv.DictReader(io.StringIO(csv_text))
            _draft_cache = list(reader)
            logger.info("[nfl_draft] Loaded %d draft pick records from nflverse", len(_draft_cache))
        except Exception as exc:
            logger.error("[nfl_draft] Failed to download draft CSV: %s", exc)
            return []
    return _draft_cache


def _normalize_name(name: str) -> str:
    """Lowercase, strip punctuation for fuzzy matching."""
    import re
    return re.sub(r"[^a-z ]", "", name.lower().strip())


def _find_player(rows: list, name: str, draft_year: Optional[int]) -> Optional[dict]:
    """Find the best-matching draft pick row for a player name."""
    name_norm = _normalize_name(name)
    candidates = []
    for row in rows:
        row_name = _normalize_name(row.get("full_name") or row.get("player_name") or "")
        if row_name == name_norm:
            candidates.append(row)

    if not candidates:
        # Try last-name match as fallback
        last = name_norm.split()[-1] if name_norm.split() else name_norm
        for row in rows:
            row_name = _normalize_name(row.get("full_name") or row.get("player_name") or "")
            if row_name.endswith(last) and last:
                candidates.append(row)

    if not candidates:
        return None

    # If draftYear specified, prefer matching rows
    if draft_year:
        year_str = str(draft_year)
        year_matches = [r for r in candidates if r.get("season") == year_str or r.get("year") == year_str]
        if year_matches:
            return year_matches[0]

    # Return most recent draft record
    def sort_key(r):
        try:
            return -int(r.get("season") or r.get("year") or 0)
        except ValueError:
            return 0

    candidates.sort(key=sort_key)
    return candidates[0]


async def scrape(
    name: str,
    draftYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Look up NFL draft pick information for a player.

    Parameters
    ----------
    name : str
        Player full name.
    draftYear : int, optional
        Expected draft year (used for disambiguation).
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Dict with draftYear, draftRound, draftPick, draftTeam, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)

    try:
        rows = await _get_draft_data(client)
        if not rows:
            return {}

        row = _find_player(rows, name, draftYear)
        if not row:
            logger.warning("[nfl_draft] No draft record found for %s", name)
            return {}

        result: dict = {}
        # Field names vary between nflverse CSV versions
        year_val = row.get("season") or row.get("year")
        if year_val:
            try:
                result["draftYear"] = int(year_val)
            except ValueError:
                pass

        round_val = row.get("round")
        if round_val:
            try:
                result["draftRound"] = int(round_val)
            except ValueError:
                pass

        pick_val = row.get("pick")
        if pick_val:
            try:
                result["draftPick"] = int(pick_val)
            except ValueError:
                pass

        team_val = row.get("team") or row.get("draft_team")
        if team_val:
            result["draftTeam"] = team_val

        college_val = row.get("college")
        if college_val:
            result["college"] = college_val

        position_val = row.get("position")
        if position_val:
            result["position"] = position_val

        logger.info("[nfl_draft] Found draft info for %s: %s", name, result)
        return result

    except Exception as exc:
        logger.warning("[nfl_draft] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
