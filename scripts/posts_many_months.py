"""
A judge of the posts that learns from four months and is asked about the fifth, each month once. Only accounts that did not teach it.
Results: docs/22, section 22.

Usage: python scripts/posts_many_months.py FOLDER NAME [freeze]      after scripts/build_next.py exam FOLDER NAME MONTH anyway, for August to December
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3 and sys.argv[3:] != ["freeze"]:
    sys.exit(__doc__)
MONTHS = ("2025-08", "2025-09", "2025-10", "2025-11", "2025-12")
D = {m: P.asked(Path(sys.argv[1]), sys.argv[2], m) for m in MONTHS}
names = [n for n in D[MONTHS[0]][5] if all(n in d[5] for d in D.values())]
table = {m: np.column_stack([d[2], d[3], d[4][:, [d[5].index(n) for n in names]]]) for m, d in D.items()}


def plain(v, y, g, crowd):
    return v > np.array([np.quantile(v[~y & (g == k)], .97) if (~y & (g == k)).any() else np.inf for k in range(4)])[g]


if sys.argv[3:] == ["freeze"]:                                  # learns from all five months, three times four fifths, and is never changed again
    import hashlib

    import joblib
    file = Path(sys.argv[1]) / f"argus_of_{sys.argv[2]}.joblib"
    if file.exists():
        sys.exit("frozen already")
    x, t = np.concatenate([table[m] for m in MONTHS]), np.concatenate([D[m][1] for m in MONTHS])
    models = []
    for r in range(3):
        u = np.random.default_rng(r).random(len(x)) < .8
        models.append(P.trees(r).fit(x[u], t[u]))
    joblib.dump({"names": names, "taught": set(np.concatenate([D[m][0] for m in MONTHS])), "month": MONTHS, "models": models}, file, compress=3)
    print(f"{t.sum()} banned, {(~t).sum()} random (account and month), {len(set(np.concatenate([D[m][0] for m in MONTHS])))} accounts; frozen: {file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")
    sys.exit()

gains = {"fair limits": [], "one limit": []}
for m in MONTHS:
    who, y, s, g, h, n, _ = D[m]
    x, t, a = (np.concatenate(v) for v in zip(*[(table[k], D[k][1], D[k][0]) for k in MONTHS if k != m]))
    rng = np.random.default_rng(1)
    new = ~np.isin(who, a)
    crowd = P.crowds(h, n)
    row = []
    for text, judge in (("fair limits", P.fair_share), ("one limit", plain)):
        base = judge(s[new], y[new], g[new], crowd[new])
        runs = []
        for r in range(3):                                      # three runs: each learns from another four fifths of the accounts
            u = np.random.default_rng(r).random(len(x)) < .8
            v = P.trees(r).fit(x[u], t[u]).decision_function(table[m])[new]
            f = judge(v, y[new], g[new], crowd[new])
            runs.append(f[y[new]].mean())
        b, d = base[y[new]].mean(), []
        ban, ran = np.flatnonzero(y[new]), np.flatnonzero(~y[new])
        for _ in range(100):
            i = np.concatenate([rng.choice(ban, len(ban)), rng.choice(ran, len(ran))])
            q = judge(v[i], y[new][i], g[new][i], crowd[new][i]), judge(s[new][i], y[new][i], g[new][i], crowd[new][i])
            d.append(q[0][y[new][i]].mean() - q[1][y[new][i]].mean())
        gains[text].append(np.mean(runs) - b)
        row.append(f"{text}: {b:.1%} -> {np.mean(runs):.1%} ({min(runs):.1%} to {max(runs):.1%}), gain of one run {np.quantile(d, .025):+.1%} to {np.quantile(d, .975):+.1%}")
    print(f"{m}, {y[new].sum()} banned, {(~y[new]).sum()} random | " + " | ".join(row), flush=True)
for k, v in gains.items():
    print(f"{k}: mean gain {np.mean(v):+.1%}, months with a gain: {sum(q > 0 for q in v)} of 5")
