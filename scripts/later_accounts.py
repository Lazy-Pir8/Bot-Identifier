"""
A test on accounts the learned model could not know: those that reached 15 comments only after its data was
collected, and only their comments of the later days are read. Results: docs/17.

Usage: python scripts/later_accounts.py FOLDER     a stream_month.py folder that has grown since training
"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from src.features.text_forensics import agreeable_and_even, even_length, plain_and_even
from src.models.learned import learned_score

TRAINING = ROOT / "data" / "external" / "bot_lab" / "habits.parquet"


def _one(item):
    kind, comments = item
    s, t = learned_score(comments), [c["body"] for c in comments[:100]]
    return kind, s.measured, s.bot, even_length(t) or agreeable_and_even(t) or plain_and_even(t)


def main(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    built = TRAINING.stat().st_mtime
    files = [f for f in sorted(folder.glob("own_*.parquet"))][:-1]
    new = [str(f) for f in files if f.stat().st_mtime > built]
    names = bouncer_list.names()
    con.execute("CREATE TABLE names AS SELECT unnest(?) AS author, unnest(?) AS outcome", [list(names), list(names.values())])
    con.execute("""CREATE TABLE own AS SELECT id, any_value(author) AS author, any_value(body) AS body, any_value(subreddit) AS subreddit, any_value(created_utc) AS t,
        any_value(parent_id) AS p, any_value(link_id) AS l, bool_or(labelled) AS labelled FROM read_parquet(?) WHERE author NOT IN (SELECT author FROM read_parquet(?)) GROUP BY id""", [new, str(TRAINING)])
    a, b = con.execute("SELECT min(t), max(t) FROM own").fetchone()
    day = lambda x: datetime.fromtimestamp(x, timezone.utc).strftime("%d %B %Y")
    hist: dict = {}
    for author, kind, body, sub, t, p, l in con.execute("""SELECT author, kind, body, subreddit, t, p, l FROM own JOIN
            (SELECT author, CASE WHEN any_value(outcome) = 'banned' THEN 'banned' ELSE 'random' END AS kind FROM own LEFT JOIN names USING (author) GROUP BY 1
             HAVING count(*) BETWEEN 15 AND 1500 AND (any_value(outcome) = 'banned' OR (any_value(outcome) IS NULL AND NOT bool_or(labelled)))) USING (author)
            QUALIFY row_number() OVER (PARTITION BY author ORDER BY t DESC) <= 150 ORDER BY t DESC""").fetchall():
        hist.setdefault((kind, author), []).append({"body": body, "subreddit": sub, "created_utc": t, "parent_id": p, "submission_id": l})
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(_one, [(k[0], c) for k, c in hist.items()], chunksize=50) if r[1]]
    n = Counter(r[0] for r in rows)
    print(f"{day(a)} to {day(b)}, {len(new)} pieces")
    for k in ("banned", "random"):
        r = [x for x in rows if x[0] == k]
        print(f"  {k:7s} {n[k]:6d}   learned {sum(x[2] for x in r) / n[k]:.1%}   text rules {sum(x[3] for x in r) / n[k]:.1%}   either {sum(x[2] or x[3] for x in r) / n[k]:.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
