"""
Deckard and Argus at several levels of strictness on the same accounts, no fair limits, only by rank within each of the four groups. Results: docs/22, section 29.

Usage: python scripts/argus_curve.py FOLDER NAME ARGUS_FILE MONTH
"""
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 5:
    sys.exit(__doc__)
folder, name, d, month = Path(sys.argv[1]), sys.argv[2], joblib.load(Path(sys.argv[1]) / sys.argv[3]), sys.argv[4]
who, y, s, g, h, n, _ = P.asked(folder, name, month)
x = np.column_stack([s, g, *[h[:, n.index(k)] if k in n else np.full(len(h), np.nan) for k in d["names"]]])
z = x.copy()
z[:, [i + 2 for i, k in enumerate(d["names"]) if k.startswith("title of a known")]] = np.nan
new = np.array([a not in d["taught"] for a in who])
y, g = y[new], g[new]
judge = lambda x: np.mean([q.decision_function(x) for q in d["models"]], axis=0)[new]
V = {name: s[new], "Argus": judge(x), "Argus without known titles": judge(z)}


def found(v, p, i):
    v, yy, gg = v[i], y[i], g[i]
    line = np.array([np.quantile(v[~yy & (gg == k)], 1 - p) if (~yy & (gg == k)).any() else np.inf for k in range(4)])
    return (v > line[gg])[yy].mean()


ban, ran = np.flatnonzero(y), np.flatnonzero(~y)
rng, every = np.random.default_rng(1), np.arange(len(y))
draws = [np.concatenate([rng.choice(ban, len(ban)), rng.choice(ran, len(ran))]) for _ in range(300)]
print(f"{month}, {len(ban)} banned, {len(ran)} random. Area under the curve: " + ", ".join(f"{k} {roc_auc_score(y, v):.3f}" for k, v in V.items()))
for p in (.01, .02, .03, .05, .10):
    text = []
    for k, v in V.items():
        gain = [found(v, p, i) - found(V[name], p, i) for i in draws] if k != name else [0]
        text.append(f"{k} {found(v, p, every):.1%}" + (f" (gain {np.quantile(gain, .025):+.1%} to {np.quantile(gain, .975):+.1%})" if k != name else ""))
    print(f"  {p:.0%} of random accounts flagged: " + " | ".join(text))
