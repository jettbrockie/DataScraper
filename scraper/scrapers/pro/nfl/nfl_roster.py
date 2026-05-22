"""
NFL roster scraper.
Aggregates player bio and statistics from ESPN NFL and Pro-Football-Reference
in parallel. Merges results into a unified Prospect dict.
"""
import asyncio
import logging
from typing import Optional
from uuid import uuid4
from datetime import datetime

import httpx

from scrapers.pro.nfl.sources import espn_nfl
from scrapers.pro.nfl.sources import pfref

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
    draftYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Scrape NFL player roster data from ESPN and Pro-Football-Reference.

    Parameters
    ----------
    name : str
        Player full name.
    position : str, optional
        Player position abbreviation (QB, RB, WR, etc.).
    draftYear : int, optional
        Year player was drafted (used for disambiguation).
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Merged Prospect dict with NFL stats and bio fields.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            espn_nfl.fetch_player(name=name, client=client),
            pfref.fetch_player(name=name, client=client),
            return_exceptions=True,
        )
    finally:
        if _own_client:
            await client.aclose()

    base: dict = {
        "id": str(uuid4()),
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "name": name,
        "sport": "football",
        "orgType": "pro",
        "league": "NFL",
        "position": position,
        # NFL stats structure
        "nflStats": {
            # Passing
            "passingYards": None,
            "passingTouchdowns": None,
            "interceptions": None,
            "completionPct": None,
            "passerRating": None,
            # Rushing
            "rushingYards": None,
            "rushingTouchdowns": None,
            "yardsPerCarry": None,
            # Receiving
            "receptions": None,
            "receivingYards": None,
            "receivingTouchdowns": None,
            "yardsPerReception": None,
            # Defense
            "tackles": None,
            "sacks": None,
            "interceptionsDef": None,
            "forcedFumbles": None,
            "passesDefended": None,
            # General
            "gamesPlayed": None,
            "gamesStarted": None,
            "season": None,
        },
        "currentTeam": None,
        "height": None,
        "weight": None,
        "age": None,
        "experience": None,
        "college": None,
    }

    for r in results:
        if isinstance(r, Exception):
            logger.warning("[nfl_roster] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            # Merge top-level fields
            stats_update = r.pop("nflStats", {}) or {}
            base = _merge(base, r)
            # Deep merge nflStats
            if stats_update and isinstance(base.get("nflStats"), dict):
                base["nflStats"] = _merge(base["nflStats"], stats_update)

    logger.info("[nfl_roster] Scraped %s", name)
    return base
