"""
Were the banned accounts already bots in that month? Results: docs/18, section 24.
BotBouncer writes one post per reported account. The date of the first one is compared with the month in which I read the account's comments.

Usage: python scripts/report_dates.py NEW.json MONTH       NEW.json: from scripts/compare_versions.py run
"""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main(file: str, month: str) -> None:
    rows = [r for r in json.loads(Path(file).read_text()) if not r[0]]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    files = str(ROOT / "data" / "external" / "bouncer_list" / "*.parquet")
    first = dict(con.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))) a, strftime(min(to_timestamp(created_utc::BIGINT)) AT TIME ZONE 'UTC', '%Y-%m')
        FROM read_parquet(?, union_by_name = true) GROUP BY 1""", [files]).fetchall())
    when = np.array([first.get(r[1].lower(), "no date") for r in rows])
    bot, short, few = np.array([r[2] == "BOT" for r in rows]), np.array([r[4] < 40 for r in rows]), np.array([r[5] < 15 for r in rows])
    print(f"{month}: {len(rows)} banned accounts, by the month of the first report\n  reported   accounts  called BOT  median under 40 characters  10 to 14 comments")
    for w in sorted(set(when)):
        u = when == w
        half = 1.96 * np.sqrt(bot[u].mean() * (1 - bot[u].mean()) / u.sum())
        print(f"  {w:9s} {u.sum():8d}   {bot[u].mean():6.1%} (+-{half:.1%})   {short[u].mean():6.0%}   {few[u].mean():6.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
