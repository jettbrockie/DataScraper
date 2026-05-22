"""Central configuration for all scrapers."""
import os
from dotenv import load_dotenv

load_dotenv()

# ── ESPN Unofficial API ───────────────────────────────────────────────────────
ESPN_SITE_API   = "https://site.api.espn.com/apis/site/v2/sports"
ESPN_COMMON_API = "https://site.web.api.espn.com/apis/common/v3/sports"

ESPN_SPORTS = {
    "nfl": {
        "sport": "football",
        "league": "nfl",
        "label": "NFL",
    },
    "nba": {
        "sport": "basketball",
        "league": "nba",
        "label": "NBA",
    },
    "mlb": {
        "sport": "baseball",
        "league": "mlb",
        "label": "MLB",
    },
    "college-football": {
        "sport": "football",
        "league": "college-football",
        "label": "College Football",
    },
    "college-basketball": {
        "sport": "basketball",
        "league": "mens-college-basketball",
        "label": "College Basketball",
    },
}

# ── Sports Reference ──────────────────────────────────────────────────────────
SPORTS_REF = {
    "pfr":   "https://www.pro-football-reference.com",
    "bbref": "https://www.basketball-reference.com",
    "bref":  "https://www.baseball-reference.com",
    "cfbref":"https://www.sports-reference.com/cfb",
    "cbbref":"https://www.sports-reference.com/cbb",
}

# ── High School ───────────────────────────────────────────────────────────────
MAXPREPS_BASE     = "https://www.maxpreps.com"
MAXPREPS_SEARCH   = "https://www.maxpreps.com/search/"
ON3_BASE          = "https://www.on3.com/db/rankings"
RIVALS_BASE       = "https://n.rivals.com/content/prospects"
PREP247_BASE      = "https://247sports.com/season/2025-football/compositerankings"

US_STATES = [
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA",
    "HI","ID","IL","IN","IA","KS","KY","LA","ME","MD",
    "MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
    "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC",
    "SD","TN","TX","UT","VT","VA","WA","WV","WI","WY",
]

# ── HTTP Settings ─────────────────────────────────────────────────────────────
REQUEST_TIMEOUT   = 30
RATE_LIMIT_DELAY  = 1.5   # seconds between requests (default)
SPORTS_REF_DELAY  = 3.5   # Sports Reference is more strict
MAX_RETRIES       = 3
BACKOFF_FACTOR    = 2

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
}

ESPN_HEADERS = {
    **DEFAULT_HEADERS,
    "Accept": "application/json",
    "Origin": "https://www.espn.com",
    "Referer": "https://www.espn.com/",
}

# ── Storage ───────────────────────────────────────────────────────────────────
DATA_DIR    = os.path.join(os.path.dirname(__file__), "data")
DB_PATH     = os.path.join(DATA_DIR, "sports_data.db")
