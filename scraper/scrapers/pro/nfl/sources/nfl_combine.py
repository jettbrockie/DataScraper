"""
NFL Combine data source.
Downloads the nflverse combine CSV from GitHub and looks up
combine measurements for a player.
"""
import asyncio
import csv
import io
import logging
import re
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

NFLVERSE_COMBINE_CSV = (
    "https://github.com/nflverse/nflverse-data/releases/download/combine/combine.csv"
)

# In-memory cache
_combine_cache: Optional[list] = None
_combine_cache_lock = asyncio.Lock()


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _download_csv(client: httpx.AsyncClient) -> str:
    resp = await client.get(NFLVERSE_COMBINE_CSV)
    resp.raise_for_status()
    return resp.text


async def _get_combine_data(client: httpx.AsyncClient) -> list:
    """Return combine rows, downloading CSV if not cached."""
    global _combine_cache
    async with _combine_cache_lock:
        if _combine_cache is not None:
            return _combine_cache
        try:
            csv_text = await _download_csv(client)
            reader = csv.DictReader(io.StringIO(csv_text))
            _combine_cache = list(reader)
            logger.info("[nfl_combine] Loaded %d combine records", len(_combine_cache))
        except Exception as exc:
            logger.error("[nfl_combine] Failed to download combine CSV: %s", exc)
            return []
    return _combine_cache


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z ]", "", name.lower().strip())


def _safe_float(val: str) -> Optional[float]:
    try:
        return float(str(val).strip())
    except (ValueError, TypeError):
        return None


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NFL Combine measurements for a player from the nflverse dataset.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with fortyTime, verticalLeap, broadJump, benchPress, threeCone,
        shuttleRun, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)

    try:
        rows = await _get_combine_data(client)
        if not rows:
            return {}

        name_norm = _normalize_name(name)
        candidates = []
        for row in rows:
            row_name = _normalize_name(
                row.get("player_name") or row.get("full_name") or row.get("name") or ""
            )
            if row_name == name_norm:
                candidates.append(row)

        if not candidates:
            # Partial match fallback
            last = name_norm.split()[-1] if name_norm.split() else ""
            first = name_norm.split()[0] if name_norm.split() else ""
            for row in rows:
                row_name = _normalize_name(
                    row.get("player_name") or row.get("full_name") or row.get("name") or ""
                )
                if last and first and last in row_name and first in row_name:
                    candidates.append(row)

        if not candidates:
            logger.warning("[nfl_combine] No combine record found for %s", name)
            return {}

        # Use most recent record
        def sort_key(r):
            try:
                return -int(r.get("season") or r.get("year") or 0)
            except ValueError:
                return 0

        candidates.sort(key=sort_key)
        row = candidates[0]

        result: dict = {}

        # Standard nflverse combine column names
        forty = _safe_float(row.get("forty_yards") or row.get("forty") or row.get("forty_yd"))
        if forty:
            result["fortyTime"] = forty

        vertical = _safe_float(row.get("vertical") or row.get("vertical_leap"))
        if vertical:
            result["verticalLeap"] = vertical

        broad = _safe_float(row.get("broad_jump") or row.get("broad"))
        if broad:
            result["broadJump"] = broad

        bench = _safe_float(row.get("bench_press") or row.get("bench") or row.get("bench_reps"))
        if bench:
            result["benchPress"] = int(bench)

        three_cone = _safe_float(row.get("three_cone") or row.get("cone"))
        if three_cone:
            result["threeCone"] = three_cone

        shuttle = _safe_float(row.get("shuttle") or row.get("twenty_yd_shuttle"))
        if shuttle:
            result["shuttleRun"] = shuttle

        # Position and year
        pos = row.get("position") or row.get("pos")
        if pos:
            result["combinePosition"] = pos

        yr = row.get("season") or row.get("year")
        if yr:
            try:
                result["combineYear"] = int(yr)
            except ValueError:
                pass

        if result:
            result["source"] = "nflverse_combine"

        logger.info("[nfl_combine] Found combine data for %s", name)
        return result

    except Exception as exc:
        logger.warning("[nfl_combine] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
