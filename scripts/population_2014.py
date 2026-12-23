"""
Measure known bots, and the simple repetition rule, on all comments from
1 to 11 June 2014 whose author is not deleted (12.2 million). Results are in docs/10, section 4.

Usage:
  python scripts/population_2014.py build DB     downloads 1.2 GB, keeps about 2 GB
  python scripts/population_2014.py measure DB
Needs: pip install -e ".[research]"
"""
import csv
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key, wilson_interval
from src.build_archive import SHARDS, SHARD_URL

REVIEW_FILE = ROOT / "data" / "review_simple_rule.csv"
FIRST_3 = r"array_to_string(regexp_extract_all(body, '[\p{L}\p{N}_]+|[^\p{L}\p{N}_\s]')[1:3], ' ')"


def build(db: str, shards=SHARDS) -> None:
    con = duckdb.connect(db)
    con.execute("CREATE TABLE w (id VARCHAR, author VARCHAR, body VARCHAR, parent_id VARCHAR)")
    with tempfile.TemporaryDirectory(dir=Path(db).resolve().parent) as folder:
        for n in shards:
            path = Path(folder) / "shard.parquet"
            urllib.request.urlretrieve(SHARD_URL.format(n), path)
            con.execute("INSERT INTO w SELECT id, author, body, parent_id FROM read_parquet(?) "
                        "WHERE author <> '[deleted]'", [str(path)])
    print("comments:", con.execute("SELECT count(*) FROM w").fetchone()[0])


def measure(db: str) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '3GB'")
    con.execute(f"ATTACH '{db}' AS d (READ_ONLY); USE d")
    accounts = json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]
    bots = [a["username"].lower() for a in accounts if a["expected_label"] == "BOT"]
    con.execute("CREATE TEMP TABLE bot AS SELECT unnest(?) AS name", [bots])
    is_bot = "lower({}.author) IN (SELECT name FROM bot)"

    total, by_bots = con.execute(f"SELECT count(*), count(*) FILTER ({is_bot.format('w')}) FROM w").fetchone()
    print(f"comments {total}, by known bots {by_bots} ({by_bots / total:.2%})")
    replies, with_bot = con.execute(f"""
        SELECT count(*), count(*) FILTER ({is_bot.format('x')} OR {is_bot.format('y')})
        FROM w x JOIN w y ON x.parent_id = 't1_' || y.id""").fetchone()
    print(f"replies with parent in window {replies}, involving a known bot {with_bot} ({with_bot / replies:.2%})")

    con.execute(f"""
        CREATE TEMP TABLE flagged AS
        WITH t AS (SELECT author, {FIRST_3} AS k FROM w), g AS (SELECT author, k, count(*) AS n FROM t GROUP BY ALL)
        SELECT author, sum(n) AS n FROM g GROUP BY author HAVING sum(n) >= 20 AND max(n) / sum(n) >= 0.3""")
    print("accounts flagged by the simple rule:", con.execute("SELECT count(*) FROM flagged").fetchone()[0])
    names = [a for (a,) in con.execute(
        "SELECT author FROM flagged ORDER BY md5('rule-review-' || author) LIMIT 60").fetchall()]
    if REVIEW_FILE.exists():
        labels = {r["key"]: r["label"] for r in csv.DictReader(open(REVIEW_FILE, encoding="utf-8"))}
        found = [labels.get(account_key(n), "MISSING") for n in names]
        lo, hi = wilson_interval(found.count("bot"), len(found))
        print("review of 60 random flagged accounts:", {x: found.count(x) for x in sorted(set(found))},
              f"clear bots 95% CI {lo:.1%} to {hi:.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("build", "measure"):
        sys.exit(__doc__)
    {"build": build, "measure": measure}[sys.argv[1]](sys.argv[2])
