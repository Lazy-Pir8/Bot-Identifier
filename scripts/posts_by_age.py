"""
Where does the judge of the posts help: young or old accounts? Learned from four months, asked about the fifth. Results: docs/22, section 25.

Usage: python scripts/posts_by_age.py FOLDER NAME      after scripts/what_others_say.py read (it stores the ages)
"""
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3:
    sys.exit(__doc__)
folder, name = Path(sys.argv[1]), sys.argv[2]
MONTHS = ("2025-08", "2025-09", "2025-10", "2025-11", "2025-12")
AGES = (("under 1 month", 0, 30), ("1 month to 1 year", 30, 365), ("1 to 2 years", 365, 730), ("over 2 years", 730, 1e9))
D = {m: P.asked(folder, name, m) for m in MONTHS}
common = [n for n in D[MONTHS[0]][5] if all(n in d[5] for d in D.values())]
table = {m: np.column_stack([d[2], d[3], d[4][:, [d[5].index(n) for n in common]]]) for m, d in D.items()}
for m in ("2025-08", "2025-09", "2025-11"):
    who, y, s, g, h, n, _ = D[m]
    rest = [k for k in MONTHS if k != m]
    new = ~np.isin(who, np.concatenate([D[k][0] for k in rest]))
    x, t, crowd = np.concatenate([table[k] for k in rest]), np.concatenate([D[k][1] for k in rest]), P.crowds(h, n)
    known = joblib.load(folder / f"others_{m}.joblib")["age"]
    age = np.array([known.get(a, np.nan) for a in who], float)[new]
    base, runs = P.fair_share(s[new], y[new], g[new], crowd[new]), []
    for r in range(3):
        u = np.random.default_rng(r).random(len(x)) < .8
        runs.append(P.fair_share(P.trees(r).fit(x[u], t[u]).decision_function(table[m])[new], y[new], g[new], crowd[new]))
    print(f"{m}, age known for {np.isfinite(age).mean():.1%}")
    for text, a, b in AGES:
        u = (age >= a) & (age < b)
        w, q, f = u & y[new], u & ~y[new], lambda v, z: f"{v[z].mean():.1%}"
        print(f"  {text:18s} banned {w.sum():5d}: {f(base, w)} -> {np.mean([v[w].mean() for v in runs]):.1%} ({min(v[w].mean() for v in runs):.1%} to {max(v[w].mean() for v in runs):.1%})"
              f" | random {q.sum():5d}: {f(base, q)} -> {np.mean([v[q].mean() for v in runs]):.1%} | with a post: {(h[new][w, 0] > 0).mean():.0%} / {(h[new][q, 0] > 0).mean():.0%}", flush=True)
