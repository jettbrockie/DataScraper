"""
College baseball prospect scraper.
Aggregates data from 247sports, Rivals, On3, MaxPreps, PerfectGame,
and PG Crosschecker. All sources run in parallel; failures are skipped.
"""
import asyncio
import logging
from typing import Optional
from uuid import uuid4
from datetime import datetime

import httpx

from scrapers.college.sources import rivals
from scrapers.college.sources import s247sports
from scrapers.college.sources import on3
from scrapers.college.sources import maxpreps
from scrapers.college.sources import transferportal
from scrapers.college.sources import perfectgame
from scrapers.college.sources import pgcrosschecker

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
    division: Optional[str] = None,
    position: Optional[str] = None,
    gradYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Scrape college baseball prospect data from multiple sources in parallel.

    Includes baseball-specific sources: PerfectGame and PG Crosschecker,
    which provide velocity, scouting grades, and national rankings.

    Parameters
    ----------
    name : str
        Full name of the prospect.
    division : str, optional
        NCAA division (e.g. "D1", "D2", "JUCO").
    position : str, optional
        Position (e.g. "RHP", "LHP", "C", "SS", "OF").
    gradYear : int, optional
        High school graduation / recruiting class year.
    client : httpx.AsyncClient, optional
        Shared HTTP client. If None, a new one is created.

    Returns
    -------
    dict
        Merged Prospect dict with college baseball and PG-specific fields.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)

    try:
        results = await asyncio.gather(
            rivals.fetch_prospect(
                name=name, sport="baseball", position=position,
                gradYear=gradYear, client=client,
            ),
            s247sports.fetch_prospect(
                name=name, sport="baseball", position=position,
                gradYear=gradYear, client=client,
            ),
            on3.fetch_prospect(
                name=name, sport="baseball", position=position,
                gradYear=gradYear, client=client,
            ),
            maxpreps.fetch_prospect(
                name=name, sport="baseball", position=position,
                gradYear=gradYear, client=client,
            ),
            transferportal.fetch_prospect(
                name=name, sport="baseball", client=client,
            ),
            perfectgame.fetch_prospect(name=name, client=client),
            pgcrosschecker.fetch_prospect(name=name, client=client),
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
        "orgType": "college",
        "division": division,
        "position": position,
        "gradYear": gradYear,
        # General recruiting fields
        "rating": None,
        "stars": None,
        "nationalRanking": None,
        "positionRanking": None,
        "stateRanking": None,
        "highSchool": None,
        "highSchoolCity": None,
        "highSchoolState": None,
        "committedTo": None,
        "offers": [],
        "transferPortalStatus": None,
        "previousCollege": None,
        "eligibilityRemaining": None,
        "height": None,
        "weight": None,
        # Baseball / PerfectGame-specific fields
        "velocity": None,
        "perfectGameRanking": None,
        "pgCrosscheckerGrade": None,
        "era": None,
        "whip": None,
        "battingAvg": None,
        "obp": None,
        "slugging": None,
        "rankingSources": [],
    }

    for r in results:
        if isinstance(r, Exception):
            logger.warning("[college/baseball] Source failed: %s", r)
        elif isinstance(r, dict) and r:
            if r.get("rankingSource"):
                base["rankingSources"].append(r.pop("rankingSource"))
            base = _merge(base, r)

    logger.info("[college/baseball] Scraped prospect: %s", name)
    return base
