"""
Generic ESPN API scraper for any sport/league combination.

Covers: NFL, NBA, MLB, College Football, College Basketball
Data source: ESPN's unofficial site and web APIs (no key required).
"""
import logging
from typing import Any, Dict, List, Optional
from tqdm import tqdm
from config import ESPN_SITE_API, ESPN_COMMON_API, ESPN_HEADERS, RATE_LIMIT_DELAY
from scrapers.base_scraper import BaseScraper
from storage.database import Database

logger = logging.getLogger(__name__)


def _val(d: dict, *keys, default=None):
    for k in keys:
        if d is None:
            return default
        d = d.get(k, None)
    return d if d is not None else default


class ESPNScraper(BaseScraper):
    """
    Unified ESPN scraper. Instantiate with a sport config dict:
        {"sport": "football", "league": "nfl", "label": "NFL"}
    """

    def __init__(
        self,
        sport_cfg: Dict[str, str],
        db: Optional[Database] = None,
        delay: float = RATE_LIMIT_DELAY,
        save_json: bool = True,
    ):
        super().__init__(db=db, delay=delay, headers=ESPN_HEADERS, save_json=save_json)
        self.sport  = sport_cfg["sport"]
        self.league = sport_cfg["league"]
        self.label  = sport_cfg["label"]
        self._base  = f"{ESPN_SITE_API}/{self.sport}/{self.league}"
        self._stats = f"{ESPN_COMMON_API}/{self.sport}/{self.league}"

    SPORT  = property(lambda self: self.sport)
    LEAGUE = property(lambda self: self.league)
    LABEL  = property(lambda self: self.label)

    # ── Teams ─────────────────────────────────────────────────────────────────

    def scrape_teams(self) -> List[Dict]:
        logger.info("[%s] Fetching teams...", self.label)
        try:
            data = self.http.get_json(f"{self._base}/teams", params={"limit": 1000})
        except Exception as exc:
            logger.error("Failed to fetch teams: %s", exc)
            return []

        raw_teams = (
            _val(data, "sports", 0, "leagues", 0, "teams") or []
        )
        teams: List[Dict] = []
        for item in raw_teams:
            t = item.get("team", {})
            team = {
                "source_id":    str(t.get("id", "")),
                "source":       "espn",
                "sport":        self.sport,
                "league":       self.league,
                "name":         t.get("displayName", ""),
                "short_name":   t.get("shortDisplayName", ""),
                "abbreviation": t.get("abbreviation", ""),
                "location":     t.get("location", ""),
                "conference":   _val(t, "conferenceId"),
                "division":     None,
                "logo_url":     _val(t, "logos", 0, "href"),
            }
            teams.append(team)
            self._persist_team(team)

        logger.info("[%s] Found %d teams", self.label, len(teams))
        self._save_json(teams, f"{self.league}_teams.json")
        return teams

    # ── Rosters ───────────────────────────────────────────────────────────────

    def scrape_players(self, include_stats: bool = False) -> List[Dict]:
        teams = self.scrape_teams()
        if not teams:
            return []
        all_players: List[Dict] = []
        for team in tqdm(teams, desc=f"[{self.label}] Rosters"):
            roster = self._fetch_roster(team["source_id"], team["name"])
            all_players.extend(roster)
            if include_stats:
                for p in roster:
                    self._fetch_and_store_stats(p["source_id"], p.get("id"))

        logger.info("[%s] Total players scraped: %d", self.label, len(all_players))
        self._save_json(all_players, f"{self.league}_players.json")
        return all_players

    def _fetch_roster(self, team_id: str, team_name: str) -> List[Dict]:
        url = f"{self._base}/teams/{team_id}/roster"
        try:
            data = self.http.get_json(url)
        except Exception as exc:
            logger.warning("Roster fetch failed for %s: %s", team_name, exc)
            return []

        players: List[Dict] = []
        # Rosters are grouped by position group: [{"position": "Offense", "items": [...]}]
        for group in data.get("athletes", []):
            for item in group.get("items", []):
                p = self._parse_athlete(item, team_id, team_name)
                pid = self._persist_player(p)
                p["id"] = pid
                players.append(p)
        return players

    def _parse_athlete(self, item: dict, team_id: str, team_name: str) -> Dict:
        draft = item.get("draft", {})
        links = item.get("links", [])
        profile_url = next(
            (l.get("href") for l in links if "athlete" in l.get("href", "")), None
        )
        return {
            "source_id":       str(item.get("id", "")),
            "source":          "espn",
            "sport":           self.sport,
            "league":          self.league,
            "full_name":       item.get("displayName", ""),
            "first_name":      item.get("firstName", ""),
            "last_name":       item.get("lastName", ""),
            "position":        _val(item, "position", "abbreviation"),
            "jersey":          item.get("jersey"),
            "age":             self._safe_int(item.get("age")),
            "height":          item.get("displayHeight", ""),
            "weight":          item.get("displayWeight", ""),
            "birthdate":       item.get("dateOfBirth", ""),
            "birthplace":      ", ".join(filter(None, [
                                   item.get("birthCity"), item.get("birthState")
                               ])),
            "college":         _val(item, "college", "name"),
            "team_id":         team_id,
            "team_name":       team_name,
            "status":          _val(item, "status", "name"),
            "experience_yrs":  self._safe_int(_val(item, "experience", "years")),
            "draft_year":      self._safe_int(draft.get("year")),
            "draft_round":     self._safe_int(draft.get("round")),
            "draft_pick":      self._safe_int(draft.get("selection")),
            "draft_team":      _val(draft, "team", "displayName"),
            "headshot_url":    _val(item, "headshot", "href"),
            "profile_url":     profile_url,
            "is_prospect":     0,
        }

    # ── Stats ─────────────────────────────────────────────────────────────────

    def _fetch_and_store_stats(self, espn_id: str, player_db_id: Optional[int]):
        url = f"{self._stats}/athletes/{espn_id}/stats"
        try:
            data = self.http.get_json(url)
        except Exception as exc:
            logger.debug("Stats unavailable for %s: %s", espn_id, exc)
            return

        splits = data.get("splits", {})
        categories = data.get("categories", [])

        for season_split in splits.get("seasons", []):
            season_label = season_split.get("displayName", "")
            for split_type in season_split.get("types", []):
                type_label = split_type.get("displayName", "")
                stats_raw: Dict[str, Any] = {}
                for cat in split_type.get("categories", []):
                    cat_name = cat.get("name", "")
                    for stat, val in zip(
                        cat.get("names", []), cat.get("totals", [])
                    ):
                        stats_raw[f"{cat_name}.{stat}"] = val

                if stats_raw:
                    self._persist_stats({
                        "player_id":   player_db_id,
                        "source_id":   espn_id,
                        "source":      "espn",
                        "sport":       self.sport,
                        "league":      self.league,
                        "season":      season_label,
                        "season_type": type_label,
                        "team":        None,
                        "stats":       stats_raw,
                    })

    # ── Draft Prospects ───────────────────────────────────────────────────────

    def scrape_draft_prospects(self, year: int = 2025) -> List[Dict]:
        """Pull the current draft class from the ESPN API."""
        url = f"{self._base}/draft/athletes"
        prospects: List[Dict] = []
        page = 1
        page_size = 500

        logger.info("[%s] Fetching %d draft prospects...", self.label, year)
        while True:
            try:
                data = self.http.get_json(
                    url,
                    params={"limit": page_size, "page": page, "year": year},
                )
            except Exception as exc:
                logger.warning("Draft fetch failed (page %d): %s", page, exc)
                break

            athletes = data.get("athletes", [])
            if not athletes:
                break

            for item in athletes:
                info = item.get("athlete", item)
                p = {
                    "source_id":        str(info.get("id", "")),
                    "source":           "espn",
                    "sport":            self.sport,
                    "league":           self.league,
                    "full_name":        info.get("displayName", ""),
                    "first_name":       info.get("firstName", ""),
                    "last_name":        info.get("lastName", ""),
                    "position":         _val(info, "position", "abbreviation"),
                    "age":              self._safe_int(info.get("age")),
                    "height":           info.get("displayHeight", ""),
                    "weight":           info.get("displayWeight", ""),
                    "college":          _val(info, "college", "name"),
                    "headshot_url":     _val(info, "headshot", "href"),
                    "is_prospect":      1,
                    "recruiting_class": year,
                    "team_name":        _val(info, "proTeam", "displayName"),
                    "draft_year":       year,
                    "draft_round":      self._safe_int(_val(info, "draft", "round")),
                    "draft_pick":       self._safe_int(_val(info, "draft", "selection")),
                }
                self._persist_player(p)
                prospects.append(p)

            if len(athletes) < page_size:
                break
            page += 1

        logger.info("[%s] %d draft prospects found", self.label, len(prospects))
        self._save_json(prospects, f"{self.league}_draft_prospects_{year}.json")
        return prospects
