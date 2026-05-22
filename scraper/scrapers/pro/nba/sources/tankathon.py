"""
Tankathon NBA draft projection source.
Fetches projected draft year and round for NBA draft prospects
from tankathon.com big board.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

TANKATHON_BIG_BOARD = "https://www.tankathon.com/big_board"
TANKATHON_BASE = "https://www.tankathon.com"


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def fetch_player(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Fetch NBA draft projection data from Tankathon big board.

    Parameters
    ----------
    name : str
        Prospect full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with draftYear, projectedRound, projectedPick, tankathonRank,
        or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(TANKATHON_BIG_BOARD, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[tankathon] HTTP %s for big board", exc.response.status_code)
            return {}
        except Exception as exc:
            logger.warning("[tankathon] Big board fetch failed: %s", exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {}
        name_lower = name.lower()

        # Tankathon renders a table of prospects; each row has rank + name
        rows = soup.select("tr.prospect-row, tr[class*='player'], .player-row, tr")
        for row in rows:
            row_text = row.get_text(" ", strip=True)
            if all(part in row_text.lower() for part in name_lower.split()):
                cells = row.select("td")
                if not cells:
                    continue
                # Usually: rank | name | position | school | age | ...
                # Extract rank
                rank_m = re.search(r"^\s*(\d+)\s*$", cells[0].get_text(strip=True))
                if rank_m:
                    result["tankathonRank"] = int(rank_m.group(1))

                # Determine round from rank
                rank_val = result.get("tankathonRank", 0)
                if rank_val:
                    result["projectedRound"] = 1 if rank_val <= 30 else 2
                    result["projectedPick"] = rank_val if rank_val <= 30 else rank_val - 30

                # Position
                if len(cells) >= 3:
                    result["position"] = cells[2].get_text(strip=True)

                # School
                if len(cells) >= 4:
                    result["college"] = cells[3].get_text(strip=True)

                # Age
                if len(cells) >= 5:
                    age_raw = cells[4].get_text(strip=True)
                    try:
                        result["age"] = float(age_raw)
                    except ValueError:
                        pass

                break

        # Try to get current draft year from page title or header
        title_el = soup.select_one("h1, h2, title")
        if title_el:
            year_m = re.search(r"(20\d{2})", title_el.get_text(strip=True))
            if year_m:
                result["draftYear"] = int(year_m.group(1))

        if result:
            result["source"] = "tankathon"
        else:
            logger.warning("[tankathon] No big board entry found for %s", name)

        logger.info("[tankathon] Scraped %s", name)
        return result

    except Exception as exc:
        logger.warning("[tankathon] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
