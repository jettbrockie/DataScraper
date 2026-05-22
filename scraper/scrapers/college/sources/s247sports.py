"""
247Sports prospect data source.
Fetches prospect bio, rating, top schools, and national ranking.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

BASE_URL = "https://247sports.com/Player"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-"))


def _parse_height(raw: str) -> Optional[str]:
    raw = raw.strip()
    m = re.match(r"(\d)['\-](\d{1,2})", raw)
    if m:
        return f"{m.group(1)}'{m.group(2)}\""
    return raw or None


def _parse_weight(raw: str) -> Optional[int]:
    m = re.search(r"(\d{2,3})", raw)
    return int(m.group(1)) if m else None


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_prospect(
    name: str,
    sport: str,
    position: Optional[str] = None,
    gradYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch prospect data from 247Sports.

    Parameters
    ----------
    name : str
        Prospect full name.
    sport : str
        Sport slug (football, basketball, baseball).
    position : str, optional
        Position filter.
    gradYear : int, optional
        Grad year filter.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with 247Sports data, or {} on failure.
    """
    slug = _slug(name)
    url = f"{BASE_URL}/{slug}/"

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        html = await _get_html(url, client)
    except httpx.HTTPStatusError as exc:
        logger.warning("[247sports] HTTP %s for %s", exc.response.status_code, url)
        return {}
    except Exception as exc:
        logger.warning("[247sports] Failed to fetch %s: %s", url, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()

    try:
        soup = BeautifulSoup(html, "lxml")
        result: dict = {"rankingSource": "247sports"}

        # Name
        name_el = soup.select_one("h1.name, .player-name h1, [class*='player-name']")
        if name_el:
            result["name"] = name_el.get_text(strip=True)

        # Bio metrics (height, weight, position, school, etc.)
        for metric in soup.select(".bio-block, .metrics li, [class*='bio'] li, .vitals li"):
            text = metric.get_text(" ", strip=True)
            lower = text.lower()
            if "ft" in lower or "'" in text:
                result["height"] = _parse_height(text)
            elif re.search(r"\d{2,3}\s*lbs", lower):
                result["weight"] = _parse_weight(text)
            elif any(k in lower for k in ("pos:", "position:")):
                result["position"] = re.sub(r"pos(ition)?:\s*", "", text, flags=re.I).strip()
            elif "class" in lower or "year" in lower:
                m = re.search(r"(20\d{2})", text)
                if m:
                    result["gradYear"] = int(m.group(1))

        # Alternative: table-based bio
        for row in soup.select("table.player-info tr, .player-bio tr"):
            cells = row.select("td, th")
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True).lower()
                value = cells[1].get_text(strip=True)
                if "pos" in label:
                    result["position"] = value
                elif "ht" in label:
                    result["height"] = _parse_height(value)
                elif "wt" in label:
                    result["weight"] = _parse_weight(value)
                elif "high school" in label or "school" == label:
                    result["highSchool"] = value
                elif "city" in label:
                    result["highSchoolCity"] = value
                elif "state" in label:
                    result["highSchoolState"] = value
                elif "class" in label:
                    try:
                        result["gradYear"] = int(value)
                    except ValueError:
                        pass

        # Composite rating
        rating_el = soup.select_one(
            ".score, .composite-rating, [class*='score']:not([class*='school'])"
        )
        if rating_el:
            raw = rating_el.get_text(strip=True)
            try:
                result["rating"] = float(raw)
            except ValueError:
                pass

        # Stars
        stars_el = soup.select_one(".stars, [class*='stars']")
        if stars_el:
            filled = stars_el.get_text(strip=True).count("★")
            if not filled:
                m = re.search(r"(\d)", stars_el.get_text(strip=True))
                filled = int(m.group(1)) if m else None
            if filled:
                result["stars"] = filled

        # National / position / state rankings
        for rank_block in soup.select(".rankings-list li, [class*='rankings'] li, .rank-list li"):
            text = rank_block.get_text(" ", strip=True).lower()
            num_m = re.search(r"#?(\d+)", text)
            if not num_m:
                continue
            rank_val = int(num_m.group(1))
            if "natl" in text or "national" in text:
                result["nationalRanking"] = rank_val
            elif "pos" in text:
                result["positionRanking"] = rank_val
            elif "state" in text:
                result["stateRanking"] = rank_val

        # Top schools / offers
        school_els = soup.select(
            ".crystal-ball-pick .school, .offers-list .school-name, [class*='offers'] [class*='school']"
        )
        if school_els:
            result["offers"] = [s.get_text(strip=True) for s in school_els if s.get_text(strip=True)]

        # Committed school
        commit_el = soup.select_one(".committed .school, [class*='commit'] [class*='school']")
        if commit_el:
            result["committedTo"] = commit_el.get_text(strip=True)

        if "gradYear" not in result and gradYear:
            result["gradYear"] = gradYear

        logger.info("[247sports] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[247sports] Parse error for %s: %s", name, exc)
        return {}
