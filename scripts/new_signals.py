"""
Which new signals separate banned from random accounts, and do they help the learned model? Results: docs/18.
Uses table.parquet of every finished month (build_months.py). Half A learns, half B tests, and a signal must
point the same way in every month.

Usage: python scripts/new_signals.py single     every candidate alone
       python scripts/new_signals.py groups     trees with groups of candidates added
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")      # several processes at once: without this they fight for the cores

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from word_analysis import auc

FILES = sorted(str(f) for f in (ROOT / "data" / "external").glob("stream_2025-*/table.parquet"))
t = duckdb.execute("SELECT * FROM read_parquet(?, union_by_name = true, filename = true)", [FILES]).fetchnumpy()
HABITS = json.loads((ROOT / "data" / "learned_model.json").read_text())["habits"]
num = lambda c: np.ma.filled(t[c].astype(float), np.nan)
BAN, A = num("banned") == 1, num("h") == 0
RUNS = 3
MONTH = np.array([f.split("stream_")[1][:7] for f in t["filename"]])
SETTINGS = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=60, l2_regularization=10.0, early_stopping=False, max_features=0.5)
columns = lambda *p: [c for c in t if c.startswith(p)]


def matrix(names) -> np.ndarray:
    return np.column_stack([num(c) for c in names])


def single() -> None:
    months = sorted(set(MONTH))
    print("accounts:", {m: (int((BAN & (MONTH == m)).sum()), int((~BAN & (MONTH == m)).sum())) for m in months}, "(banned, random)")
    rows = []
    for c in [c for c in t if c.startswith(("new:", "word:"))]:
        v = num(c)
        ok = ~np.isnan(v)
        a = [auc(v[ok & BAN & (MONTH == m) & (A == h)], v[ok & ~BAN & (MONTH == m) & (A == h)]) for m in months for h in (True, False)]
        rows.append((min(abs(x - .5) for x in a) if len({x > .5 for x in a}) == 1 else 0, c, a, np.median(v[ok & BAN]), np.median(v[ok & ~BAN]), ok.mean()))
    print("AUC, half A and B of every month; median banned, random; share measured")
    for _, c, a, b, r, ok in sorted(rows, reverse=True)[:45]:
        print(f"  {c:42s} " + " ".join(f"{x:.2f}" for x in a) + f"   {b:8.3f} {r:8.3f}   {ok:.0%}")


def _trees(item) -> str:
    name, cols, test = item
    x, months = matrix(cols), sorted(set(MONTH))
    use = A if test == "both" else A & (MONTH != test)
    w = np.where(BAN, 1.0, 3.0)
    s = np.mean([HistGradientBoostingClassifier(random_state=k, **SETTINGS).fit(x[use], BAN[use], sample_weight=w[use]).decision_function(x) for k in range(RUNS)], axis=0)
    out = []
    for m in months if test == "both" else [test]:
        b, r = s[~A & BAN & (MONTH == m)], s[~A & ~BAN & (MONTH == m)]
        out.append(f"{m}: AUC {auc(b, r):.3f}, " + " / ".join(f"{(b > np.quantile(r, 1 - q)).mean():.1%}" for q in (.01, .02, .03, .05)))
    return f"  {name:44s} " + "   ".join(out)


def groups() -> None:
    new, word, talk = columns("new:"), columns("word:"), columns("talk:")
    score = ["new: score of 1 or less", "new: score of 10 or more", "new: score under 0"]
    hours = ["new: hours used", "new: hours at night, busiest 8 hours", "new: days used", "new: busiest day"]
    language = ["new: English words", "new: letters outside ASCII"]
    tests = [("46 habits", HABITS), ("+ language", HABITS + language), ("+ hours and days", HABITS + hours), ("+ votes", HABITS + score), ("+ in its own thread, edited", HABITS + ["new: in its own thread", "new: edited"]),
             ("+ all new, without votes", HABITS + [c for c in new if c not in score]), ("+ common words", HABITS + word), ("+ conversations", HABITS + talk),
             ("+ new without votes, words", HABITS + [c for c in new if c not in score] + word), ("+ everything", HABITS + new + word + talk)]
    print("Half B, banned found at 1 / 2 / 3 / 5% of random accounts. ")
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(_trees, [(n, c, "both") for n, c in tests]):
            print(r, flush=True)


if __name__ == "__main__":
    if sys.argv[1:] not in (["single"], ["groups"]):
        sys.exit(__doc__)
    globals()[sys.argv[1]]()
