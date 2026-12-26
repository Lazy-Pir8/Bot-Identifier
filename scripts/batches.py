"""
Batches: accounts made within one hour of each other that write in the same place, many more than the days around that hour
in the same place, and than all of Reddit, let us expect. Counted over everybody, without names. How many of them are on
BotBouncer's list? Results: docs/18.

Usage: python scripts/batches.py FOLDER            batches against the list
       python scripts/batches.py FOLDER chance     how many batches would chance make?
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batch_test import B36
from bot_lab import SKIP_SUB, SKIP
from src.features.account_number import _NUMBERS, _SEEN, _TIMES


def build(folder: Path, shift: int = 0, since: str = "2024-10") -> duckdb.DuckDBPyConnection:
    """Table cell: subreddit, hour of creation, accounts, expected; table seat: who sits where.
    shift: move every creation time by chance, up to so many hours. What is left then are batches that arise by chance.
    since: only accounts made from this month on, which keeps the memory small"""
    files = [str(f) for f in sorted(folder.glob("crowd_[0-9]*.parquet"))]
    files = files if (folder / "complete").exists() else files[:-1]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2200MB'; SET preserve_insertion_order = false")
    con.execute(f"SET temp_directory = '{folder.resolve().parent / 'batches_temporary'}'")      # beside the data, where there is space
    ends, first = list(zip(_NUMBERS, _TIMES)), dict(_SEEN)[since]
    con.execute("CREATE TABLE step (a DOUBLE, b DOUBLE, s DOUBLE, t DOUBLE)")
    last = 2 * ends[-1][0] - ends[-2][0]
    con.executemany("INSERT INTO step VALUES (?, ?, ?, ?)", [(float(a), float(b), s, t) for (a, s), (b, t) in zip(ends, ends[1:] + [(last, 2 * ends[-1][1] - ends[-2][1])])])
    con.execute(f"""CREATE TABLE acc AS SELECT who, floor((s + (n - a) / (b - a) * (t - s)) / 3600 + {2 * shift} * (hash(who, 7) % 1000003 / 1000003.0 - 0.5))::INT AS born FROM
        (SELECT who, {B36} AS n FROM (SELECT who, any_value(number) AS number FROM read_parquet(?) WHERE length(number) > length('t2_{first}') OR (length(number) = length('t2_{first}') AND number > 't2_{first}') GROUP BY 1)) JOIN step ON n >= a AND n < b""", [files])
    con.execute("CREATE TABLE seat AS SELECT DISTINCT subreddit, who, born FROM read_parquet(?) JOIN acc USING (who) WHERE subreddit NOT ILIKE 'u!_%' ESCAPE '!'", [files])
    con.execute("CREATE TABLE hours AS SELECT subreddit, born, count(*) AS n FROM seat GROUP BY 1, 2")
    con.execute("""CREATE TABLE cell AS SELECT h.subreddit, h.born, h.n, greatest(p.n * g.n / (SELECT count(*) FROM seat), (near - h.n) / 144.0, 0.02) AS expected FROM
        (SELECT *, sum(n) OVER (PARTITION BY subreddit ORDER BY born RANGE BETWEEN 72 PRECEDING AND 72 FOLLOWING) AS near FROM hours) h
        JOIN (SELECT subreddit, sum(n) AS n FROM hours GROUP BY 1) p USING (subreddit) JOIN (SELECT born, sum(n) AS n FROM hours GROUP BY 1) g USING (born)""")
    return con


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] == "chance":
        SIZES = ((3, 10), (4, 10), (5, 10), (5, 30), (8, 10), (12, 10))
        found = {}
        for shift in (0, 36):
            con = build(Path(sys.argv[1]), shift)
            found[shift] = [con.execute("SELECT count(DISTINCT who) FROM seat JOIN cell USING (subreddit, born) WHERE n >= ? AND n >= ? * expected", list(x)).fetchone()[0] for x in SIZES]
            con.close()
        print("accounts in batches: real creation times / times moved by up to 36 hours / share that chance explains")
        for (n, t), a, b in zip(SIZES, found[0], found[36]):
            print(f"  {n:3d} accounts, {t}x expected   {a:7,d} / {b:7,d} / {b / max(a, 1):.0%}")
        sys.exit()
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    con = build(Path(sys.argv[1]))
    con.execute("CREATE TABLE listed AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    total, base = con.execute("SELECT count(*), avg((who IN (SELECT who FROM listed))::INT) FROM acc").fetchone()
    print(f"{total:,} accounts made since October 2024, {base:.2%} of them on the list; under 180 days old: {con.execute('SELECT avg((who IN (SELECT who FROM listed))::INT) FROM acc WHERE born > (SELECT max(born) FROM acc) - 4320').fetchone()[0]:.2%}")
    adult = [s for s, in con.execute("SELECT DISTINCT subreddit FROM cell WHERE n >= 3").fetchall() if SKIP_SUB.search(s) or SKIP.search(s)]
    con.execute("CREATE TABLE adult AS SELECT unnest(?) AS subreddit", [adult])
    listed = con.execute("SELECT count(*) FROM acc WHERE who IN (SELECT who FROM listed)").fetchone()[0]
    print("batch: at least N accounts and TIMES the expected number.   accounts, on the list; without adult places: accounts, on the list, places; of all listed accounts")
    for least, times in ((3, 10), (3, 30), (4, 10), (4, 30), (5, 10), (5, 30), (8, 10), (8, 30), (12, 10)):
        q = f"""SELECT count(DISTINCT who), count(DISTINCT who) FILTER (who IN (SELECT who FROM listed)) / count(DISTINCT who), count(DISTINCT subreddit) FROM seat JOIN cell USING (subreddit, born) WHERE n >= {least} AND n >= {times} * expected"""
        a, b = con.execute(q).fetchone(), con.execute(q + " AND subreddit NOT IN (SELECT subreddit FROM adult)").fetchone()
        print(f"  {least:3d} {times:3d}x   {a[0]:7,d} {a[1] or 0:6.1%}      {b[0]:7,d} {b[1] or 0:6.1%} {b[2]:6d}   {a[0] * (a[1] or 0) / listed:5.1%}")
    print("largest batches, without adult places: place, accounts, expected, on the list")
    for r in con.execute("""SELECT subreddit, any_value(n), round(any_value(expected), 2), round(avg((who IN (SELECT who FROM listed))::INT), 2) FROM seat JOIN cell USING (subreddit, born)
            WHERE n >= 5 AND n >= 10 * expected AND subreddit NOT IN (SELECT subreddit FROM adult) GROUP BY subreddit, born ORDER BY 2 DESC LIMIT 25""").fetchall():
        print("  ", *r)
