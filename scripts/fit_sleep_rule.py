"""
Find the best "never sleeps" rule: every break length against every duration, June 2014.
A limit is safe when no account that looks like a person, and no unreviewed account, reaches it.
Results are in docs/12, section 5.

Usage: python scripts/fit_sleep_rule.py FOLDER   (folder made by identical_comments.py build)
"""
import csv
import json
import math
import random
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key

BREAKS = (1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8)
RULE = {3: 48, 5: 96}


def stretches(con, brk: float, newest: int | None = None) -> dict:
    keep = f"WHERE r <= {newest}" if newest else ""
    return dict(con.execute(f"""
        WITH g AS (SELECT author, t, coalesce((t - lag(t) OVER x > {brk * 3600})::INT, 0) AS cut
                   FROM w {keep} WINDOW x AS (PARTITION BY author ORDER BY t)),
        s AS (SELECT author, t, sum(cut) OVER (PARTITION BY author ORDER BY t, cut DESC) AS k FROM g),
        q AS (SELECT author, (max(t) - min(t)) / 3600 AS h FROM s GROUP BY author, k)
        SELECT author, max(h) FROM q GROUP BY 1""").fetchall())


def load_labels() -> tuple[dict, dict]:
    label, split = {}, {}
    for name in ("review_never_sleeps.csv", "review_sleep_blind.csv"):
        for r in csv.DictReader(open(ROOT / "data" / name, encoding="utf-8")):
            label[r["key"]] = "bot" if r["label"] == "benchmark_bot" else r["label"]
    for a in json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]:
        key = a.get("key") or account_key(a["username"])
        label[key] = "bot" if a["expected_label"] == "BOT" else "looks_human"
        split[key] = (a["split"], a["expected_label"])
    return label, split


def main(folder: str) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW f AS SELECT author, created_utc AS t FROM read_parquet('{folder}/*.parquet')")
    con.execute("CREATE TEMP TABLE w AS SELECT author, t, row_number() OVER (PARTITION BY author ORDER BY t DESC) AS r "
                "FROM f WHERE author IN (SELECT author FROM f GROUP BY 1 HAVING count(*) >= 20)")
    longest = {b: stretches(con, b) for b in BREAKS}
    by_key, split = load_labels()
    label = {a: by_key.get(account_key(a), "unreviewed") for a in longest[1]}
    bots = [a for a in label if label[a] == "bot"]
    not_bots = [a for a in label if label[a] in ("looks_human", "unreviewed")]
    print(f"{len(label)} accounts, {len(bots)} known bots")

    def limit(brk, accounts, margin=1.0):
        worst = max(longest[brk][a] for a in accounts)
        return 3 * (math.floor(worst / 3) + 1) * margin

    print("\nbreak  longest person  safe limit  bots found")
    for b in BREAKS:
        safe = limit(b, not_bots)
        print(f"{b:>4}h {max(longest[b][a] for a in not_bots):>12.0f}h {safe:>10.0f}h {sum(longest[b][a] >= safe for a in bots):>8}")

    # Only accounts near the limits can change the result, so sample those.
    near = [a for a in not_bots if longest[3][a] >= 18 or longest[5][a] >= 30]
    rng = random.Random(1)
    print("\nlimit chosen on a random half, tested on the other half (200 splits)")
    for b in (2, 3, 5):
        for margin in (1.0, 1.15):
            flagged, found = 0, 0.0
            for _ in range(200):
                half = set(rng.sample(near, len(near) // 2))
                h = limit(b, half, margin)
                flagged += sum(longest[b][a] >= h for a in near if a not in half)
                found += sum(longest[b][a] >= h for a in bots) / len(bots)
            print(f"  {b}h break, margin {margin}: {flagged / 200:.2f} likely people flagged on average, {found / 200:.0%} of bots found")

    for rule in ({5: 72}, {3: 48}, RULE):
        hit = [a for a in label if any(longest[b][a] >= h for b, h in rule.items())]
        bench = [split.get(account_key(a)) for a in hit]
        print(f"\nrule {rule}:", {x: sum(label[a] == x for a in hit) for x in ("bot", "looks_human", "unclear", "unreviewed")},
              "benchmark", {f"{s} {l}": bench.count((s, l)) for s in ("dev", "test") for l in ("BOT", "HUMAN")})

    print("\nbelow the hard rule, longest stretch without a 3-hour break")
    for lo, hi in ((24, 30), (30, 36), (36, 48)):
        band = [a for a in label if lo <= longest[3][a] < hi and longest[5][a] < RULE[5]]
        print(f"  {lo}-{hi}h:", {x: sum(label[a] == x for a in band) for x in ("bot", "looks_human", "unclear", "unreviewed")})
    for n in (100, 250, 500, 1000):
        short = {b: stretches(con, b, n) for b in RULE}
        print(f"newest {n} comments only: rule finds {sum(any(short[b][a] >= h for b, h in RULE.items()) for a in bots)} bots")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
