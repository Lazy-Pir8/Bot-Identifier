"""
Read a whole month of Reddit comments without storing it: download a piece, keep what is
needed, delete the piece, take the next one. A month is about 38 GB compressed, and what is
kept is about 1% of it. Results: docs/12, section 9.

Kept, for every account in a public labelled set or reported to BotBouncer, and for a random 1 in 100 of all accounts:
  own       their comments
  parents   the comments they answered (when posted less than about 20 hours before; first 150 characters)
  replies   the comments that answered them

Kept from all comments:
  shared    texts, without names, links and numbers, that several accounts post (scripts/platform_messages.py)
  declared  accounts whose comments say that they are a bot

Source: docs/13 (monthly comment files of the Arctic Shift project, copy on Hugging Face).

The computer may be switched off at any time: started again with the same folder, it goes on from the last saved state, which is
at most SAVE_EVERY pieces old (scripts/resumable_zstd.c).

Usage: python scripts/stream_month.py 2025-10 FOLDER [DAYS]
Needs: pip install -e ".[research]", and the decoder, built once in data/external/tools (do not build it again while a month is unfinished,
       its saved state fits only the same program):
       zstddeclib.c from the source of zstd 1.5.7 (build/single_file_libs/create_single_file_decoder.sh), then
       gcc -O3 -fno-pie -no-pie -I data/external/tools -o data/external/tools/resumable_zstd scripts/resumable_zstd.c
"""
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import bouncer_list
from labelled_sets import load

# IPv4 first: with a broken IPv6 network, Python waits a minute for every IPv6 address of the server
_addresses = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: sorted(_addresses(*a, **k), key=lambda x: x[0] != socket.AF_INET)

URL = "https://huggingface.co/datasets/Binxk/pushshift-reddit/resolve/main/original_dump/comments/RC_{}.zst"
NEWER = "https://seed.pullpush.io/file/RaiderB/reddit/comments/RC_{}.zst"      # from 2026 on: the web server named in the torrents of Arctic Shift
PIECE = 400 * 2**20      # bytes of text per piece, about half an hour of Reddit
DECODER = Path(__file__).resolve().parents[1] / "data" / "external" / "tools" / "resumable_zstd"
SLOW = 200_000           # bytes per second, below that the download connects again
SAVE_EVERY = 25          # pieces between two saved states, about 4 minutes
WINDOW = 40              # pieces of slim text kept to look up what somebody answered, most of a day
SAMPLE = 100
KEEP_FREE = 0.8 * 1e9     # stop before the disk is fuller than this
# The same as message_key in src/features/platform_messages.py, for the first 400 characters
KEY = r"""trim(left(array_to_string(regexp_extract_all(lower(regexp_replace(regexp_replace(regexp_replace(left(body, 400),
    '\[([^\]]*)\]\([^)]*\)|https?://\S+', 'LINK', 'g'), '/?\bu/[\w-]+', 'USER', 'g'), '[0-9][0-9.,:/]*', '0', 'g')), '[\p{L}\p{N}_]+'), ' '), 60))"""
DECLARED = r"(\bi''?m a bot\b|\bi am a bot\b|this action was performed automatically|\bbeep boop\b|\bbleep bloop\b)"
COLUMNS = ("{id: 'VARCHAR', author: 'VARCHAR', body: 'VARCHAR', subreddit: 'VARCHAR', created_utc: 'BIGINT', parent_id: 'VARCHAR', "
           "link_id: 'VARCHAR', score: 'BIGINT', is_submitter: 'BOOLEAN', edited: 'VARCHAR', distinguished: 'VARCHAR', "
           "author_fullname: 'VARCHAR', author_flair_text: 'VARCHAR', author_premium: 'BOOLEAN', controversiality: 'BIGINT'}")   # the account number shows the age


def download(url: str, sink, state: dict, done: int = 0) -> None:
    """Feed the file to `sink`; go on from the same place when the connection breaks."""
    failures = 0
    try:
        while True:
            try:
                request = urllib.request.Request(url, headers={"Range": f"bytes={done}-", "User-Agent": "research-script"})
                with urllib.request.urlopen(request, timeout=60) as r:
                    if done and r.status != 206:
                        raise RuntimeError("the server cannot continue a download")
                    total = done + int(r.headers["Content-Length"])
                    waited = got = 0
                    while True:
                        begun = time.monotonic()
                        block = r.read1(2**20)
                        waited, got = waited + time.monotonic() - begun, got + len(block)
                        if not block:
                            break
                        sink.write(block)
                        done += len(block)
                        state["done"], failures = done, 0
                        if waited > 60:         # a connection can shrink to a trickle and never break by itself
                            if got < 60 * SLOW:
                                raise RuntimeError(f"only {got / waited / 1000:.0f} kB/s, connecting again")
                            waited = got = 0
                if done >= total:
                    state["complete"] = True
                    return
            except BrokenPipeError:
                return
            except Exception as e:
                failures += 1
                print(f"connection problem at {done / 1e9:.2f} GB: {e}", flush=True)
                if failures > 30:
                    return
                time.sleep(min(10 * failures, 120))
    finally:
        try:
            sink.close()
        except BrokenPipeError:
            pass


