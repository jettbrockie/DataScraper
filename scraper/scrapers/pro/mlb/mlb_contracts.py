"""
MLB contract scraper — Spotrac.
Fetches current contract value, AAV, years remaining, and CBT implications.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "ScoutHQ/1.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

_CONTRACT_STATUS_MAP = {
    "active": "active",
    "free agent": "free_agent",
    "minor league": "minor_league",
    "option year": "option_year",
}


def _parse_money(text: str) -> Optional[float]:
    if not text:
        return None
    text = text.replace(",", "").replace("$", "").strip()
    if text.endswith("M"):
        try:
            return float(text[:-1]) * 1_000_000
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-").replace(".", ""))


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    slug = _slug(name)
    url = f"https://www.spotrac.com/mlb/player/{slug}/contract/"
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(headers=HEADERS, timeout=15.0, follow_redirects=True)
    try:
        resp = await client.get(url)
        if resp.status_code != 200:
            return {}
        soup = BeautifulSoup(resp.text, "lxml")
        return _parse_contract(soup)
    except Exception as exc:
        logger.debug("[mlb_contracts] %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()


def _parse_contract(soup: BeautifulSoup) -> dict:
    result: dict = {}

    total_el = soup.select_one(".contract-value span.total")
    if total_el:
        result["contractValue"] = _parse_money(total_el.get_text(strip=True))

    aav_el = soup.select_one(".contract-value span.aav")
    if aav_el:
        result["annualAvgValue"] = _parse_money(aav_el.get_text(strip=True))

    years_el = soup.select_one(".contract-value span.years")
    if years_el:
        try:
            result["contractYears"] = int(re.sub(r"\D", "", years_el.get_text()))
        except ValueError:
            pass

    status_el = soup.select_one(".contract-status")
    if status_el:
        raw = status_el.get_text(strip=True).lower()
        result["contractStatus"] = _CONTRACT_STATUS_MAP.get(raw, "active")

    # Service time
    st_el = soup.select_one('[data-label="Service Time"]')
    if st_el:
        try:
            result["serviceTime"] = float(re.sub(r"[^0-9.]", "", st_el.get_text()))
        except ValueError:
            pass

    return result


async def scrape(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    return await fetch_player(name=name, client=client)
