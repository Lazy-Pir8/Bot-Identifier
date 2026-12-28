"""
How much more common are banned accounts than random ones at each height of the score? Steps from four months, counted in the fifth. Results: docs/22, section 26.

Usage: python scripts/how_sure.py FOLDER NAME [MONTH]      after scripts/build_next.py exam for all five months. With MONTH: steps from the five months, counted only there
"""
import sys
from pathlib import Path

import numpy as np

if len(sys.argv) not in (3, 4):
    sys.exit(__doc__)
MONTHS, ABOVE = ("2025-08", "2025-09", "2025-10", "2025-11", "2025-12"), (.003, .01, .03, .1, .3)
E, ASKED = {}, sys.argv[3:] or MONTHS
for m in dict.fromkeys([*MONTHS, *ASKED]):
    e = np.load(Path(sys.argv[1]) / f"exam_{sys.argv[2]}_{m}.npz")
    E[m] = e["who"], e["y"], e["scores"][-1], 2 * e["other"] + e["short"]
text = ["top 0.3%", "0.3 to 1%", "1 to 3%", "3 to 10%", "10 to 30%", "the lower 70%"]
total = np.zeros((6, 2))
for m in ASKED:
    rest = [E[k] for k in MONTHS if k != m]
    a, y, s, g = (np.concatenate([r[i] for r in rest]) for i in range(4))
    who, yy, ss, gg = E[m]
    new = ~np.isin(who, a)
    step = np.zeros(len(who), int)
    for k in range(4):                                  # short writers and other languages have their own steps
        r = s[~y & (g == k)]
        if len(r):
            step[gg == k] = 5 - np.searchsorted(np.sort(np.quantile(r, [1 - p for p in ABOVE])), ss[gg == k])
    n = np.array([[(new & yy & (step == i)).sum(), (new & ~yy & (step == i)).sum()] for i in range(6)])
    total += n / n.sum(axis=0)
    print(f"{m}: " + " | ".join(f"{t}: {b / n[:, 0].sum():.1%} / {r / n[:, 1].sum():.1%}" + (f" = {b / n[:, 0].sum() / (r / n[:, 1].sum()):.1f}x" if r else " = no random one") + f" ({b}, {r})" for t, (b, r) in zip(text, n)))
print("mean of the months: " + " | ".join(f"{t}: {b / len(ASKED):.1%} / {r / len(ASKED):.1%} = {b / r:.1f}x" for t, (b, r) in zip(text, total) if r))
