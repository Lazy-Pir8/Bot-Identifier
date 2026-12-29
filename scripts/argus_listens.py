"""
Argus who reads also hears what the hand rules say (from scripts/ask_hand_rules.py). Learned from five months, tested on the sixth. Plan and results: docs/22, section 42.

Usage: python scripts/argus_listens.py FOLDER NAME
"""
import sys
from pathlib import Path

import numpy as np

from argus_reads import MONTHS, P, judged, learn_books, part, read, table

SHUFFLES = 3


def equally(v: np.ndarray, before: np.ndarray, y: np.ndarray, rng) -> np.ndarray:
    """flags as many random accounts as 'before' does"""
    v = v + rng.random(len(v)) * 1e-9
    return v > np.sort(v[~y])[::-1][int(before[~y].sum())]


def main(folder: Path, name: str) -> None:
    months = MONTHS + ("2025-06",)
    R = {m: read(folder, name, m, m in MONTHS) for m in months}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    said, keep = {}, {}
    for m in months:
        z = np.load(folder / f"hand_rules_{m}.npz")
        at = dict(zip(z["who"], z["x"]))
        keep[m] = np.array([a in at for a in R[m][1]["who"]])
        said[m] = np.array([at[a] for a in R[m][1]["who"][keep[m]]])
    y, p = ({m: f(R[m][1])[keep[m]] for m in months} for f in (lambda b: b["y"].astype(bool), lambda b: part(b["who"])))
    rng, rows = np.random.default_rng(1), {}
    print("month   | banned/random | random flagged | before | Argus who reads | Argus who listens | shuffled")
    for m in months:
        rest = [k for k in MONTHS if k != m]
        # every month is read by books that know neither that month nor the tested one
        x = {k: table(R[k][1], learn_books([R[q][0] for q in rest if q != k]), names)[keep[k]] for k in [*rest, m]}
        Y, W = np.concatenate([y[k] for k in rest]), np.concatenate([p[k] for k in rest])

        def score(extra):
            t = {k: np.column_stack([x[k], extra[k]]) if extra else x[k] for k in x}
            X = np.concatenate([t[k] for k in rest])
            judges = [[P.trees(r).fit(X[u], Y[u]) for r in range(3) if (u := (W != k) & (np.random.default_rng(r).random(len(X)) < .8)).any()] for k in range(5)]
            return judged(judges, t[m], p[m])
        before = said[m][:, 0] == 2
        f = [before, *(equally(score(e), before, y[m], rng) for e in (None, said, *[{k: v[rng.permutation(len(v))] for k, v in said.items()} for _ in range(SHUFFLES)]))]
        rows[m] = [q[y[m]].astype(float) for q in f]
        print(f"{m} | {y[m].sum()}/{(~y[m]).sum()} | {before[~y[m]].mean():.1%} | " + " | ".join(f"{q.mean():.1%}" for q in rows[m]), flush=True)
    for text, i, j in (("listens minus before", 2, 0), ("listens minus Argus who reads", 2, 1), *((f"shuffled {s + 1} minus Argus who reads", 3 + s, 1) for s in range(SHUFFLES))):
        d = [rows[m][i] - rows[m][j] for m in MONTHS]
        v = [np.mean([q[rng.integers(0, len(q), len(q))].mean() for q in d]) for _ in range(2000)]
        print(f"{text}, mean of six months: {np.mean([q.mean() for q in d]):+.1%} (95% interval {np.quantile(v, .025):+.1%} to {np.quantile(v, .975):+.1%}), better in {sum(q.mean() > 0 for q in d)} of 6")


if __name__ == "__main__":
    s, t, g = np.arange(100.), np.arange(100) >= 80, np.arange(100) % 20 == 0
    assert equally(s, g, t, np.random.default_rng(0))[~t].sum() == g[~t].sum()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2])
