"""
Can the conversation around an account show whether it is a bot, when its own text is gone?
Uses only other people's comments and thread structure, on the dev half of the benchmark.
Results are in docs/12, section 3.

Usage: python scripts/context_only.py FOLDER   (folder made by identical_comments.py build)
"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key

FEATURES = ["reply_rate", "replies_say_bot", "median_reply_length", "top_level_share"]


def auc(pos, neg):
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def main(folder: str) -> None:
    accounts = json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]
    label = {a.get("key") or account_key(a["username"]): a["expected_label"] for a in accounts if a["split"] == "dev"}
    erased = {line.split(",")[0] for line in (ROOT / "data" / "review_identical_rule.csv").read_text().splitlines()
              if line.endswith("human_erased")}
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW w AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    names = [n for (n,) in con.execute("SELECT DISTINCT author FROM w").fetchall()
             if (k := account_key(n)) in label or k in erased]
    con.execute("CREATE TEMP TABLE p AS SELECT author, 't1_' || id AS pid, parent_id FROM w "
                "WHERE author IN (SELECT unnest(?))", [names])
    con.execute("CREATE TEMP TABLE q AS SELECT p.author, w.body FROM w JOIN p ON w.parent_id = p.pid "
                "WHERE w.author <> p.author")
    rows = con.execute(r"""
        SELECT a.author, a.n, coalesce(r.k, 0) / a.n, r.bot, r.len, a.top, coalesce(r.k, 0)
        FROM (SELECT author, count(*) AS n, avg((parent_id LIKE 't3_%')::INT) AS top FROM p GROUP BY 1) a
        LEFT JOIN (SELECT author, count(*) AS k, avg(regexp_matches(lower(body), '\bbots?\b')::INT) AS bot,
                          median(length(body)) AS len FROM q GROUP BY 1) r USING (author)""").fetchall()
    group = {"BOT": [], "HUMAN": [], "ERASED": []}
    for author, n, *values in rows:
        k = account_key(author)
        group["ERASED" if k in erased else label[k]].append(values)
    print({g: len(v) for g, v in group.items()}, "accounts; with 5+ replies:",
          {g: sum(r[4] >= 5 for r in v) for g, v in group.items()})
    for i, name in enumerate(FEATURES):
        need = 5 if i in (1, 2) else 0
        vals = {g: sorted(r[i] for r in v if r[4] >= need and r[i] is not None) for g, v in group.items()}
        med = {g: round(v[len(v) // 2], 3) if v else None for g, v in vals.items()}
        print(f"{name}: medians {med}, AUC bot above human {auc(vals['BOT'], vals['HUMAN']):.2f} "
              f"({len(vals['BOT'])} bots, {len(vals['HUMAN'])} humans)")
    for limit in (0.05, 0.1, 0.2):
        print(f"replies saying 'bot' >= {limit:.0%}:", {g: f"{sum(r[1] >= limit for r in v if r[4] >= 5)}/{sum(r[4] >= 5 for r in v)}"
                                                        for g, v in group.items()})


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
