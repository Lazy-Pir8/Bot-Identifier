"""
Group signal: were many accounts in a place made in the same days? A factory makes its accounts in batches and sends them to the
same places. Counted over everybody (crowd_*.parquet, no names) against what the age of all accounts lets us expect.
Results: docs/18. Usage: python scripts/batch_test.py FOLDER
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from src.features.account_number import _NUMBERS, _TIMES
from word_analysis import auc

B36 = "list_reduce(list_transform(string_split(substr(number, 4), ''), lambda c: (instr('0123456789abcdefghijklmnopqrstuvwxyz', c) - 1)::DOUBLE), lambda a, b: a * 36 + b)"

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    files = lambda t: [str(f) for f in sorted(folder.glob(f"{t}_[0-9]*.parquet"))][:-1]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'; SET preserve_insertion_order = false")
    ends = sorted(zip(_NUMBERS, _TIMES))
    con.execute("CREATE TABLE step (a DOUBLE, b DOUBLE, s DOUBLE, t DOUBLE)")
    last = ends[-1][0] + (ends[-1][0] - ends[-2][0])
    con.executemany("INSERT INTO step VALUES (?, ?, ?, ?)", [(float(a), float(b), s, t) for (a, s), (b, t) in zip(ends, ends[1:] + [(last, 2 * ends[-1][1] - ends[-2][1])])])
    con.execute(f"""CREATE TABLE acc AS SELECT who, floor((s + (n - a) / (b - a) * (t - s)) / 3600)::INT AS born FROM
        (SELECT who, {B36} AS n FROM (SELECT who, any_value(number) AS number FROM read_parquet(?) WHERE number IS NOT NULL GROUP BY 1)) JOIN step ON n >= a AND n < b""", [files("crowd")])
    con.execute("CREATE TABLE seat AS SELECT subreddit, who, born, sum(comments) AS comments FROM read_parquet(?) JOIN acc USING (who) WHERE subreddit NOT ILIKE 'u!_%' ESCAPE '!' GROUP BY 1, 2, 3", [files("crowd")])
    con.execute("CREATE TABLE banned AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    print(len(files("crowd")), "pieces;", con.execute("SELECT count(*), count(DISTINCT who) FROM seat").fetchone(), "rows and accounts since July 2018")
    for hours in (1, 6, 24, 72):
        con.execute(f"""CREATE OR REPLACE TABLE cell AS SELECT subreddit, born // {hours} AS w, count(*) AS n FROM seat GROUP BY 1, 2""")
        con.execute(f"""CREATE OR REPLACE TABLE surprise AS SELECT c.subreddit, c.w, c.n, p.n * g.n / (SELECT count(*) FROM seat) AS expected FROM cell c
            JOIN (SELECT subreddit, count(*) AS n FROM seat GROUP BY 1) p USING (subreddit) JOIN (SELECT w, sum(n) AS n FROM cell GROUP BY 1) g USING (w)""")
        r = con.execute(f"""SELECT who IN (SELECT who FROM banned) AS ban, max(born) AS born, sum(comments * ln((n - 1 + 1) / (expected + 1))) / sum(comments) AS mean, max(n - 1 - expected) AS most FROM seat JOIN surprise s ON s.subreddit = seat.subreddit AND s.w = seat.born // {hours}
            WHERE who IN (SELECT who FROM banned) OR who % 100 = 0 GROUP BY who""").fetchnumpy()
        ban, born = r["ban"].astype(bool), np.asarray(r["born"], float)
        young = born > born.max() - 180 * 24
        for name in ("mean", "most"):
            v = np.asarray(r[name], float)
            q = np.quantile(v[~ban], .99)
            print(f"  made within {hours} hours, {name:5s} AUC all {auc(v[ban], v[~ban]):.3f}, young {auc(v[ban & young], v[~ban & young]):.3f}, old {auc(v[ban & ~young], v[~ban & ~young]):.3f};  1% of random flagged: banned {np.mean(v[ban] > q):.1%}")
        top = con.execute("SELECT subreddit, count(*) AS batches, sum(n)::INT AS accounts, sum(s.expected)::INT AS expected FROM surprise s WHERE n >= 8 AND n > 6 * s.expected + 5 GROUP BY 1 ORDER BY sum(n - s.expected) DESC LIMIT 12").fetchall()
        print("     largest surprises:", top)
    print(ban.sum(), "banned,", (~ban).sum(), "random")
