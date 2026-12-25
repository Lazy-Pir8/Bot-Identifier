"""
Cost of the "agreeable and impersonal" signal: how many random accounts of June 2014 meet
it, without and with the protection by human words? A random quarter of all accounts with
15 or more comments. Results: docs/12, section 9.

Usage: python scripts/agreeable.py FOLDER [--read]   (folder made by identical_comments.py build)
"""
import statistics
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.features.text_forensics import _kept, even_length, human_words, length_spread, writing_habits

# longest spread, most "I", least agreement, human words below
LIMITS = [(0.70, 0.15, 0.05, 2), (0.70, 0.15, 0.05, 0.6), (0.80, 0.25, 0.05, 2), (0.80, 0.25, 0.05, 0.6), (0.80, 0.25, 0.05, 0.5)]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    con = duckdb.connect()
    con.execute("SET threads = 5; SET memory_limit = '4GB'")
    source = (f"read_parquet('{sys.argv[1]}/*.parquet') WHERE hash(author) % 4 = 0 "
              "AND trim(body) NOT IN ('[deleted]', '[removed]', '')")
    total = con.execute(f"SELECT count(*) FROM (SELECT 1 FROM {source} GROUP BY author HAVING count(*) >= 15)").fetchone()[0]
    # A wide first cut on all comments, then the real limits on the newest 100
    con.execute(f"CREATE TEMP TABLE near AS SELECT author FROM {source} GROUP BY 1 HAVING count(*) >= 15 "
                "AND avg(length(trim(body))) >= 50 AND stddev_pop(length(trim(body))) / avg(length(trim(body))) <= 1.0")
    texts: dict[str, list[str]] = {}
    for author, body in con.execute(f"SELECT author, trim(body) FROM {source} AND author IN (SELECT author FROM near) "
                                    "ORDER BY created_utc DESC").fetchall():
        texts.setdefault(author, []).append(body)
    print(f"{total} accounts, {len(texts)} after the first cut")
    found = {limits: [] for limits in LIMITS}
    for t in texts.values():
        t = _kept(t[:100])
        if len(t) < 15 or statistics.mean(map(len, t)) < 60 or length_spread(t) > 0.8 or even_length(t):
            continue
        net, own = writing_habits(t)
        for limits in LIMITS:
            if length_spread(t) <= limits[0] and own <= limits[1] and net >= limits[2] and human_words(t) < limits[3]:
                found[limits].append(t)
    for limits, accounts in found.items():
        print(limits, len(accounts), f"accounts, {1000 * len(accounts) / total:.2f} in 1,000")
        if "--read" in sys.argv and limits[3] < 2:
            for t in accounts:
                print("   ", len(t), f"{human_words(t):.2f}", " || ".join(x[:90].replace("\n", " ") for x in t[:4]))
