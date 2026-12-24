"""
How long do accounts keep commenting without one long pause? People have to sleep.
Measures the longest stretch with no pause of PAUSE hours, June 2014. Results are in docs/12, section 4.

Usage: python scripts/never_sleeps.py FOLDER   (folder made by identical_comments.py build)
"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key

PAUSE = 5  # hours


def main(folder: str) -> None:
    accounts = json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]
    label = {a.get("key") or account_key(a["username"]): (a["expected_label"], a["split"]) for a in accounts}
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    rows = con.execute(f"""
        WITH w AS (SELECT author, created_utc AS t FROM read_parquet('{folder}/*.parquet')),
        busy AS (SELECT author FROM w GROUP BY 1 HAVING count(*) >= 20),
        g AS (SELECT author, t, coalesce((t - lag(t) OVER x > {PAUSE * 3600})::INT, 0) AS cut
              FROM w WHERE author IN (SELECT author FROM busy) WINDOW x AS (PARTITION BY author ORDER BY t)),
        s AS (SELECT author, t, sum(cut) OVER (PARTITION BY author ORDER BY t, cut DESC) AS k FROM g),
        r AS (SELECT author, k, (max(t) - min(t)) / 3600 AS h, count(*) AS c FROM s GROUP BY 1, 2)
        SELECT author, max(h), sum(c) FROM r GROUP BY 1""").fetchall()
    print("accounts with 20 or more comments:", len(rows))
    dev = {"BOT": [], "HUMAN": []}
    for author, hours, _ in rows:
        name, split = label.get(account_key(author), (None, None))
        if split == "dev":
            dev[name].append(hours)
    for name, v in dev.items():
        v.sort()
        print(f"dev {name}: {len(v)} accounts, median {v[len(v) // 2]:.0f}h, longest {v[-1]:.0f}h")
    for limit in (24, 36, 48, 72, 96):
        over = [(a, h, n) for a, h, n in rows if h >= limit]
        print(f"{limit}h or more without a {PAUSE}h pause: {len(over)} accounts; dev",
              {k: f"{sum(h >= limit for h in v)}/{len(v)}" for k, v in dev.items()},
              f"; name ends in 'bot': {sum(a.lower().rstrip('_-0123456789').endswith('bot') for a, _, _ in over)}")
    if "--list" in sys.argv:
        for a, h, n in sorted(rows, key=lambda r: -r[1])[:int(sys.argv[-1])]:
            print(a, round(h), n)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
