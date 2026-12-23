"""
src/build_archive.py — Build the local archive the benchmark runs on.

Reads one fixed window of the Arctic Shift dumps mirrored on Hugging Face
(open-index/arctic, comments from 2014-06-01 to 2014-06-11), keeps the newest
100 comments of every account in data/benchmark_v2.json, and stores them in the
local archive. About 1.2 GB is downloaded in total, but only a few files are on
disk at any time.

Usage: botid build-archive   (needs: pip install -e ".[research]")
"""
import json
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.collectors.local_archive import add_history

DATASET_FILE = Path(__file__).resolve().parents[1] / "data" / "benchmark_v2.json"
SOURCE = "open-index/arctic comments 2014/06"
SHARD_URL = "https://huggingface.co/datasets/open-index/arctic/resolve/main/data/comments/2014/06/{:03d}.parquet"
SHARDS = range(28)
HISTORY_LIMIT = 100

# Usernames are matched by hash so the dataset file need not name private people
ACCOUNT_KEY_SQL = "substr(sha256(lower(author)), 1, 16)"
SELECT = f"""
    SELECT id, author, subreddit, body, created_utc, score,
           link_id AS submission_id, parent_id
    FROM read_parquet(?) WHERE {ACCOUNT_KEY_SQL} IN (SELECT unnest(?))
"""


def _rows_from_shard(args) -> list[tuple]:
    import duckdb
    number, keys, folder = args
    path = Path(folder) / f"{number:03d}.parquet"
    with urllib.request.urlopen(SHARD_URL.format(number), timeout=120) as resp, open(path, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    try:
        con = duckdb.connect()
        con.execute("SET threads = 2")
        return con.execute(SELECT, [str(path), keys]).fetchall()
    finally:
        path.unlink()


def newest_per_account(rows: list[tuple], limit: int = HISTORY_LIMIT) -> list[dict]:
    cols = ("id", "author", "subreddit", "body", "created_utc", "score", "submission_id", "parent_id")
    by_author: dict[str, list[dict]] = {}
    for r in rows:
        d = dict(zip(cols, r))
        d["source"] = SOURCE
        by_author.setdefault(d["author"].lower(), []).append(d)
    kept = []
    for items in by_author.values():
        items.sort(key=lambda d: (d["created_utc"], d["id"]), reverse=True)
        kept.extend(items[:limit])
    return kept


def build(archive_path: str | None = None) -> tuple[int, int]:
    """Returns (accounts found, comments added)."""
    accounts = json.loads(DATASET_FILE.read_text(encoding="utf-8"))["accounts"]
    keys = [a["key"] for a in accounts]
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        parts = pool.map(_rows_from_shard, [(n, keys, folder) for n in SHARDS])
        rows = [r for part in parts for r in part]
    kept = newest_per_account(rows)
    return len({d["author"].lower() for d in kept}), add_history(kept, archive_path)
