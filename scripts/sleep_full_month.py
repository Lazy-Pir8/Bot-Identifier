"""
Check the "never sleeps" rule on every account over all of June 2014 (the rule was fitted on 11 days).
Prints how many accounts each limit catches and how they were labelled. Results: docs/12, section 5.

Usage: python scripts/sleep_full_month.py FOLDER   (made by build_june.py)
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key

LIMITS = {3: (36, 42, 48, 54, 60, 66, 72, 84, 96), 5: (72, 84, 96, 108, 120, 132, 144, 168, 192)}


def labels() -> dict[str, str]:
    out = {}
    for path in sorted((ROOT / "data").glob("review_*.csv")):
        out |= {r["key"]: r["label"] for r in csv.DictReader(open(path, encoding="utf-8"))}
    return out


def stretches(folder: str, pause: int, at_least: int) -> list[tuple[str, float, int]]:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"SET temp_directory = '{folder}/tmp'")
    return con.execute(f"""
        WITH busy AS (SELECT author FROM read_parquet('{folder}/times_*.parquet') GROUP BY 1 HAVING count(*) >= 20),
        gaps AS (SELECT author, t, (t - lag(t) OVER w > {pause * 3600})::INT AS new FROM read_parquet('{folder}/times_*.parquet')
                 SEMI JOIN busy USING (author) WINDOW w AS (PARTITION BY author ORDER BY t)),
        runs AS (SELECT author, t, sum(coalesce(new, 0)) OVER (PARTITION BY author ORDER BY t ROWS UNBOUNDED PRECEDING) AS run FROM gaps)
        SELECT author, max(hours) AS longest, max(n) FROM
            (SELECT author, run, (max(t) - min(t)) / 3600.0 AS hours, count(*) AS n FROM runs GROUP BY 1, 2)
        GROUP BY 1 HAVING longest >= {at_least} ORDER BY 2 DESC""").fetchall()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    known = labels()
    bots = {r["username"].lower() for r in csv.DictReader(open(ROOT / "data" / "bot_candidates.csv", encoding="utf-8"))}
    caught: dict[int, dict[str, float]] = {}

    def label(a: str) -> str:
        return known.get(account_key(a)) or ("listed bot" if a.lower() in bots else "not reviewed")

    for pause, limits in LIMITS.items():
        found = stretches(sys.argv[1], pause, limits[0])
        caught[pause] = {a: h for a, h, _ in found}
        for limit in limits:
            print(f"no {pause}h break for {limit}h:", dict(Counter(label(a) for a, h, _ in found if h >= limit)))
        print("  longest likely people:", [(round(h), n) for a, h, n in found if label(a) == "looks_human"][:8])
        print("  longest not reviewed:", [(a, round(h), n) for a, h, n in found if label(a) == "not reviewed"][:25])
    print("\nBoth limits together (either one is enough):")
    for a3, a5 in ((48, 96), (54, 120), (60, 144), (66, 192), (66, 10 ** 6), (72, 192), (72, 216)):
        both = {a for a, h in caught[3].items() if h >= a3} | {a for a, h in caught[5].items() if h >= a5}
        print(f"  {a3}h without 3h, or {a5}h without 5h:", dict(Counter(label(a) for a in both)))
