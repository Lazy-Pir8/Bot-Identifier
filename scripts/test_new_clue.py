"""
Is the tool of scripts/new_clue.py right? With made-up clues, where the answer is known. docs/27, section 14.

Usage: python scripts/test_new_clue.py FOLDER
"""
import sys
from pathlib import Path

import numpy as np

from new_clue import flags, judge, judge_line

d = np.load(Path(sys.argv[1]) / "team_2025-11.npz")
u = np.isin(d["learned month"], ["2025-09", "2025-10", "2025-12"])
who, y, cell, age, v = (d[f"learned {q}"][u] for q in ("who", "y", "cell", "age", "v"))
ty, tcell, tage, tv = (d[f"tested {q}"] for q in ("y", "cell", "age", "v"))
y, ty = y.astype(bool), ty.astype(bool)
old = flags(v, y, cell, age, tv, tcell, tage)
print(f"Argus alone: banned {old[ty].mean():.1%}, random {old[~ty].mean():.2%}")
rng, seen = np.random.default_rng(5), {}
for name, tool in (("trees, the first tool", judge), ("logistic, the second tool", judge_line)):
    for text, strong in (("useless clue", 0), ("weak but true clue", .5), ("good clue", 1.)):
        a, b = (rng.normal(size=len(q)) + strong * q for q in (y, ty))
        s = tool(np.column_stack([v, cell, a]), y, who, np.column_stack([tv, tcell, b]))
        new = flags(s[0], y, cell, age, s[1], tcell, tage)
        seen[name[:4], strong] = (new[ty].mean() - old[ty].mean()) * 100
        print(f"{name}, {text}: banned {seen[name[:4], strong]:+.2f} points, random {(new[~ty].mean() - old[~ty].mean()) * 100:+.2f}", flush=True)
ok = abs(seen["logi", 0]) <= 1 and seen["logi", 1.] >= 2 and seen["logi", 1.] > seen["logi", .5] > seen["logi", 0]
print("the second tool works" if ok else "THE SECOND TOOL DOES NOT WORK")
