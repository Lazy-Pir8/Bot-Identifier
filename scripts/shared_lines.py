"""
The same words in different accounts: runs of eight words that only 2 to 10 accounts of the month use. No labels are needed. Results: docs/22, section 24.

Usage: python scripts/shared_lines.py FOLDER NAME MONTH      then: python scripts/what_others_say.py posts FOLDER NAME shared
"""
import re
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
WORD, LINK, QUOTE = re.compile(r"[a-z0-9']+"), re.compile(r"https?://\S+"), re.compile(r"^\s*(>|&gt;).*$", re.M)
RUN, MOST, COMMENTS = 8, 10, 100
NAMES = ["comments with shared words", "partners", "most shared with one partner", "partners in the same subreddit", "comments long enough"]


def runs(text: str) -> set[int]:
    w = WORD.findall(LINK.sub(" ", QUOTE.sub(" ", text)).lower())
    return {hash(tuple(w[i:i + RUN])) for i in range(len(w) - RUN + 1)}


def shared(rows: list[tuple[int, str, str]], n: int) -> np.ndarray:
    """rows: (number of the account, subreddit, text)"""
    a, c, h, place, long = [], [], [], [], np.zeros(n)
    for i, (who, sub, text) in enumerate(rows):
        r = runs(text)
        long[who] += bool(r)
        a += [who] * len(r)
        c += [i] * len(r)
        h += r
        place += [hash(sub)] * len(r)
    t = {"a": np.array(a, np.int32), "c": np.array(c, np.int32), "h": np.array(h, np.int64), "p": np.array(place, np.int64)}
    del a, c, h, place
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '2000MB'; SET preserve_insertion_order = false")
    con.execute(f"CREATE TABLE r AS SELECT * FROM t WHERE h IN (SELECT h FROM t GROUP BY h HAVING count(DISTINCT a) BETWEEN 2 AND {MOST})")
    con.execute("CREATE TABLE x AS SELECT DISTINCT r.a, r.c, o.a b, r.p = o.p near FROM r JOIN r o ON r.h = o.h AND r.a <> o.a")
    out = np.zeros((n, 5))
    out[:, 4] = long
    for who, *v in con.execute("""SELECT a, count(DISTINCT c), count(DISTINCT b), max(k), count(DISTINCT b) FILTER (near)
            FROM (SELECT *, count(DISTINCT c) OVER (PARTITION BY a, b) k FROM x) GROUP BY a""").fetchall():
        out[who, :4] = v
    out[:, 0] /= np.maximum(long, 1)
    return out


def main(folder: Path, name: str, month: str) -> None:
    d, con = ROOT / "data" / "external" / f"stream_{month}", duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1500MB'; SET preserve_insertion_order = false")
    e = np.load(folder / f"exam_{name}_{month}.npz")
    pool = [r[0] for r in con.execute("""SELECT author FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned') ORDER BY hash(author) LIMIT 20000""", [str(d / "signals.parquet")]).fetchall()]
    who = list(dict.fromkeys([*e["who"], *pool]))
    number = {a: i for i, a in enumerate(who)}
    con.execute("CREATE TEMP TABLE w AS SELECT unnest(?) author", [who])
    rows = [(number[a], s, b) for a, s, b in con.execute(f"""SELECT author, subreddit, left(body, 600) FROM read_parquet('{d}/own_kept.parquet') WHERE author IN (SELECT author FROM w)
            QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= {COMMENTS}""").fetchall()]
    m = shared(rows, len(who))[:len(e["who"])]
    joblib.dump({"who": e["who"], "teach": np.zeros(len(e["who"]), bool), "numbers": m}, folder / f"shared_{month}.joblib")
    y = e["y"]
    print(f"{month}: {len(who)} accounts, {len(rows)} comments")
    for t, c in (("at least one shared run", m[:, 1] > 0), ("two or more comments with one partner", m[:, 2] > 1), ("three or more partners", m[:, 1] > 2), ("a partner in the same subreddit", m[:, 3] > 0)):
        print(f"  {t:40s} banned {c[y].mean():6.1%}   random {c[~y].mean():6.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    x = "one two three four five six seven eight nine"
    t = shared([(0, "a", x), (1, "a", "well " + x), (2, "b", "nothing here is the same as in the other two"), (2, "b", "> " + x)], 3)
    assert t[:, 1].tolist() == [1, 1, 0] and t[0, 3] == 1 and t[2, 0] == 0
    main(Path(sys.argv[1]), *sys.argv[2:])
