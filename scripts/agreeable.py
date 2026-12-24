"""
Cost of the "agreeable and impersonal" signal: how many random accounts of June 2014 meet it?
A random quarter of all accounts with 15 or more comments. Results: docs/12, section 9.

Usage: python scripts/agreeable.py FOLDER [--read]   (folder made by identical_comments.py build)
"""
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.features.text_forensics import agreeable_and_even, even_length

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    con = duckdb.connect()
    con.execute("SET threads = 5; SET memory_limit = '4GB'")
    source = (f"read_parquet('{sys.argv[1]}/*.parquet') WHERE hash(author) % 4 = 0 "
              "AND trim(body) NOT IN ('[deleted]', '[removed]', '')")
    total = con.execute(f"SELECT count(*) FROM (SELECT 1 FROM {source} GROUP BY author HAVING count(*) >= 15)").fetchone()[0]
    # A wide first cut on all comments, then the real rule on the newest 100
    con.execute(f"CREATE TEMP TABLE near AS SELECT author FROM {source} GROUP BY 1 HAVING count(*) >= 15 "
                "AND avg(length(trim(body))) >= 50 AND stddev_pop(length(trim(body))) / avg(length(trim(body))) <= 0.85")
    texts: dict[str, list[str]] = {}
    for author, body in con.execute(f"SELECT author, trim(body) FROM {source} AND author IN (SELECT author FROM near) "
                                    "ORDER BY created_utc DESC").fetchall():
        texts.setdefault(author, []).append(body)
    found = [t[:100] for t in texts.values() if agreeable_and_even(t[:100]) and not even_length(t[:100])]
    print(f"{len(found)} of {total} accounts ({1000 * len(found) / total:.2f} in 1,000), not counting those with even length")
    if "--read" in sys.argv:
        for t in found:
            print(len(t), " || ".join(x[:75].replace("\n", " ") for x in t[:4]))
