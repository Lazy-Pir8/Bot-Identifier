"""
Accounts with fewer than 10 comments in November 2025: how many have 10 or more if several months are put together? Random accounts, 1 in 100, kept the same way in all these months. Results: docs/27, section 12.

Usage: python scripts/few_comments.py
"""
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parents[1] / "data" / "external"
con = duckdb.connect()
con.execute("SET threads = 2; SET memory_limit = '3GB'")
count = lambda m: f"SELECT author, count(*) AS n FROM read_parquet('{DATA}/stream_2025-{m}/own_kept.parquet') WHERE hash(author) % 100 = 0 AND author NOT IN ('[deleted]', 'AutoModerator') GROUP BY 1"
con.execute(f"CREATE TABLE nov AS {count('11')}")
con.execute(f"CREATE TABLE past AS SELECT author, sum(n) AS n FROM ({' UNION ALL '.join(count(m) for m in ('06', '07', '08', '09'))}) GROUP BY 1")
total, accounts = con.execute("SELECT sum(n), count(*) FROM nov").fetchone()
print(f"November 2025: {accounts:,} accounts, {total:,} comments")
for text, rule in (("10 or more in November alone", "nov.n >= 10"), ("fewer, but 10 or more together with June to September", "nov.n < 10 AND nov.n + coalesce(past.n, 0) >= 10"), ("still fewer than 10", "nov.n + coalesce(past.n, 0) < 10"),
                   ("   of those: nothing at all from June to September", "nov.n < 10 AND past.n IS NULL")):
    a, c = con.execute(f"SELECT count(*), sum(nov.n) FROM nov LEFT JOIN past USING (author) WHERE {rule}").fetchone()
    print(f"{text:55s} {a / accounts:6.1%} of accounts | {c / total:6.1%} of comments")
