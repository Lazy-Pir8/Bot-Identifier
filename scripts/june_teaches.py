"""
Does it help Argus if June teaches too? Both versions equally strict, limits set on the tested month. Results: docs/27.

Usage: python scripts/june_teaches.py FOLDER      after scripts/team.py scores and june
"""
import sys

import numpy as np

from team import MONTHS, fair_limits, limit_of

if len(sys.argv) != 2:
    sys.exit(__doc__)
rng, gains = np.random.default_rng(1), []
for m in MONTHS:
    f = []
    for s in ("team", "team7"):
        d = np.load(f"{sys.argv[1]}/{s}_{m}.npz")
        v, y, c, a = (d[f"tested {k}"] for k in ("v", "y", "cell", "age"))
        f.append(v > limit_of(c, a, fair_limits(v, y, c, a)))
    gains.append((f[1].astype(float) - f[0])[y])
    print(f"{m}: without June {f[0][y].mean():.1%}, with June {f[1][y].mean():.1%} | random {f[0][~y].mean():.1%}, {f[1][~y].mean():.1%}")
b = [np.mean([g[rng.integers(0, len(g), len(g))].mean() for g in gains]) for _ in range(1000)]
print(f"mean {np.mean([g.mean() for g in gains]):+.2%} (95% interval {np.quantile(b, .025):+.2%} to {np.quantile(b, .975):+.2%}), better in {sum(g.mean() > 0 for g in gains)} of 6")
