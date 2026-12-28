"""How many banned accounts does a frozen detector find, by age of the account? Results: docs/18, section 29.

Usage: python scripts/found_by_age.py FOLDER NAME MONTH ...      after scripts/build_next.py exam"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.account_number import created

if len(sys.argv) < 4:
    sys.exit(__doc__)
for month in sys.argv[3:]:
    e = np.load(Path(sys.argv[1]) / f"exam_{sys.argv[2]}_{month}.npz")
    who, y, s, g = e["who"], e["y"], e["scores"][-1], 2 * e["other"] + e["short"]
    hit = s > np.array([np.quantile(s[~y & (g == k)], .97) for k in range(4)])[g]
    rows = duckdb.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1",
                          [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), list(who)]).fetchall()
    age = {a: (last - t) / 86400 for a, n, last in rows if (t := created(n))}
    v = np.array([age.get(a, np.nan) for a in who])
    print(f"{month}, 3% of the random accounts flagged: share of all banned | banned found | random flagged")
    for text, low, high in (("under 1 month", -1, 30), ("1 to 6 months", 30, 180), ("6 months to 2 years", 180, 730), ("over 2 years", 730, 1e5)):
        u = (v >= low) & (v < high)
        print(f"  {text:20s} {u[y].mean():.0%} | {hit[u & y].mean():.1%} of {(u & y).sum()} | {hit[u & ~y].mean():.1%} of {(u & ~y).sum()}")
