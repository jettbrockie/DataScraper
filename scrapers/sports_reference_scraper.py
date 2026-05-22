"""
Sports Reference scrapers for Pro Football Reference, Basketball Reference,
Baseball Reference, and their college counterparts.

Each site returns data as HTML tables (<table id="...">). We parse them
with BeautifulSoup. Rate limit: 1 request per 3.5 s (enforced by client).
"""
import logging
import re
import time
from typing import Dict, List, Optional
from bs4 import BeautifulSoup, Comment
from tqdm import tqdm
from config import SPORTS_REF, SPORTS_REF_DELAY, DEFAULT_HEADERS
from scrapers.base_scraper import BaseScraper
from storage.database import Database

logger = logging.getLogger(__name__)

ALPHA = "abcdefghijklmnopqrstuvwxyz"


def _uncomment_tables(soup: BeautifulSoup) -> BeautifulSoup:
    """Sports Reference hides some tables inside HTML comments."""
    for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
        if "<table" in comment:
            fragment = BeautifulSoup(comment, "lxml")
            comment.replace_with(fragment)
    return soup


def _parse_stat_table(table) -> List[Dict]:
    rows = []
    if not table:
        return rows
    headers = [th.get("data-stat", th.get_text(strip=True))
               for th in table.find("thead").find_all("th")]
    for tr in table.find("tbody").find_all("tr"):
        if "thead" in tr.get("class", []) or "over_header" in tr.get("class", []):
            continue
        cells = tr.find_all(["td", "th"])
        if not cells:
            continue
        row = {}
        for header, cell in zip(headers, cells):
            row[header] = cell.get_text(strip=True)
        if any(row.values()):
            rows.append(row)
    return rows


class SportsRefScraper(BaseScraper):
    """Base for all Sports Reference scrapers."""

    BASE_URL: str = ""

    def __init__(self, db: Optional[Database] = None, save_json: bool = True):
        super().__init__(
            db=db,
            delay=SPORTS_REF_DELAY,
            headers=DEFAULT_HEADERS,
            save_json=save_json,
        )

    def scrape_teams(self) -> List[Dict]:
        return []  # Teams come with rosters for SR sites

    def _player_index_urls(self) -> List[str]:
        return [f"{self.BASE_URL}/players/{letter}/" for letter in ALPHA]

    def _fetch_player_links(self, letter: str) -> List[Dict]:
        url = f"{self.BASE_URL}/players/{letter}/"
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.warning("Failed index page %s: %s", url, exc)
            return []
        links = []
        div = soup.find("div", id="div_players")
        if not div:
            return []
        for a in div.find_all("a"):
            href = a.get("href", "")
            bold = a.find("b")
            links.append({
                "name":      a.get_text(strip=True),
                "url":       f"{self.BASE_URL}{href}",
                "active":    bold is not None,
            })
        return links

    def _fetch_player_stats(self, player_url: str) -> Optional[Dict]:
        raise NotImplementedError


# ── Pro Football Reference ────────────────────────────────────────────────────

class PFRScraper(SportsRefScraper):
    """Scrapes Pro Football Reference for NFL player stats."""

    BASE_URL = SPORTS_REF["pfr"]
    SPORT    = "football"
    LEAGUE   = "nfl"
    LABEL    = "NFL (PFR)"

    def scrape_players(self, include_stats: bool = True) -> List[Dict]:
        all_players: List[Dict] = []
        for letter in tqdm(ALPHA, desc="[PFR] Player index pages"):
            links = self._fetch_player_links(letter)
            for link in links:
                if not link["active"]:
                    continue  # skip retired players unless needed
                player = self._fetch_player_stats(link["url"])
                if player:
                    player.update({
                        "full_name":   link["name"],
                        "profile_url": link["url"],
                        "source":      "pfr",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                    })
                    self._persist_player(player)
                    all_players.append(player)

        self._save_json(all_players, "pfr_nfl_players.json")
        return all_players

    def _fetch_player_stats(self, url: str) -> Optional[Dict]:
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.debug("PFR page failed %s: %s", url, exc)
            return None

        soup = _uncomment_tables(soup)

        # ── Bio info ──────────────────────────────────────────────────────────
        meta = soup.find("div", id="meta")
        player: Dict = {"source_id": url.split("/")[-1].replace(".htm", "")}

        if meta:
            for p_tag in meta.find_all("p"):
                text = p_tag.get_text(" ", strip=True)
                if "Position:" in text:
                    player["position"] = text.split("Position:")[-1].strip().split()[0]
                if "Born:" in text:
                    player["birthdate"] = p_tag.find("span", id=re.compile("birthdate")) and \
                        p_tag.find("span", id=re.compile("birthdate")).get_text(strip=True)
                if "College:" in text:
                    player["college"] = text.split("College:")[-1].strip()
                if "Height:" in text:
                    player["height"] = text.split("Height:")[-1].strip().split()[0]
                if "Weight:" in text:
                    player["weight"] = text.split("Weight:")[-1].strip().split()[0]
                if "Draft:" in text:
                    draft_text = text.split("Draft:")[-1].strip()
                    m = re.search(r"(\d{4}).*?round (\d+).*?pick (\d+)", draft_text, re.I)
                    if m:
                        player["draft_year"]  = int(m.group(1))
                        player["draft_round"] = int(m.group(2))
                        player["draft_pick"]  = int(m.group(3))

        # ── Season stats table ────────────────────────────────────────────────
        for table_id in ("passing", "rushing", "receiving", "defense", "kicking"):
            table = soup.find("table", id=table_id)
            if table:
                rows = _parse_stat_table(table)
                if rows and player.get("source_id"):
                    for row in rows:
                        self._persist_stats({
                            "source_id": player["source_id"],
                            "source":    "pfr",
                            "sport":     self.SPORT,
                            "league":    self.LEAGUE,
                            "season":    row.get("year", ""),
                            "team":      row.get("team", ""),
                            "stats":     row,
                        })
                break  # take the first stat table found

        return player


