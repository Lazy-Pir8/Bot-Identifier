"""
Deckard's score of the last month alone, against the mean and the highest of all months up to it. Nothing is learned. Results: docs/22, section 35.

Usage: python scripts/more_months.py FOLDER NAME
"""
import sys
from pathlib import Path

import numpy as np

if len(sys.argv) != 3:
    sys.exit(__doc__)
seen, info = {}, {}
for m in range(7, 13):
    e = np.load(Path(sys.argv[1]) / f"exam_{sys.argv[2]}_2025-{m:02d}.npz")
    for a, v, y, g in zip(e["who"], e["scores"][-1], e["y"], 2 * e["other"].astype(int) + e["short"]):
        seen.setdefault(a, {})[m] = v
        info[a] = y, g                       # the group of the last month
rng = np.random.default_rng(1)
for least in (2, 3, 4):
    who = [a for a, v in seen.items() if len(v) >= least]
    y, g = np.array([info[a][0] for a in who]), np.array([info[a][1] for a in who])
    ways = {"last month": np.array([seen[a][max(seen[a])] for a in who]), "mean": np.array([np.mean(list(seen[a].values())) for a in who]), "highest": np.array([max(seen[a].values()) for a in who])}

    def found(v, i):
        y_, g_, v = y[i], g[i], v[i]
        return (v > np.array([np.quantile(v[~y_ & (g_ == k)], .97) if (~y_ & (g_ == k)).any() else np.inf for k in range(4)])[g_])[y_].mean()

    ban, ran = np.flatnonzero(y), np.flatnonzero(~y)
    draws = [np.concatenate([rng.choice(ban, len(ban)), rng.choice(ran, len(ran))]) for _ in range(300)]
    out = [f"last month {found(ways['last month'], slice(None)):.1%}"]
    for w in ("mean", "highest"):
        d = [found(ways[w], i) - found(ways["last month"], i) for i in draws]
        out.append(f"{w} {found(ways[w], slice(None)):.1%} (gain {np.quantile(d, .025):+.1%} to {np.quantile(d, .975):+.1%})")
    print(f"{least} or more months: {len(ban)} banned, {len(ran)} random | " + " | ".join(out))
