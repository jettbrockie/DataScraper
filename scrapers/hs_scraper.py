"""
High School sports scrapers.

Sources:
  - MaxPreps  : player profiles & team rosters (football + basketball)
  - On3       : recruiting rankings & prospect profiles
  - 247Sports : composite recruiting rankings

MaxPreps pages are partially server-rendered; we parse the initial HTML.
Recruiting ranking sites expose paginated listing pages with JSON payloads.
"""
import logging
import re
import time
from typing import Dict, List, Optional
from tqdm import tqdm
from bs4 import BeautifulSoup

from config import (
    MAXPREPS_BASE, ON3_BASE, PREP247_BASE,
    DEFAULT_HEADERS, SPORTS_REF_DELAY, US_STATES,
)
from scrapers.base_scraper import BaseScraper
from storage.database import Database

logger = logging.getLogger(__name__)

HS_SPORTS_MAP = {
    "football":   "football",
    "basketball": "basketball",
}

ON3_SPORT_SLUGS = {
    "football":   "football/high-school",
    "basketball": "basketball/high-school",
}

_247_SPORT_SLUGS = {
    "football":   "2025-football/compositerankings",
    "basketball": "2025-basketball/compositerankings",
}


class MaxPrepsScraper(BaseScraper):
    """
    Scrapes MaxPreps for high school football and basketball players.

    Strategy:
    1. Pull state-level rankings pages for each state → player cards with name/school/rank.
    2. Follow individual athlete profile links for full bio.
    """

    SPORT  = "hs"
    LEAGUE = "hs"
    LABEL  = "High School (MaxPreps)"

    def __init__(
        self,
        db: Optional[Database] = None,
        save_json: bool = True,
        hs_sport: str = "football",
    ):
        super().__init__(db=db, delay=SPORTS_REF_DELAY, headers=DEFAULT_HEADERS, save_json=save_json)
        self.hs_sport = hs_sport  # "football" or "basketball"
        self.league   = f"hs-{hs_sport}"
        self.label    = f"HS {hs_sport.title()} (MaxPreps)"
        # MaxPreps needs a cookie/session; add Accept header
        self.http.session.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Referer": "https://www.maxpreps.com/",
        })

    def scrape_teams(self) -> List[Dict]:
        return []  # MaxPreps team scraping is separate

    def scrape_players(
        self,
        states: List[str] = None,
        include_stats: bool = False,
    ) -> List[Dict]:
        states = states or US_STATES
        all_players: List[Dict] = []

        for state in tqdm(states, desc=f"[{self.label}] States"):
            players = self._scrape_state_rankings(state)
            all_players.extend(players)

        logger.info("[%s] Total HS players: %d", self.label, len(all_players))
        self._save_json(all_players, f"hs_{self.hs_sport}_players.json")
        return all_players

    def _scrape_state_rankings(self, state: str) -> List[Dict]:
        # MaxPreps ranking URLs vary by sport
        sport_slug = "football" if self.hs_sport == "football" else "basketball"
        url = f"{MAXPREPS_BASE}/rankings/athletes/{sport_slug}/{state.lower()}/"
        try:
            soup = self.http.get_soup(url)
        except Exception as exc:
            logger.debug("MaxPreps state %s failed: %s", state, exc)
            return []

        players: List[Dict] = []
        # Player cards appear in multiple possible selectors
        cards = (
            soup.select("li.athlete-card")
            or soup.select("div.player-card")
            or soup.select("div[class*='athlete']")
            or soup.select("a[href*='/athlete/']")
        )

        for card in cards:
            p = self._parse_maxpreps_card(card, state)
            if p:
                self._persist_player(p)
                players.append(p)

        # Also try extracting from structured JSON in page scripts
        players.extend(self._extract_from_script(soup, state))
        return players

    def _parse_maxpreps_card(self, card, state: str) -> Optional[Dict]:
        # Try to find athlete link
        if card.name == "a":
            href = card.get("href", "")
            name_el = card.find(re.compile(r"h\d|strong|span"))
        else:
            a = card.find("a", href=re.compile(r"/athlete/"))
            if not a:
                return None
            href = a.get("href", "")
            name_el = card.find(re.compile(r"h\d|strong"))

        name = name_el.get_text(strip=True) if name_el else ""
        if not name:
            return None

        profile_url = f"{MAXPREPS_BASE}{href}" if href.startswith("/") else href
        source_id   = re.search(r"/athlete/([^/]+)/", href)
        source_id   = source_id.group(1) if source_id else href

        school = ""
        school_el = card.find(class_=re.compile(r"school|team", re.I))
        if school_el:
            school = school_el.get_text(strip=True)

        position = ""
        pos_el = card.find(class_=re.compile(r"position|pos", re.I))
        if pos_el:
            position = pos_el.get_text(strip=True)

        rank_el = card.find(class_=re.compile(r"rank", re.I))
        rank = self._safe_int(rank_el.get_text(strip=True).strip("#")) if rank_el else None

        return {
            "source_id":       source_id,
            "source":          "maxpreps",
            "sport":           self.hs_sport,
            "league":          self.league,
            "full_name":       name,
            "position":        position,
            "high_school":     school,
            "birthplace":      state,
            "profile_url":     profile_url,
            "is_prospect":     1,
            "recruiting_rank": rank,
        }

    def _extract_from_script(self, soup: BeautifulSoup, state: str) -> List[Dict]:
        """Try extracting embedded JSON from Next.js __NEXT_DATA__ or similar."""
        import json
        players: List[Dict] = []
        for script in soup.find_all("script", {"id": "__NEXT_DATA__"}):
            try:
                data = json.loads(script.string)
                athletes = self._deep_find(data, "athletes") or self._deep_find(data, "players") or []
                for a in athletes:
                    if isinstance(a, dict) and a.get("name"):
                        p = {
                            "source_id":   str(a.get("id", a.get("name", ""))),
                            "source":      "maxpreps",
                            "sport":       self.hs_sport,
                            "league":      self.league,
                            "full_name":   a.get("displayName") or a.get("name", ""),
                            "first_name":  a.get("firstName", ""),
                            "last_name":   a.get("lastName", ""),
                            "position":    a.get("position", ""),
                            "high_school": a.get("school", {}).get("name", "") if isinstance(a.get("school"), dict) else a.get("schoolName", ""),
                            "birthplace":  state,
                            "is_prospect": 1,
                            "profile_url": f"{MAXPREPS_BASE}/athlete/{a.get('slug', a.get('id', ''))}",
                            "recruiting_rank": self._safe_int(a.get("rank")),
                            "height":      a.get("height", ""),
                            "weight":      a.get("weight", ""),
                        }
                        self._persist_player(p)
                        players.append(p)
            except Exception:
                pass
        return players

    def _deep_find(self, obj, key: str):
        """Recursively search for a key in a nested dict/list."""
        if isinstance(obj, dict):
            if key in obj:
                return obj[key]
            for v in obj.values():
                result = self._deep_find(v, key)
                if result:
                    return result
        elif isinstance(obj, list):
            for item in obj:
                result = self._deep_find(item, key)
                if result:
                    return result
        return None

    def scrape_athlete_profile(self, profile_url: str) -> Optional[Dict]:
        """Scrape a full athlete profile page for detailed bio."""
        try:
            soup = self.http.get_soup(profile_url)
        except Exception as exc:
            logger.debug("MaxPreps profile failed %s: %s", profile_url, exc)
            return None

        info: Dict = {}
        for script in soup.find_all("script", {"id": "__NEXT_DATA__"}):
            import json
            try:
                data = json.loads(script.string)
                athlete = (
                    self._deep_find(data, "athlete")
                    or self._deep_find(data, "player")
                    or {}
                )
                if isinstance(athlete, dict):
                    info = {
                        "full_name":   athlete.get("displayName") or athlete.get("name", ""),
                        "position":    athlete.get("position", ""),
                        "height":      athlete.get("height", ""),
                        "weight":      athlete.get("weight", ""),
                        "high_school": (athlete.get("school") or {}).get("name", ""),
                        "birthplace":  athlete.get("hometown", ""),
                        "graduating_class": athlete.get("graduatingClass"),
                    }
            except Exception:
                pass
        return info or None


