"""
Limits for Argus that are fixed before a month is asked. From five months, each judged by an Argus that learned from the other four. Results: docs/22, section 29.

Usage: python scripts/argus_limits.py FOLDER NAME ARGUS_FILE MONTH      writes FOLDER/argus_limits_of_NAME.json once, then asks MONTH
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 5:
    sys.exit(__doc__)
folder, name, d = Path(sys.argv[1]), sys.argv[2], joblib.load(Path(sys.argv[1]) / sys.argv[3])
file, asked = folder / f"argus_limits_of_{name}.json", sys.argv[4]


def table(month):
    who, y, s, g, h, n, _ = P.asked(folder, name, month)
    return who, y, g, P.crowds(h, n), np.column_stack([s, g, *[h[:, n.index(k)] if k in n else np.full(len(h), np.nan) for k in d["names"]]])


def find(v, y, g, crowd) -> dict:
    """as post_habits.fair_share, but gives the limits"""
    r = ~y
    out = {f"crowd {c}": float(np.quantile(v[r & (crowd == c)], .94)) for c in (1, 2)}
    over = sum((v[r & (crowd == c)] > out[f"crowd {c}"]).sum() for c in (1, 2))
    left = (.03 * r.sum() - over) / (r & (crowd == 0)).sum()
    return out | {f"group {k}": float(np.quantile(v[r & (crowd == 0) & (g == k)], 1 - left)) for k in range(4)}


def bot(v, g, crowd, limits):
    return v > np.where(crowd > 0, np.array([0, limits["crowd 1"], limits["crowd 2"]])[crowd], np.array([limits[f"group {k}"] for k in range(4)])[g])


if not file.exists():
    months = d["month"]
    T = {m: table(m) for m in months}
    parts = []
    for m in months:
        rest = [k for k in months if k != m]
        x, t = np.concatenate([T[k][4] for k in rest]), np.concatenate([T[k][1] for k in rest])
        new, v = ~np.isin(T[m][0], np.concatenate([T[k][0] for k in rest])), []
        for r in range(3):
            u = np.random.default_rng(r).random(len(x)) < .8
            v.append(P.trees(r).fit(x[u], t[u]).decision_function(T[m][4][new]))
        parts.append((np.mean(v, axis=0), *[q[new] for q in T[m][1:4]]))
        print(f"  {m}: {(~T[m][1][new]).sum()} random accounts for the limits")
    v, y, g, crowd = (np.concatenate(q) for q in zip(*parts))
    limits = find(v, y, g, crowd)
    assert np.isclose(bot(v, g, crowd, limits)[~y].mean(), .03, atol=.004)
    file.write_text(json.dumps(limits, indent=1))
    print("fixed now:", limits, "| on their own accounts", f"{bot(v, g, crowd, limits)[y].mean():.1%} / {bot(v, g, crowd, limits)[~y].mean():.1%}")
limits = json.loads(file.read_text())
who, y, g, crowd, x = table(asked)
new = np.array([a not in d["taught"] for a in who])
f = bot(np.mean([q.decision_function(x) for q in d["models"]], axis=0), g, crowd, limits)
line = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])
deck = x[:, 0] > line[g]
for text, u in (("all", new), ("everybody but heavy and over 18 posters", new & (crowd == 0)), ("20 or more posts", new & (crowd == 1)), ("mostly over 18", new & (crowd == 2))):
    print(f"{asked}, fixed limits, {text}: {(u & y).sum()} / {(u & ~y).sum()} | {name} {deck[u & y].mean():.1%} / {deck[u & ~y].mean():.1%} | Argus {f[u & y].mean():.1%} / {f[u & ~y].mean():.1%}")
