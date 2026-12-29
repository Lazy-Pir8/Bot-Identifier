"""
How many accounts copy comments of other people word for word? Looks for every long comment of the accounts of the exam in all stored comments of the month. Results: docs/27, section 7.
Only a part of all comments is stored, so the expected number of hits of a real copy bot is given beside it.

Usage: python scripts/how_many_copy.py FOLDER NAME MONTH TOTAL      TOTAL: all comments of the month (from its log)
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 5:
    sys.exit(__doc__)
e, d = np.load(Path(sys.argv[1]) / f"exam_{sys.argv[2]}_{sys.argv[3]}.npz"), ROOT / "data" / "external" / f"stream_{sys.argv[3]}"
con = duckdb.connect()
con.execute(f"SET threads = 4; SET memory_limit = '3500MB'; SET temp_directory = '{Path(sys.argv[1]).parent / 'tmp'}'")
KEY = "left(regexp_replace(lower(left(body, 150)), '[^a-z0-9]+', ' ', 'g'), 120)"
con.execute(f"""CREATE TABLE pool AS SELECT id, any_value(author) AS author, min(created_utc::BIGINT) AS t, hash(any_value(k)) AS k FROM (
    {' UNION ALL '.join(f"SELECT id, author, created_utc, {KEY} AS k FROM read_parquet('{d / f}.parquet') WHERE length(body) >= 80" for f in ('own_kept', 'replies_kept', 'parents_kept'))}) WHERE length(k) >= 60 GROUP BY id""")
con.execute("CREATE TABLE seen AS SELECT k, count(DISTINCT author) AS authors, min(t) AS first, arg_min(author, t) AS by FROM pool GROUP BY k HAVING count(DISTINCT author) BETWEEN 2 AND 4")      # more authors: quotes and copypasta
con.execute("CREATE TABLE asked AS SELECT unnest(?) AS author, unnest(?) AS banned", [[str(a) for a in e["who"]], [bool(y) for y in e["y"]]])
rows = np.array(con.execute("""SELECT a.banned, count(p.id), count(s.k) FILTER (s.by <> a.author) FROM asked a LEFT JOIN pool p USING (author) LEFT JOIN seen s USING (k) GROUP BY a.author, a.banned""").fetchall(), float)
stored = con.execute("SELECT count(*) FROM read_parquet(?)", [[str(d / f"{f}.parquet") for f in ("own_kept",)]]).fetchone()[0]
n_all = con.execute(f"SELECT count(DISTINCT id) FROM (SELECT id FROM read_parquet('{d}/own_kept.parquet') UNION ALL SELECT id FROM read_parquet('{d}/replies_kept.parquet') UNION ALL SELECT id FROM read_parquet('{d}/parents_kept.parquet'))").fetchone()[0]
cover = n_all / float(sys.argv[4])
print(f"{sys.argv[3]}: {n_all:,} stored comments = {cover:.1%} of all")
rng = np.random.default_rng(1)
for text, u in (("banned", rows[:, 0] == 1), ("random", rows[:, 0] == 0)):
    long, hit = rows[u, 1], rows[u, 2]
    use = long >= 10
    chance = np.mean(1 - (1 - cover) ** long[use] - long[use] * cover * (1 - cover) ** (long[use] - 1))
    b = [(hit[use][rng.integers(0, use.sum(), use.sum())] >= 2).mean() for _ in range(1000)]
    print(f"{text}: {u.sum()} accounts, {use.sum()} with 10 or more long comments | at least 1 copied comment {(hit[use] >= 1).mean():.2%}, at least 2: {(hit[use] >= 2).mean():.2%} (95% interval {np.quantile(b, .025):.2%} to {np.quantile(b, .975):.2%})"
          f" | an account that only copies would get at least 2 with a chance of {chance:.0%}")