# ── Recruiting Rankings (On3, 247Sports) ─────────────────────────────────────

class RecruitingRankingsScraper(BaseScraper):
    """
    Scrapes On3 and 247Sports for national/state recruiting rankings.
    Returns prospect profiles with ranking, grade, committed school, etc.
    """

    SPORT  = "hs"
    LEAGUE = "recruiting"
    LABEL  = "Recruiting Rankings"

    def __init__(
        self,
        db: Optional[Database] = None,
        save_json: bool = True,
        hs_sport: str = "football",
    ):
        super().__init__(db=db, delay=SPORTS_REF_DELAY, headers=DEFAULT_HEADERS, save_json=save_json)
        self.hs_sport = hs_sport
        self.league   = f"hs-{hs_sport}-recruiting"

    def scrape_teams(self) -> List[Dict]:
        return []

    def scrape_players(
        self,
        year: int = 2025,
        include_stats: bool = False,
        max_pages: int = 20,
    ) -> List[Dict]:
        players: List[Dict] = []
        players.extend(self._scrape_247(year, max_pages))
        players.extend(self._scrape_on3(year, max_pages))
        self._save_json(players, f"recruiting_{self.hs_sport}_{year}.json")
        return players

    # ── 247Sports ────────────────────────────────────────────────────────────

    def _scrape_247(self, year: int, max_pages: int) -> List[Dict]:
        sport_path = "football" if self.hs_sport == "football" else "basketball"
        base = f"https://247sports.com/season/{year}-{sport_path}/compositerankings"
        players: List[Dict] = []

        for page in tqdm(range(1, max_pages + 1), desc=f"[247] {year} {sport_path}"):
            url = f"{base}/?page={page}"
            try:
                soup = self.http.get_soup(url)
            except Exception as exc:
                logger.debug("247Sports page %d failed: %s", page, exc)
                break

            rows = soup.select("li.rankings-page__list-item")
            if not rows:
                rows = soup.select("div.ri-page__list-item")
            if not rows:
                break

            for row in rows:
                p = self._parse_247_row(row, year)
                if p:
                    self._persist_player(p)
                    players.append(p)

        return players

    def _parse_247_row(self, row, year: int) -> Optional[Dict]:
        name_el = row.select_one("a.rankings-page__name-link") or row.select_one("a.ri-page__name-link")
        if not name_el:
            return None
        name     = name_el.get_text(strip=True)
        href     = name_el.get("href", "")
        source_id = re.search(r"/Player/([^/]+)-(\d+)/", href)
        source_id = source_id.group(2) if source_id else href

        rank_el  = row.select_one("span.rank-column__composite-rank") or row.select_one(".rankings-page__rank")
        rank     = self._safe_int(rank_el.get_text(strip=True).strip("#")) if rank_el else None

        grade_el = row.select_one("span.score") or row.select_one(".score")
        grade    = grade_el.get_text(strip=True) if grade_el else None

        pos_el   = row.select_one("span.position") or row.select_one(".player-ratings-position")
        position = pos_el.get_text(strip=True) if pos_el else None

        school_el = row.select_one("span.school") or row.select_one(".player-ratings-league")
        school    = school_el.get_text(strip=True) if school_el else None

        commit_el = row.select_one("a.college") or row.select_one(".rankings-page__commit")
        commit    = commit_el.get("title", commit_el.get_text(strip=True)) if commit_el else None

        ht_el    = row.select_one(".metrics") or row.select_one(".player-ratings-metrics")
        height, weight = "", ""
        if ht_el:
            m = re.search(r"(\d+'\d+\")\s*/\s*(\d+)", ht_el.get_text())
            if m:
                height, weight = m.group(1), m.group(2)

        state_el = row.select_one(".state") or row.select_one(".player-ratings-home")
        state    = state_el.get_text(strip=True) if state_el else None

        return {
            "source_id":        source_id,
            "source":           "247sports",
            "sport":            self.hs_sport,
            "league":           self.league,
            "full_name":        name,
            "position":         position,
            "height":           height,
            "weight":           weight,
            "high_school":      school,
            "birthplace":       state,
            "team_name":        commit,
            "is_prospect":      1,
            "recruiting_rank":  rank,
            "recruiting_grade": grade,
            "recruiting_class": year,
            "profile_url":      href if href.startswith("http") else f"https://247sports.com{href}",
        }

    # ── On3 ───────────────────────────────────────────────────────────────────

    def _scrape_on3(self, year: int, max_pages: int) -> List[Dict]:
        sport_slug = ON3_SPORT_SLUGS.get(self.hs_sport, "football/high-school")
        players: List[Dict] = []

        for page in tqdm(range(1, max_pages + 1), desc=f"[On3] {year} {self.hs_sport}"):
            url = f"{ON3_BASE}/{sport_slug}/?year={year}&page={page}"
            try:
                soup = self.http.get_soup(url)
            except Exception as exc:
                logger.debug("On3 page %d failed: %s", page, exc)
                break

            rows = (
                soup.select("div.DatabaseAthleteCard_container__")
                or soup.select("div[class*='AthleteCard']")
                or soup.select("li[class*='prospect']")
            )
            if not rows:
                break

            for row in rows:
                p = self._parse_on3_card(row, year)
                if p:
                    self._persist_player(p)
                    players.append(p)

        return players

    def _parse_on3_card(self, card, year: int) -> Optional[Dict]:
        name_el = card.select_one("a[class*='name']") or card.select_one("h3") or card.select_one("a")
        if not name_el:
            return None
        name = name_el.get_text(strip=True)
        href = name_el.get("href", "")
        source_id = href.strip("/").split("/")[-1] or name

        pos_el   = card.select_one("[class*='position']")
        position = pos_el.get_text(strip=True) if pos_el else None

        school_el = card.select_one("[class*='school']") or card.select_one("[class*='HighSchool']")
        school    = school_el.get_text(strip=True) if school_el else None

        rank_el  = card.select_one("[class*='rank']")
        rank     = self._safe_int(rank_el.get_text(strip=True).strip("#.")) if rank_el else None

        grade_el = card.select_one("[class*='grade']") or card.select_one("[class*='rating']")
        grade    = grade_el.get_text(strip=True) if grade_el else None

        commit_el = card.select_one("[class*='commit']") or card.select_one("[class*='college']")
        commit    = commit_el.get_text(strip=True) if commit_el else None

        return {
            "source_id":        source_id,
            "source":           "on3",
            "sport":            self.hs_sport,
            "league":           self.league,
            "full_name":        name,
            "position":         position,
            "high_school":      school,
            "team_name":        commit,
            "is_prospect":      1,
            "recruiting_rank":  rank,
            "recruiting_grade": grade,
            "recruiting_class": year,
            "profile_url":      href if href.startswith("http") else f"https://www.on3.com{href}",
        }
