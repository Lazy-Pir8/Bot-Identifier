"""
A simple rule from "plainness" (never doing things that people do now and then) and lengths near
the middle. Chosen on half A of October 2025, shown on half B, on every older labelled set, and on
the lab bots. Counts only accounts that the rule for even length does not already find. Results: docs/15.

Usage: python scripts/plain_rule.py JUNE_2014_FOLDER
"""
import itertools
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_results import LAB, histories
from labelled_sets import enough, load
from src.features.text_forensics import even_length
from style_features import clean, features
from word_analysis import half

USED = ("new: kinds of things never done (of 10)", "new: length near the middle", "length: spread", "old: human words", "length: median", "words: same first word")


def one(item):
    key, comments = item
    texts = clean(comments[:300])
    f = features(texts)
    return key, ([f[c] for c in USED] + [even_length(texts)] if f and len(texts) >= 30 else None)


def main(june: str) -> None:
    sets = [((title, label), c) for title, groups in load(june).items() for label, users in groups.items() for c in enough(users, 30).values()]
    sets += [(("lab", w), c) for (w, _), c in histories().items()]
    con = duckdb.connect()
    con.execute("CREATE TABLE k AS SELECT author, kind FROM read_parquet(?)", [str(LAB / "style.parquet")])
    hist: dict = {}
    for a, k, b, s in con.execute("SELECT author, kind, body, subreddit FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?)) JOIN k USING (author) ORDER BY created_utc DESC",
                                  [[str(f) for f in sorted((LAB.parent / "stream_2025-10").glob("own_*.parquet"))][:-1]]).fetchall():
        hist.setdefault((a, k), []).append({"body": b, "subreddit": s})
    sets += [((k, "AB"[half(a)]), c) for (a, k), c in hist.items()]
    got: dict = {}
    with ProcessPoolExecutor(6) as pool:
        for key, v in pool.map(one, sets, chunksize=60):
            if v:
                got.setdefault(key, []).append(v)
    got = {k: np.array(v, float) for k, v in got.items()}

    def rule(m, never, middle, words, spread):
        return (m[:, 0] >= never) & (m[:, 1] >= middle) & (m[:, 3] < words) & (m[:, 2] <= spread) & (m[:, 4] >= 15) & (m[:, 6] == 0)
    a_bot, a_rnd, best = got["banned", "A"], got["random", "A"], {}
    for p in itertools.product((5, 6, 7, 8, 9), (0, .5, .55, .6, .65, .7, .75), (.5, .6, .7, .8, 2), (.5, .55, .6, .65, .7, .8, 9)):
        b, r = rule(a_bot, *p).mean(), rule(a_rnd, *p).mean()
        for most in (0.002, 0.004, 0.007, 0.012):
            if r <= most and b > best.get(most, (0,))[0]:
                best[most] = (b, p)
    print("rule: never done at least, share near the middle at least, human words under, length spread at most")
    for most, (_, p) in best.items():
        print(f"\nat most {most:.1%} of random accounts: {p}")
        print("   ", ",  ".join(f"{k[0]} {k[1]} {rule(m, *p).sum()}/{len(m)}" for k, m in got.items() if k[0] != "lab"))
        print("    lab:", ", ".join(f"{k[1]} {rule(m, *p).sum()}/{len(m)}" for k, m in got.items() if k[0] == "lab" and rule(m, *p).any()))
    print("\nalready found by even length:", ",  ".join(f"{k[0]} {k[1]} {int(m[:, 6].sum())}/{len(m)}" for k, m in got.items() if k[0] != "lab"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
