"""
Spotrac NFL contract data source.
Fetches contract value, annual average value, years, and cap hit.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

SPOTRAC_SEARCH_URL = "https://www.spotrac.com/nfl/search/?q={query}"
SPOTRAC_NFL_BASE = "https://www.spotrac.com/nfl"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", name.lower().replace(" ", "-"))


def _parse_money(raw: str) -> Optional[float]:
    """Parse '$12,345,678' or '12.3M' style values → float dollars."""
    raw = raw.replace("$", "").replace(",", "").strip()
    m_m = re.search(r"([\d.]+)\s*[Mm]", raw)
    if m_m:
        return float(m_m.group(1)) * 1_000_000
    m_k = re.search(r"([\d.]+)\s*[Kk]", raw)
    if m_k:
        return float(m_k.group(1)) * 1_000
    m_plain = re.search(r"[\d.]+", raw)
    if m_plain:
        val = float(m_plain.group())
        return val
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
    Fetch NFL contract data from Spotrac.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial dict with contractValue, annualAvgValue, contractYears, capHit,
        or {} on failure.
    """
    # First, try to find the player via search
    search_url = SPOTRAC_SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        try:
            html = await _get_html(search_url, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[spotrac_nfl] HTTP %s for %s", exc.response.status_code, search_url)
            return {}
        except Exception as exc:
            logger.warning("[spotrac_nfl] Search failed for %s: %s", name, exc)
            return {}

        soup = BeautifulSoup(html, "lxml")

        # Find player link in results
        player_link = None
        name_lower = name.lower()
        for link in soup.select("a[href*='/nfl/']"):
            link_text = link.get_text(strip=True).lower()
            if all(part in link_text for part in name_lower.split()):
                href = link.get("href", "")
                if "/nfl/" in href and "search" not in href:
                    player_link = href
                    break

        if not player_link:
            # Construct direct slug URL
            slug = _slug(name)
            player_link = f"{SPOTRAC_NFL_BASE}/{slug}/"

        if player_link and not player_link.startswith("http"):
            player_link = "https://www.spotrac.com" + player_link

        try:
            player_html = await _get_html(player_link, client)
        except httpx.HTTPStatusError as exc:
            logger.warning("[spotrac_nfl] Player page HTTP %s for %s", exc.response.status_code, player_link)
            return {}
        except Exception as exc:
            logger.warning("[spotrac_nfl] Player page failed for %s: %s", name, exc)
            return {}

        player_soup = BeautifulSoup(player_html, "lxml")
        result: dict = {}

        # Contract summary box
        contract_box = player_soup.select_one(
            "[class*='contract-wrap'], [class*='contract-summary'], .contract-info"
        )
        target = contract_box if contract_box else player_soup

        def _extract_field(keywords: list, soup_obj) -> Optional[str]:
            for keyword in keywords:
                # Try to find label containing keyword, then get adjacent value
                label_el = soup_obj.find(
                    lambda tag: tag.name in ("td", "th", "dt", "span", "div", "li")
                    and keyword.lower() in tag.get_text(strip=True).lower()
                )
                if label_el:
                    # Sibling or parent's sibling
                    sib = label_el.find_next_sibling()
                    if sib:
                        return sib.get_text(strip=True)
                    parent = label_el.parent
                    if parent:
                        next_p = parent.find_next_sibling()
                        if next_p:
                            return next_p.get_text(strip=True)
            return None

        # Contract value
        total_raw = _extract_field(["total value", "contract value", "total contract"], target)
        if total_raw:
            result["contractValue"] = _parse_money(total_raw)

        # Average annual value
        aav_raw = _extract_field(["avg", "annual", "aav", "average value"], target)
        if aav_raw:
            result["annualAvgValue"] = _parse_money(aav_raw)

        # Contract years
        years_raw = _extract_field(["years", "length", "yr"], target)
        if years_raw:
            m = re.search(r"(\d+)", years_raw)
            if m:
                result["contractYears"] = int(m.group(1))

        # Cap hit (current year)
        cap_raw = _extract_field(["cap hit", "cap number", "salary cap"], target)
        if cap_raw:
            result["capHit"] = _parse_money(cap_raw)

        # Guaranteed money
        gtd_raw = _extract_field(["guaranteed", "gtd"], target)
        if gtd_raw:
            result["guaranteedMoney"] = _parse_money(gtd_raw)

        # Dead cap
        dead_raw = _extract_field(["dead cap", "dead money"], target)
        if dead_raw:
            result["deadCap"] = _parse_money(dead_raw)

        # Current team
        team_el = player_soup.select_one(
            "[class*='team-name'], [class*='player-team'] a, .team a"
        )
        if team_el:
            result["currentTeam"] = team_el.get_text(strip=True)

        # Table-based fallback scan for all contract rows
        if not result.get("contractValue"):
            for row in player_soup.select("table tr"):
                cells = row.select("td")
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).lower()
                    value = cells[1].get_text(strip=True)
                    if "total" in label or "value" in label:
                        result["contractValue"] = _parse_money(value)
                    elif "aav" in label or "annual" in label or "avg" in label:
                        result["annualAvgValue"] = _parse_money(value)
                    elif "year" in label or "length" in label:
                        m = re.search(r"(\d+)", value)
                        if m:
                            result["contractYears"] = int(m.group(1))
                    elif "cap hit" in label or "cap number" in label:
                        result["capHit"] = _parse_money(value)
                    elif "guaranteed" in label or "gtd" in label:
                        result["guaranteedMoney"] = _parse_money(value)
                    elif "dead" in label:
                        result["deadCap"] = _parse_money(value)

        if result:
            result["source"] = "spotrac_nfl"

        logger.info("[spotrac_nfl] Scraped contract for %s", name)
        return result

    except Exception as exc:
        logger.warning("[spotrac_nfl] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
