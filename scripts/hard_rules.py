"""
Compare versions of the "never sleeps" rule, and measure the hard rules together.
Results are in docs/12, section 5.

Usage: python scripts/hard_rules.py FOLDER   (folder made by identical_comments.py build)
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key

REVIEW_FILE = ROOT / "data" / "review_never_sleeps.csv"


def main(folder: str) -> None:
    accounts = json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]
    label = {a.get("key") or account_key(a["username"]): (a["split"], a["expected_label"]) for a in accounts}
    review = {r["key"]: r["label"] for r in csv.DictReader(open(REVIEW_FILE, encoding="utf-8"))}
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW f AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    con.execute("CREATE TEMP TABLE w AS SELECT author, created_utc AS t FROM f WHERE author IN "
                "(SELECT author FROM f GROUP BY 1 HAVING count(*) >= 20)")

    def stretch(pause: int) -> dict:
        return {account_key(a): h for a, h in con.execute(f"""
            WITH g AS (SELECT author, t, coalesce((t - lag(t) OVER x > {pause * 3600})::INT, 0) AS cut
                       FROM w WINDOW x AS (PARTITION BY author ORDER BY t)),
            s AS (SELECT author, t, sum(cut) OVER (PARTITION BY author ORDER BY t, cut DESC) AS k FROM g),
            r AS (SELECT author, (max(t) - min(t)) / 3600 AS h FROM s GROUP BY author, k)
            SELECT author, max(h) FROM r GROUP BY 1""").fetchall()}

    longest = {p: stretch(p) for p in (3, 4, 5)}
    names = [a for (a,) in con.execute("SELECT DISTINCT author FROM w").fetchall() if account_key(a) in label]
    identical = {account_key(a) for (a,) in con.execute(r"""
        WITH g AS (SELECT author, hash(lower(trim(regexp_replace(body, '\s+', ' ', 'g')))) AS h, count(*) AS n,
                          count(DISTINCT created_utc // 86400) AS days
                   FROM f WHERE author IN (SELECT unnest(?)) GROUP BY 1, 2)
        SELECT author FROM g GROUP BY 1
        HAVING sum(n) >= 20 AND max(n) / sum(n) >= 0.9 AND arg_max(days, n) >= 7""", [names]).fetchall()}

    def rule(pause, hours):
        return {k for k, h in longest[pause].items() if h >= hours}

    rules = {"48h without 5h pause": rule(5, 48), "72h without 5h pause": rule(5, 72),
             "48h without 4h pause": rule(4, 48), "48h without 3h pause": rule(3, 48),
             "72h/5h or 48h/3h": rule(5, 72) | rule(3, 48)}
    for name, hit in rules.items():
        print(f"{name}: {len(hit)} accounts, review {dict(Counter(review.get(k, 'MISSING') for k in hit))}")
        for extra, both in (("", hit), (" + identical", hit | identical)):
            print("   benchmark" + extra, {f"{s} {l}": f"{sum(k in both for k, v in label.items() if v == (s, l))}/"
                                           f"{sum(v == (s, l) for v in label.values())}"
                                           for s in ("dev", "test") for l in ("BOT", "HUMAN")})


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
