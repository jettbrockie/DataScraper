"""
NFL contract data scraper.
Aggregates contract details from Spotrac and Over The Cap in parallel.
"""
import asyncio
import logging
from typing import Optional

import httpx

from scrapers.pro.nfl.sources import spotrac_nfl
from scrapers.pro.nfl.sources import overthecap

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
    Scrape NFL contract data from Spotrac and Over The Cap.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Merged dict with contractValue, contractYears, annualAvgValue,
        capHit, deadCap, guaranteedMoney, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            spotrac_nfl.fetch_player(name=name, client=client),
            overthecap.fetch_player(name=name, client=client),
            return_exceptions=True,
        )
    finally:
        if _own_client:
            await client.aclose()

    merged: dict = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("[nfl_contracts] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            merged = _merge(merged, r)

    logger.info("[nfl_contracts] Scraped contract for %s", name)
    return merged
