"""
Argus without throwing anybody out: five parts of the accounts, each judged by an Argus that learned from the other four. Limits from August to December, then another month. Results: docs/22, section 31.

Usage: python scripts/argus_folds.py FOLDER NAME MONTH [freeze FILE]
freeze: keeps the five judges and the limits in FOLDER/FILE, never to be changed again. If FILE exists, it is used and nothing is learned.
"""
import hashlib
import os
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) not in (4, 6):
    sys.exit(__doc__)
folder, name, asked = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
file = folder / sys.argv[5] if len(sys.argv) == 6 else None
MONTHS = tuple(os.environ.get("ARGUS_MONTHS", "2025-08,2025-09,2025-10,2025-11,2025-12").split(","))
part = lambda who: np.array([int(hashlib.sha256(("five" + a).encode()).hexdigest(), 16) % 5 for a in who])
cell = lambda g, h, n: np.where((c := P.crowds(h, n)) > 0, 3 + c, g)         # 0 to 3: the groups, 4: heavy posters, 5: over 18
fill = lambda s, g, h, n, names: np.column_stack([s, g, *[h[:, n.index(k)] if k in n else np.full(len(h), np.nan) for k in names]])


def judged(d, x, p):
    v = np.empty(len(x))
    for k in range(5):
        if (p == k).any():
            v[p == k] = np.mean([q.decision_function(x[p == k]) for q in d["judges"][k]], axis=0)
    return v


def learn():
    D = {m: P.asked(folder, name, m) for m in MONTHS}
    names = [n for n in D[MONTHS[0]][5] if all(n in q[5] for q in D.values())]
    x = np.concatenate([fill(q[2], q[3], q[4], q[5], names) for q in D.values()])
    y, p = np.concatenate([q[1] for q in D.values()]), np.concatenate([part(q[0]) for q in D.values()])
    c = np.concatenate([cell(q[3], q[4], q[5]) for q in D.values()])
    d = {"names": names, "months": MONTHS, "judges": []}
    for k in range(5):
        ms = []
        for r in range(3):
            u = (p != k) & (np.random.default_rng(r).random(len(x)) < .8)
            ms.append(P.trees(r).fit(x[u], y[u]))
        d["judges"].append(ms)
    v = judged(d, x, p)
    # 3% of the random accounts in all, of heavy and over 18 posters at most 6%
    line = np.zeros(6)
    for k in (4, 5):
        line[k] = np.quantile(v[~y & (c == k)], .94)
    left = (.03 * (~y).sum() - (~y & (c > 3) & (v > line[c])).sum()) / (~y & (c < 4)).sum()
    for k in range(4):
        line[k] = np.quantile(v[~y & (c == k)], 1 - left)
    d["limits"] = line
    month = np.concatenate([[m] * len(q[0]) for m, q in D.items()])
    for m in MONTHS:
        u = month == m
        print(f"  {m}, accounts it has not seen, the same limits: Argus {(v > line[c])[u & y].mean():.1%} / {(v > line[c])[u & ~y].mean():.1%}, {name} {deck(x)[u & y].mean():.1%} / {deck(x)[u & ~y].mean():.1%}")
    return d


LINE = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])
deck = lambda x: x[:, 0] > LINE[x[:, 1].astype(int)]
if file and file.exists():
    d = joblib.load(file)
else:
    d = learn()
    if file:
        joblib.dump(d, file, compress=3)
if file:
    print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")
who, y, s, g, h, n, _ = P.asked(folder, name, asked)
x, c = fill(s, g, h, n, d["names"]), cell(g, h, n)
v = judged(d, x, part(who))
f, b = v > d["limits"][c], deck(x)
rng, ban, ran = np.random.default_rng(1), np.flatnonzero(y), np.flatnonzero(~y)
dif = [f[i].mean() - b[i].mean() for i in (rng.choice(ban, len(ban)) for _ in range(500))]
for text, u in (("all", y == y), ("everybody else", c < 4), ("20 or more posts", c == 4), ("mostly over 18", c == 5)):
    print(f"{asked}, fixed limits, {text}: {(u & y).sum()} / {(u & ~y).sum()} | {name} {b[u & y].mean():.1%} / {b[u & ~y].mean():.1%} | Argus {f[u & y].mean():.1%} / {f[u & ~y].mean():.1%}")
print(f"more banned accounts than {name}: 95% interval {np.quantile(dif, .025):+.1%} to {np.quantile(dif, .975):+.1%} (limits fixed)")
same = lambda q: q > np.array([np.quantile(q[~y & (g == k)], .97) for k in range(4)])[g]
print(f"equally strict, 3% in each group: {name} {same(s)[y].mean():.1%}, Argus {same(v)[y].mean():.1%}")