def part(url: str, a: int, b: int) -> bytes:
    """bytes a to b (without b), tried again until they are complete"""
    for failures in range(1, 32):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={a}-{b - 1}", "User-Agent": "research-script"}), timeout=60) as r:
                if r.status != 206:
                    raise RuntimeError(f"no part of the file, but answer {r.status}")
                got, begun = bytearray(), time.monotonic()
                while block := r.read1(2**20):
                    got += block
                    if (waited := time.monotonic() - begun) > 60 and len(got) < waited * SLOW:
                        raise RuntimeError("only a trickle, connecting again")
                if len(got) != b - a:
                    raise RuntimeError(f"{len(got)} instead of {b - a} bytes")
                return bytes(got)
        except Exception as e:
            print(f"connection problem at {a / 1e9:.2f} GB: {e}", flush=True)
            time.sleep(min(10 * failures, 120))
    raise RuntimeError("the server doesn't answer any more")


def download_side_by_side(url: str, sink, state: dict, done: int, lines: int, size: int = 16 * 2**20, end: int | None = None) -> None:
    """the same as download(), with several connections; the parts are written in their order"""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={done}-{done}", "User-Agent": "research-script"}), timeout=60) as r:
            total = end or int(r.headers["Content-Range"].split("/")[1])
        with ThreadPoolExecutor(lines) as pool:
            waiting, at = deque(), done
            while waiting or at < total:
                while at < total and len(waiting) < lines + 1:
                    waiting.append(pool.submit(part, url, at, min(at + size, total)))
                    at += size
                block = waiting.popleft().result()
                sink.write(block)
                done += len(block)
                state["done"] = done
        state["complete"] = True
    except (BrokenPipeError, RuntimeError) as e:
        print(f"the download ended: {e!r}", flush=True)
    finally:
        try:
            sink.close()
        except BrokenPipeError:
            pass


def saved(out: Path) -> tuple[int, Path | None]:
    """(first piece still to do, the decoder's state for it) of an unfinished month. Pieces after that state are thrown away and done again"""
    done = {int(f.stem[-5:]) for f in out.glob("crowd_[0-9]*.parquet")}      # the last file of every piece
    for f in sorted((out / "temporary").glob("state_*"), reverse=True):
        n = int(f.name[-5:])
        try:
            if not set(range(n)) <= done:
                continue
            duckdb.execute(f"SELECT count(id), count(body) FROM read_parquet({[str(out / f'own_{i:05d}.parquet') for i in range(n)]})").fetchone()
            duckdb.execute(f"SELECT count(who) FROM read_parquet({[str(out / f'crowd_{i:05d}.parquet') for i in range(n)]})").fetchone()
        except duckdb.Error as e:       # a file that was not completely written when the power went
            print(f"state {n} is not usable: {e}", flush=True)
            continue
        for old in [*out.glob("*_[0-9]*.parquet"), *(out / "temporary").glob("slim_*.parquet")]:
            if int(old.stem[-5:]) >= n:
                old.unlink()
        return n, f
    return 0, None


