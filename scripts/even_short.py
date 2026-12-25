"""
Even length among short comments: how many bots and people of every labelled set would a lower
limit for the mean length add? Results: docs/15.

Usage: python scripts/even_short.py JUNE_2014_FOLDER
"""
import statistics as st
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from labelled_sets import enough, load
from src.features.text_forensics import EVEN_LENGTH, _kept, length_spread
from style_features import clean

MEANS = (60, 40, 30, 25, 20, 15)


def one(item):
    key, comments = item
    kept = clean(comments[:300])
    limit = next((l for n, l in EVEN_LENGTH.items() if len(kept) >= n), None)
    if limit is None:
        return key, None
    mean = st.mean(map(len, kept))
    # how many different texts: a person who types the same two words again and again is not this sign
    return key, (length_spread(kept) <= limit, mean, len({k.lower() for k in kept}) / len(kept))


def main(june: str) -> None:
    items = [((title, label), c) for title, groups in load(june).items() for label, users in groups.items() for c in enough(users, 10).values()]
    con = duckdb.connect()
    folder = ROOT / "data" / "external" / "stream_2025-10"
    con.execute("CREATE TABLE k AS SELECT author, kind FROM read_parquet(?)", [str(ROOT / "data/external/bot_lab/style.parquet")])
    hist: dict = {}
    for a, k, b, s in con.execute("SELECT author, kind, body, subreddit FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?)) JOIN k USING (author) ORDER BY created_utc DESC",
                                  [[str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]]).fetchall():
        hist.setdefault((a, k), []).append({"body": b, "subreddit": s})
    items += [(("October 2025", k), c) for (_, k), c in hist.items()]
    out: dict = {}
    with ProcessPoolExecutor(6) as pool:
        for key, r in pool.map(one, items, chunksize=80):
            if r:
                out.setdefault(key, []).append(r)
    print(f"{'even length, mean at least':34s} accounts " + "".join(f"{m:>7d}" for m in MEANS) + "    15 and 90%+ different texts, the rule: 60, or 15 and different")
    for (t, l), rs in out.items():
        print(f"{t + ', ' + l:34s} {len(rs):8d} " + "".join(f"{sum(e and m >= x for e, m, _ in rs):7d}" for x in MEANS) + f"{sum(e and m >= 15 and d >= 0.9 for e, m, d in rs):7d}{sum(e and (m >= 60 or m >= 15 and d >= 0.9) for e, m, d in rs):9d}")
    # a look at the random accounts the lower limit adds
    names = [(a, c) for (a, k), c in hist.items() if k == "random"]
    shown = 0
    for a, c in names:
        _, r = one((None, c))
        if r and r[0] and 15 <= r[1] < 60:
            print("  random:", len(c), "comments, r/" + Counter(x["subreddit"] for x in c).most_common(1)[0][0], "|", " | ".join(x["body"][:55].replace("\n", " ") for x in c[:5]))
            shown += 1
            if shown == 24:
                break


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
