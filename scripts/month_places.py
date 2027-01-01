"""Boils the crowd files of a month (about 4.7 GB) down to one small table per community, so question 2 works without them (docs/13).
Columns: s (community, lower case), n (comments), accounts, characters, short, answers_posts. Usage: python scripts/month_places.py FOLDER_OF_MONTH..."""
import sys
from pathlib import Path
import duckdb

for d in map(Path, sys.argv[1:]):
    files, out = [str(f) for f in sorted(d.glob("crowd_[0-9]*.parquet"))], str(d / "places.parquet")
    con = duckdb.connect(); con.execute("SET threads=1; SET memory_limit='3GB'; SET max_temp_directory_size='0GB'")  # one thread: the estimate of accounts needs about 1 GB per thread
    con.execute("""COPY (SELECT lower(subreddit) AS s, sum(comments)::BIGINT AS n, approx_count_distinct(who) AS accounts, sum(characters)::BIGINT AS characters,
        sum(short)::BIGINT AS short, sum(answers_posts)::BIGINT AS answers_posts FROM read_parquet(?) GROUP BY 1 ORDER BY n DESC) TO '%s' (FORMAT parquet, COMPRESSION zstd)""" % out.replace("'", "''"), [files])
    a = con.execute("SELECT sum(comments), sum(characters) FROM read_parquet(?)", [files]).fetchone()
    b = con.execute("SELECT sum(n), sum(characters), count(*) FROM read_parquet(?)", [out]).fetchone()
    assert a == b[:2], (d, a, b)
    print(f"{d.name}: {len(files)} files, {b[0]:,} comments, {b[2]:,} communities, {Path(out).stat().st_size / 1e6:.1f} MB", flush=True)
