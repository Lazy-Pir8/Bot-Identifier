"""
After the June exam: intervals for the differences between Deckard, Argus and Argus with books (all with their frozen limits), and the found share by the time until the first report. Results: docs/22.

Usage: python scripts/june_look.py FOLDER NAME MONTH
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from argus_reads import judged, part, read, table

if len(sys.argv) != 4:
    sys.exit(__doc__)
folder, name, month = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
e = np.load(folder / f"exam_{name}_{month}.npz")
limits = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])
said = dict(zip(e["who"], e["scores"][-1] > limits[2 * e["other"].astype(int) + e["short"].astype(int)]))
d = joblib.load(folder / "argus_reads.joblib")
b = read(folder, name, month, False)[1]
y, c = b["y"].astype(bool), b["cell"]
flags = {"Deckard": np.array([said[a] for a in b["who"]]), "Argus with books": judged(d["judges"], table(b, d["books"], d["names"]), part(b["who"])) > d["limits"][c]}
rng = np.random.default_rng(1)
for k, f in flags.items():
    print(f"{k:18s} banned {f[y].mean():.1%}, random {f[~y].mean():.1%}, random with 20 or more posts {f[~y & (c == 4)].mean():.1%}, mostly over 18 {f[~y & (c == 5)].mean():.1%}")
one, two = flags.values()
for text, u in (("banned", y), ("random", ~y)):
    x = two[u].astype(float) - one[u]
    v = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
    print(f"with books minus Deckard, {text}: {x.mean():+.1%} (95% interval {np.quantile(v, .025):+.1%} to {np.quantile(v, .975):+.1%})")
con = duckdb.connect()
first = dict(con.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))), min(created_utc::BIGINT) FROM read_parquet(?, union_by_name = true) GROUP BY 1""",
                         [str(ROOT / "data" / "external" / "bouncer_list" / "*.parquet")]).fetchall())
number = lambda s: 12 * int(s[:4]) + int(s[5:7])
wait = np.array([number(str(np.datetime64(int(first[a.lower()]), "s"))) - number(month) if a.lower() in first else -99 for a in b["who"]])
print("months until the first report (-99: no date): banned accounts, " + ", ".join(flags))
for k in sorted(set(wait[y])):
    u = y & (wait == k)
    print(f"{k:4d} {u.sum():6d} | " + " | ".join(f"{f[u].mean():6.1%}" for f in flags.values()))
