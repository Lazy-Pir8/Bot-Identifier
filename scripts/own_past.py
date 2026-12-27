"""
An account against its own past: how far have its habits moved since the last month I have of it? Results: docs/18, section 26.
Only accounts of November and December that were also there in an earlier month (from October on). Learns from half A, tested on half B.
The change of a habit counts in units of what is usual between two months of random accounts of half A.

Usage: python scripts/own_past.py [RUNS]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def main(runs: int = 3) -> None:
    import train_months as T
    from src.models.learned import SHORT
    from text_net import MONTHS
    from unseen_month import fit
    from word_analysis import auc
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    place = {(a, m): i for i, (a, m) in enumerate(zip(T.AUTHOR[:T.N], T.MONTH[:T.N])) if (T.BAN | T.RND)[i]}
    now, past = [], []
    for (a, m), i in place.items():
        before = [place[a, q] for q in MONTHS if q < m and (a, q) in place]
        if before:
            now.append(i)
            past.append(before[-1])
    now, past = np.array(now), np.array(past)
    y, a, b, mon = ~T.RND[now], T.A[now], T.B[now], T.MONTH[now]
    here, there = T.M[now], T.M[past]
    move = here - there
    usual = np.nanmedian(np.abs(move[a & ~y]), axis=0)
    step = np.clip(move / np.where(usual > 0, usual, np.nan), -50, 50)
    total = np.column_stack([np.nanmean(np.minimum(np.abs(step), 10), axis=1), np.nanmean(np.abs(step) > 3, axis=1)])
    print(f"accounts with an earlier month: half A {(a & y).sum()} banned, {(a & ~y).sum()} random; half B {(b & y).sum()} and {(b & ~y).sum()}")
    print(f"mean change in half B, in usual steps: banned {total[b & y, 0].mean():.2f}, random {total[b & ~y, 0].mean():.2f}, AUC {auc(total[b & y, 0], total[b & ~y, 0]):.3f}")
    best = sorted(((abs(auc(v[u & y], v[u & ~y]) - .5), auc(v[u & y], v[u & ~y]), name) for v, name in zip(np.abs(step).T, T.NAMES) if (u := b & np.isfinite(v)).sum() > 1000), reverse=True)[:8]
    print("habits whose change says most (AUC over 0.5: banned accounts change more): " + ", ".join(f"{n} {v:.2f}" for _, v, n in best))
    train = T.TRAIN[now]
    ways = {"habits of this month": (train, here), "and the change": (np.hstack([train, step, total]), np.hstack([here, step, total])),
            "and the month before": (np.hstack([train, there]), np.hstack([here, there])), "only the change": (np.hstack([step, total]),) * 2}
    w = np.ones(len(y))
    for m in set(mon):
        u = a & (mon == m)
        w[u & ~y] = (u & y).sum() / T.BANNED_PER_RANDOM / (u & ~y).sum()
    short = here[:, T.NAMES.index("median length")] < SHORT
    age = T.NAMES.index("account age")
    old = np.nan_to_num(here[:, age]) > 365
    jobs = [(x[a], y[a], w[a], q, s) for x, q in ways.values() for s in range(1, runs + 1)]
    with ProcessPoolExecutor(2) as pool:
        scores = list(pool.map(fit, jobs))
    r = b & ~y
    print(f"\nbanned found in half B at 3% of the random accounts, short writers apart; mean of {runs} runs (lowest to highest)")
    for i, name in enumerate(ways):
        f = [s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97)) for s in scores[i * runs:(i + 1) * runs]]
        say = lambda u: f"{np.mean([v[u].mean() for v in f]):.1%} ({min(v[u].mean() for v in f):.1%} to {max(v[u].mean() for v in f):.1%})"
        print(f"  {name:22s} all {say(b & y)}; over a year old {say(b & y & old)}, random ones over a year {say(r & old)}")
    print(f"  ({(b & y & old).sum()} banned and {(r & old).sum()} random accounts of half B are over a year old, where the age is known)")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
