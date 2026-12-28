"""
The same banned account in the month of its first report and in an earlier month: does Deckard change its mind? Results: docs/22, section 34.

Usage: python scripts/before_and_after_report.py FOLDER NAME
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
seen, born, banned = {}, {}, {}
for m in range(7, 13):
    e = np.load(folder / f"exam_{sys.argv[2]}_2025-{m:02d}.npz")
    over = e["scores"][-1] - limits[2 * e["other"] + e["short"]]
    for a, v, y in zip(e["who"], over, e["y"]):
        seen.setdefault(a, {})[m], banned[a] = v, bool(y)
    file = str(ROOT / "data" / "external" / f"stream_2025-{m:02d}" / "own_kept.parquet")
    if "author_fullname" in [r[0] for r in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [file]).fetchall()]:
        born |= {a: b for a, n in con.execute("SELECT author, any_value(author_fullname) FROM read_parquet(?) GROUP BY 1", [file]).fetchall() if (b := created(n))}
rng = np.random.default_rng(1)


def show(text, pairs):
    if len(pairs) < 30:
        return print(f"{text}: only {len(pairs)} accounts")
    p = np.array(pairs)
    d = (p[:, 1] > 0).astype(float) - (p[:, 0] > 0)
    lo, hi = np.quantile([d[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)], [.025, .975])
    print(f"{text}: {len(p)} accounts, found {np.mean(p[:, 0] > 0):.1%} -> {np.mean(p[:, 1] > 0):.1%}, change {d.mean():+.1%} (95% interval {lo:+.1%} to {hi:+.1%}), score {np.mean(p[:, 1] - p[:, 0]):+.2f}")


at = lambda a: int(np.datetime64(int(first[a.lower()]), "s").astype(str)[5:7]) if a.lower() in first else 0
for gap in ((1, 1), (2, 5)):
    for text, old in (("over two years old", True), ("under two years old", False)):
        pairs = [(v[k], v[r]) for a, v in seen.items() if banned[a] and a in born and (r := at(a)) in v and ((first[a.lower()] - born[a]) / 86400 >= 730) == old
                 for k in [max((q for q in v if gap[0] <= r - q <= gap[1]), default=None)] if k]
        show(f"banned, {text}, {gap[0]} to {gap[1]} months before the report -> month of the report", pairs)
for text, old in (("over two years old", True), ("under two years old", False)):      # does everybody drift, also without a report?
    show(f"random, {text}, first month -> last month", [(v[min(v)], v[max(v)]) for a, v in seen.items() if not banned[a] and len(v) > 1 and a in born and ((1.7672e9 - born[a]) / 86400 >= 730) == old])
