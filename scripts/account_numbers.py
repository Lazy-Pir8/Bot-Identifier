"""
How old every account of the finished months was at its newest comment there. Reddit's account number is in the months read
since 2026-12-26 only, so accounts of older months get it when they also wrote in a later-read one.
Writes data/external/account_numbers.parquet (author, month, age in days). Not public: it holds names.

Usage: python scripts/account_numbers.py
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.account_number import created

DATA = ROOT / "data" / "external"

if __name__ == "__main__":
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    con.execute("CREATE TABLE numbers (author VARCHAR, born DOUBLE)")
    con.execute("CREATE TABLE last (author VARCHAR, month VARCHAR, t DOUBLE)")
    for folder in sorted(DATA.glob("stream_2025-*")):
        month, kept = folder.name[7:], folder / "own_kept.parquet"
        files = [str(kept)] if kept.exists() else [str(f) for f in sorted(folder.glob("own_[0-9]*.parquet"))][:-1]     # the last may be unfinished
        if not files:
            continue
        if "author_fullname" in [c[0] for c in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [files]).fetchall()]:
            rows = [(a, b) for a, n in con.execute("SELECT author, any_value(author_fullname) FROM read_parquet(?) GROUP BY 1", [files]).fetchall() if (b := created(n))]
            con.execute("INSERT INTO numbers SELECT unnest(?), unnest(?)", [[a for a, _ in rows], [b for _, b in rows]])
        con.execute("INSERT INTO last SELECT author, ?, max(created_utc) FROM read_parquet(?) GROUP BY 1", [month, files])
    con.execute(f"""COPY (SELECT author, month, greatest(t - born, 0) / 86400 AS age FROM last JOIN (SELECT author, min(born) AS born FROM numbers GROUP BY 1) USING (author))
                    TO '{DATA}/account_numbers.parquet' (FORMAT parquet)""")
    print(con.execute(f"SELECT month, count(*), median(age) FROM read_parquet('{DATA}/account_numbers.parquet') GROUP BY 1 ORDER BY 1").fetchall())
