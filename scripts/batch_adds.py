"""
What do alike batches (batch_alike.py) add to the detector? For accounts it judged in a finished month: how many banned and random
accounts sit in such a batch, and how many of them the detector had missed. Results: docs/18, section 17. Usage: python scripts/batch_adds.py FOLDER
"""
import sys
from pathlib import Path

import duckdb

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    con = duckdb.connect()
    con.execute("CREATE TABLE t AS SELECT s.\"group\" AS g, s.label, b.who IS NOT NULL AS hit FROM read_parquet(?) s LEFT JOIN read_parquet(?) b ON b.who = hash(s.author)", [str(folder / "signals.parquet"), str(folder / "batch_accounts.parquet")])
    print("group | accounts judged | BOT by the detector | in an alike batch | BOT with batches | in a batch, by the detector's answer")
    for r in con.execute("""SELECT g, count(*), avg((label = 'BOT')::INT), avg(hit::INT), avg((label = 'BOT' OR hit)::INT),
            (SELECT string_agg(label || ' ' || k, ', ' ORDER BY k DESC) FROM (SELECT label, count(*) AS k FROM t u WHERE u.g = t.g AND hit GROUP BY 1)) FROM t GROUP BY g ORDER BY 2 DESC""").fetchall():
        print(f"  {r[0]} | {r[1]:,} | {r[2]:.2%} | {r[3]:.2%} | {r[4]:.2%} | {r[5]}")
