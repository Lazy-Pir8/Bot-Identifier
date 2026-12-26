"""
Where an account writes, only as support (question 30). Results: docs/17.

A subreddit is a "bot place" when many more banned than random accounts of half A write mostly there.
The place never decides: an account must also be over a looser limit of the learned model.
Compared with the same looser limit for everyone, and with the place alone. Tested on half B.
The detector is not changed by this script.

Usage: python scripts/place_support.py
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_trees as T
from train_trees import A, B, BAN, BUSY, CHOSEN, OLD, RND, SHORT

SUB = np.asarray(np.ma.filled(T.t["sub"], "")).astype(str)


def places(use, times: float, least: int) -> set[str]:
    """Subreddits with at most 1/times as many random accounts as banned ones, compared with all subreddits"""
    b, r = Counter(SUB[BAN & use]), Counter(SUB[RND & use])
    base = (RND & use).sum() / (BAN & use).sum()
    return {s for s, n in b.items() if s and n >= least and n * base / (r[s] + 1) >= times}


def main() -> None:
    inside, score = T.honest(CHOSEN, 3.0), T.fit(A & (BAN | RND), CHOSEN, 3.0).decision_function(T.M)

    def over(q: float) -> np.ndarray:
        base = np.where(SHORT, *(np.quantile(inside[A & RND & p], 1 - q) for p in (SHORT, ~SHORT)))
        return score > base + BUSY * max(0.0, np.quantile((inside - base)[A & RND & BUSY], 1 - q))

    now = over(0.01) | OLD
    show = lambda name, f: print(f"  {name:62s} banned {f[BAN & B].mean():6.1%}   random {f[RND & B].mean():6.2%}")
    print(f"half B: {(BAN & B).sum()} banned, {(RND & B).sum()} random")
    show("now: model at 1%, or text rules", now)
    for times, least in ((5, 5), (10, 5), (20, 10)):
        hot = places(A, times, least)
        at = np.isin(SUB, list(hot))
        print(f"\n{len(hot)} bot places: {least}+ banned accounts of half A, {times} times more than expected")
        show("place alone (never to be used)", at)
        for q in (0.02, 0.05, 0.10, 0.20):
            show(f"now, or bot place and model over the {q:.0%} limit", now | (at & over(q)))
    print("\nWithout places, a looser limit for everyone")
    for q in (0.015, 0.02, 0.03, 0.05):
        show(f"model at {q:.1%}, or text rules", over(q) | OLD)
    hot = np.isin(SUB, list(places(A, 10, 5)))
    top = Counter(SUB[BAN & B & hot]).most_common(5)
    big = {s for s, _ in top}
    extra = hot & over(0.10) & ~now
    print(f"\nExtra banned accounts of half B from the 5 largest places: {(extra & BAN & B & np.isin(SUB, list(big))).sum()} of {(extra & BAN & B).sum()}")
    print("Checked people in a bot place, called BOT now / with support (10% limit):")
    for g in sorted(set(T.GROUP)):
        if g.endswith("HUMAN"):
            u = T.GROUP == g
            print(f"  {g:24s} {u.sum():4d}   {(u & now).sum()} / {(u & (now | hot & over(0.10))).sum()}")


if __name__ == "__main__":
    main()
