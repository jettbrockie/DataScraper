"""
GitHub-hosted open sports datasets scraper.

These datasets are available via GitHub release downloads and raw file access
without API keys, making them reliable regardless of network policy.

Sources:
  NFL  — nflverse/nflverse-data (rosters, player_stats, combine, draft_picks)
  NBA  — bttmly/nba (players), fivethirtyeight/data (RAPTOR advanced stats)
  MLB  — maxtoki/baseball_R (Lahman batting stats)
"""
import csv
import io
import json
import logging
from typing import Dict, List, Optional
from tqdm import tqdm
from config import RATE_LIMIT_DELAY, DEFAULT_HEADERS
from scrapers.base_scraper import BaseScraper
from storage.database import Database

logger = logging.getLogger(__name__)

# ── Dataset URLs ─────────────────────────────────────────────────────────────
NFLVERSE_BASE = "https://github.com/nflverse/nflverse-data/releases/download"
FTE_BASE      = "https://raw.githubusercontent.com/fivethirtyeight/data/master"
BTTMLY_BASE   = "https://raw.githubusercontent.com/bttmly/nba/master/data"
MAXTOKI_BASE  = "https://raw.githubusercontent.com/maxtoki/baseball_R/master/data"

DATASETS = {
    "nfl_roster":        f"{NFLVERSE_BASE}/rosters/roster_2024.csv",
    "nfl_stats_2024":    f"{NFLVERSE_BASE}/player_stats/player_stats_2024.csv",
    "nfl_stats_2023":    f"{NFLVERSE_BASE}/player_stats/player_stats_2023.csv",
    "nfl_combine":       f"{NFLVERSE_BASE}/combine/combine.csv",
    "nfl_draft":         f"{NFLVERSE_BASE}/draft_picks/draft_picks.csv",
    "nfl_adv_pass":      f"{NFLVERSE_BASE}/pfr_advstats/advstats_season_pass.csv",
    "nfl_adv_rush":      f"{NFLVERSE_BASE}/pfr_advstats/advstats_season_rush.csv",
    "nfl_adv_rec":       f"{NFLVERSE_BASE}/pfr_advstats/advstats_season_rec.csv",
    "nfl_adv_def":       f"{NFLVERSE_BASE}/pfr_advstats/advstats_season_def.csv",
    "nfl_snap_counts":   f"{NFLVERSE_BASE}/snap_counts/snap_counts_2024.csv",
    "nba_players":       f"{BTTMLY_BASE}/players.json",
    "nba_teams":         f"{BTTMLY_BASE}/teams.json",
    "nba_raptor_modern": f"{FTE_BASE}/nba-raptor/modern_RAPTOR_by_player.csv",
    "nba_raptor_hist":   f"{FTE_BASE}/nba-raptor/historical_RAPTOR_by_player.csv",
    "mlb_batting":       f"{MAXTOKI_BASE}/Batting.csv",
}


def _fetch_csv(http, url: str) -> List[Dict]:
    try:
        resp = http.get(url)
        reader = csv.DictReader(io.StringIO(resp.text))
        return list(reader)
    except Exception as exc:
        logger.error("Failed to fetch CSV %s: %s", url, exc)
        return []


def _fetch_json(http, url: str):
    try:
        return http.get_json(url)
    except Exception as exc:
        logger.error("Failed to fetch JSON %s: %s", url, exc)
        return None


# ── NFL ───────────────────────────────────────────────────────────────────────

