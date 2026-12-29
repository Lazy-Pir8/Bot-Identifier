"""
Accounts reported to BotBouncer, from the posts in its own subreddit: one post per account,
"Overview for NAME", and a flair with the outcome (banned, organic, ...). Results: docs/12, section 9.

Reads only four columns of the public post files, over the web. Months already read are skipped.
Names stay in data/external/, out of git.

Usage: python scripts/bouncer_list.py 2025-10 [MONTH ...]     then without months: a summary
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

REPO = "https://huggingface.co/datasets/open-index/arctic/resolve/da567f9441c5a7ebf02d13eeeaa020b11f321f8d/"
FILES = "https://huggingface.co/api/datasets/open-index/arctic/tree/main/data/submissions/{}/{}"
FOLDER = Path(__file__).resolve().parents[1] / "data" / "external" / os.environ.get("BOUNCER_LIST", "bouncer_list")      # January 2026 has its own, longer list


def read(path: str) -> None:
    out = FOLDER / (path.removeprefix("data/submissions/").replace("/", "-"))
    for attempt in range(4):
        if out.exists():
            return
        try:
            con = duckdb.connect()
            con.execute("INSTALL httpfs; LOAD httpfs; SET threads = 2; SET memory_limit = '700MB'; SET http_timeout = 120000")
            con.execute(f"""COPY (SELECT title, author, created_utc, link_flair_text AS outcome, subreddit FROM read_parquet('{REPO}{path}')
                WHERE subreddit IN ('BotBouncer', 'BotDefense')) TO '{out}.part' (FORMAT parquet)""")
            Path(f"{out}.part").rename(out)
            print(out.name, con.execute(f"SELECT count(*) FROM read_parquet('{out}')").fetchone()[0], flush=True)
        except Exception as e:
            print(out.name, "attempt", attempt + 1, str(e)[:120], flush=True)


def names() -> dict[str, str]:
    """{account: last known outcome}, lower case outcome"""
    if not any(FOLDER.glob("*.parquet")):
        return {}
    rows = duckdb.execute(f"""SELECT regexp_extract(title, '^Overview for (?:/?u/)?([\\w-]+)', 1) AS name, lower(coalesce(arg_max(outcome, created_utc), ''))
        FROM read_parquet('{FOLDER}/*.parquet') WHERE title LIKE 'Overview for %' GROUP BY 1""").fetchall()
    return {n: o for n, o in rows if n}


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    paths = [f["path"] for m in sys.argv[1:] for f in json.load(urllib.request.urlopen(FILES.format(*m.split("-")), timeout=60))]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(read, paths))
    from collections import Counter
    found = names()
    print(len(found), "accounts:", Counter(found.values()).most_common(12))