# ── Basketball Reference ──────────────────────────────────────────────────────

class BBRefScraper(SportsRefScraper):
    """Scrapes Basketball Reference for NBA player stats."""

    BASE_URL = SPORTS_REF["bbref"]
    SPORT    = "basketball"
    LEAGUE   = "nba"
    LABEL    = "NBA (BBRef)"

    def scrape_players(self, include_stats: bool = True) -> List[Dict]:
        all_players: List[Dict] = []
        for letter in tqdm(ALPHA, desc="[BBRef] Player index pages"):
            links = self._fetch_player_links(letter)
            for link in links:
                if not link["active"]:
                    continue
                player = self._fetch_player_stats(link["url"])
                if player:
                    player.update({
                        "full_name":   link["name"],
                        "profile_url": link["url"],
                        "source":      "bbref",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                    })
                    self._persist_player(player)
                    all_players.append(player)

        self._save_json(all_players, "bbref_nba_players.json")
        return all_players

    def _fetch_player_stats(self, url: str) -> Optional[Dict]:
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.debug("BBRef page failed %s: %s", url, exc)
            return None

        soup = _uncomment_tables(soup)
        player: Dict = {"source_id": url.split("/")[-1].replace(".html", "")}

        meta = soup.find("div", id="meta")
        if meta:
            for p_tag in meta.find_all("p"):
                text = p_tag.get_text(" ", strip=True)
                if "Position:" in text:
                    player["position"] = text.split("Position:")[-1].strip().split()[0]
                if "Born:" in text:
                    span = p_tag.find("span", id="necro-birth")
                    if span:
                        player["birthdate"] = span.get("data-birth", "")
                        player["birthplace"] = span.get_text(strip=True).split("in")[-1].strip()
                if "College:" in text:
                    player["college"] = text.split("College:")[-1].strip()
                if "High School:" in text:
                    player["high_school"] = text.split("High School:")[-1].strip()
                if "Draft:" in text:
                    m = re.search(r"(\d{4}).*?round (\d+).*?pick (\d+)", text, re.I)
                    if m:
                        player["draft_year"]  = int(m.group(1))
                        player["draft_round"] = int(m.group(2))
                        player["draft_pick"]  = int(m.group(3))

        table = soup.find("table", id="per_game")
        if table:
            rows = _parse_stat_table(table)
            for row in rows:
                if row.get("season") and player.get("source_id"):
                    self._persist_stats({
                        "source_id": player["source_id"],
                        "source":    "bbref",
                        "sport":     self.SPORT,
                        "league":    self.LEAGUE,
                        "season":    row.get("season", ""),
                        "team":      row.get("team_id", ""),
                        "stats":     row,
                    })
        return player


# ── Baseball Reference ────────────────────────────────────────────────────────

