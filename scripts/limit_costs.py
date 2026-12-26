"""
What does it cost to flag every group of people equally often? Each row sets the limits on half A so that 3% of all random accounts are
over them, but allows some groups up to CAP. Counted on half B, months weighted equally. Results: docs/18, section 20.
Usage: python scripts/limit_costs.py [SHARE]     SHARE of random accounts flagged, 0.03 if not given. Needs the scores kept by train_months.py test
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_months as T
from train_months import A, B, BAN, BUSY, FEW, MONTH, OTHER, RND, SHORT, YOUNG

GROUPS = {"short": SHORT, "busy": BUSY, "young": YOUNG, "other language": OTHER}
MONTHS = sorted(set(MONTH[:T.N]))
INSIDE, FINAL = T.scores()
W = np.zeros(len(MONTH))
for g in (BAN, RND):
    for h in (A, B):
        for m in MONTHS:
            u = g & h & (MONTH == m)
            W[u] = 1 / u.sum()


def limit(x, w, q):
    """over it: a share q of the weight"""
    o = np.argsort(-x)
    return x[o][min(np.searchsorted(np.cumsum(w[o]), q * w.sum()), len(o) - 1)]


def fit(q: float, caps: dict[str, float]):
    """one limit for all, and as much extra for a group as it needs to stay under its cap"""
    r, extra = A & RND, dict.fromkeys(caps, 0.0)
    for _ in range(40):
        total = sum((extra[k] * GROUPS[k] for k in caps), np.zeros(len(W)))
        base = limit((INSIDE - total)[r], W[r], q)
        for k, cap in caps.items():
            u = r & GROUPS[k]
            extra[k] = max(0.0, limit((INSIDE - base - total + extra[k] * GROUPS[k])[u], W[u], cap))
    return base + sum((extra[k] * GROUPS[k] for k in caps), np.zeros(len(W)))


if __name__ == "__main__":
    q = float(sys.argv[1]) if len(sys.argv) > 1 else 0.03
    rate = lambda f, u: (W[u] @ f[u]) / W[u].sum()
    every = list(GROUPS)
    rows = {"one limit for all": {}, **{f"only {k} equal": {k: q} for k in every}, **{f"all equal but {k}": {j: q for j in every if j != k} for k in every},
            "every group equal": dict.fromkeys(every, q), "groups up to 1.5 times": dict.fromkeys(every, 1.5 * q), "groups up to 2 times": dict.fromkeys(every, 2 * q), "groups up to 3 times": dict.fromkeys(every, 3 * q)}
    print(f"limits for {q:.0%} of all random accounts, set on half A, counted on half B: banned accounts found | random accounts flagged: all, then per group | banned accounts found per group")
    print(f"{'':28s}{'banned':>8s}{'random':>8s}  |" + "".join(f"{k:>16s}" for k in every) + "  |" + "".join(f"{k:>16s}" for k in every))
    for name, caps in rows.items():
        f = FINAL > fit(q, caps)
        print(f"{name:28s}{rate(f, BAN & B):8.1%}{rate(f, RND & B):8.2%}  |" + "".join(f"{rate(f, RND & B & g):16.1%}" for g in GROUPS.values()) + "  |" + "".join(f"{rate(f, BAN & B & g):16.1%}" for g in GROUPS.values()))
    print("size of the groups, random / banned:", {k: f"{W[RND & B & g].sum() / 3:.1%} / {W[BAN & B & g].sum() / 3:.1%}" for k, g in GROUPS.items()})
