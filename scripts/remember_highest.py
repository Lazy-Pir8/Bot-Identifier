"""
The highest score of this and all earlier months, checked strictly: limits from the months before only, fair to heavy posters, over 18 posters and newcomers. Results: docs/27.

Usage: python scripts/remember_highest.py FOLDER      after scripts/team.py scores
"""
import sys
from pathlib import Path

import numpy as np

from team import fair_limits, limit_of

if len(sys.argv) != 2:
    sys.exit(__doc__)
rng, past, before, gains = np.random.default_rng(1), {}, {"now": [], "highest": []}, []
print("month   | limits from | all accounts, seen before or not: this month alone (banned / random) | highest | random by months seen: 1, 2, 3, 4 or more: alone, highest")
for k in range(6, 13):
    m = f"2025-{k:02d}"
    d = np.load(Path(sys.argv[1]) / f"team_{m}.npz")
    who, y, c, age, v = (d[f"tested {n}"] for n in ("who", "y", "cell", "age", "v"))
    v = v - np.median(v[~y])
    n = np.array([1 + len(past.get(a, ())) for a in who])
    top = np.array([max([s, *past.get(a, ())]) for a, s in zip(who, v)])
    if k >= 8:
        f = []
        for t, s in (("now", v), ("highest", top)):
            L = [np.concatenate(q) for q in zip(*before[t])]
            f.append(s > limit_of(c, age, fair_limits(*L)))
        gains.append(((f[1].astype(float) - f[0])[y], (f[1].astype(float) - f[0])[~y]))
        by = lambda q: " ".join(f"{q[~y & (np.minimum(n, 4) == j)].mean():.1%}" for j in range(1, 5) if (~y & (np.minimum(n, 4) == j)).sum() >= 30)
        print(f"{m} | June to {k - 1:2d} | " + " | ".join(f"{q[y].mean():.1%} / {q[~y].mean():.1%}" for q in f) + f" | {by(f[0])} | {by(f[1])}")
    for t, s in (("now", v), ("highest", top)):
        before[t].append((s, y, c, age))
    for a, s in zip(who, v):
        past.setdefault(a, []).append(s)
for t, j in (("banned", 0), ("random", 1)):
    b = [np.mean([g[j][rng.integers(0, len(g[j]), len(g[j]))].mean() for g in gains]) for _ in range(2000)]
    print(f"highest minus alone, {t}: {np.mean([g[j].mean() for g in gains]):+.1%} (95% interval {np.quantile(b, .025):+.1%} to {np.quantile(b, .975):+.1%}), more in {sum(g[j].mean() > 0 for g in gains)} of {len(gains)}")
