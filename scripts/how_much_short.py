"""
How much of Reddit do the accounts write that the detector can't judge well? The random accounts (1 in 100, chosen by a fixed rule) of a month. Results: docs/27, section 7.

Usage: python scripts/how_much_short.py MONTH
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from src.features.account_number import created

if len(sys.argv) != 2:
    sys.exit(__doc__)
rows = duckdb.execute("""SELECT author, count(*) AS n, sum(length(body)) AS c, median(length(body)) AS m, any_value(author_fullname) AS num, max(created_utc) AS t FROM read_parquet(?)
    WHERE hash(author) % 100 = 0 AND author NOT IN ('AutoModerator') GROUP BY 1""", [str(ROOT / "data" / "external" / f"stream_{sys.argv[1]}" / "own_kept.parquet")]).fetchall()
groups = {"fewer than 10 comments (never judged)": lambda n, m, a: n < 10, "10 or more, mostly under 40 characters": lambda n, m, a: n >= 10 and m < 40,
          "  of those: over two years old": lambda n, m, a: n >= 10 and m < 40 and a >= 730, "10 or more, longer ones": lambda n, m, a: n >= 10 and m >= 40}
rows = [(n, c, m, (t - b) / 86400 if (b := created(num)) else -1) for _, n, c, m, num, t in rows]
N, C, L = len(rows), sum(r[0] for r in rows), sum(r[1] for r in rows)
print(f"{sys.argv[1]}: {N:,} random accounts, {C:,} comments\n{'':42s} accounts | comments | written characters")
for t, f in groups.items():
    u = [r for r in rows if f(r[0], r[2], r[3])]
    print(f"{t:42s} {len(u) / N:7.1%} | {sum(r[0] for r in u) / C:7.1%} | {sum(r[1] for r in u) / L:7.1%}")
