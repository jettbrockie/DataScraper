"""
NBA free agent status scraper.
Checks current contract and team status for NBA players.
"""
import logging
import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SPOTRAC_NBA_FA = "https://www.spotrac.com/nba/free-agents/"
ESPN_NBA_FA = "https://www.espn.com/nba/freeagents"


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
    Scrape NBA free agent status for a player.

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

        for url in (SPOTRAC_NBA_FA, ESPN_NBA_FA):
            try:
                html = await _get_html(url, client)
                soup = BeautifulSoup(html, "lxml")
                for row in soup.select("tr"):
                    row_text = row.get_text(" ", strip=True)
                    if all(part in row_text.lower() for part in name_lower.split()):
                        cells = row.select("td")
                        if cells:
                            result["name"] = cells[0].get_text(strip=True)
                        if len(cells) >= 2:
                            result["position"] = cells[1].get_text(strip=True)
                        if len(cells) >= 3:
                            team_val = cells[2].get_text(strip=True)
                            if team_val.lower() in ("fa", "free agent", "unk", "—", ""):
                                result["contractStatus"] = "free_agent"
                                result["currentTeam"] = None
                            else:
                                result["currentTeam"] = team_val
                                result["contractStatus"] = "signed"
                        break
                if result:
                    break
            except Exception as exc:
                logger.warning("[nba_freeagents] Failed %s: %s", url, exc)

        logger.info("[nba_freeagents] %s status: %s", name, result.get("contractStatus"))
        return result

    except Exception as exc:
        logger.warning("[nba_freeagents] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
