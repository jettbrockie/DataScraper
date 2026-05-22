"""SQLite storage layer for all scraped sports data."""
import json
import logging
import os
import sqlite3
from typing import Any, Dict, List, Optional
from config import DATA_DIR, DB_PATH

logger = logging.getLogger(__name__)


def _json_col(value) -> Optional[str]:
    return json.dumps(value) if value is not None else None


class Database:
    """Thread-safe-ish SQLite database for sports player data."""

    def __init__(self, path: str = DB_PATH):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._create_schema()

    # ── Schema ────────────────────────────────────────────────────────────────

    def _create_schema(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS players (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id       TEXT,
            source          TEXT,
            sport           TEXT NOT NULL,
            league          TEXT NOT NULL,
            full_name       TEXT,
            first_name      TEXT,
            last_name       TEXT,
            position        TEXT,
            jersey          TEXT,
            age             INTEGER,
            height          TEXT,
            weight          TEXT,
            birthdate       TEXT,
            birthplace      TEXT,
            nationality     TEXT,
            college         TEXT,
            high_school     TEXT,
            team_id         TEXT,
            team_name       TEXT,
            status          TEXT,
            experience_yrs  INTEGER,
            draft_year      INTEGER,
            draft_round     INTEGER,
            draft_pick      INTEGER,
            draft_team      TEXT,
            headshot_url    TEXT,
            profile_url     TEXT,
            is_prospect     INTEGER DEFAULT 0,
            recruiting_rank INTEGER,
            recruiting_grade TEXT,
            recruiting_class INTEGER,
            extra           TEXT,
            scraped_at      TEXT DEFAULT (datetime('now')),
            UNIQUE(source_id, source, league)
        );

        CREATE TABLE IF NOT EXISTS player_stats (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id   INTEGER REFERENCES players(id),
            source_id   TEXT,
            source      TEXT,
            sport       TEXT,
            league      TEXT,
            season      TEXT,
            season_type TEXT,
            team        TEXT,
            stats       TEXT,
            scraped_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS teams (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id   TEXT,
            source      TEXT,
            sport       TEXT,
            league      TEXT,
            name        TEXT,
            short_name  TEXT,
            abbreviation TEXT,
            location    TEXT,
            conference  TEXT,
            division    TEXT,
            logo_url    TEXT,
            UNIQUE(source_id, source, league)
        );

        CREATE INDEX IF NOT EXISTS idx_players_league ON players(league);
        CREATE INDEX IF NOT EXISTS idx_players_sport  ON players(sport);
        CREATE INDEX IF NOT EXISTS idx_players_team   ON players(team_name);
        CREATE INDEX IF NOT EXISTS idx_stats_player   ON player_stats(player_id);
        CREATE INDEX IF NOT EXISTS idx_stats_season   ON player_stats(season);
        """)
        self.conn.commit()

    # ── Upsert helpers ────────────────────────────────────────────────────────

    def upsert_player(self, data: Dict[str, Any]) -> int:
        extra = data.pop("extra", None)
        row = {**data, "extra": _json_col(extra)}
        cols = list(row.keys())
        placeholders = ", ".join(["?" for _ in cols])
        updates = ", ".join(
            f"{c}=excluded.{c}" for c in cols
            if c not in ("source_id", "source", "league")
        )
        sql = (
            f"INSERT INTO players ({', '.join(cols)}) "
            f"VALUES ({placeholders}) "
            f"ON CONFLICT(source_id, source, league) DO UPDATE SET {updates}"
        )
        cur = self.conn.execute(sql, [row[c] for c in cols])
        self.conn.commit()
        if cur.lastrowid:
            return cur.lastrowid
        row_id = self.conn.execute(
            "SELECT id FROM players WHERE source_id=? AND source=? AND league=?",
            (data.get("source_id"), data.get("source"), data.get("league")),
        ).fetchone()
        return row_id["id"] if row_id else -1

    def upsert_team(self, data: Dict[str, Any]):
        cols = list(data.keys())
        placeholders = ", ".join(["?" for _ in cols])
        updates = ", ".join(
            f"{c}=excluded.{c}" for c in cols
            if c not in ("source_id", "source", "league")
        )
        sql = (
            f"INSERT INTO teams ({', '.join(cols)}) "
            f"VALUES ({placeholders}) "
            f"ON CONFLICT(source_id, source, league) DO UPDATE SET {updates}"
        )
        self.conn.execute(sql, [data[c] for c in cols])
        self.conn.commit()

    def insert_stats(self, data: Dict[str, Any]):
        data = {**data, "stats": _json_col(data.get("stats"))}
        cols = list(data.keys())
        placeholders = ", ".join(["?" for _ in cols])
        self.conn.execute(
            f"INSERT INTO player_stats ({', '.join(cols)}) VALUES ({placeholders})",
            [data[c] for c in cols],
        )
        self.conn.commit()

    # ── Query helpers ─────────────────────────────────────────────────────────

    def get_players(
        self,
        league: str = None,
        sport: str = None,
        team: str = None,
        is_prospect: bool = None,
    ) -> List[Dict]:
        clauses, params = [], []
        if league:
            clauses.append("league=?"); params.append(league)
        if sport:
            clauses.append("sport=?"); params.append(sport)
        if team:
            clauses.append("team_name LIKE ?"); params.append(f"%{team}%")
        if is_prospect is not None:
            clauses.append("is_prospect=?"); params.append(int(is_prospect))
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(
            f"SELECT * FROM players {where} ORDER BY league, team_name, last_name",
            params,
        ).fetchall()
        return [dict(r) for r in rows]

    def count(self, table: str = "players") -> int:
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
