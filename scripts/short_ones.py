"""
Is the team really blind for accounts that write short comments? The banned accounts found by group. Results: docs/27, section 8.

Usage: python scripts/short_ones.py FOLDER      after scripts/team.py scores and scripts/ask_hand_rules.py
"""
import sys

import numpy as np

from team import MONTHS, fair_limits, limit_of

if len(sys.argv) != 2:
    sys.exit(__doc__)
out = {}
for m in MONTHS:
    d, h = np.load(f"{sys.argv[1]}/team_{m}.npz"), np.load(f"{sys.argv[1]}/hand_rules_{m}.npz")
    e = np.load(f"{sys.argv[1]}/exam_next_1_{m}.npz")
    at, short = dict(zip(h["who"], h["x"][:, 0] == 2)), dict(zip(e["who"], e["short"].astype(bool)))
    k = np.array([a in at for a in d["tested who"]])
    y, c, age, v = (d[f"tested {q}"][k] for q in ("y", "cell", "age", "v"))
    a = v > limit_of(c, age, fair_limits(*[d[f"learned {q}"] for q in ("v", "y", "cell", "age")]))
    now, s = np.array([at[q] for q in d["tested who"][k]]), np.array([short[q] for q in d["tested who"][k]])
    old = age >= 730
    for t, u in (("short comments", s), ("longer comments", ~s), ("short, over two years old", s & old), ("longer, over two years old", ~s & old), ("short, under two years old", s & (age < 730)), ("longer, under two years old", ~s & (age < 730))):
        if (u & y).sum() >= 30:
            out.setdefault(t, []).append([(a & now)[u & y].mean(), (a | now)[u & y].mean(), (a & now)[u & ~y].mean(), (a | now)[u & ~y].mean(), (u & y).sum()])
print("mean over the months from July to December 2025 | almost surely | almost surely or maybe | random: almost surely | with maybe | banned accounts")
for t, r in out.items():
    q = np.mean(r, axis=0)
    print(f"{t:28s} ({len(r)} months) | {q[0]:.1%} | {q[1]:.1%} | {q[2]:.1%} | {q[3]:.1%} | {sum(z[4] for z in r)}")
