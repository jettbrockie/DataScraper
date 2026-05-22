# DataScraper — Sports Data Scraper

A modular Python scraper for NFL, NBA, MLB, College Football, College Basketball, and High School sports player data.

## Coverage

| Sport | Source (default) | Players | Stats |
|---|---|---|---|
| NFL | nflverse GitHub releases | Active roster + combine/draft history | Weekly stats, advanced pass/rush/rec/def |
| NBA | bttmly/nba + FiveThirtyEight | Current players | RAPTOR advanced stats (1977–present) |
| MLB | Lahman Baseball Database | ~17,000 historical players | Batting by season |
| College Football | ESPN API | All FBS + FCS teams via rosters | — |
| College Basketball | ESPN API | All D1 teams via rosters | — |
| HS Football | MaxPreps (web) + 247Sports + On3 | State rankings, recruiting classes | — |
| HS Basketball | MaxPreps (web) + 247Sports + On3 | State rankings, recruiting classes | — |

## Quick Start

```bash
pip install -r requirements.txt

# NFL active roster (works offline via GitHub datasets)
python main.py --sport nfl

# NBA players
python main.py --sport nba

# MLB historical players + batting stats
python main.py --sport mlb --include-stats

# NFL Combine prospects (already included with --sport nfl)
python main.py --sport nfl --prospects --year 2025

# College Football rosters (requires full internet access)
python main.py --sport college-football --source espn

# College Basketball rosters
python main.py --sport college-basketball --source espn

# High school football rankings (all 50 states via MaxPreps)
python main.py --sport hs-football --source maxpreps

# HS football recruiting rankings from 247Sports + On3
python main.py --sport hs-football --source recruiting --year 2025

# Run everything
python main.py --all

# CSV output
python main.py --sport nfl --output csv

# Include stats
python main.py --sport nfl --include-stats
python main.py --sport nba --include-stats  # adds RAPTOR stats
```

## Data Sources

### `--source github` (default for NFL/NBA/MLB)
Uses open datasets hosted on GitHub. Works without any API keys.

- **NFL**: [nflverse/nflverse-data](https://github.com/nflverse/nflverse-data) — rosters, weekly stats, combine measurements, draft history, advanced stats
- **NBA**: [bttmly/nba](https://github.com/bttmly/nba) + [FiveThirtyEight RAPTOR](https://github.com/fivethirtyeight/data/tree/master/nba-raptor)
- **MLB**: [Lahman Baseball Database](https://github.com/maxtoki/baseball_R) — historical batting stats back to 1871

### `--source espn` (default for college sports)
Scrapes ESPN's unofficial public API for player rosters and stats.
All sports supported: `nfl`, `nba`, `mlb`, `college-football`, `college-basketball`.

### `--source pfr / bbref / bref / cfbref`
Scrapes [Sports Reference](https://www.sports-reference.com/) sites for detailed historical stats.
Respects the 3.5s rate limit required by these sites.

- `pfr`    → Pro Football Reference (NFL)
- `bbref`  → Basketball Reference (NBA)
- `bref`   → Baseball Reference (MLB)
- `cfbref` → CFB Reference (College Football)

### `--source maxpreps`
Scrapes [MaxPreps](https://www.maxpreps.com) for high school player rankings by state.
Use `--states TX CA FL` to limit to specific states.

### `--source recruiting`
Scrapes **247Sports** and **On3** recruiting rankings pages.
Returns high school prospects with national rank, grade, committed school.

## Project Structure

```
DataScraper/
├── main.py                          # CLI entry point
├── config.py                        # URLs, constants, settings
├── requirements.txt
├── scrapers/
│   ├── base_scraper.py             # Abstract base class
│   ├── espn_scraper.py             # ESPN API (all sports)
│   ├── github_data_scraper.py      # Open GitHub datasets (NFL/NBA/MLB)
│   ├── sports_reference_scraper.py # PFR, BBRef, BRef, CFBRef
│   └── hs_scraper.py               # MaxPreps + 247Sports + On3
├── storage/
│   └── database.py                 # SQLite storage layer
├── utils/
│   └── http_client.py              # Rate-limited HTTP client
└── data/                           # Output directory (created on first run)
    ├── sports_data.db              # SQLite database
    ├── nfl_roster_2024.json
    ├── nfl_combine_prospects.json
    └── ...
```

## Database Schema

All data lands in `data/sports_data.db` (SQLite):

- **`players`** — all players/prospects across every sport
- **`player_stats`** — season/weekly stats keyed to players
- **`teams`** — team info

```sql
-- Example queries
SELECT full_name, position, team_name, college FROM players WHERE league = 'nfl';
SELECT full_name, recruiting_rank FROM players WHERE league = 'hs-football-recruiting' ORDER BY recruiting_rank;
SELECT p.full_name, s.season, s.stats FROM players p JOIN player_stats s ON p.id = s.player_id WHERE p.league = 'nba';
```

## Network Requirements

| Source | Requires |
|---|---|
| `github` | GitHub.com (usually always accessible) |
| `espn` | espn.com API (may be geo/bot blocked in some environments) |
| `pfr/bbref/bref/cfbref` | sports-reference.com (~3.5s rate limit) |
| `maxpreps` | maxpreps.com |
| `recruiting` | 247sports.com, on3.com |

## Extending

Each scraper inherits from `BaseScraper` and implements `scrape_teams()` and `scrape_players()`. Adding a new source is as simple as:

```python
class MyScraper(BaseScraper):
    SPORT = "football"
    LEAGUE = "nfl"
    LABEL = "My Source"

    def scrape_teams(self): ...
    def scrape_players(self, include_stats=False): ...
```
