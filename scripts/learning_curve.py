"""
Does Argus get better with more months to learn from? Results: docs/22, section 36.

Usage: python scripts/learning_curve.py FOLDER NAME
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3:
    sys.exit(__doc__)
MONTHS = [f"2025-{k:02d}" for k in range(7, 13)]
part = np.vectorize(lambda a: int(hashlib.sha256(("five" + a).encode()).hexdigest(), 16) % 5)
D = {m: P.asked(Path(sys.argv[1]), sys.argv[2], m) for m in MONTHS}
common = [n for n in D[MONTHS[0]][5] if all(n in d[5] for d in D.values())]
X = {m: np.column_stack([d[2], d[3], d[4][:, [d[5].index(n) for n in common]]]) for m, d in D.items()}
Q = {m: part(d[0]) for m, d in D.items()}


def run(job):
    m, use, r = job
    x, t, p = (np.concatenate(v) for v in zip(*[(X[k], D[k][1], Q[k]) for k in use]))
    y, g, v = D[m][1], D[m][3], np.empty(len(D[m][1]))
    for q in range(5):
        u = (p != q) & (np.random.default_rng(r).random(len(x)) < .8)
        v[Q[m] == q] = P.trees(r).fit(x[u], t[u]).decision_function(X[m][Q[m] == q])
    return (v > np.array([np.quantile(v[~y & (g == k)], .97) for k in range(4)])[g])[y].mean()


jobs = [(m, tuple(np.random.default_rng(100 * r + i).permutation([k for k in MONTHS if k != m])[:n]), r) for i, m in enumerate(MONTHS) for n in range(1, 6) for r in range(3)]
with ThreadPoolExecutor(2) as pool:
    out = np.array(list(pool.map(run, jobs))).reshape(len(MONTHS), 5, 3)
print("banned accounts found, mean of three choices of months | learned from 1, 2, 3, 4, 5 months")
for m, o in zip(MONTHS, out):
    y, g, s = D[m][1], D[m][3], D[m][2]
    base = (s > np.array([np.quantile(s[~y & (g == k)], .97) for k in range(4)])[g])[y].mean()
    print(f"{m}: Deckard {base:.1%} | " + "  ".join(f"{v:.1%}" for v in o.mean(axis=1)))
mean = out.mean(axis=(0, 2))
print("mean: " + "  ".join(f"{v:.1%}" for v in mean) + " | steps: " + "  ".join(f"{v:+.1%}" for v in np.diff(mean)))
