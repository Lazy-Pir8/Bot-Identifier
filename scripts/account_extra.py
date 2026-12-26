"""
Two things about the accounts of the finished months that their tables do not have yet: how old each was at its newest comment,
and the crowd in the places where it writes (data/place_crowd.json). Reddit's account number is in the months read since
2026-12-26 only, so accounts of older months get an age only when they also wrote in a later-read one.
Writes data/external/account_extra.parquet (author, month, age in days, young, short). Not public: it holds names.

Usage: python scripts/account_extra.py
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.account_number import created
from src.features.habits import _crowd

DATA = ROOT / "data" / "external"

if __name__ == "__main__":
    con = duckdb.connect()
    con.execute(f"SET temp_directory = '{(DATA / 'stream_2025-11').resolve().parent / 'temporary_account_extra'}'")      # beside the data, where there is space
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    # greatest() ignores NULL: without the CASE below, every unknown age would become 0
    con.execute("CREATE TABLE numbers (author VARCHAR, born DOUBLE)")
    con.execute("CREATE TABLE last (author VARCHAR, month VARCHAR, t DOUBLE, young DOUBLE, short DOUBLE)")
    con.execute("CREATE TABLE place (subreddit VARCHAR, young DOUBLE, short DOUBLE)")
    c = _crowd()
    con.execute("INSERT INTO place SELECT unnest(?), unnest(?), unnest(?)", [list(c), [v[0] for v in c.values()], [v[1] for v in c.values()]])
    for folder in sorted(DATA.glob("stream_2025-*")):
        month, kept = folder.name[7:], folder / "own_kept.parquet"
        files = [str(kept)] if kept.exists() else [str(f) for f in sorted(folder.glob("own_[0-9]*.parquet"))][:-1]     # the last may be unfinished
        if not files:
            continue
        if "author_fullname" in [c[0] for c in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [files]).fetchall()]:
            rows = [(a, b) for a, n in con.execute("SELECT author, any_value(author_fullname) FROM read_parquet(?) GROUP BY 1", [files]).fetchall() if (b := created(n))]
            con.execute("INSERT INTO numbers SELECT unnest(?), unnest(?)", [[a for a, _ in rows], [b for _, b in rows]])
        # the newest 100 comments, and half of them in known places, as in habits()
        con.execute("""INSERT INTO last SELECT author, $1, max(created_utc), CASE WHEN count(young) >= count(*) / 2 THEN avg(young) END, CASE WHEN count(young) >= count(*) / 2 THEN avg(short) END FROM
            (SELECT author, created_utc, subreddit FROM read_parquet($2) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100) LEFT JOIN place USING (subreddit) GROUP BY 1""", [month, files])
    con.execute(f"""COPY (SELECT author, month, CASE WHEN born IS NOT NULL THEN greatest(t - born, 0) / 86400 END AS age, young, short FROM last LEFT JOIN (SELECT author, min(born) AS born FROM numbers GROUP BY 1) USING (author))
                    TO '{DATA}/account_extra.parquet' (FORMAT parquet)""")
    print(con.execute(f"SELECT month, count(*), avg((age IS NOT NULL)::INT), median(age), avg((young IS NOT NULL)::INT) FROM read_parquet('{DATA}/account_extra.parquet') GROUP BY 1 ORDER BY 1").fetchall())