class BRefScraper(SportsRefScraper):
    """Scrapes Baseball Reference for MLB player stats."""

    BASE_URL = SPORTS_REF["bref"]
    SPORT    = "baseball"
    LEAGUE   = "mlb"
    LABEL    = "MLB (BRef)"

    def scrape_players(self, include_stats: bool = True) -> List[Dict]:
        all_players: List[Dict] = []
        for letter in tqdm(ALPHA, desc="[BRef] Player index pages"):
            links = self._fetch_player_links(letter)
            for link in links:
                if not link["active"]:
                    continue
                player = self._fetch_player_stats(link["url"])
                if player:
                    player.update({
                        "full_name":   link["name"],
                        "profile_url": link["url"],
                        "source":      "bref",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                    })
                    self._persist_player(player)
                    all_players.append(player)

        self._save_json(all_players, "bref_mlb_players.json")
        return all_players

    def _fetch_player_stats(self, url: str) -> Optional[Dict]:
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.debug("BRef page failed %s: %s", url, exc)
            return None

        soup = _uncomment_tables(soup)
        player: Dict = {"source_id": url.split("/")[-1].replace(".shtml", "")}

        meta = soup.find("div", id="meta")
        if meta:
            for p_tag in meta.find_all("p"):
                text = p_tag.get_text(" ", strip=True)
                if "Position:" in text:
                    player["position"] = text.split("Position:")[-1].strip().split()[0]
                if "Born:" in text:
                    span = p_tag.find("span", id="necro-birth")
                    if span:
                        player["birthdate"] = span.get("data-birth", "")
                if "School:" in text or "College:" in text:
                    player["college"] = text.split(":")[-1].strip()
                if "High School:" in text:
                    player["high_school"] = text.split(":")[-1].strip()
                if "Draft:" in text:
                    m = re.search(r"(\d{4}).*?round (\d+).*?pick (\d+)", text, re.I)
                    if m:
                        player["draft_year"]  = int(m.group(1))
                        player["draft_round"] = int(m.group(2))
                        player["draft_pick"]  = int(m.group(3))

        # Try batting first, then pitching
        for table_id in ("batting_standard", "pitching_standard"):
            table = soup.find("table", id=table_id)
            if table:
                rows = _parse_stat_table(table)
                for row in rows:
                    if row.get("year_id") and player.get("source_id"):
                        self._persist_stats({
                            "source_id": player["source_id"],
                            "source":    "bref",
                            "sport":     self.SPORT,
                            "league":    self.LEAGUE,
                            "season":    row.get("year_id", ""),
                            "team":      row.get("team_ID", ""),
                            "stats":     row,
                        })
                break

        return player


# ── College Football Reference ────────────────────────────────────────────────

class CFBRefScraper(SportsRefScraper):
    """Scrapes Sports Reference CFB for college football player stats."""

    BASE_URL = SPORTS_REF["cfbref"]
    SPORT    = "football"
    LEAGUE   = "college-football"
    LABEL    = "College Football (CFBRef)"

    def _fetch_player_links(self, letter: str) -> List[Dict]:
        url = f"{self.BASE_URL}/players/{letter}/"
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.warning("CFBRef index failed %s: %s", url, exc)
            return []
        links = []
        table = soup.find("table", id="players")
        if not table:
            return []
        for a in table.find_all("a", href=re.compile(r"/players/")):
            links.append({
                "name": a.get_text(strip=True),
                "url":  f"{self.BASE_URL}{a['href']}",
                "active": True,
            })
        return links

    def scrape_players(self, include_stats: bool = True) -> List[Dict]:
        all_players: List[Dict] = []
        for letter in tqdm(ALPHA, desc="[CFBRef] Player index"):
            for link in self._fetch_player_links(letter):
                player = self._fetch_player_stats(link["url"])
                if player:
                    player.update({
                        "full_name":   link["name"],
                        "profile_url": link["url"],
                        "source":      "cfbref",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                    })
                    self._persist_player(player)
                    all_players.append(player)

        self._save_json(all_players, "cfbref_players.json")
        return all_players

    def _fetch_player_stats(self, url: str) -> Optional[Dict]:
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.debug("CFBRef player failed %s: %s", url, exc)
            return None
        soup = _uncomment_tables(soup)
        player: Dict = {"source_id": url.split("/")[-1].replace(".html", "")}

        meta = soup.find("div", id="meta")
        if meta:
            for p_tag in meta.find_all("p"):
                text = p_tag.get_text(" ", strip=True)
                if "Position:" in text:
                    player["position"] = text.split("Position:")[-1].strip().split()[0]
                if "School:" in text:
                    player["college"] = text.split("School:")[-1].strip()
                if "Hometown:" in text:
                    player["birthplace"] = text.split("Hometown:")[-1].strip()

        for table_id in ("passing", "rushing", "receiving", "defense", "kicking"):
            table = soup.find("table", id=table_id)
            if table:
                for row in _parse_stat_table(table):
                    if row.get("year"):
                        self._persist_stats({
                            "source_id": player["source_id"],
                            "source":    "cfbref",
                            "sport":     self.SPORT,
                            "league":    self.LEAGUE,
                            "season":    row.get("year", ""),
                            "team":      row.get("school", ""),
                            "stats":     row,
                        })
                break
        return player
