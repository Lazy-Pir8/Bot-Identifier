"""
The posts of the accounts of a month, without their long texts. Source: open-index/arctic on Hugging Face (submissions). Results: docs/22, section 20.
Everything else in the archive is skipped while reading. Goes on where it stopped.

Usage: python scripts/read_posts.py 2025-08 [quiet]     the posts of the accounts of stream_quiet instead
       python scripts/read_posts.py 2025-08      writes data/external/stream_2025-08/posts.parquet (not public: it holds names)
"""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
API = "https://huggingface.co/api/datasets/open-index/arctic"


def main(month: str, to: str | None = None) -> None:
    folder = ROOT / "data" / "external" / f"stream_{to or month}"
    parts = folder / "posts_parts" / (month if to else "")       # several months can go into one folder
    parts.mkdir(exist_ok=True, parents=True)
    version = json.load(urllib.request.urlopen(API))["sha"]
    files = [x["path"] for x in json.load(urllib.request.urlopen(f"{API}/tree/{version}/data/submissions/{month.replace('-', '/')}?limit=1000")) if x["path"].endswith(".parquet")]
    print(f"{len(files)} files, version {version}", flush=True)

    def one(p: str) -> int:
        out = parts / Path(p).name
        if not out.exists():
            for attempt in range(4):
                try:
                    con = duckdb.connect()
                    con.execute("INSTALL httpfs; LOAD httpfs; SET threads = 1; SET memory_limit = '700MB'")
                    con.execute(f"""COPY (SELECT id, author, subreddit, title, score, created_utc, num_comments, url, over_18, link_flair_text IS NOT NULL AS flair
                        FROM read_parquet('https://huggingface.co/datasets/open-index/arctic/resolve/{version}/{p}')
                        WHERE author IN (SELECT author FROM read_parquet('{folder}/signals.parquet') WHERE "group" IN ('random', 'BotBouncer list, banned'))) TO '{out}.new' (FORMAT parquet, COMPRESSION zstd)""")
                    Path(f"{out}.new").rename(out)
                    break
                except duckdb.Error as e:
                    if attempt == 3:
                        raise
                    print(p, "again:", str(e)[:100], flush=True)
        return 1
    with ThreadPoolExecutor(3) as pool:
        for i, _ in enumerate(pool.map(one, files), 1):
            if i % 15 == 0:
                print(i, "of", len(files), flush=True)
    n = duckdb.execute(f"COPY (SELECT DISTINCT * FROM read_parquet('{folder}/posts_parts/**/*.parquet')) TO '{folder}/posts.parquet' (FORMAT parquet, COMPRESSION zstd)").fetchone()[0]
    print(n, "posts by", duckdb.execute(f"SELECT count(DISTINCT author) FROM read_parquet('{folder}/posts.parquet')").fetchone()[0], "accounts")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