def run(month: str, out: Path, days: float) -> None:
    out.mkdir(parents=True, exist_ok=True)
    n, at = saved(out)
    if not at and any(out.glob("own_*.parquet")):
        sys.exit(f"{out} already holds results; choose another folder")
    slim = out / "temporary"
    slim.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET threads = 4; SET memory_limit = '3GB'; SET temp_directory = '{slim}'")
    con.execute("CREATE TABLE known (author VARCHAR PRIMARY KEY)")
    names = {a for title, groups in load().items() for users in groups.values() for a in users}
    names |= set(bouncer_list.names())
    con.execute("INSERT OR IGNORE INTO known SELECT DISTINCT unnest(?)", [list(names)])
    print(len(names), "known accounts", flush=True)
    con.execute("CREATE TABLE mine (id VARCHAR)")    # ids of all comments of the kept accounts so far

    start, first, raw = time.time(), None, Path(tempfile.mkdtemp()) / "piece.jsonl"
    if at:
        con.execute(f"INSERT INTO mine SELECT id FROM read_parquet('{out}/own_*.parquet')")
        first = con.execute(f"SELECT max(created_utc) FROM read_parquet('{out}/own_00000.parquet')").fetchone()[0]
        print(f"going on with piece {n + 1}", flush=True)
    zstd = subprocess.Popen([DECODER, slim, str(PIECE), str(SAVE_EVERY), *([at] if at else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    offset = int(zstd.stdout.readline().split()[1])
    state = {"done": offset, "complete": False}
    lines = int(os.environ.get("CONNECTIONS", 1))
    args = ((NEWER if month >= "2026" else URL).format(month), zstd.stdin, state, offset)
    threading.Thread(target=download_side_by_side if lines > 1 else download, args=(*args, lines) if lines > 1 else args, daemon=True).start()
    while True:
        size = 0
        with open(raw, "wb") as f:
            while (k := struct.unpack("Q", zstd.stdout.read(8).ljust(8, b"\xff"))[0]) not in (0, 2**64 - 1):
                f.write(zstd.stdout.read(k))
                size += k
        if not size:
            break
        part = slim / f"slim_{n:05d}.parquet"
        con.execute(f"""CREATE OR REPLACE TABLE piece AS
            SELECT id, author, left(body, 3000) AS body, subreddit, created_utc, parent_id, link_id, score, is_submitter,
                   edited NOT IN ('false', '') AS edited, distinguished,
                   author_fullname, coalesce(author_flair_text, '') <> '' AS flair, author_premium AS premium, controversiality
            FROM read_ndjson('{raw}', columns = {COLUMNS}, ignore_errors = true, maximum_object_size = 50000000)
            WHERE author <> '[deleted]'""")
        raw.unlink()
        con.execute(f"COPY (SELECT id, author, left(body, 150) AS body, length(body) AS size, created_utc FROM piece) TO '{part}' (FORMAT parquet, COMPRESSION zstd)")
        con.execute(f"""CREATE OR REPLACE TABLE own AS SELECT *, author IN (SELECT author FROM known) AS labelled FROM piece
            WHERE author IN (SELECT author FROM known) OR hash(author) % {SAMPLE} = 0""")
        con.execute("INSERT INTO mine SELECT id FROM own")
        con.execute(f"COPY own TO '{out}/own_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)")
        con.execute(f"""COPY (SELECT id, author, left(body, 1000) AS body, created_utc, parent_id, score FROM piece
            WHERE parent_id LIKE 't1_%' AND substr(parent_id, 4) IN (SELECT id FROM mine)) TO '{out}/replies_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        con.execute(f"""COPY (SELECT * FROM read_parquet('{slim}/slim_*.parquet')
            WHERE id IN (SELECT substr(parent_id, 4) FROM own WHERE parent_id LIKE 't1_%')) TO '{out}/parents_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        con.execute(f"""COPY (SELECT key, count(*) AS comments, list(DISTINCT (hash(author) % 1000000)::INTEGER) AS accounts, list(DISTINCT subreddit) AS subreddits FROM
            (SELECT {KEY} AS key, subreddit, author FROM piece) WHERE length(key) >= 12
            GROUP BY 1 HAVING count(DISTINCT author) >= 3) TO '{out}/shared_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        con.execute(f"""COPY (SELECT author, count(*) AS comments, any_value(subreddit) AS subreddit, any_value(left(body, 300)) AS body FROM piece
            WHERE regexp_matches(body, '{DECLARED}', 'i') GROUP BY 1) TO '{out}/declared_{n:05d}.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        # Everybody, without names: the only way to see that many young accounts of the same kind meet in one place (docs/18)
        con.execute(f"""COPY (SELECT subreddit, hash(author) AS who, any_value(author_fullname) AS number, min(created_utc) AS first, count(*)::INTEGER AS comments,
            sum(length(body))::INTEGER AS characters, count(*) FILTER (length(body) < 40)::INTEGER AS short, count(*) FILTER (parent_id LIKE 't3_%')::INTEGER AS answers_posts
            FROM piece GROUP BY 1, 2 ORDER BY 1, number) TO '{slim}/crowd.unfinished' (FORMAT parquet, COMPRESSION zstd)""")
        (slim / "crowd.unfinished").rename(out / f"crowd_{n:05d}.parquet")      # its name says that the piece is complete
        last, rows = con.execute("SELECT max(created_utc), count(*) FROM piece").fetchone()
        first = first or last
        (slim / f"slim_{n - WINDOW:05d}.parquet").unlink(missing_ok=True)
        n += 1
        for old in sorted(f for f in slim.glob("state_*") if int(f.name[-5:]) <= n)[:-2]:      # two states stay
            old.unlink()
        own, labelled = con.execute("SELECT count(*), count(*) FILTER (labelled) FROM own").fetchone()
        print(f"piece {n}: {rows:,} comments, up to {time.strftime('%Y-%m-%d %H:%M', time.gmtime(last))}, kept {own} ({labelled} labelled), "
              f"{state['done'] / 1e9:.1f} GB, {(time.time() - start) / 60:.0f} min", flush=True)
        if shutil.disk_usage(out).free < KEEP_FREE:
            print("stopped: the disk is nearly full", flush=True)
            break
        if last - first > days * 86400:
            break
    finished = state["complete"] and zstd.wait() == 0
    if not finished:
        zstd.kill()
        if any(slim.glob("state_*")) and last - first <= days * 86400:
            sys.exit("not finished: start it again to go on")
    shutil.rmtree(raw.parent)
    for f in slim.glob("*"):
        f.unlink()
    slim.rmdir()
    if finished:
        (out / "complete").touch()
    print("finished", "the whole month" if finished else f"after {(last - first) / 86400:.1f} days", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    run(sys.argv[1], Path(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 99)
