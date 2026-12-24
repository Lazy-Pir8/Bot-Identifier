"""
Test the detector on accounts that other people labelled, on days no rule was fitted on.

  bots    on a public bot list
  people  with an expert tag approved by the moderators of r/askscience or r/AskHistorians
  days    after the 11-day window used for fitting, up to 30 June 2014

Results are in docs/12, section 9.

Usage: python scripts/outside_labels.py FOLDER [--show]   (folder made by build_june.py)
"""
import csv
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from evaluate import evaluate, report, show
from src.benchmark import account_key

FITTED_UNTIL = 1402452692  # last comment of the 11-day window
COLUMNS = ("id", "author", "subreddit", "body", "created_utc", "parent_id")


def load(folder: str) -> tuple[dict, dict]:
    """Returns ({account: comments, newest first}, {account: group})."""
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    con.execute(f"CREATE VIEW f AS SELECT * FROM read_parquet('{folder}/full_*.parquet') WHERE created_utc > {FITTED_UNTIL}")
    experts = {a for (a,) in con.execute(f"SELECT DISTINCT author FROM read_parquet('{folder}/experts_*.parquet')").fetchall()}
    listed = {r["username"].lower(): r["sources"] for r in csv.DictReader(open(ROOT / "data" / "bot_candidates.csv", encoding="utf-8"))}
    used = {a["key"] for a in json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]}
    group = {}
    for (a,) in con.execute("SELECT author FROM f GROUP BY 1 HAVING count(*) >= 20").fetchall():
        if a.lower() in listed:
            group[a] = "listed bot, in benchmark" if account_key(a) in used else "listed bot, new"
        elif a in experts:
            group[a] = "expert"
    # A few accounts write tens of thousands of comments. The newest 10,000 cover many days.
    rows = con.execute("""SELECT id, author, subreddit, body, created_utc::DOUBLE, parent_id FROM f
        WHERE author IN (SELECT unnest(?))
        QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 10000
        ORDER BY created_utc DESC""", [list(group)]).fetchall()
    history: dict[str, list[dict]] = {}
    for r in rows:
        history.setdefault(r[1], []).append({**dict(zip(COLUMNS, r)), "score": 1, "permalink": "", "submission_id": ""})
    return history, group


def main(folder: str, details: bool) -> None:
    history, group = load(folder)
    rows = evaluate(history)
    for g in sorted(set(group.values())):
        some = [r for r in rows if group[r["name"]] == g]
        report(g, some)
        if details:
            show(some, lambda got: (got == "BOT") == (g == "expert"))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], "--show" in sys.argv)
