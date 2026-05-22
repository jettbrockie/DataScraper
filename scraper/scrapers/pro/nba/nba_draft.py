"""
NBA draft data scraper.
Fetches draft year, round, and pick from Basketball-Reference draft pages
and the NBA official API.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

BREF_DRAFT_SEARCH = "https://www.basketball-reference.com/search/search.fcgi?search={query}"
NBA_STATS_DRAFT = "https://stats.nba.com/stats/drafthistory?College=&LeagueID=00&Overall_Pick=&Round_Number=&Round_Pick=&Season={season}&TeamID=0&TopX="


@retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
async def _get_html(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.text


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z ]", "", name.lower().strip())


async def scrape(
    name: str,
    draftYear: Optional[int] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """
    Look up NBA draft pick information for a player.

    Parameters
    ----------
    name : str
        Player full name.
    draftYear : int, optional
        Expected draft year.
    client : httpx.AsyncClient, optional
        Shared HTTP client.

    Returns
    -------
    dict
        Dict with draftYear, draftRound, draftPick, draftTeam, or {} on failure.
    """
    search_url = BREF_DRAFT_SEARCH.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[nba_draft] HTTP %s for %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[nba_draft] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")
        result: dict = {}
        name_norm = _normalize_name(name)

        # If redirected to player page directly, look for draft info in bio
        draft_li = soup.find(lambda tag: tag.name in ("p", "li") and "draft" in (tag.get_text("", strip=True) or "").lower())
        if draft_li:
            text = draft_li.get_text(" ", strip=True)
            draft_m = re.search(
                r"(\d{4}).*?(?:nba draft|draft).*?(\d+)(?:st|nd|rd|th)\s+round.*?(\d+)(?:st|nd|rd|th)\s+pick",
                text, re.I,
            )
            if draft_m:
                result["draftYear"] = int(draft_m.group(1))
                result["draftRound"] = int(draft_m.group(2))
                result["draftPick"] = int(draft_m.group(3))
            else:
                # Simpler pattern
                year_m = re.search(r"(\d{4})\s+NBA\s+Draft", text, re.I)
                if year_m:
                    result["draftYear"] = int(year_m.group(1))
                pick_m = re.search(r"(\d+)(?:st|nd|rd|th)\s+pick\s+in\s+the\s+(\d+)(?:st|nd|rd|th)\s+round", text, re.I)
                if pick_m:
                    result["draftPick"] = int(pick_m.group(1))
                    result["draftRound"] = int(pick_m.group(2))
                overall_m = re.search(r"(\d+)(?:st|nd|rd|th)\s+overall", text, re.I)
                if overall_m:
                    result["draftPickOverall"] = int(overall_m.group(1))

        # Search results table: find draft rows
        if not result:
            for tr in soup.select("tr"):
                row_text = tr.get_text(" ", strip=True)
                if all(part in row_text.lower() for part in name_norm.split()):
                    # Look for year in the row
                    year_m = re.search(r"(19|20)\d{2}", row_text)
                    if year_m:
                        result["draftYear"] = int(year_m.group())
                    # Look for round/pick
                    round_m = re.search(r"Round\s+(\d+)", row_text, re.I)
                    if round_m:
                        result["draftRound"] = int(round_m.group(1))
                    pick_m = re.search(r"Pick\s+(\d+)", row_text, re.I)
                    if pick_m:
                        result["draftPick"] = int(pick_m.group(1))
                    # Team
                    team_link = tr.select_one("a[href*='/teams/']")
                    if team_link:
                        result["draftTeam"] = team_link.get_text(strip=True)
                    break

        if result and draftYear and "draftYear" not in result:
            result["draftYear"] = draftYear

        logger.info("[nba_draft] Draft info for %s: %s", name, result)
        return result

    except Exception as exc:
        logger.warning("[nba_draft] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
