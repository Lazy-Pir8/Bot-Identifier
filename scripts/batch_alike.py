"""
Do the accounts of a batch behave alike? A factory should, a wave of new people should not. For every batch this compares the spread of
three habits (comments per account, characters per comment, share of answers to posts) with sets of the same size drawn from other
young accounts of the same subreddit, made up to 30 days before or after, that are in no batch. For length and answers the drawn
accounts have about the same number of comments, because few comments alone make an average jump about.
Without names. Results: docs/18.

Usage: python scripts/batch_alike.py FOLDER [OUT.parquet]     OUT: the batches. The accounts (only numbers made from names) go to
       FOLDER/batch_accounts.parquet, which is not public
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batches import build

DRAWS, LEAST, TIMES = 1000, 3, 10
# alike enough, so that among all batches of this size hardly any would be strangers. Chosen from chance alone, never from the list
RULE = "((n >= 3 AND score >= 22.5) OR (n >= 4 AND score >= 16.8) OR (n >= 8 AND score >= 12.6))"
rng = np.random.default_rng(0)


def alike(x: np.ndarray, pool: np.ndarray) -> tuple[float, float, float]:
    """x, pool: rows of (log comments, log length, share of answers to posts). Chance that strangers are as much alike, per habit"""
    level, groups = np.minimum(np.round(x[:, 0] / np.log(2)), 6), np.minimum(np.round(pool[:, 0] / np.log(2)), 6)
    any_ = pool[rng.integers(len(pool), size=(DRAWS, len(x)))]
    same = np.empty((DRAWS, len(x), 3))
    for i, g in enumerate(level):
        near = np.flatnonzero(np.abs(groups - g) == np.abs(groups - g).min())
        same[:, i] = pool[rng.choice(near, DRAWS)]
    spread = lambda a: np.abs(a - np.median(a, axis=-1, keepdims=True)).mean(axis=-1)
    return tuple(float((1 + (spread(d[..., k]) <= spread(x[:, k]) + 1e-9).sum()) / (DRAWS + 1)) for k, d in ((0, any_), (1, same), (2, same)))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    con = build(folder)
    files = [str(f) for f in sorted(folder.glob("crowd_[0-9]*.parquet"))]
    files = files if (folder / "complete").exists() else files[:-1]
    con.execute("CREATE TABLE listed AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    con.execute(f"CREATE TABLE b AS SELECT row_number() OVER (ORDER BY subreddit, born) AS id, * FROM cell WHERE n >= {LEAST} AND n >= {TIMES} * expected")
    con.execute("CREATE TABLE m AS SELECT id, who FROM seat JOIN b USING (subreddit, born)")
    con.execute("""CREATE TABLE ctl AS SELECT id, who FROM (SELECT b.id, s.who, row_number() OVER (PARTITION BY b.id ORDER BY hash(s.who, b.id)) AS k FROM b JOIN seat s ON s.subreddit = b.subreddit
                   AND s.born BETWEEN b.born - 720 AND b.born + 720 AND s.born <> b.born WHERE s.who NOT IN (SELECT who FROM m)) WHERE k <= 300""")
    con.execute("CREATE TABLE need AS SELECT who FROM m UNION SELECT who FROM ctl")
    con.execute("""CREATE TABLE act AS SELECT who, ln(sum(comments)) AS c, ln(1 + sum(characters) / sum(comments)) AS len, sum(answers_posts) / sum(comments) AS ap, count(DISTINCT subreddit) AS places, min(first) / 3600.0 AS f
                   FROM read_parquet(?) WHERE who IN (SELECT who FROM need) GROUP BY 1""", [files])
    size = dict(con.execute("SELECT id, n FROM b").fetchall())
    get = lambda t: con.execute(f"SELECT id, c, len, ap FROM {t} JOIN act USING (who) ORDER BY id").fetchnumpy()
    M, C = get("m"), get("ctl")
    cut = lambda d, i: slice(np.searchsorted(d["id"], i), np.searchsorted(d["id"], i, "right"))
    row = lambda d, s: np.column_stack([d["c"][s], d["len"][s], d["ap"][s]]).astype(float)
    out, few = [], 0
    for i in size:
        x, pool = row(M, cut(M, i)), row(C, cut(C, i))
        if len(pool) < 30:
            few += 1
            continue
        out.append((i, *alike(x, pool)))
    con.execute("CREATE TABLE p (id BIGINT, c DOUBLE, len DOUBLE, ap DOUBLE)")
    con.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", out)
    con.execute("""CREATE TABLE r AS SELECT b.*, p.c AS pc, p.len AS pl, p.ap AS pa, -2 * (ln(p.c) + ln(p.len) + ln(p.ap)) AS score, w.wait, w.listed, w.places FROM b JOIN p USING (id)
                   JOIN (SELECT id, median(f - born) AS wait, avg((who IN (SELECT who FROM listed))::INT) AS listed, median(places) AS places FROM m JOIN b USING (id) JOIN act USING (who) GROUP BY 1) w USING (id)""")
    if len(sys.argv) > 2:
        con.execute(f"COPY r TO '{sys.argv[2]}' (FORMAT parquet)")
    total = con.execute("SELECT count(*) FROM acc WHERE who IN (SELECT who FROM listed)").fetchone()[0]
    print(f"{len(size):,} batches of {LEAST} or more; {few} left out, fewer than 30 others to compare with. Score: 12.6 is reached by about 5% of sets of strangers, 16.8 by 1%, 22.5 by 0.1%")
    print("size | likeness | batches | accounts | on the list | of all listed accounts | batches with nobody listed | strangers would give")
    for name, a, b in (("3", 3, 3), ("4", 4, 4), ("5-7", 5, 7), ("8-11", 8, 11), ("12+", 12, 10 ** 6)):
        every = con.execute("SELECT count(*) FROM r WHERE n BETWEEN ? AND ?", [a, b]).fetchone()[0]
        for lo, hi, chance in ((0, 12.6, .95), (12.6, 16.8, .04), (16.8, 22.5, .009), (22.5, 1e9, .001)):
            k = con.execute("""SELECT count(DISTINCT id), count(DISTINCT who), count(DISTINCT who) FILTER (who IN (SELECT who FROM listed)), count(DISTINCT id) FILTER (listed = 0) FROM r JOIN m USING (id) WHERE n BETWEEN ? AND ? AND score >= ? AND score < ?""", [a, b, lo, hi]).fetchone()
            print(f"  {name:5s} {lo:5.1f}+  {k[0]:6,d} {k[1]:7,d} {k[2] / max(k[1], 1):6.1%} {k[2] / total:6.2%} {k[3]:6,d}   {every * chance:7.0f}")
    con.execute(f"CREATE TABLE hit AS SELECT who, max(n) AS n, max(score) AS score, count(*) AS batches FROM m JOIN r USING (id) WHERE {RULE} GROUP BY 1")
    con.execute(f"COPY hit TO '{folder / 'batch_accounts.parquet'}' (FORMAT parquet)")
    print("THE RULE, alike batches together: accounts, on the list, share of all listed accounts made since October 2024, share of the random 1 in 100 that are not on the list")
    print("  ", *con.execute(f"""SELECT count(*), round(avg((who IN (SELECT who FROM listed))::INT), 4), round(sum((who IN (SELECT who FROM listed))::INT) / {total}, 4),
        round(count(*) FILTER (who % 100 = 0 AND who NOT IN (SELECT who FROM listed)) / (SELECT count(*) FROM acc WHERE who % 100 = 0 AND who NOT IN (SELECT who FROM listed)), 6) FROM hit""").fetchone(), sep=" | ")
    print("batches of 8 or more, least alike first: place | size | score | comments, length, answers: chance | wait in hours | listed")
    for r in con.execute("SELECT subreddit, n, round(score, 1), round(pc, 3), round(pl, 3), round(pa, 3), round(wait), round(listed, 2) FROM r WHERE n >= 8 ORDER BY score LIMIT 25").fetchall():
        print("  ", *r, sep=" | ")
