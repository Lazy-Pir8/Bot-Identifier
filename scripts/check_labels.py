"""
The three answers of the detector itself, with whole threads, on accounts we have labels for.

1. 2014: old bots and people (docs/12, section 9).
2. A month of stream_month.py: accounts split into those the human rule was chosen on (half A)
   and the others (half B). Uses the file month_signals.py made.

Usage: python scripts/check_labels.py 2014 FOLDER
       python scripts/check_labels.py month FILE      signals.parquet or look.parquet
"""
import asyncio
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import conversations
from month_signals import _work
from word_analysis import half

ANSWERS = ("BOT", "SUSPECT", "UNSURE", "HUMAN", "UNKNOWN")


def show(name: str, labels: list[str]) -> None:
    n = Counter(labels)
    print(f"{name:44s} {len(labels):6d}  " + "  ".join(f"{a} {n[a]:5d} ({n[a] / max(len(labels), 1):5.1%})" for a in ANSWERS))


def old(folder: str) -> None:
    con = duckdb.connect()
    con.execute(f"SET threads = 4; SET memory_limit = '4GB'; CREATE VIEW w AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    group = conversations.labels_2014(con)
    con.execute("CREATE TEMP TABLE own AS SELECT * FROM w WHERE author IN (SELECT unnest(?))", [list(group)])
    con.execute("CREATE TEMP TABLE parents AS SELECT *, length(body) AS size FROM w WHERE id IN (SELECT substr(parent_id, 4) FROM own)")
    con.execute("CREATE TEMP TABLE replies AS SELECT * FROM w WHERE substr(parent_id, 4) IN (SELECT id FROM own)")
    habits = {r.pop("name"): r for r in conversations.gather(con, dict.fromkeys(group, "all"))["all"]}
    history: dict[str, list[dict]] = {}
    for id_, a, body, sub, created, parent in con.execute(
            "SELECT id, author, body, subreddit, created_utc, parent_id FROM own ORDER BY created_utc DESC").fetchall():
        history.setdefault(a, []).append({"id": id_, "body": body, "subreddit": sub, "created_utc": float(created), "score": 1,
                                          "permalink": "", "submission_id": "", "parent_id": parent})
    items = [(a, c[:1000], habits.get(a, {})) for a, c in history.items()]
    with ProcessPoolExecutor(5) as pool:
        rows = [r for part in pool.map(_work, [items[k::20] for k in range(20)]) for r in part]
    for g in ("BOT", "HUMAN"):
        show(f"2014, {g}", [r["label"] for r in rows if group[r["author"]] == g])


def month(file: str) -> None:
    rows = duckdb.execute('SELECT author, "group", label FROM read_parquet(?)', [file]).fetchall()
    for g, _ in Counter(g for _, g, _ in rows).most_common():
        for h, name in ((0, "half A"), (1, "half B")):
            show(f"{g}, {name}", [l for a, x, l in rows if x == g and half(a) == h])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("2014", "month"):
        sys.exit(__doc__)
    {"2014": old, "month": month}[sys.argv[1]](sys.argv[2])
