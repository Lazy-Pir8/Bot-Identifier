"""
Collect June 2014 for accounts whose label comes from someone outside this project.

  bots    names on public bot lists (data/bot_candidates.csv)
  people  accounts with an expert tag in r/askscience or r/AskHistorians. The
          moderators of those subreddits approve the tags.

Keeps all comments of these accounts, of the benchmark and of the accounts I
labelled, plus the bare posting times of everyone. Results are in docs/12, section 9.

Usage: python scripts/build_june.py FOLDER     downloads 3.8 GB, keeps about 0.5 GB
"""
import csv
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.build_archive import ACCOUNT_KEY_SQL, SHARD_URL

SHARDS = range(84)
EXPERT_SUBS = ("askscience", "AskHistorians")


def wanted_keys() -> set[str]:
    keys = {a["key"] for a in json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]}
    for path in (ROOT / "data").glob("review_*.csv"):
        keys |= {r["key"] for r in csv.DictReader(open(path, encoding="utf-8"))}
    return keys


def shard(folder: Path, n: int, keys: list[str], names: list[str]) -> None:
    done = folder / f"times_{n:03d}.parquet"
    if done.exists():
        return
    raw = folder / f"{n:03d}.download"
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(SHARD_URL.format(n), raw)
            break
        except OSError:
            if attempt == 3:
                raise
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1200MB'")
    con.execute(f"CREATE VIEW r AS SELECT * FROM read_parquet('{raw}') WHERE author <> '[deleted]'")
    subs = ", ".join(f"'{s}'" for s in EXPERT_SUBS)
    con.execute(f"COPY (SELECT DISTINCT author, subreddit, author_flair_text AS tag FROM r WHERE subreddit IN ({subs}) "
                f"AND author_flair_text <> '') TO '{folder}/experts_{n:03d}.parquet'")
    con.execute(f"""COPY (SELECT id, author, subreddit, body, created_utc, parent_id FROM r
        WHERE {ACCOUNT_KEY_SQL} IN (SELECT unnest({keys!r})) OR lower(author) IN (SELECT unnest({names!r}))
           OR author IN (SELECT author FROM r WHERE subreddit IN ({subs})))
        TO '{folder}/full_{n:03d}.parquet' (COMPRESSION zstd)""")
    part = done.with_suffix(".part")
    con.execute(f"COPY (SELECT author, created_utc AS t FROM r) TO '{part}' (FORMAT parquet, COMPRESSION zstd)")
    part.rename(done)
    raw.unlink()


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    keys = sorted(wanted_keys())
    names = sorted(r["username"].lower() for r in csv.DictReader(open(ROOT / "data" / "bot_candidates.csv", encoding="utf-8")))
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda n: shard(folder, n, keys, names), SHARDS))
    print("done")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
