"""
The posts of a month from the monthly file of Arctic Shift, without storing it: everything by known accounts and by 1 in 100 of all others.
Same columns as scripts/read_posts.py, whose source is closed since 2027-01-01. Not public: it holds names. Plan: docs/27, section 17.

Usage: BOUNCER_LIST=... python scripts/stream_posts.py 2026-02 FOLDER     writes FOLDER/posts_all.parquet; once started it has to run through
       python scripts/stream_posts.py keep FOLDER                         after the comments: FOLDER/posts.parquet, only the accounts in signals.parquet
"""
import subprocess
import sys
import threading
import time
from pathlib import Path

import duckdb

import bouncer_list
from labelled_sets import load
from stream_month import download

URL = "https://seed.pullpush.io/file/RaiderB/reddit/submissions/RS_{}.zst"
PIECE = 400 * 2 ** 20
COLUMNS = "{id: 'VARCHAR', author: 'VARCHAR', subreddit: 'VARCHAR', title: 'VARCHAR', score: 'BIGINT', created_utc: 'BIGINT', num_comments: 'BIGINT', url: 'VARCHAR', over_18: 'BOOLEAN', link_flair_text: 'VARCHAR'}"


def pieces(stream, size: int = PIECE):
    """whole lines, about `size` bytes at a time"""
    rest = b""
    while block := stream.read(size):
        cut = block.rfind(b"\n") + 1
        yield rest + block[:cut]
        rest = block[cut:]
    if rest:
        yield rest


def run(month: str, out: Path) -> None:
    parts = out / "posts_all"
    parts.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1500MB'")
    con.execute("CREATE TABLE known AS SELECT DISTINCT unnest(?) AS author", [list({a for g in load().values() for u in g.values() for a in u} | set(bouncer_list.names()))])
    zstd = subprocess.Popen(["zstd", "-dc", "--long=31"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    state, begun, raw, total = {"done": 0, "complete": False}, time.time(), parts / "piece.jsonl", 0
    threading.Thread(target=download, args=(URL.format(month), zstd.stdin, state), daemon=True).start()
    for n, text in enumerate(pieces(zstd.stdout)):
        raw.write_bytes(text)
        rows = con.execute(f"CREATE OR REPLACE TABLE piece AS SELECT * FROM read_ndjson('{raw}', columns = {COLUMNS}, ignore_errors = true, maximum_object_size = 50000000) WHERE author <> '[deleted]'").fetchone()[0]
        kept = con.execute(f"""COPY (SELECT id, author, subreddit, title, score, created_utc, num_comments, url, over_18, coalesce(link_flair_text, '') <> '' AS flair FROM piece
            WHERE author IN (SELECT author FROM known) OR hash(author) % 100 = 0) TO '{parts}/part_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)""").fetchone()[0]
        total += rows
        if n % 20 == 0:
            print(f"piece {n}: {rows:,} posts, kept {kept:,}, {state['done'] / 1e9:.2f} GB, {(time.time() - begun) / 60:.0f} min", flush=True)
    raw.unlink(missing_ok=True)
    if zstd.wait() or not state["complete"]:
        sys.exit("the file did not arrive completely")
    n = duckdb.execute(f"COPY (SELECT DISTINCT * FROM read_parquet('{parts}/part_*.parquet')) TO '{out}/posts_all.parquet' (FORMAT parquet, COMPRESSION zstd)").fetchone()[0]
    print(f"complete: {total:,} posts read, {n:,} kept")


def keep(out: Path) -> None:
    n, a = duckdb.execute(f"""COPY (SELECT * FROM read_parquet('{out}/posts_all.parquet') WHERE author IN (SELECT author FROM read_parquet('{out}/signals.parquet') WHERE "group" IN ('random', 'BotBouncer list, banned')))
        TO '{out}/posts.parquet' (FORMAT parquet, COMPRESSION zstd)""").fetchone()[0], duckdb.execute(f"SELECT count(DISTINCT author) FROM read_parquet('{out}/posts.parquet')").fetchone()[0]
    print(n, "posts by", a, "accounts")


if __name__ == "__main__":
    import io
    assert list(pieces(io.BytesIO(b"ab\ncd\nef"), 4)) == [b"ab\n", b"cd\n", b"ef"] and b"".join(pieces(io.BytesIO(b"abcdefgh\ni\n"), 3)) == b"abcdefgh\ni\n"
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    keep(Path(sys.argv[2])) if sys.argv[1] == "keep" else run(sys.argv[1], Path(sys.argv[2]))