class NFLGitHubScraper(BaseScraper):
    """
    Fetches NFL data from nflverse's open GitHub release datasets.

    Datasets:
      - roster_2024        : active roster with full bio + draft info
      - player_stats_2024  : weekly offensive stats per player
      - combine            : NFL Combine measurements (prospects)
      - draft_picks        : historical draft picks since 1980
      - pfr_advstats       : advanced passing/rushing/receiving/defense
    """
    SPORT  = "football"
    LEAGUE = "nfl"
    LABEL  = "NFL (nflverse)"

    def scrape_teams(self) -> List[Dict]:
        logger.info("[%s] Teams embedded in roster data.", self.label)
        return []

    def scrape_players(self, include_stats: bool = False) -> List[Dict]:
        players = self._scrape_roster()
        if include_stats:
            self._scrape_weekly_stats()
        return players

    def _scrape_roster(self) -> List[Dict]:
        logger.info("[%s] Fetching active roster...", self.label)
        rows = _fetch_csv(self.http, DATASETS["nfl_roster"])
        players: List[Dict] = []

        for row in tqdm(rows, desc="[NFL] Roster"):
            p = {
                "source_id":      row.get("gsis_id") or row.get("full_name", "").replace(" ", "_"),
                "source":         "nflverse",
                "sport":          self.SPORT,
                "league":         self.LEAGUE,
                "full_name":      row.get("full_name", ""),
                "first_name":     row.get("first_name", ""),
                "last_name":      row.get("last_name", ""),
                "position":       row.get("position", ""),
                "jersey":         row.get("jersey_number", ""),
                "age":            None,
                "height":         row.get("height", ""),
                "weight":         row.get("weight", ""),
                "birthdate":      row.get("birth_date", ""),
                "college":        row.get("college", ""),
                "team_name":      row.get("team", ""),
                "status":         row.get("status", ""),
                "experience_yrs": self._safe_int(row.get("years_exp")),
                "draft_year":     self._safe_int(row.get("entry_year")),
                "headshot_url":   row.get("headshot_url", ""),
                "is_prospect":    0,
                "extra": {
                    "espn_id":        row.get("espn_id"),
                    "pfr_id":         row.get("pfr_id"),
                    "draft_club":     row.get("draft_club"),
                    "draft_number":   row.get("draft_number"),
                    "ngs_position":   row.get("ngs_position"),
                    "season":         row.get("season"),
                },
            }
            self._persist_player(p)
            players.append(p)

        logger.info("[%s] %d active players stored.", self.label, len(players))
        self._save_json(players, "nfl_roster_2024.json")
        return players

    def _scrape_weekly_stats(self):
        for label, key in [("2024", "nfl_stats_2024"), ("2023", "nfl_stats_2023")]:
            logger.info("[%s] Fetching %s weekly stats...", self.label, label)
            rows = _fetch_csv(self.http, DATASETS[key])
            for row in tqdm(rows, desc=f"[NFL] Stats {label}"):
                stat_keys = [
                    "completions","attempts","passing_yards","passing_tds","interceptions",
                    "sacks","carries","rushing_yards","rushing_tds","receiving_yards",
                    "receiving_tds","receptions","targets","special_teams_tds",
                    "fantasy_points","fantasy_points_ppr",
                ]
                stats = {k: row.get(k) for k in stat_keys if row.get(k) not in ("", None)}
                self._persist_stats({
                    "source_id":   row.get("player_id", ""),
                    "source":      "nflverse",
                    "sport":       self.SPORT,
                    "league":      self.LEAGUE,
                    "season":      row.get("season", ""),
                    "season_type": row.get("season_type", ""),
                    "team":        row.get("recent_team", ""),
                    "stats":       stats,
                })

    def scrape_combine(self) -> List[Dict]:
        """NFL Combine data — treated as draft prospects."""
        logger.info("[%s] Fetching Combine data...", self.label)
        rows = _fetch_csv(self.http, DATASETS["nfl_combine"])
        prospects: List[Dict] = []

        for row in tqdm(rows, desc="[NFL] Combine"):
            p = {
                "source_id":       row.get("pfr_id") or row.get("player_name", "").replace(" ", "_"),
                "source":          "nflverse-combine",
                "sport":           self.SPORT,
                "league":          self.LEAGUE,
                "full_name":       row.get("player_name", ""),
                "position":        row.get("pos", ""),
                "height":          row.get("ht", ""),
                "weight":          row.get("wt", ""),
                "college":         row.get("school", ""),
                "team_name":       row.get("draft_team", ""),
                "draft_year":      self._safe_int(row.get("draft_year")),
                "draft_round":     self._safe_int(row.get("draft_round")),
                "draft_pick":      self._safe_int(row.get("draft_ovr")),
                "is_prospect":     1,
                "recruiting_class": self._safe_int(row.get("season")),
                "extra": {
                    "forty":       row.get("forty"),
                    "bench":       row.get("bench"),
                    "vertical":    row.get("vertical"),
                    "broad_jump":  row.get("broad_jump"),
                    "cone":        row.get("cone"),
                    "shuttle":     row.get("shuttle"),
                },
            }
            self._persist_player(p)
            prospects.append(p)

        logger.info("[%s] %d combine prospects stored.", self.label, len(prospects))
        self._save_json(prospects, "nfl_combine_prospects.json")
        return prospects

    def scrape_draft_history(self) -> List[Dict]:
        """Complete NFL draft history since 1980."""
        logger.info("[%s] Fetching draft history...", self.label)
        rows = _fetch_csv(self.http, DATASETS["nfl_draft"])
        picks: List[Dict] = []

        for row in tqdm(rows, desc="[NFL] Draft History"):
            p = {
                "source_id":       row.get("pfr_player_id") or row.get("pfr_player_name", ""),
                "source":          "nflverse-draft",
                "sport":           self.SPORT,
                "league":          self.LEAGUE,
                "full_name":       row.get("pfr_player_name", ""),
                "position":        row.get("position", ""),
                "college":         row.get("college", ""),
                "team_name":       row.get("team", ""),
                "draft_year":      self._safe_int(row.get("season")),
                "draft_round":     self._safe_int(row.get("round")),
                "draft_pick":      self._safe_int(row.get("pick")),
                "is_prospect":     0,
                "extra": {
                    "hof":         row.get("hof"),
                    "allpro":      row.get("allpro"),
                    "probowls":    row.get("probowls"),
                    "seasons_started": row.get("seasons_started"),
                },
            }
            self._persist_player(p)
            picks.append(p)

        logger.info("[%s] %d draft picks stored.", self.label, len(picks))
        self._save_json(picks, "nfl_draft_history.json")
        return picks

    def scrape_advanced_stats(self):
        """Advanced passing, rushing, receiving, and defense stats."""
        for stat_type, key in [
            ("passing",   "nfl_adv_pass"),
            ("rushing",   "nfl_adv_rush"),
            ("receiving", "nfl_adv_rec"),
            ("defense",   "nfl_adv_def"),
        ]:
            logger.info("[%s] Fetching advanced %s stats...", self.label, stat_type)
            rows = _fetch_csv(self.http, DATASETS[key])
            for row in tqdm(rows, desc=f"[NFL] Adv {stat_type}"):
                stats = {k: v for k, v in row.items() if k not in ("pfr_id","player","season","team") and v}
                if stats:
                    self._persist_stats({
                        "source_id":   row.get("pfr_id", row.get("player", "")),
                        "source":      "pfr-advstats",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                        "season":      row.get("season", ""),
                        "season_type": stat_type,
                        "team":        row.get("team", ""),
                        "stats":       stats,
                    })


