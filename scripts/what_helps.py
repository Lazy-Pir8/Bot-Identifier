"""
What helps the model: more months, account age, other weights? Every version learns on half A and is asked about the same accounts of
half B, each month alone, at the same share of random accounts flagged in that month. So neither the limits nor the month can
flatter a version. Results: docs/18, section 20.

Usage: python scripts/what_helps.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_months as T
from train_months import A, B, BAN, MONTH, NAMES, RND, YOUNG
from word_analysis import auc

MONTHS = sorted(set(MONTH[:T.N]))
AGE = NAMES.index("account age")
ALL, NO_AGE = list(range(len(NAMES))), [j for j in range(len(NAMES)) if j != AGE]
VERSIONS = {f"all months": (MONTHS, ALL), "all months, no age": (MONTHS, NO_AGE)}
VERSIONS |= {f"without {m}": ([x for x in MONTHS if x != m], ALL) for m in MONTHS} | {f"without {m}, no age": ([x for x in MONTHS if x != m], NO_AGE) for m in MONTHS}


def one(item):
    name, seed = item
    months, cols = VERSIONS[name]
    return name, T.fit(A & (BAN | RND) & np.isin(MONTH, months), cols, seed).decision_function(T.M[:, cols])


if __name__ == "__main__":
    s: dict = {}
    with ProcessPoolExecutor(5) as pool:
        for name, x in pool.map(one, [(n, k) for n in VERSIONS for k in (1, 2)]):
            s[name] = s.get(name, 0) + x / 2
    rng = np.random.default_rng(1)
    print("half B: AUC, then banned found when 3% of the random accounts of the same month are flagged (95% range of 200 new draws). Two trainings averaged")
    print(f"{'':28s}" + "".join(f"{m:>34s}" for m in MONTHS))
    for name, x in s.items():
        cells = []
        for m in MONTHS:
            b, r = x[BAN & B & (MONTH == m)], x[RND & B & (MONTH == m)]
            d = [(rng.choice(b, len(b)) > np.quantile(rng.choice(r, len(r)), .97)).mean() for _ in range(200)]
            cells.append(f"{auc(b, r):.3f} {(b > np.quantile(r, .97)).mean():6.1%} ({np.quantile(d, .025):.1%}-{np.quantile(d, .975):.1%})")
        print(f"{name:28s}" + "".join(f"{c:>34s}" for c in cells))
    print("\nthe same, only accounts not known to be under 180 days old")
    for name, x in s.items():
        print(f"{name:28s}" + "".join(f"{(x[BAN & B & ~YOUNG & (MONTH == m)] > np.quantile(x[RND & B & ~YOUNG & (MONTH == m)], .97)).mean():34.1%}" for m in MONTHS))
    print("\nrandom accounts of half B per month:", {str(m): int((RND & B & (MONTH == m)).sum()) for m in MONTHS})
