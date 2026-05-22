"""
Over The Cap (overthecap.com) NFL contract data source.
Fetches cap hit, dead cap, and guaranteed money details.
"""
import logging
import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

OTC_BASE = "https://overthecap.com"
OTC_PLAYER_URL = "https://overthecap.com/player/{slug}"
OTC_SEARCH_URL = "https://overthecap.com/search?q={query}"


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
    Fetch NFL cap hit, dead cap, and guaranteed money from Over The Cap.

    Parameters
    ----------
    name : str
        Player full name.
    client : httpx.AsyncClient
        Shared async HTTP client.

    Returns
    -------
    dict
        Partial dict with capHit, deadCap, guaranteedMoney, or {} on failure.
    """
    slug = _slug(name)
    direct_url = OTC_PLAYER_URL.format(slug=slug)
    search_url = OTC_SEARCH_URL.format(query=quote_plus(name))

    _own_client = client is None
    if _own_client:
        client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)

    try:
        # Try direct player URL first
        player_html = None
        try:
            player_html = await _get_html(direct_url, client)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                # Fall through to search
                pass
            else:
                logger.warning("[overthecap] HTTP %s for %s", exc.response.status_code, direct_url)
        except Exception as exc:
            logger.warning("[overthecap] Direct fetch failed for %s: %s", name, exc)

        # Fallback to search
        if not player_html:
            try:
                search_html = await _get_html(search_url, client)
                search_soup = BeautifulSoup(search_html, "lxml")
                name_lower = name.lower()
                for link in search_soup.select("a[href*='/player/']"):
                    if all(part in link.get_text(strip=True).lower() for part in name_lower.split()):
                        href = link.get("href", "")
                        if not href.startswith("http"):
                            href = OTC_BASE + href
                        try:
                            player_html = await _get_html(href, client)
                        except Exception:
                            pass
                        break
            except Exception as exc:
                logger.warning("[overthecap] Search failed for %s: %s", name, exc)

        if not player_html:
            return {}

        soup = BeautifulSoup(player_html, "lxml")
        result: dict = {}

        # OTC player page has a contract breakdown table
        # Cap hit
        for row in soup.select("table tr, [class*='contract'] tr"):
            cells = row.select("td, th")
            if len(cells) < 2:
                continue
            label = cells[0].get_text(strip=True).lower()
            value = cells[-1].get_text(strip=True)
            if "cap hit" in label or "cap number" in label:
                result["capHit"] = _parse_money(value)
            elif "dead cap" in label or "dead money" in label or "dead" == label:
                result["deadCap"] = _parse_money(value)
            elif "guaranteed" in label or "gtd" in label:
                result["guaranteedMoney"] = _parse_money(value)
            elif "base salary" in label:
                result["baseSalary"] = _parse_money(value)
            elif "signing bonus" in label:
                result["signingBonus"] = _parse_money(value)
            elif "roster bonus" in label:
                result["rosterBonus"] = _parse_money(value)
            elif "total cash" in label or "total value" in label:
                result["contractValue"] = _parse_money(value)
            elif "year" in label and "contract" in label:
                m = re.search(r"(\d+)", value)
                if m:
                    result["contractYears"] = int(m.group(1))

        # Structured data blocks / dl patterns
        for dl in soup.select("dl"):
            terms = dl.select("dt")
            defs = dl.select("dd")
            for dt, dd in zip(terms, defs):
                label = dt.get_text(strip=True).lower()
                value = dd.get_text(strip=True)
                if "cap hit" in label:
                    result["capHit"] = result.get("capHit") or _parse_money(value)
                elif "dead" in label:
                    result["deadCap"] = result.get("deadCap") or _parse_money(value)
                elif "guaranteed" in label:
                    result["guaranteedMoney"] = result.get("guaranteedMoney") or _parse_money(value)

        if result:
            result["source"] = "overthecap"

        logger.info("[overthecap] Scraped contract for %s", name)
        return result

    except Exception as exc:
        logger.warning("[overthecap] Unexpected error for %s: %s", name, exc)
        return {}
    finally:
        if _own_client:
            await client.aclose()
