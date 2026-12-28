"""
How long after the month that I read was a banned account reported for the first time, and how many of them are found? Results: docs/22, section 34.

Usage: python scripts/report_delay.py FOLDER NAME
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.account_number import created

if len(sys.argv) != 3:
    sys.exit(__doc__)
folder, limits = Path(sys.argv[1]), np.array(joblib.load(Path(sys.argv[1]) / f"{sys.argv[2]}.joblib")["limits"]["book"][.03])
con = duckdb.connect()
con.execute("SET threads = 3; SET memory_limit = '2GB'")
first = dict(con.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))), min(created_utc::BIGINT) FROM read_parquet(?, union_by_name = true) GROUP BY 1""",
                         [str(ROOT / "data" / "external" / "bouncer_list" / "*.parquet")]).fetchall())
month_of = lambda t: 12 * int(np.datetime64(int(t), "s").astype(str)[:4]) + int(np.datetime64(int(t), "s").astype(str)[5:7])
print("months from reading to the first report: accounts, found by Deckard | the same for accounts over two years old, then under two years")
rows = []
for m in range(7, 13):
    e = np.load(folder / f"exam_{sys.argv[2]}_2025-{m:02d}.npz")
    f, y = e["scores"][-1] > limits[2 * e["other"] + e["short"]], e["y"]
    file = str(ROOT / "data" / "external" / f"stream_2025-{m:02d}" / "own_kept.parquet")
    has = "author_fullname" in [r[0] for r in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [file]).fetchall()]
    age = {a: (t - b) / 86400 for a, n, t in con.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) GROUP BY 1", [file]).fetchall() if (b := created(n))} if has else {}
    wait = np.array([month_of(first[a.lower()]) - 12 * 2025 - m if a.lower() in first else -99 for a in e["who"]])
    old = np.array([age.get(a, np.nan) for a in e["who"]])
    rows.append((np.where(y, wait, 99), f, old))
    print(f"2025-{m:02d}, flagged of the random ones {f[~y].mean():.1%} | " + " | ".join(f"{k:+d}: {(u := y & (wait == k)).sum()}, {f[u].mean():.1%}" for k in range(-5, 6) if (y & (wait == k)).sum() >= 30) + f" | no date {(y & (wait == -99)).sum()}")
wait, f, old = (np.concatenate(v) for v in zip(*rows))
for text, a, b in (("reported before", -12, -1), ("the same month", 0, 0), ("1 month later", 1, 1), ("2 months later", 2, 2), ("3 or more later", 3, 12)):
    u = (wait >= a) & (wait <= b)
    print(f"{text:18s}" + " | ".join(f"{t} {q.sum()}: {f[q].mean():.1%}" for t, q in (("all", u), ("over two years old", u & (old >= 730)), ("under two years old", u & (old < 730)))) + f" | share of old ones {(old[u] >= 730).sum() / np.isfinite(old[u]).sum():.0%}")
