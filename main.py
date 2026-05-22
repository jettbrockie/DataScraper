#!/usr/bin/env python3
"""
Sports Data Scraper — CLI entry point.

Usage examples:
    # Pro leagues (ESPN + Sports Reference)
    python main.py --sport nfl
    python main.py --sport nba --include-stats
    python main.py --sport mlb
    python main.py --sport nfl --source espn
    python main.py --sport nfl --source pfr

    # College
    python main.py --sport college-football
    python main.py --sport college-basketball

    # Prospects / draft classes
    python main.py --sport nfl --prospects --year 2025
    python main.py --sport nba --prospects

    # High school
    python main.py --sport hs-football
    python main.py --sport hs-basketball --states TX CA FL
    python main.py --sport hs-football --source recruiting --year 2025

    # Recruiting rankings (247Sports + On3)
    python main.py --sport hs-football --source recruiting

    # Run all
    python main.py --all

    # Output
    python main.py --sport nfl --output csv
    python main.py --sport nba --output json   # default
"""
import argparse
import csv
import json
import logging
import os
import sys
from typing import List

from config import ESPN_SPORTS, DATA_DIR, DB_PATH, US_STATES
from storage.database import Database
from scrapers.espn_scraper import ESPNScraper
from scrapers.sports_reference_scraper import PFRScraper, BBRefScraper, BRefScraper, CFBRefScraper
from scrapers.hs_scraper import MaxPrepsScraper, RecruitingRankingsScraper
from scrapers.github_data_scraper import NFLGitHubScraper, NBAGitHubScraper, MLBGitHubScraper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


# ── Source mapping ────────────────────────────────────────────────────────────

ESPN_SPORTS_KEYS = list(ESPN_SPORTS.keys())
ALL_SPORTS = ESPN_SPORTS_KEYS + ["hs-football", "hs-basketball"]

SR_SCRAPERS = {
    "pfr":    PFRScraper,
    "bbref":  BBRefScraper,
    "bref":   BRefScraper,
    "cfbref": CFBRefScraper,
}

GH_SCRAPERS = {
    "nfl": NFLGitHubScraper,
    "nba": NBAGitHubScraper,
    "mlb": MLBGitHubScraper,
}


def run_espn(sport_key: str, db: Database, include_stats: bool, prospects: bool, year: int) -> List[dict]:
    cfg = ESPN_SPORTS[sport_key]
    scraper = ESPNScraper(cfg, db=db)
    players = []
    if prospects:
        players = scraper.scrape_draft_prospects(year=year)
    else:
        players = scraper.scrape_players(include_stats=include_stats)
    scraper.close()
    return players


def run_github(sport_key: str, db: Database, include_stats: bool) -> List[dict]:
    cls = GH_SCRAPERS.get(sport_key)
    if not cls:
        logger.error("No GitHub datasource for sport '%s'. Try: %s", sport_key, list(GH_SCRAPERS))
        return []
    scraper = cls(db=db)
    players = scraper.scrape_players(include_stats=include_stats)
    # For NFL, also scrape combine prospects
    if sport_key == "nfl":
        scraper.scrape_combine()
    scraper.close()
    return players


def run_sports_ref(source: str, db: Database, include_stats: bool) -> List[dict]:
    cls = SR_SCRAPERS.get(source)
    if not cls:
        logger.error("Unknown sports-reference source: %s", source)
        return []
    scraper = cls(db=db)
    players = scraper.scrape_players(include_stats=include_stats)
    scraper.close()
    return players


def run_hs(hs_sport: str, source: str, db: Database, states: List[str], year: int) -> List[dict]:
    if source == "recruiting":
        scraper = RecruitingRankingsScraper(db=db, hs_sport=hs_sport)
        players = scraper.scrape_players(year=year)
    else:
        scraper = MaxPrepsScraper(db=db, hs_sport=hs_sport)
        players = scraper.scrape_players(states=states)
    scraper.close()
    return players


# ── Export helpers ────────────────────────────────────────────────────────────

