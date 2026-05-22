"""
Rivals.com prospect data source.
Fetches prospect bio, rating, and recruiting info from n.rivals.com.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

BASE_URL = "https://n.rivals.com/content/prospects"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-"))


def _parse_height(raw: str) -> Optional[str]:
    """Convert '6-2' or '6\'2"' → '6\'2"'."""
    raw = raw.strip()
    m = re.match(r"(\d)['\-](\d{1,2})", raw)
    if m:
        return f"{m.group(1)}'{m.group(2)}\""
    return raw or None


def _parse_weight(raw: str) -> Optional[int]:
    m = re.search(r"(\d{2,3})", raw)
    return int(m.group(1)) if m else None


def _parse_stars(raw: str) -> Optional[int]:
    # Count filled star characters or digits
    filled = raw.count("★")
    if filled:
        return filled
    m = re.search(r"(\d)", raw)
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
    Fetch prospect data from Rivals.

    Parameters
    ----------
    name : str
        Prospect full name.
    sport : str
        Sport slug (football, basketball, baseball).
    position : str, optional
        Position filter (not used in URL, but stored in return).
    gradYear : int, optional
        Grad year filter.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial Prospect dict with Rivals data, or {} on failure.
    """
    slug = _slug(name)
    url = f"{BASE_URL}/{slug}"

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        html = await _get_html(url, client)
    except httpx.HTTPStatusError as exc:
        logger.warning("[rivals] HTTP %s for %s", exc.response.status_code, url)
        return {}
    except Exception as exc:
        logger.warning("[rivals] Failed to fetch %s: %s", url, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()

    try:
        soup = BeautifulSoup(html, "lxml")
        result: dict = {"rankingSource": "rivals"}

        # Name
        name_el = soup.select_one("h1.name, h1.prospect-name, [class*='name'] h1")
        if name_el:
            result["name"] = name_el.get_text(strip=True)

        # Position, height, weight from bio table or header metrics
        bio_rows = soup.select(".bio-item, .prospect-bio tr, [class*='bio'] [class*='item']")
        for row in bio_rows:
            label_el = row.select_one(".label, th, [class*='label']")
            value_el = row.select_one(".value, td, [class*='value']")
            if not label_el or not value_el:
                continue
            label = label_el.get_text(strip=True).lower()
            value = value_el.get_text(strip=True)
            if "pos" in label:
                result["position"] = value
            elif "height" in label or "ht" == label:
                result["height"] = _parse_height(value)
            elif "weight" in label or "wt" == label:
                result["weight"] = _parse_weight(value)
            elif "school" in label and "high" in label:
                result["highSchool"] = value
            elif "city" in label:
                result["highSchoolCity"] = value
            elif "state" in label:
                result["highSchoolState"] = value
            elif "year" in label or "class" in label:
                try:
                    result["gradYear"] = int(value)
                except ValueError:
                    pass

        # Rating / stars
        rating_el = soup.select_one(
            ".rating-value, [class*='rating'], .stars-value, [class*='stars']"
        )
        if rating_el:
            raw = rating_el.get_text(strip=True)
            try:
                result["rating"] = float(raw)
            except ValueError:
                stars = _parse_stars(raw)
                if stars:
                    result["stars"] = stars

        stars_el = soup.select_one("[class*='stars'], .star-rating")
        if stars_el and "stars" not in result:
            result["stars"] = _parse_stars(stars_el.get_text(strip=True))

        # National / position / state rankings
        for rank_item in soup.select("[class*='rank-item'], [class*='ranking-item']"):
            label_el = rank_item.select_one("[class*='label'], [class*='title']")
            value_el = rank_item.select_one("[class*='value'], [class*='rank']")
            if not label_el or not value_el:
                continue
            label = label_el.get_text(strip=True).lower()
            raw_rank = value_el.get_text(strip=True).lstrip("#")
            try:
                rank_val = int(raw_rank.replace(",", ""))
            except ValueError:
                continue
            if "natl" in label or "national" in label:
                result["nationalRanking"] = rank_val
            elif "pos" in label:
                result["positionRanking"] = rank_val
            elif "state" in label:
                result["stateRanking"] = rank_val

        # Committed school
        commit_el = soup.select_one("[class*='commit'] [class*='school'], [class*='committed']")
        if commit_el:
            result["committedTo"] = commit_el.get_text(strip=True)

        # Top offers list
        offer_els = soup.select("[class*='offer'] [class*='school'], [class*='offers'] li")
        if offer_els:
            result["offers"] = [el.get_text(strip=True) for el in offer_els if el.get_text(strip=True)]

        # Fallback: if gradYear not found, use parameter
        if "gradYear" not in result and gradYear:
            result["gradYear"] = gradYear

        logger.info("[rivals] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[rivals] Parse error for %s: %s", name, exc)
        return {}
