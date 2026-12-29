"""
A detector that remembers: does the mean of Argus's scores over this and earlier months beat this month alone? Results: docs/27.

Usage: python scripts/remember.py FOLDER      after scripts/team.py scores
"""
import sys
from pathlib import Path

import numpy as np

if len(sys.argv) != 2:
    sys.exit(__doc__)
rng, past, gains = np.random.default_rng(1), {}, []
print("month   | accounts seen before: banned, random | found with this month alone | with the mean | with the highest | past alone")
for k in range(6, 13):
    m = f"2025-{k:02d}"
    d = np.load(Path(sys.argv[1]) / f"team_{m}.npz")
    who, y, v, c = (d[f"tested {n}"] for n in ("who", "y", "v", "cell"))
    v = v - np.median(v[~y])            # the months have slightly different models
    i = np.array([a in past for a in who])
    if i.sum() and (~y & i).sum() > 200:
        old = np.array([np.mean(past[a]) for a in who[i]])
        both = np.array([np.mean([*past[a], s]) for a, s in zip(who[i], v[i])])
        top = np.array([max(*past[a], s) if len(past[a]) else s for a, s in zip(who[i], v[i])])
        f = [s > np.quantile(s[~y[i]], .97) for s in (v[i], both, top, old)]
        gains.append((f[1].astype(float) - f[0])[y[i]])
        print(f"{m} | {(y & i).sum():5d} {(~y & i).sum():5d} | " + " | ".join(f"{q[y[i]].mean():.1%}" for q in f))
    for a, s in zip(who, v):
        past.setdefault(a, []).append(s)
b = [np.mean([g[rng.integers(0, len(g), len(g))].mean() for g in gains]) for _ in range(2000)]
print(f"mean minus this month alone: {np.mean([g.mean() for g in gains]):+.1%} (95% interval {np.quantile(b, .025):+.1%} to {np.quantile(b, .975):+.1%}), better in {sum(g.mean() > 0 for g in gains)} of {len(gains)}")
