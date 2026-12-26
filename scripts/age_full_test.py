"""
What are account age and the crowd worth when every account number is known? Uses a month read with numbers, finished or not.
Trees are trained without the subreddits they are tested on, so no bot factory is on both sides. Results: docs/18.

Usage: python scripts/age_full_test.py FOLDER
"""
import hashlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from src.features.habits import habits
from word_analysis import auc

AGE, CROWD = ["account age"], ["young accounts in its places", "short writers in its places"]
SETTINGS = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=40, l2_regularization=10.0, early_stopping=False, max_features=0.5)
md5 = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16)


def load(folder: Path):
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'; SET preserve_insertion_order = false")
    files = [str(f) for f in sorted(folder.glob("own_[0-9]*.parquet"))][:-1]
    state = bouncer_list.names()
    con.execute("CREATE TABLE banned AS SELECT unnest(?) AS author", [[a for a, s in state.items() if s == "banned"]])
    con.execute("""CREATE TABLE c AS SELECT DISTINCT ON (id) * FROM read_parquet(?) WHERE author IN (SELECT author FROM banned) OR (NOT labelled AND hash(author) % 100 = 0)""", [files])
    hist: dict = {}
    for a, body, sub, t, p, l, own, ed, num in con.execute("""SELECT author, body, subreddit, created_utc, parent_id, link_id, is_submitter, edited, author_fullname FROM c
            QUALIFY count(*) OVER (PARTITION BY author) >= 10 AND row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100 ORDER BY created_utc DESC""").fetchall():
        hist.setdefault(a, []).append({"body": body, "subreddit": sub, "created_utc": float(t), "parent_id": p, "submission_id": l, "is_submitter": own, "edited": bool(ed), "author_fullname": num})
    print(len(files), "pieces,", len(hist), "accounts with 10 comments")
    return hist, state


def scored(x, y, fold, cols) -> np.ndarray:
    s = np.full(len(y), np.nan)
    w = np.where(y, 1.0, max(1.0, y.sum() / (~y).sum() / 3))
    for k in range(5):
        tr = fold != k
        s[~tr] = np.mean([HistGradientBoostingClassifier(random_state=i, **SETTINGS).fit(x[tr][:, cols], y[tr], sample_weight=w[tr]).decision_function(x[~tr][:, cols]) for i in range(2)], axis=0)
    return s


def _job(a):
    return scored(*a)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    hist, state = load(Path(sys.argv[1]))
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(habits, hist.values(), chunksize=100))
        keep = [(a, h) for a, h in zip(hist, rows) if h]
        names = list(keep[0][1])
        x = np.array([[h.get(c, np.nan) for c in names] for _, h in keep], float)
        y = np.array([state.get(a) == "banned" for a, _ in keep])
        main = np.array([Counter(c["subreddit"] for c in hist[a]).most_common(1)[0][0] for a, _ in keep])
        fold = np.array([md5("p" + m) % 5 for m in main])
        short = x[:, names.index("median length")] < 40
        age = x[:, names.index("account age")]
        print(y.sum(), "banned,", (~y).sum(), "random; age known:", f"{np.mean(~np.isnan(age[y])):.1%} / {np.mean(~np.isnan(age[~y])):.1%}; crowd known: {np.mean(~np.isnan(x[y][:, names.index(CROWD[0])])):.1%} / {np.mean(~np.isnan(x[~y][:, names.index(CROWD[0])])):.1%}")
        print(f"age alone: AUC {auc(-age[y & ~np.isnan(age)], -age[~y & ~np.isnan(age)]):.3f}; under 180 days: banned {np.mean(age[y] < 180):.1%}, random {np.mean(age[~y] < 180):.1%}")
        sets = {"without both": AGE + CROWD, "with crowd": AGE, "with age": CROWD, "with both": []}
        got = dict(zip(sets, pool.map(_job, [(x, y, fold, [i for i, n in enumerate(names) if n not in drop]) for drop in sets.values()])))
    young = age < 180
    print("banned found when 1 / 2 / 3 / 5% of random accounts are flagged; then at 3%: random young / random old flagged, banned young / banned old found")
    size = Counter(main[y])
    weight = np.array([min(1.0, 20 / size[m]) if b else 1.0 for m, b in zip(main, y)])
    hits = {}
    for name, s in got.items():
        f = {}
        for q in (.01, .02, .03, .05):
            f[q] = s > np.where(short, *(np.quantile(s[~y & p], 1 - q) for p in (short, ~short)))
        hits[name] = f[.03]
        g = f[.03]
        print(f"  {name:14s} AUC {auc(s[y], s[~y]):.4f}   " + "   ".join(f"{v[y].mean():.1%}" for v in f.values()) + f"   at most 20 per place, 3%: {np.average(g[y], weights=weight[y]):.1%}"
              + f"   |   {g[~y & young].mean():.1%} of {(~y & young).sum()} / {g[~y & ~young].mean():.1%}   {g[y & young].mean():.1%} / {g[y & ~young].mean():.1%}")
    print("the same with an own limit for young accounts too, so that at most 3% (then 5%) of random young, and of random old accounts are flagged")
    for name, v in got.items():
        out = []
        for q in (.03, .05):
            f = np.zeros(len(y), bool)
            for sh in (short, ~short):
                for yo in (young, ~young):
                    u = sh & yo
                    f[u] = v[u] > np.quantile(v[u & ~y], 1 - q)
            out.append(f"{q:.0%}: banned {f[y].mean():.1%} (young {f[y & young].mean():.1%}, old {f[y & ~young].mean():.1%}), random {f[~y].mean():.1%}")
        print(f"  {name:14s} " + "    ".join(out))
    rng, d = np.random.default_rng(1), hits["with both"][y].astype(float) - hits["without both"][y]
    places = sorted(set(main[y]))
    idx = {p: np.flatnonzero(main[y] == p) for p in places}
    boot = [d[np.concatenate([idx[places[i]] for i in rng.integers(0, len(places), len(places))])].mean() for _ in range(400)]
    print(f"gain in banned accounts at 3%, whole places drawn again: {d.mean():+.1%} ({np.quantile(boot, .025):+.1%} to {np.quantile(boot, .975):+.1%})")
