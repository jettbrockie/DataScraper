"""Abstract base class for all scrapers."""
import json
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from config import DATA_DIR, ESPN_HEADERS, RATE_LIMIT_DELAY
from utils.http_client import RateLimitedSession
from storage.database import Database

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    LEAGUE: str = ""
    SPORT: str  = ""
    LABEL: str  = ""

    @property
    def label(self) -> str:
        return self.LABEL

    def __init__(
        self,
        db: Optional[Database] = None,
        delay: float = RATE_LIMIT_DELAY,
        headers: dict = None,
        save_json: bool = True,
    ):
        self.db        = db or Database()
        self.http      = RateLimitedSession(delay=delay, headers=headers or ESPN_HEADERS)
        self.save_json = save_json

    # ── Abstract interface ────────────────────────────────────────────────────

    @abstractmethod
    def scrape_teams(self) -> List[Dict]:
        """Return list of team dicts and persist them."""

    @abstractmethod
    def scrape_players(self, include_stats: bool = False) -> List[Dict]:
        """Return list of player dicts and persist them."""

    # ── Shared helpers ────────────────────────────────────────────────────────

    def _save_json(self, data: Any, filename: str):
        if not self.save_json:
            return
        os.makedirs(DATA_DIR, exist_ok=True)
        path = os.path.join(DATA_DIR, filename)
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        logger.info("Saved %s", path)

    def _persist_player(self, player: Dict) -> int:
        return self.db.upsert_player(player)

    def _persist_team(self, team: Dict):
        self.db.upsert_team(team)

    def _persist_stats(self, stats: Dict):
        self.db.insert_stats(stats)

    @staticmethod
    def _safe_int(value) -> Optional[int]:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _feet_inches(inches: int) -> str:
        if not inches:
            return ""
        return f"{inches // 12}'{inches % 12}\""

    def close(self):
        self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
