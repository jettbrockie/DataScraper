"""
ScoutHQ Scraper API
FastAPI server that routes prospect scrape requests to the appropriate
sport/league scrapers and merges results from multiple sources.
"""
import asyncio
import logging
import os
import time
from collections import defaultdict
from datetime import datetime
from typing import Literal, Optional
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── College scrapers ──────────────────────────────────────────────────────────
from scrapers.college import football as college_football
from scrapers.college import basketball as college_basketball
from scrapers.college import baseball as college_baseball

# ── Pro NFL scrapers ──────────────────────────────────────────────────────────
from scrapers.pro.nfl import nfl_roster
from scrapers.pro.nfl import nfl_draft
from scrapers.pro.nfl import nfl_contracts

# ── Pro NBA scrapers ──────────────────────────────────────────────────────────
from scrapers.pro.nba import nba_roster
from scrapers.pro.nba import nba_draft

# ── Pro MLB scrapers ──────────────────────────────────────────────────────────
from scrapers.pro.mlb import mlb_roster
from scrapers.pro.mlb import mlb_contracts
from scrapers.pro.mlb import mlb_minors
from scrapers.pro.mlb.sources import fangraphs
from scrapers.pro.mlb.sources import statcast

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────

API_VERSION = "1.0.0"
RATE_LIMIT_REQUESTS = 10   # per window
RATE_LIMIT_WINDOW   = 60   # seconds

DEFAULT_HEADERS = {
    "User-Agent": os.getenv("USER_AGENT", "ScoutHQ/1.0"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
}

# ── In-memory rate-limit tracker: {ip: [(timestamp, count), ...]} ─────────────
_rate_limit_store: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit(ip: str) -> bool:
    """Return True if request is allowed; False if rate-limited."""
    now = time.monotonic()
    window_start = now - RATE_LIMIT_WINDOW
    timestamps = _rate_limit_store[ip]
    # Purge old entries
    timestamps[:] = [t for t in timestamps if t > window_start]
    if len(timestamps) >= RATE_LIMIT_REQUESTS:
        return False
    timestamps.append(now)
    return True


# ── Application ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="ScoutHQ Scraper API",
    version=API_VERSION,
    description="Prospect data aggregation service for ScoutHQ sports scouting SaaS.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    name: str
    sport: Literal["football", "basketball", "baseball"]
    orgType: Literal["college", "pro"]
    league: Optional[Literal["NFL", "NBA", "MLB"]] = None
    division: Optional[str] = None
    position: Optional[str] = None
    gradYear: Optional[int] = None
    draftYear: Optional[int] = None
    includeMinors: Optional[bool] = False


# ── Helper: merge partial dicts ───────────────────────────────────────────────

def _merge(*dicts) -> dict:
    """Left-to-right merge; later dicts win on key conflicts, skipping None values."""
    merged: dict = {}
    for d in dicts:
        if isinstance(d, dict):
            for k, v in d.items():
                if v is not None or k not in merged:
                    merged[k] = v
    return merged


def _base_envelope(request: ScrapeRequest) -> dict:
    return {
        "id": str(uuid4()),
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "name": request.name,
        "sport": request.sport,
        "orgType": request.orgType,
        "league": request.league,
        "position": request.position,
    }


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": API_VERSION}


@app.post("/scrape")
async def scrape(request: Request, body: ScrapeRequest) -> dict:
    # ── Rate limiting ──────────────────────────────────────────────────────────
    client_ip = request.client.host if request.client else "unknown"
    if not _check_rate_limit(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Max 10 requests per minute per IP.",
        )

    logger.info(
        "Scrape request: name=%r sport=%s orgType=%s league=%s",
        body.name, body.sport, body.orgType, body.league,
    )

    base = _base_envelope(body)

    async with httpx.AsyncClient(
        headers=DEFAULT_HEADERS,
        timeout=httpx.Timeout(20.0, connect=5.0),
        follow_redirects=True,
    ) as client:
        if body.orgType == "college":
            prospect = await _scrape_college(body, client)
        elif body.orgType == "pro":
            prospect = await _scrape_pro(body, client)
        else:
            raise HTTPException(status_code=400, detail="Unknown orgType")

    return _merge(base, prospect)


# ── College routing ───────────────────────────────────────────────────────────

async def _scrape_college(body: ScrapeRequest, client: httpx.AsyncClient) -> dict:
    kwargs = dict(
        name=body.name,
        division=body.division,
        position=body.position,
        gradYear=body.gradYear,
        client=client,
    )
    if body.sport == "football":
        return await college_football.scrape(**kwargs)
    elif body.sport == "basketball":
        return await college_basketball.scrape(**kwargs)
    elif body.sport == "baseball":
        return await college_baseball.scrape(**kwargs)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown college sport: {body.sport}")


# ── Pro routing ───────────────────────────────────────────────────────────────

async def _scrape_pro(body: ScrapeRequest, client: httpx.AsyncClient) -> dict:
    league = (body.league or "").upper()

    if league == "NFL":
        return await _scrape_nfl(body, client)
    elif league == "NBA":
        return await _scrape_nba(body, client)
    elif league == "MLB":
        return await _scrape_mlb(body, client)
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown pro league: {body.league}. Expected NFL, NBA, or MLB.",
        )


async def _scrape_nfl(body: ScrapeRequest, client: httpx.AsyncClient) -> dict:
    name       = body.name
    position   = body.position
    draft_year = body.draftYear

    results = await asyncio.gather(
        nfl_roster.scrape(name=name, position=position, draftYear=draft_year, client=client),
        nfl_draft.scrape(name=name, draftYear=draft_year, client=client),
        nfl_contracts.scrape(name=name, client=client),
        return_exceptions=True,
    )

    merged: dict = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("NFL scrape source failed: %s", r)
        elif isinstance(r, dict):
            merged = _merge(merged, r)
    return merged


async def _scrape_nba(body: ScrapeRequest, client: httpx.AsyncClient) -> dict:
    name       = body.name
    position   = body.position
    draft_year = body.draftYear

    results = await asyncio.gather(
        nba_roster.scrape(name=name, position=position, client=client),
        nba_draft.scrape(name=name, draftYear=draft_year, client=client),
        return_exceptions=True,
    )

    merged: dict = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("NBA scrape source failed: %s", r)
        elif isinstance(r, dict):
            merged = _merge(merged, r)
    return merged


async def _scrape_mlb(body: ScrapeRequest, client: httpx.AsyncClient) -> dict:
    name       = body.name
    position   = body.position
    draft_year = body.draftYear

    tasks = [
        mlb_roster.scrape(name=name, position=position, client=client),
        mlb_contracts.scrape(name=name, client=client),
        fangraphs.fetch_player(name=name, client=client),
        statcast.fetch_player(name=name, client=client),
    ]
    if body.includeMinors:
        tasks.append(mlb_minors.scrape(name=name, client=client))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    merged: dict = {}
    for r in results:
        if isinstance(r, Exception):
            logger.warning("MLB scrape source failed: %s", r)
        elif isinstance(r, dict):
            merged = _merge(merged, r)
    return merged
