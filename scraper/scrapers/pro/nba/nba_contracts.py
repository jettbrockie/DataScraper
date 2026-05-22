"""
NBA contract data scraper.
Aggregates contract details from Spotrac NBA and Basketball-GM
in parallel. Returns capHit, playerOption, teamOption, and birdRights.
"""
import asyncio
import logging
from typing import Optional

import httpx

from scrapers.pro.nba.sources import spotrac_nba
from scrapers.pro.nba.sources import basketball_gm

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
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Scrape NBA contract data from Spotrac and Basketball-GM.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Merged dict with capHit, playerOption, teamOption, birdRights,
        contractValue, contractYears, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            spotrac_nba.fetch_player(name=name, client=client),
            basketball_gm.fetch_player(name=name, client=client),
            return_exceptions=True,
        )
    finally:
        if _own_client:
            await client.aclose()

    merged: dict = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("[nba_contracts] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            merged = _merge(merged, r)

    logger.info("[nba_contracts] Scraped contract for %s", name)
    return merged
