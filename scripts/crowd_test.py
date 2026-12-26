"""
Group signals: what kind of crowd meets in the places where an account writes? Counted over everybody (crowd_*.parquet, no names),
leaving out the account itself. Results: docs/18. Usage: python scripts/crowd_test.py FOLDER
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from src.features.account_number import _NUMBERS, _SEEN
from word_analysis import auc

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    files = lambda t: [str(f) for f in sorted(folder.glob(f"{t}_[0-9]*.parquet"))][:-1]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'; SET preserve_insertion_order = false")
    B36 = "list_reduce(list_transform(string_split(substr(number, 4), ''), lambda c: (instr('0123456789abcdefghijklmnopqrstuvwxyz', c) - 1)::DOUBLE), lambda a, b: a * 36 + b)"
    half_year = _NUMBERS[[m for m, _ in _SEEN].index("2025-04")]
    con.execute(f"""CREATE TABLE crowd AS SELECT subreddit, who, {B36} AS number, comments, characters, short, answers_posts FROM
        (SELECT subreddit, who, any_value(number) AS number, sum(comments) AS comments, sum(characters) AS characters, sum(short) AS short, sum(answers_posts) AS answers_posts
         FROM read_parquet(?) WHERE number IS NOT NULL GROUP BY 1, 2)""", [files("crowd")])
    print(len(files("crowd")), "pieces;", con.execute("SELECT count(*), count(DISTINCT who), count(DISTINCT subreddit), avg((number > ?)::INT) FROM crowd", [half_year]).fetchone(), "rows, accounts, places, share made since April 2025")
    con.execute(f"CREATE TABLE place AS SELECT subreddit, count(*) AS n, sum((number > {half_year})::INT) AS young, sum((short >= comments / 2)::INT) AS shorts, sum((short >= comments / 2 AND number > {half_year})::INT) AS youngshort FROM crowd GROUP BY 1")
    con.execute("CREATE TABLE banned (author VARCHAR)")
    con.execute("INSERT INTO banned SELECT unnest(?)", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    con.execute("CREATE TABLE who AS SELECT hash(author) AS who, author IN (SELECT author FROM banned) AS ban FROM (SELECT DISTINCT author FROM read_parquet(?)) WHERE author IN (SELECT author FROM banned) OR hash(author) % 100 = 0", [files("own")])
    r = con.execute(f"""SELECT ban, sum(w * (young - y + 1) / (n + 9)), sum(w * (shorts - s + 1) / (n + 5)), sum(w * (youngshort - b + .3) / (n + 14)), max(y), sum(w * ln(n)) FROM
        (SELECT *, comments / sum(comments) OVER (PARTITION BY who) AS w, (number > {half_year})::INT AS y, (short >= comments / 2)::INT AS s, y * s AS b FROM crowd JOIN who USING (who) JOIN place USING (subreddit)) GROUP BY who, ban""").fetchnumpy()
    ban, own = r["ban"].astype(bool), np.asarray(r["max(\"y\")"] if "max(\"y\")" in r else r[list(r)[4]], float)
    print(ban.sum(), "banned,", (~ban).sum(), "random")
    for name, k in (("young accounts in its places", 1), ("short writers in its places", 2), ("young short writers in its places", 3), ("the account itself is young", 4), ("size of its places", 5)):
        v = np.asarray(r[list(r)[k]], float)
        q = np.quantile(v[~ban], .97)
        print(f"  {name:36s} AUC {auc(v[ban], v[~ban]):.3f}   over the 97% limit: banned {np.mean(v[ban] > q):.1%}   AUC among old accounts {auc(v[ban & (own == 0)], v[~ban & (own == 0)]):.3f}, young {auc(v[ban & (own == 1)], v[~ban & (own == 1)]):.3f}")
    print("places with most young accounts (300 or more accounts):", con.execute("SELECT subreddit, n, round(young / n, 2), round(shorts / n, 2) FROM place WHERE n >= 300 ORDER BY young / n DESC LIMIT 25").fetchall())
