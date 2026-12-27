"""
Trying to break the closeness to known bots (scripts/same_hand.py). Results: docs/23, section 12.
1. Without factories: the 10 subreddits where most banned accounts of half B are at home are left out of the test, and out of the known bots too
2. Only the past is known: learns from October and November, judges December (and September would be the future, so it is not asked)
3. The known bots are thinned out: how many does it need?

Usage: python scripts/same_hand_check.py FOLDER [RUNS]
"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def home(months) -> dict:
    """{(author, month): the subreddit it writes in most}"""
    import duckdb
    out = {}
    for m in months:
        d = ROOT / "data" / "external" / f"stream_{m}"
        out |= {(a, m): s for a, s in duckdb.execute("""SELECT author, arg_max(subreddit, n) FROM (SELECT author, subreddit, count(*) n FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?)
            WHERE "group" IN ('random', 'BotBouncer list, banned')) GROUP BY 1, 2) GROUP BY 1""", [str(d / "own_kept.parquet"), str(d / "signals.parquet")]).fetchall()}
    return out


def main(folder: Path, runs: int = 3) -> None:
    import train_months as T
    from ready_habit import NEW
    from same_hand import near
    from src.models.learned import SHORT
    from text_net import MONTHS
    from unseen_month import fit, month_accounts
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    got = {}
    for m in (*MONTHS, NEW):
        d = np.load(folder / f"style_{m}.npz")
        got |= {(k, m): v for k, v in zip(d["key"], d["four"][:, :512])}
    real = np.array([i for i in np.flatnonzero((T.BAN | T.RND)[:T.N]) if (T.AUTHOR[i], T.MONTH[i]) in got])
    seen = [r for r in month_accounts(NEW) if (r[1], NEW) in got]
    who = np.concatenate([T.AUTHOR[real], [r[1] for r in seen]])
    mon = np.concatenate([T.MONTH[real], np.full(len(seen), NEW)])
    y = np.concatenate([~T.RND[real], [bool(r[0]) for r in seen]])
    x = np.vstack([T.M[real], [[float(h.get(c, np.nan)) for c in T.NAMES] for _, _, h, _ in seen]])
    learn = x.copy()
    learn[:len(real)] = T.TRAIN[real]
    x[:, T.NAMES.index("account age")] = learn[:, T.NAMES.index("account age")] = np.nan
    a = np.append(T.A[real], np.zeros(len(seen), bool))
    b = np.append(T.B[real], np.ones(len(seen), bool))
    style = np.array([got[k] for k in zip(who, mon)])
    short = x[:, T.NAMES.index("median length")] < SHORT
    where = home((*MONTHS, NEW))
    place = np.array([where.get(k, "") for k in zip(who, mon)])
    big = {s for s, _ in Counter(place[b & y]).most_common(10)}
    factory = np.isin(place, list(big))
    print("the 10 places with most banned accounts: " + ", ".join(f"r/{s}" for s in sorted(big)) + f"; {factory[b & y].mean():.0%} of the banned and {factory[b & ~y].mean():.0%} of the random accounts of half B")
    rng = np.random.default_rng(7)
    tests = {"everything": (a, b), "without the 10 places": (a & ~factory, b & ~factory), "only the past is known": (a & (mon < MONTHS[-1]) & (mon != NEW), b & (mon == MONTHS[-1])),
             "only 1,000 known bots": (a, b), "only 200 known bots": (a, b)}
    jobs, names = [], []
    for name, (may, _) in tests.items():
        w = np.ones(len(y))
        for m in MONTHS:
            u = may & (mon == m)
            if u.any():
                w[u & ~y] = (u & y).sum() / T.BANNED_PER_RANDOM / (u & ~y).sum()
        most = 1000 if "1,000" in name else 200 if "200" in name else 5000
        close = near(style, y, may, who, most)
        for way, (l, q) in {"habits": (learn, x), "and closeness": (np.hstack([learn, close]), np.hstack([x, close]))}.items():
            if way == "habits" and "known bots" in name:
                continue
            for s in range(1, runs + 1):
                jobs.append((l[may], y[may], w[may], q, s))
                names.append((name, way))
    with ProcessPoolExecutor(2) as pool:
        scores = list(pool.map(fit, jobs))
    print(f"banned found at 3% of the random accounts of the same months (short writers apart), half B, mean of {runs} runs (lowest to highest)")
    for name, (_, t) in tests.items():
        for way in ("habits", "and closeness"):
            got_ = [s for s, q in zip(scores, names) if q == (name, way)]
            if not got_:
                continue
            line = []
            for title, u in (("known months", t & (mon != NEW)), (NEW, t & (mon == NEW))):
                if not u.any() or (name.startswith("only the past") and title == NEW):
                    continue
                r = u & ~y
                f = [(s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97)))[u & y].mean() for s in got_]
                line.append(f"{MONTHS[-1] if name.startswith('only the past') else title} {np.mean(f):.1%} ({min(f):.1%} to {max(f):.1%})")
            print(f"  {name:24s} {way:14s} " + "; ".join(line))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), *map(int, sys.argv[2:]))
