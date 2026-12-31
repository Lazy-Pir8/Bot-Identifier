"""
The count of all months together. Added after the single months were seen. Results: docs/10, section 10.

Usage: python scripts/count_together.py FOLDER      after scripts/count_comments.py scores
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from count_comments import MONTHS, load, measure

DRAWS, F = 200, Path(sys.argv[1]) if len(sys.argv) == 2 else None


def one(seed: int) -> list:
    """mean of the months, comments and accounts, each with three rulers. Seed 0: nothing redrawn. An account is drawn with all its months, the people of 2022 once for all months"""
    rng = np.random.default_rng(seed)
    data, people, sure = {m: load(F, m) for m in MONTHS}, load(F, "2022-07")[0], load(F, "clean")[1]
    again = lambda x: x[rng.integers(0, len(x), len(x))] if seed else x

    def drawn(side):
        """every account gets how often it is drawn, the same in all months"""
        names, at = np.unique(np.concatenate([data[m][side + 2] for m in MONTHS]), return_inverse=True)
        times = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names)) if seed else np.ones(len(names), int)
        ends = np.cumsum([len(data[m][side + 2]) for m in MONTHS])[:-1]
        return {m: np.repeat(data[m][side], times[i], axis=0) for m, i in zip(MONTHS, np.split(at, ends))}
    people, sure, crowd, bots = again(people), again(sure), drawn(0), drawn(1)
    out = []
    for accounts in (False, True):
        out += [np.mean([measure(people, bots[m], crowd[m], accounts) for m in MONTHS]), np.mean([measure(people, bots[m], crowd[m], accounts) for m in MONTHS if m != "2025-06"]), np.mean([measure(people, sure, crowd[m], accounts) for m in MONTHS])]
    return out


if __name__ == "__main__":
    if F is None:
        sys.exit(__doc__)
    with ProcessPoolExecutor(4) as pool:
        here, *rest = pool.map(one, range(DRAWS + 1), chunksize=10)
    low, high = np.quantile(rest, [.025, .975], axis=0)
    print("mean of the months, hidden bots beyond July 2022, 95% interval")
    for i, t in enumerate(f"share of the {w}, {r}" for w in ("comments", "accounts") for r in ("banned accounts of the same month as ruler", "the same without June", "confirmed bots as ruler")):
        print(f"{t}: {here[i]:.2%} ({max(0, min(low[i], 2 * here[i] - high[i])):.2%} to {max(high[i], 2 * here[i] - low[i]):.2%})", flush=True)
