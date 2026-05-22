"""
NBA roster scraper.
Aggregates player bio and statistics from Basketball-Reference and ESPN
in parallel. Merges results into a unified Prospect dict.
"""
import asyncio
import logging
from typing import Optional
from uuid import uuid4
from datetime import datetime

import httpx

from scrapers.pro.nba.sources import bref_nba
from scrapers.pro.nba.sources import espn_nba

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
    Scrape NBA player roster data from Basketball-Reference and ESPN.

    Parameters
    ----------
    name : str
        Player full name.
    position : str, optional
        Player position (PG, SG, SF, PF, C).
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Merged Prospect dict with NBA stats and bio fields.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            bref_nba.fetch_player(name=name, client=client),
            espn_nba.fetch_player(name=name, client=client),
            return_exceptions=True,
        )
    finally:
        if _own_client:
            await client.aclose()

    base: dict = {
        "id": str(uuid4()),
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "name": name,
        "sport": "basketball",
        "orgType": "pro",
        "league": "NBA",
        "position": position,
        "currentTeam": None,
        "height": None,
        "weight": None,
        "age": None,
        "experience": None,
        "college": None,
        "nbaStats": {
            # Per-game averages
            "ppg": None,
            "rpg": None,
            "apg": None,
            "spg": None,
            "bpg": None,
            "topg": None,
            # Shooting
            "fgPct": None,
            "threePPct": None,
            "ftPct": None,
            # Advanced
            "per": None,
            "tsPercent": None,
            "winShares": None,
            "vorp": None,
            "bpm": None,
            "obpm": None,
            "dbpm": None,
            "usagePct": None,
            "trueShootingAttempts": None,
            # Misc
            "gamesPlayed": None,
            "minutesPerGame": None,
            "season": None,
        },
    }

    for r in results:
        if isinstance(r, Exception):
            logger.warning("[nba_roster] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            stats_update = r.pop("nbaStats", {}) or {}
            base = _merge(base, r)
            if stats_update and isinstance(base.get("nbaStats"), dict):
                base["nbaStats"] = _merge(base["nbaStats"], stats_update)

    logger.info("[nba_roster] Scraped %s", name)
    return base
