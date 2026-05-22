"""
On3.com prospect data source.
Fetches prospect bio, On3 NIL Valuation, and recruiting data.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

BASE_URL = "https://www.on3.com/db"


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
    Fetch prospect data from On3.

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
        Partial Prospect dict with On3 data, or {} on failure.
    """
    slug = _slug(name)
    url = f"{BASE_URL}/{sport}/{slug}/"

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        html = await _get_html(url, client)
    except httpx.HTTPStatusError as exc:
        logger.warning("[on3] HTTP %s for %s", exc.response.status_code, url)
        return {}
    except Exception as exc:
        logger.warning("[on3] Failed to fetch %s: %s", url, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()

    try:
        soup = BeautifulSoup(html, "lxml")
        result: dict = {"rankingSource": "on3"}

        # Name
        name_el = soup.select_one("h1, [class*='player-name'], [class*='prospect-name']")
        if name_el:
            result["name"] = name_el.get_text(strip=True)

        # Bio attributes - On3 uses data-attribute spans or definition lists
        for item in soup.select("[class*='bio-item'], [class*='attribute'], dl dt"):
            label_el = item
            value_el = item.find_next_sibling()
            label = label_el.get_text(strip=True).lower()
            value = value_el.get_text(strip=True) if value_el else ""
            if not value:
                continue
            if "pos" in label:
                result["position"] = value
            elif "ht" in label or "height" in label:
                result["height"] = _parse_height(value)
            elif "wt" in label or "weight" in label:
                result["weight"] = _parse_weight(value)
            elif "school" in label and "high" in label:
                result["highSchool"] = value
            elif "city" in label:
                result["highSchoolCity"] = value
            elif "state" in label:
                result["highSchoolState"] = value
            elif "class" in label or "grad" in label:
                try:
                    result["gradYear"] = int(value)
                except ValueError:
                    pass

        # Attempt data from Next.js __NEXT_DATA__ JSON
        script_tag = soup.find("script", id="__NEXT_DATA__")
        if script_tag:
            import json
            try:
                next_data = json.loads(script_tag.string or "{}")
                player_data = (
                    next_data.get("props", {})
                    .get("pageProps", {})
                    .get("player", {})
                )
                if player_data:
                    result["name"] = result.get("name") or player_data.get("fullName")
                    result["position"] = result.get("position") or player_data.get("position")
                    result["height"] = result.get("height") or player_data.get("height")
                    result["weight"] = result.get("weight") or player_data.get("weight")
                    result["highSchool"] = result.get("highSchool") or player_data.get("highSchool")
                    result["highSchoolCity"] = result.get("highSchoolCity") or player_data.get("city")
                    result["highSchoolState"] = result.get("highSchoolState") or player_data.get("state")
                    result["gradYear"] = result.get("gradYear") or player_data.get("classYear")

                    # On3 rating
                    rating = player_data.get("rating") or player_data.get("on3Rating")
                    if rating:
                        result["rating"] = float(rating)
                    stars = player_data.get("stars")
                    if stars:
                        result["stars"] = int(stars)

                    # Rankings
                    rankings = player_data.get("rankings", {})
                    result["nationalRanking"] = rankings.get("national")
                    result["positionRanking"] = rankings.get("position")
                    result["stateRanking"] = rankings.get("state")

                    # Commit
                    commit = player_data.get("commitment") or player_data.get("committedTeam")
                    if isinstance(commit, dict):
                        result["committedTo"] = commit.get("name")
                    elif isinstance(commit, str):
                        result["committedTo"] = commit

                    # NIL valuation (On3-specific)
                    nil_val = player_data.get("nilValuation") or player_data.get("on3NilValue")
                    if nil_val:
                        result["on3NilValuation"] = nil_val
            except (json.JSONDecodeError, AttributeError, TypeError):
                pass

        # HTML fallback: rating
        if "rating" not in result:
            rating_el = soup.select_one("[class*='rating-value'], [class*='on3-rating']")
            if rating_el:
                raw = rating_el.get_text(strip=True)
                try:
                    result["rating"] = float(raw)
                except ValueError:
                    pass

        if "gradYear" not in result and gradYear:
            result["gradYear"] = gradYear

        logger.info("[on3] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[on3] Parse error for %s: %s", name, exc)
        return {}
