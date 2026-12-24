"""
Test the hard rule "the same comment every time, for a long time, is a BOT" on all
comments from 1 to 11 June 2014 whose author is not deleted. Results are in docs/12, section 3.

Usage:
  python scripts/identical_comments.py build FOLDER     downloads 1.2 GB, keeps about 1.1 GB
  python scripts/identical_comments.py measure FOLDER   about a minute
Needs: pip install -e ".[research]"
"""
import csv
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import account_key
from src.build_archive import SHARDS, SHARD_URL
from src.features.text_forensics import same_comment_everywhere

REVIEW_FILE = ROOT / "data" / "review_identical_rule.csv"
RULE = (20, 0.9, 7)  # comments, share that is identical, different days (UTC)


def _shard(folder: Path, n: int) -> None:
    out = folder / f"{n:03d}.parquet"
    if out.exists():
        return
    raw, part = out.with_suffix(".download"), out.with_suffix(".part")
    urllib.request.urlretrieve(SHARD_URL.format(n), raw)
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1GB'")
    con.execute(f"COPY (SELECT id, author, subreddit, body, created_utc, parent_id FROM read_parquet('{raw}') "
                f"WHERE author <> '[deleted]') TO '{part}' (FORMAT parquet, COMPRESSION zstd)")
    part.rename(out)
    raw.unlink()


def build(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda n: _shard(folder, n), SHARDS))


def measure(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW w AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    con.execute(r"""
        CREATE TEMP TABLE a AS
        WITH busy AS (SELECT author FROM w GROUP BY author HAVING count(*) >= 10),
        g AS (SELECT author, hash(lower(trim(regexp_replace(body, '\s+', ' ', 'g')))) AS h, count(*) AS n,
                     count(DISTINCT created_utc // 86400) AS days, lower(trim(any_value(left(body, 50)))) AS b
              FROM w WHERE author IN (SELECT author FROM busy) GROUP BY 1, 2)
        SELECT author, sum(n) AS n, max(n) / sum(n) AS share, arg_max(days, n) AS days, arg_max(b, n) AS b
        FROM g GROUP BY author""")
    print("accounts with 20 or more comments:", con.execute("SELECT count(*) FROM a WHERE n >= 20").fetchone()[0])
    for rule in [(20, 0.9, 1), (20, 0.9, 5), RULE, (10, 0.9, 7), (10, 0.8, 1)]:
        rows = con.execute("SELECT author, b FROM a WHERE n >= ? AND share >= ? AND days >= ?", list(rule)).fetchall()
        print(f"comments>={rule[0]} identical>={rule[1]:.0%} days>={rule[2]}: {len(rows)} accounts, "
              f"{sum(b.startswith('added') for _, b in rows)} only say 'added'")
        if rule == RULE and REVIEW_FILE.exists():
            labels = {r["key"]: r["label"] for r in csv.DictReader(open(REVIEW_FILE, encoding="utf-8"))}
            print("  review:", dict(Counter(labels.get(account_key(a), "MISSING") for a, _ in rows)))


    # The rule as the detector applies it, with erased comments left out
    near = [a for (a,) in con.execute("SELECT author FROM a WHERE n >= 20 AND share >= 0.5").fetchall()]
    history: dict[str, list[dict]] = {}
    for author, body, t in con.execute("SELECT author, body, created_utc FROM w WHERE author IN (SELECT unnest(?))", [near]).fetchall():
        history.setdefault(author, []).append({"body": body, "created_utc": t})
    found = {a: same_comment_everywhere(c) for a, c in history.items()}
    found = {a: text for a, text in found.items() if text}
    print(f"rule in the detector: {len(found)} accounts, "
          f"review: {dict(Counter(labels.get(account_key(a), 'not reviewed') for a in found))}")
    print("  not caught:", dict(Counter(labels[account_key(a)] for a in history if account_key(a) in labels and a not in found)))
    for a, text in found.items():
        if labels.get(account_key(a)) != "bot":
            print("  ", labels.get(account_key(a)), len(history[a]), repr(text[:80]))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("build", "measure"):
        sys.exit(__doc__)
    {"build": build, "measure": measure}[sys.argv[1]](Path(sys.argv[2]))