def export_csv(players: List[dict], sport: str):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, f"{sport.replace('-','_')}_players.csv")
    if not players:
        logger.warning("No players to export.")
        return
    keys = list(players[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(players)
    logger.info("CSV saved → %s", path)


def export_json(players: List[dict], sport: str):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, f"{sport.replace('-','_')}_players.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(players, f, indent=2, default=str)
    logger.info("JSON saved → %s", path)


# ── CLI ───────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Sports Data Scraper — NFL, NBA, MLB, College, High School",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--sport",
        choices=ALL_SPORTS,
        help="Which sport/league to scrape",
    )
    p.add_argument(
        "--all",
        action="store_true",
        help="Run all scrapers sequentially",
    )
    p.add_argument(
        "--source",
        default="github",
        choices=["github", "espn", "pfr", "bbref", "bref", "cfbref", "maxpreps", "recruiting"],
        help="Data source (default: github — uses open GitHub-hosted datasets)",
    )
    p.add_argument(
        "--include-stats",
        action="store_true",
        help="Also fetch per-season stats for each player",
    )
    p.add_argument(
        "--prospects",
        action="store_true",
        help="Fetch draft prospect list instead of active roster",
    )
    p.add_argument(
        "--year",
        type=int,
        default=2025,
        help="Draft class or recruiting class year (default: 2025)",
    )
    p.add_argument(
        "--states",
        nargs="+",
        default=US_STATES,
        metavar="STATE",
        help="Two-letter state codes for HS scrapers (default: all states)",
    )
    p.add_argument(
        "--output",
        choices=["json", "csv", "db"],
        default="json",
        help="Output format (default: json; db always written)",
    )
    p.add_argument(
        "--db",
        default=DB_PATH,
        help=f"Path to SQLite database (default: {DB_PATH})",
    )
    p.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )
    return p


def dispatch(args, db: Database) -> List[dict]:
    sport   = args.sport
    source  = args.source
    stats   = args.include_stats
    year    = args.year
    states  = [s.upper() for s in args.states]

    # ── Pro / College ESPN / GitHub ───────────────────────────────────────────
    if sport in ESPN_SPORTS:
        if source == "github" and sport in GH_SCRAPERS:
            return run_github(sport, db, stats)
        if source == "espn" or sport in ("college-football", "college-basketball"):
            return run_espn(sport, db, stats, args.prospects, year)
        if source in SR_SCRAPERS:
            return run_sports_ref(source, db, stats)
        if source == "github":
            logger.info("No GitHub source for %s, falling back to ESPN.", sport)
            return run_espn(sport, db, stats, args.prospects, year)
        logger.warning("Source '%s' not supported for %s, using ESPN.", source, sport)
        return run_espn(sport, db, stats, args.prospects, year)

    # ── High School ───────────────────────────────────────────────────────────
    if sport == "hs-football":
        return run_hs("football", source, db, states, year)
    if sport == "hs-basketball":
        return run_hs("basketball", source, db, states, year)

    logger.error("Unknown sport: %s", sport)
    return []


def run_all(args, db: Database):
    results = {}
    # Pro leagues: use GitHub datasets (reliable); ESPN for college
    for key in ESPN_SPORTS_KEYS:
        logger.info("=== %s ===", ESPN_SPORTS[key]["label"])
        args.sport = key
        args.source = "github" if key in GH_SCRAPERS else "espn"
        players = dispatch(args, db)
        results[key] = len(players)
        if args.output == "csv":
            export_csv(players, key)

    # High school
    for hs_sport in ("football", "basketball"):
        sport_key = f"hs-{hs_sport}"
        logger.info("=== HS %s ===", hs_sport.title())
        args.sport  = sport_key
        args.source = "maxpreps"
        players = dispatch(args, db)
        results[sport_key] = len(players)
        if args.output == "csv":
            export_csv(players, sport_key)

    print("\n── Summary ──────────────────────────────")
    for k, n in results.items():
        print(f"  {k:30s}  {n:>6,} players")
    total = sum(results.values())
    print(f"  {'TOTAL':30s}  {total:>6,} players")
    print(f"\n  Database: {db.path}")


def main():
    parser = build_parser()
    args   = parser.parse_args()

    logging.getLogger().setLevel(args.log_level)

    if not args.sport and not args.all:
        parser.print_help()
        sys.exit(0)

    os.makedirs(DATA_DIR, exist_ok=True)
    db = Database(path=args.db)

    try:
        if args.all:
            run_all(args, db)
        else:
            players = dispatch(args, db)
            if args.output == "csv":
                export_csv(players, args.sport)
            elif args.output == "json":
                export_json(players, args.sport)
            print(f"\n{len(players):,} players scraped → database: {db.path}")
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
