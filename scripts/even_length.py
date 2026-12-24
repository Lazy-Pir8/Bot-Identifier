"""
How often do ordinary accounts write comments of very even length? A random quarter of all
accounts in the 11-day window, newest 100 comments each. Results: docs/12, section 9.

Usage: python scripts/even_length.py FOLDER [--read]   (folder made by identical_comments.py build)
"""
import hashlib
import sys

import duckdb

BASE = """x AS (SELECT author, trim(body) AS b, created_utc AS t FROM read_parquet('{f}/*.parquet')
    WHERE hash(author) % 4 = 0 AND trim(body) NOT IN ('[deleted]', '[removed]', '')),
  y AS (SELECT author, length(b) AS l, row_number() OVER (PARTITION BY author ORDER BY t DESC) AS k FROM x),
  z AS (SELECT author, stddev_pop(l) / avg(l) AS spread, avg(l) AS mean, count(*) AS n FROM y WHERE k <= 100 GROUP BY 1)"""


def main(folder: str, read: bool) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 5; SET memory_limit = '4GB'")
    base = BASE.format(f=folder)
    for low, high in ((10, 19), (20, 100)):
        row = con.execute(f"WITH {base} SELECT count(*), " + ", ".join(
            f"count(*) FILTER (spread <= {t} AND mean >= 60)" for t in (0.30, 0.35, 0.40, 0.45, 0.50)) +
            f" FROM z WHERE n BETWEEN {low} AND {high}").fetchone()
        print(f"{low} to {high} comments: {row[0]} accounts, spread at most 0.30/0.35/0.40/0.45/0.50 (mean 60+): {row[1:]}")
    if read:
        rows = con.execute(f"WITH {base} SELECT author, spread, mean, n FROM z WHERE n >= 20 AND spread <= 0.45 AND mean >= 60").fetchall()
        text = {a: [] for a, *_ in rows}
        for a, b in con.execute(f"SELECT author, trim(body) FROM read_parquet('{folder}/*.parquet') WHERE author IN (SELECT unnest(?)) "
                                "QUALIFY row_number() OVER (PARTITION BY author ORDER BY md5(id)) <= 3", [list(text)]).fetchall():
            text[a].append(b[:75].replace("\n", " "))
        for i, (a, spread, mean, n) in enumerate(sorted(rows, key=lambda r: hashlib.md5(r[0].encode()).hexdigest())):
            print(i, f"{spread:.2f} {mean:.0f} {n}", " || ".join(text[a]))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], "--read" in sys.argv)
