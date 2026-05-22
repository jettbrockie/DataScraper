"""
Spotrac NBA contract data source.
Fetches cap hit, player/team options, bird rights, and contract value.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SPOTRAC_SEARCH_URL = "https://www.spotrac.com/nba/search/?q={query}"
SPOTRAC_NBA_BASE = "https://www.spotrac.com/nba"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-"))


def _parse_money(raw: str) -> Optional[float]:
    raw = raw.replace("$", "").replace(",", "").strip()
    m_m = re.search(r"([\d.]+)\s*[Mm]", raw)
    if m_m:
        return float(m_m.group(1)) * 1_000_000
    m_k = re.search(r"([\d.]+)\s*[Kk]", raw)
    if m_k:
        return float(m_k.group(1)) * 1_000
    m_plain = re.search(r"[\d.]+", raw)
    if m_plain:
        return float(m_plain.group())
    return None


def _parse_bool(val: str) -> Optional[bool]:
    lower = val.lower()
    if lower in ("yes", "true", "✓", "x", "1"):
        return True
    if lower in ("no", "false", "—", "0", ""):
        return False
    return None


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
    Fetch NBA contract data from Spotrac.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Dict with capHit, playerOption, teamOption, birdRights,
        contractValue, contractYears, annualAvgValue, or {} on failure.
    """
    search_url = SPOTRAC_SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        player_url = None
        # Try search first
        try:
            html = await _get_html(search_url, client)
            soup = BeautifulSoup(html, "lxml")
            name_lower = name.lower()
            for link in soup.select("a[href*='/nba/']"):
                link_text = link.get_text(strip=True).lower()
                href = link.get("href", "")
                if all(part in link_text for part in name_lower.split()) and "/nba/" in href and "search" not in href:
                    player_url = href
                    break
        except Exception as exc:
            logger.warning("[spotrac_nba] Search failed for %s: %s", name, exc)

        if not player_url:
            slug = _slug(name)
            player_url = f"{SPOTRAC_NBA_BASE}/{slug}/"

        if not player_url.startswith("http"):
            player_url = "https://www.spotrac.com" + player_url

        try:
            player_html = await _get_html(player_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[spotrac_nba] HTTP %s for %s", exc.response.status_code, player_url)
            return {}
        except Exception as exc:
            logger.warning("[spotrac_nba] Player page failed for %s: %s", name, exc)
            return {}

        player_soup = BeautifulSoup(player_html, "lxml")
        result: dict = {}

        # Scan all table rows and structured elements for contract data
        def _scan(soup_obj):
            for row in soup_obj.select("table tr, dl, [class*='contract'] [class*='item']"):
                if row.name == "dl":
                    terms = row.select("dt")
                    defs = row.select("dd")
                    pairs = list(zip(terms, defs))
                else:
                    cells = row.select("td, th")
                    if len(cells) < 2:
                        continue
                    pairs = [(cells[0], cells[-1])]
                for label_el, value_el in pairs:
                    label = label_el.get_text(strip=True).lower()
                    value = value_el.get_text(strip=True)
                    if "cap hit" in label or "cap number" in label:
                        result["capHit"] = result.get("capHit") or _parse_money(value)
                    elif "player option" in label or "player opt" in label:
                        result["playerOption"] = result.get("playerOption") or _parse_bool(value)
                    elif "team option" in label or "team opt" in label:
                        result["teamOption"] = result.get("teamOption") or _parse_bool(value)
                    elif "bird right" in label or "bird" in label:
                        result["birdRights"] = result.get("birdRights") or value or True
                    elif "total" in label and "value" in label:
                        result["contractValue"] = result.get("contractValue") or _parse_money(value)
                    elif "aav" in label or "annual" in label or "avg" in label:
                        result["annualAvgValue"] = result.get("annualAvgValue") or _parse_money(value)
                    elif "year" in label or "length" in label:
                        if "contractYears" not in result:
                            m = re.search(r"(\d+)", value)
                            if m:
                                result["contractYears"] = int(m.group(1))
                    elif "guaranteed" in label:
                        result["guaranteedMoney"] = result.get("guaranteedMoney") or _parse_money(value)

        _scan(player_soup)

        # Team
        team_el = player_soup.select_one("[class*='team-name'] a, .player-team a")
        if team_el:
            result["currentTeam"] = team_el.get_text(strip=True)

        if result:
            result["source"] = "spotrac_nba"

        logger.info("[spotrac_nba] Scraped contract for %s", name)
        return result

    except Exception as exc:
        logger.warning("[spotrac_nba] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