# ── NBA ───────────────────────────────────────────────────────────────────────

class NBAGitHubScraper(BaseScraper):
    """
    Fetches NBA data from:
      - bttmly/nba  : current player roster (basic bio)
      - fivethirtyeight/nba-raptor : advanced RAPTOR stats by season
    """
    SPORT  = "basketball"
    LEAGUE = "nba"
    LABEL  = "NBA (GitHub)"

    def scrape_teams(self) -> List[Dict]:
        logger.info("[%s] Fetching teams...", self.label)
        data = _fetch_json(self.http, DATASETS["nba_teams"])
        if not data:
            return []
        teams = []
        for t in data:
            team = {
                "source_id":    str(t.get("teamId", "")),
                "source":       "nba-github",
                "sport":        self.SPORT,
                "league":       self.LEAGUE,
                "name":         t.get("teamName", ""),
                "short_name":   t.get("simpleName", ""),
                "abbreviation": t.get("abbreviation", ""),
                "location":     t.get("location", ""),
            }
            self._persist_team(team)
            teams.append(team)
        self._save_json(teams, "nba_teams.json")
        return teams

    def scrape_players(self, include_stats: bool = False) -> List[Dict]:
        logger.info("[%s] Fetching players...", self.label)
        data = _fetch_json(self.http, DATASETS["nba_players"])
        if not data:
            return []
        players: List[Dict] = []
        for item in tqdm(data, desc="[NBA] Players"):
            p = {
                "source_id": str(item.get("playerId", "")),
                "source":    "nba-github",
                "sport":     self.SPORT,
                "league":    self.LEAGUE,
                "full_name": f"{item.get('firstName','')} {item.get('lastName','')}".strip(),
                "first_name": item.get("firstName", ""),
                "last_name":  item.get("lastName", ""),
                "team_id":    str(item.get("teamId", "")),
                "is_prospect": 0,
            }
            self._persist_player(p)
            players.append(p)
        if include_stats:
            self._scrape_raptor()
        logger.info("[%s] %d NBA players stored.", self.label, len(players))
        self._save_json(players, "nba_players.json")
        return players

    def _scrape_raptor(self):
        """FiveThirtyEight RAPTOR advanced stats (modern era: 2014+)."""
        logger.info("[%s] Fetching RAPTOR stats...", self.label)
        rows = _fetch_csv(self.http, DATASETS["nba_raptor_modern"])
        stat_keys = [
            "poss", "mp", "raptor_box_offense", "raptor_box_defense",
            "raptor_box_total", "raptor_onoff_offense", "raptor_onoff_defense",
            "raptor_onoff_total", "raptor_total", "war_total", "war_reg_season",
        ]
        for row in tqdm(rows, desc="[NBA] RAPTOR Stats"):
            stats = {k: row.get(k) for k in stat_keys if row.get(k)}
            if stats:
                self._persist_stats({
                    "source_id":   row.get("player_id", ""),
                    "source":      "fte-raptor",
                    "sport":       self.SPORT,
                    "league":      self.LEAGUE,
                    "season":      row.get("season", ""),
                    "season_type": row.get("season_type", ""),
                    "team":        None,
                    "stats":       stats,
                })

    def scrape_historical_raptor(self):
        """RAPTOR stats going back to 1977."""
        logger.info("[%s] Fetching historical RAPTOR...", self.label)
        rows = _fetch_csv(self.http, DATASETS["nba_raptor_hist"])
        for row in tqdm(rows, desc="[NBA] Historical RAPTOR"):
            # Store player if not seen
            p = {
                "source_id": row.get("player_id", ""),
                "source":    "fte-raptor-hist",
                "sport":     self.SPORT,
                "league":    self.LEAGUE,
                "full_name": row.get("player_name", ""),
                "is_prospect": 0,
            }
            if p["source_id"]:
                self._persist_player(p)
            stats = {
                k: row.get(k) for k in
                ["poss","mp","raptor_offense","raptor_defense","raptor_total","war_total"]
                if row.get(k)
            }
            if stats:
                self._persist_stats({
                    "source_id":   row.get("player_id", ""),
                    "source":      "fte-raptor-hist",
                    "sport":       self.SPORT,
                    "league":      self.LEAGUE,
                    "season":      row.get("season", ""),
                    "season_type": "regular",
                    "team":        None,
                    "stats":       stats,
                })


