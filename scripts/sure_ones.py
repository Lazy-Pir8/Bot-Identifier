"""
Argus taught with all banned accounts, or only with those reported within a month of the month that was read. Results: docs/22, section 39.

Usage: python scripts/sure_ones.py FOLDER NAME
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3:
    sys.exit(__doc__)
MONTHS = [f"2025-{k:02d}" for k in range(7, 13)]
part = np.vectorize(lambda a: int(hashlib.sha256(("five" + a).encode()).hexdigest(), 16) % 5)
con = duckdb.connect()
con.execute("SET threads = 2; SET memory_limit = '2GB'")
first = dict(con.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))), month(to_timestamp(min(created_utc::BIGINT)) AT TIME ZONE 'UTC') FROM read_parquet(?, union_by_name = true) GROUP BY 1""",
                         [str(ROOT / "data" / "external" / "bouncer_list" / "*.parquet")]).fetchall())
D = {m: P.asked(Path(sys.argv[1]), sys.argv[2], m) for m in MONTHS}
common = [n for n in D[MONTHS[0]][5] if all(n in d[5] for d in D.values())]
X = {m: np.column_stack([d[2], d[3], d[4][:, [d[5].index(n) for n in common]]]) for m, d in D.items()}
Q = {m: part(d[0]) for m, d in D.items()}
late = {m: np.array([abs(first.get(a.lower(), 99) - int(m[-2:])) for a in d[0]]) for m, d in D.items()}


def run(job):
    m, sure, r = job
    use = [k for k in MONTHS if k != m]
    x, t, p, w = (np.concatenate(v) for v in zip(*[(X[k], D[k][1], Q[k], late[k]) for k in use]))
    y, g, v = D[m][1], D[m][3], np.empty(len(D[m][1]))
    for q in range(5):
        u = (p != q) & (np.random.default_rng(r).random(len(x)) < .8) & (~t | (w <= 1) | (not sure))
        v[Q[m] == q] = P.trees(r).fit(x[u], t[u]).decision_function(X[m][Q[m] == q])
    f = v > np.array([np.quantile(v[~y & (g == k)], .97) for k in range(4)])[g]
    return f[y].mean(), f[y & (late[m] == 0)].mean() if (y & (late[m] == 0)).any() else np.nan


jobs = [(m, s, r) for m in MONTHS for s in (False, True) for r in range(3)]
with ThreadPoolExecutor(2) as pool:
    out = np.array(list(pool.map(run, jobs))).reshape(len(MONTHS), 2, 3, 2)
for m, o in zip(MONTHS, out):
    n = [(D[m][1] & (late[m] <= 1)).sum(), D[m][1].sum()]
    print(f"{m} ({n[0]} of {n[1]} banned are sure): taught by all {o[0, :, 0].mean():.1%}, by the sure ones {o[1, :, 0].mean():.1%} | only accounts reported in the same month: {o[0, :, 1].mean():.1%}, {o[1, :, 1].mean():.1%}")
d = out[:, 1].mean(axis=1) - out[:, 0].mean(axis=1)
print(f"mean gain, all banned {d[:, 0].mean():+.1%}, months with a gain {(d[:, 0] > 0).sum()} of 6 | reported in the same month {np.nanmean(d[:, 1]):+.1%}")
