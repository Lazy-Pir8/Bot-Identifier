"""
Why is Argus too strict in July with limits fixed beforehand? Every month is asked with limits from the others, by judges that did not learn from it. Results: docs/22, section 30.
July only serves to find the reason here, it is no exam any more.

Usage: python scripts/why_too_strict.py FOLDER NAME ARGUS_FILE
"""
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 4:
    sys.exit(__doc__)
folder, name, d = Path(sys.argv[1]), sys.argv[2], joblib.load(Path(sys.argv[1]) / sys.argv[3])
FIVE = list(d["month"])
T = {}
for m in [*FIVE, "2025-07"]:
    who, y, s, g, h, n, _ = P.asked(folder, name, m)
    T[m] = who, y, g, P.crowds(h, n), np.column_stack([s, g, *[h[:, n.index(k)] if k in n else np.full(len(h), np.nan) for k in d["names"]]])


def learn(months):
    x, t, v = np.concatenate([T[k][4] for k in months]), np.concatenate([T[k][1] for k in months]), []
    for r in range(3):
        u = np.random.default_rng(r).random(len(x)) < .8
        v.append(P.trees(r).fit(x[u], t[u]))
    return lambda x: np.mean([q.decision_function(x) for q in v], axis=0)


cell = lambda g, c: np.where(c > 0, 3 + c, g)                # 0 to 3: the four groups, 4: heavy, 5: over 18
judges = {m: learn([k for k in FIVE if k != m]) for m in FIVE}
whole = lambda x: np.mean([q.decision_function(x) for q in d["models"]], axis=0)
july_new = ~np.isin(T["2025-07"][0], list(d["taught"]))
S = {}
for m in FIVE:                                               # every month judged by the one that did not learn from it
    new = ~np.isin(T[m][0], np.concatenate([T[k][0] for k in FIVE if k != m]))
    S[m] = judges[m](T[m][4])[new], T[m][1][new], cell(T[m][2], T[m][3])[new], T[m][4][new, 0]


def limits(parts):
    v, y, c = (np.concatenate([p[i] for p in parts]) for i in range(3))
    return np.array([np.quantile(v[~y & (c == k)], .97) if (~y & (c == k)).sum() >= 20 else np.inf for k in range(6)])


show = lambda text, v, y, c, line: print(f"  {text:52s} found {(v > line[c])[y].mean():.1%}, flagged {(v > line[c])[~y].mean():.1%}", flush=True)
print("1. Months differ: each month with limits from the other four (3% wanted)")
for m in FIVE:
    v, y, c, s = S[m]
    show(m + ", Argus", v, y, c, limits([S[k] for k in FIVE if k != m]))
    show(m + ", " + name, s, y, c, limits([(S[k][3], *S[k][1:3]) for k in FIVE if k != m]))
print("2. Other judges: July with the same limits (from all five months)")
_, y, g, c, x = (q[july_new] for q in T["2025-07"])
c, line = cell(g, c), limits([S[k] for k in FIVE])
show("the judge that learned from five months", whole(x), y, c, line)
for m in FIVE:
    show(f"the judge without {m}", judges[m](x), y, c, line)
show("the mean of these five judges", np.mean([judges[m](x) for m in FIVE], axis=0), y, c, line)
print("3. Without the titles of known accounts (the clue is emptied)")
i = [k + 2 for k, q in enumerate(d["names"]) if q.startswith("title of a known")]
for q in T.values():
    q[4][:, i] = np.nan
blind = {m: learn([k for k in FIVE if k != m]) for m in FIVE}
B = [(blind[m](T[m][4])[~np.isin(T[m][0], np.concatenate([T[k][0] for k in FIVE if k != m]))], *S[m][1:3]) for m in FIVE]
z = T["2025-07"][4][july_new]
show("July, learned from five months without this clue", learn(FIVE)(z), y, c, limits(B))