# ── MLB ───────────────────────────────────────────────────────────────────────

class MLBGitHubScraper(BaseScraper):
    """
    Fetches MLB data from the Lahman Baseball Database (open license).
    Source: maxtoki/baseball_R (Batting.csv — historical batting stats)
    """
    SPORT  = "baseball"
    LEAGUE = "mlb"
    LABEL  = "MLB (Lahman)"

    def scrape_teams(self) -> List[Dict]:
        return []

    def scrape_players(self, include_stats: bool = False) -> List[Dict]:
        logger.info("[%s] Fetching batting stats (Lahman DB)...", self.label)
        rows = _fetch_csv(self.http, DATASETS["mlb_batting"])
        if not rows:
            return []

        seen: Dict[str, Dict] = {}
        for row in tqdm(rows, desc="[MLB] Batting"):
            pid = row.get("playerID", "")
            if not pid:
                continue
            # Deduplicate: keep the most recent season's bio
            if pid not in seen:
                seen[pid] = {
                    "source_id":  pid,
                    "source":     "lahman",
                    "sport":      self.SPORT,
                    "league":     self.LEAGUE,
                    "full_name":  pid,
                    "team_name":  row.get("teamID", ""),
                    "is_prospect": 0,
                    "_latest_year": self._safe_int(row.get("yearID", "0")) or 0,
                }
            else:
                yr = self._safe_int(row.get("yearID", "0")) or 0
                if yr > seen[pid]["_latest_year"]:
                    seen[pid]["team_name"]    = row.get("teamID", "")
                    seen[pid]["_latest_year"] = yr

            if include_stats:
                stat_keys = [
                    "G","AB","R","H","2B","3B","HR","RBI",
                    "SB","CS","BB","SO","IBB","HBP","SH","SF","GIDP",
                ]
                stats = {k: row.get(k) for k in stat_keys if row.get(k) not in ("", None)}
                if stats:
                    self._persist_stats({
                        "source_id":   pid,
                        "source":      "lahman",
                        "sport":       self.SPORT,
                        "league":      self.LEAGUE,
                        "season":      row.get("yearID", ""),
                        "season_type": "regular",
                        "team":        row.get("teamID", ""),
                        "stats":       stats,
                    })

        # Persist all unique players
        players = []
        for pid, p in seen.items():
            p.pop("_latest_year", None)
            self._persist_player(p)
            players.append(p)

        logger.info("[%s] %d unique MLB players stored.", self.label, len(players))
        self._save_json(players, "mlb_players_lahman.json")
        return players
