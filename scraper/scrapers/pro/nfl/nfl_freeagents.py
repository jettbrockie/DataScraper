"""
NFL free agent status scraper.
Checks contract and free-agent status for NFL players via Spotrac and Over The Cap.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SPOTRAC_FA_URL = "https://www.spotrac.com/nfl/free-agents/"
OTC_FA_URL = "https://overthecap.com/free-agents"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-"))


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


async def scrape(
    name: str,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Scrape NFL free agent status for a player.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Dict with contractStatus and currentTeam, or {} on failure.
    """
    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        result: dict = {}
        name_lower = name.lower()

        # Try Spotrac free agent list
        try:
            html = await _get_html(SPOTRAC_FA_URL, client)
            soup = BeautifulSoup(html, "lxml")
            for row in soup.select("tr"):
                row_text = row.get_text(" ", strip=True)
                if all(part in row_text.lower() for part in name_lower.split()):
                    cells = row.select("td")
                    if len(cells) >= 1:
                        result["name"] = cells[0].get_text(strip=True)
                    if len(cells) >= 2:
                        result["position"] = cells[1].get_text(strip=True)
                    if len(cells) >= 3:
                        result["currentTeam"] = cells[2].get_text(strip=True)
                        if result["currentTeam"].lower() in ("fa", "free agent", "unk", "—", ""):
                            result["contractStatus"] = "free_agent"
                            result["currentTeam"] = None
                        else:
                            result["contractStatus"] = "signed"
                    break
        except Exception as exc:
            logger.warning("[nfl_freeagents] Spotrac fetch failed: %s", exc)

        # Fallback: OTC free agents page
        if not result:
            try:
                html = await _get_html(OTC_FA_URL, client)
                soup = BeautifulSoup(html, "lxml")
                for row in soup.select("tr"):
                    row_text = row.get_text(" ", strip=True)
                    if all(part in row_text.lower() for part in name_lower.split()):
                        cells = row.select("td")
                        if cells:
                            result["name"] = cells[0].get_text(strip=True)
                            result["contractStatus"] = "free_agent"
                            result["currentTeam"] = None
                        break
            except Exception as exc:
                logger.warning("[nfl_freeagents] OTC fetch failed: %s", exc)

        logger.info("[nfl_freeagents] Scraped %s: %s", name, result.get("contractStatus"))
        return result

    except Exception as exc:
        logger.warning("[nfl_freeagents] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
