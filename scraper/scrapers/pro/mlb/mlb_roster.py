"""
MLB roster scraper.
Aggregates player bio and statistics from Baseball-Reference and ESPN in parallel.
"""
import asyncio
import logging
from typing import Optional
from uuid import uuid4
from datetime import datetime

import httpx

from scrapers.pro.mlb.sources import bref_mlb
from scrapers.pro.mlb.sources import espn_mlb

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def _merge(*dicts) -> dict:
    merged: dict = {}
    for d in dicts:
        if isinstance(d, dict):
            for k, v in d.items():
                if v is not None or k not in merged:
                    merged[k] = v
    return merged


async def scrape(
    name: str,
    position: Optional[str] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Scrape MLB player roster data from Baseball-Reference and ESPN.

    Parameters
    ----------
    name : str
        Player full name.
    position : str, optional
        Player position (SP, RP, C, 1B, 2B, 3B, SS, LF, CF, RF, DH).
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Merged Prospect dict with MLB stats and bio fields.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            bref_mlb.fetch_player(name=name, client=client),
            espn_mlb.fetch_player(name=name, client=client),
            return_exceptions=True,
        )
    finally:
        if _own_client:
            await client.aclose()

    base: dict = {
        "id": str(uuid4()),
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "name": name,
        "sport": "baseball",
        "orgType": "pro",
        "league": "MLB",
        "position": position,
        "currentTeam": None,
        "height": None,
        "weight": None,
        "age": None,
        "bats": None,
        "throws": None,
        "mlbStats": {
            # Hitting
            "avg": None,
            "obp": None,
            "slg": None,
            "ops": None,
            "opsPlus": None,
            "wrcPlus": None,
            "war": None,
            "homeRuns": None,
            "rbi": None,
            "stolenBases": None,
            "strikeoutRate": None,
            "walkRate": None,
            "babip": None,
            "iso": None,
            "woba": None,
            # Pitching
            "era": None,
            "fip": None,
            "xfip": None,
            "whip": None,
            "strikeoutsPer9": None,
            "walksPer9": None,
            "hrsPer9": None,
            "era_plus": None,
            "saves": None,
            "holds": None,
            "inningsPitched": None,
            # Misc
            "gamesPlayed": None,
            "gamesStarted": None,
            "season": None,
        },
        "serviceTime": None,
        "optionsRemaining": None,
        "minorLeagueLevel": None,
        "arbitrationEligible": None,
    }

    for r in results:
        if isinstance(r, Exception):
            logger.warning("[mlb_roster] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            stats_update = r.pop("mlbStats", {}) or {}
            base = _merge(base, r)
            if stats_update and isinstance(base.get("mlbStats"), dict):
                base["mlbStats"] = _merge(base["mlbStats"], stats_update)

    logger.info("[mlb_roster] Scraped %s", name)
    return base
