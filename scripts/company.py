"""
The company an account keeps: does it meet known bots in the same threads, answer the same comments, talk with them? Results: docs/18, section 25.
Known bots are only the banned accounts of half A of the same month, never the account itself. So half B is judged by bots it does not contain.
Because bots like certain communities, the meetings are also compared with what is usual in each subreddit.

Usage: python scripts/company.py count FOLDER          FOLDER: keeps the numbers (names of real people, never published)
       python scripts/company.py test FOLDER [RUNS]    trees with and without the company; half B of October to December, and unseen September
"""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
NAMES = ("known bots in its threads", "threads with a known bot", "more than usual in the subreddit", "known bot within 10 minutes in the thread", "answers the same comment as a known bot",
         "answers a known bot", "answered by a known bot")
NEW = "2025-09"


def count(folder: Path) -> None:
    import duckdb
    from text_net import MONTHS
    for m in (*MONTHS, NEW):
        out, d = folder / f"company_{m}.parquet", ROOT / "data" / "external" / f"stream_{m}"
        if out.exists():
            continue
        con = duckdb.connect()
        con.execute(f"SET threads = 3; SET memory_limit = '3GB'; SET temp_directory = '{folder}/temporary'")
        con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
        own, sig, par, rep = (str(d / f"{x}.parquet") for x in ("own_kept", "signals", "parents_kept", "replies_kept"))
        con.execute("""CREATE TABLE who AS SELECT author, "group" <> 'random' AS banned, half(author) AS h FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [sig])
        con.execute("CREATE TABLE bot AS SELECT author FROM who WHERE banned AND h = 0")
        con.execute("""CREATE TABLE own AS SELECT o.id, o.author, o.subreddit, o.link_id, o.parent_id, o.created_utc AS t, b.author IS NOT NULL AS bot
            FROM (SELECT * FROM read_parquet(?) SEMI JOIN who USING (author)) o LEFT JOIN bot b USING (author)""", [own])
        con.execute("CREATE TABLE thread AS SELECT link_id, count(DISTINCT author) FILTER (bot) AS bots FROM own GROUP BY 1")
        con.execute("CREATE TABLE seen AS SELECT o.author, o.subreddit, o.link_id, any_value(t.bots) - any_value(o.bot)::INT AS bots FROM own o JOIN thread t USING (link_id) GROUP BY 1, 2, 3")
        con.execute("CREATE TABLE usual AS SELECT subreddit, avg(bots) AS u FROM seen SEMI JOIN (SELECT author FROM who WHERE h = 0) USING (author) GROUP BY 1")
        con.execute("""CREATE TABLE near AS WITH hit AS (SELECT DISTINCT o.id FROM own o JOIN (SELECT link_id, author, t FROM own WHERE bot) k ON k.link_id = o.link_id AND k.author <> o.author AND abs(k.t - o.t) <= 600)
            SELECT author, avg((hit.id IS NOT NULL)::INT) AS close FROM own LEFT JOIN hit USING (id) GROUP BY 1""")
        con.execute("""CREATE TABLE same AS SELECT o.author, avg((p.n - o.bot::INT > 0)::INT) AS same FROM own o JOIN (SELECT parent_id, count(DISTINCT author) FILTER (bot) AS n FROM own GROUP BY 1) p USING (parent_id)
            WHERE o.parent_id LIKE 't1_%' GROUP BY 1""")
        con.execute("CREATE TABLE asks AS SELECT o.author, avg((b.author IS NOT NULL)::INT) AS asks FROM own o JOIN read_parquet(?) p ON p.id = substr(o.parent_id, 4) LEFT JOIN bot b ON b.author = p.author WHERE p.author <> o.author GROUP BY 1", [par])
        con.execute("CREATE TABLE gets AS SELECT o.author, avg((b.author IS NOT NULL)::INT) AS gets FROM own o JOIN read_parquet(?) r ON substr(r.parent_id, 4) = o.id LEFT JOIN bot b ON b.author = r.author WHERE r.author <> o.author GROUP BY 1", [rep])
        con.execute(f"""COPY (SELECT author, any_value(w.banned) AS banned, any_value(w.h) AS h, avg(ln(1 + s.bots)) AS a, avg((s.bots > 0)::INT) AS b, avg((s.bots - u.u) / (u.u + 0.5)) AS c,
            any_value(near.close) AS d, any_value(same.same) AS e, any_value(asks.asks) AS f, any_value(gets.gets) AS g FROM seen s JOIN who w USING (author) JOIN usual u USING (subreddit)
            LEFT JOIN near USING (author) LEFT JOIN same USING (author) LEFT JOIN asks USING (author) LEFT JOIN gets USING (author) GROUP BY 1) TO '{out}' (FORMAT parquet)""")
        print(m, con.execute(f"SELECT banned, h, count(*), " + ", ".join(f"round(avg({c}), 3)" for c in "abcdefg") + f" FROM '{out}' GROUP BY 1, 2 ORDER BY 1, 2").fetchall(), flush=True)


def test(folder: Path, runs: int) -> None:
    import duckdb
    import train_months as T
    from src.models.learned import SHORT
    from text_net import MONTHS
    from unseen_month import fit, month_accounts
    from word_analysis import auc
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    got = {f"{a} {m}": v for m in (*MONTHS, NEW) for a, *v in duckdb.execute("SELECT author, a, b, c, d, e, f, g FROM read_parquet(?)", [str(folder / f"company_{m}.parquet")]).fetchall()}
    of = lambda a, m: [np.nan if v is None else v for v in got.get(f"{a} {m}", [None] * 7)]
    seen = month_accounts(NEW)
    rows = np.flatnonzero((T.BAN | T.RND) | T.LAB)
    x = np.array([of(a, m) for a, m in zip(T.AUTHOR[rows], T.MONTH[rows])])
    new_x = np.array([of(a, NEW) for _, a, *_ in seen])
    people = np.flatnonzero((T.A & T.RND)[rows])
    lab = np.flatnonzero(T.LAB[rows])
    learn_x = x.copy()
    learn_x[lab] = x[np.random.default_rng(3).choice(people, len(lab))]        # lab bots met nobody, that must not mean anything
    age = T.NAMES.index("account age")
    M, L, S = T.M[rows].copy(), T.TRAIN[rows].copy(), np.array([[float(h.get(c, np.nan)) for c in T.NAMES] for _, _, h, _ in seen])
    M[:, age] = L[:, age] = S[:, age] = np.nan
    a, b, y = (T.A | T.LAB)[rows], T.B[rows], ~T.RND[rows]
    ban = np.array([v for v, *_ in seen], bool)
    print("one habit alone, AUC in half B: " + " / ".join((*MONTHS, NEW)))
    for j, name in enumerate(NAMES):
        f = [(x[b & (T.MONTH[rows] == m), j], y[b & (T.MONTH[rows] == m)]) for m in MONTHS] + [(new_x[:, j], ban)]
        print(f"  {name:42s} " + " / ".join(f"{auc(v[np.isfinite(v) & t], v[np.isfinite(v) & ~t]):.2f}" for v, t in f))
    ask, short = np.vstack([M, S]), np.append(M[:, T.NAMES.index("median length")], S[:, T.NAMES.index("median length")]) < SHORT
    all_x, n = np.vstack([x, new_x]), len(rows)
    yy, limit = np.append(y, ban), np.append(b & ~y, np.zeros(len(seen), bool))
    mon = np.append(T.MONTH[rows], np.full(len(seen), NEW))
    test_ = np.append(b, np.ones(len(seen), bool))
    ways = {"habits": [], "and company": list(range(7)), "and only talking with bots": [5, 6], "and only 'more than usual'": [2]}
    jobs = [(np.hstack([L, learn_x[:, c]])[a], y[a], T.WEIGHT[rows][a], np.hstack([ask, all_x[:, c]]), s) for c in ways.values() for s in range(1, runs + 1)]
    print(f"\nlimits: 3% of the random accounts of half B, October to December, short writers apart. Banned found / random flagged, mean of {runs} runs (lowest to highest banned)")
    with ProcessPoolExecutor(2) as pool:
        scores = list(pool.map(fit, jobs))
    for i, way in enumerate(ways):
        f = [s > np.where(short, np.quantile(s[limit & short], .97), np.quantile(s[limit & ~short], .97)) for s in scores[i * runs:(i + 1) * runs]]
        print(f"  {way:28s} " + "  ".join(f"{m}: {np.mean([v[(u := test_ & (mon == m)) & yy].mean() for v in f]):.1%} / {np.mean([v[u & ~yy].mean() for v in f]):.1%}"
              + f" ({min(v[u & yy].mean() for v in f):.1%} to {max(v[u & yy].mean() for v in f):.1%})" for m in (*MONTHS, NEW)))
        # the same number of random accounts of the new month flagged by every way, or finding fewer bots could just mean being stricter
        r = (mon == NEW) & ~yy
        f = [s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97)) for s in scores[i * runs:(i + 1) * runs]]
        g = [v[(mon == NEW) & yy].mean() for v in f]
        print(f"  {'':28s} {NEW} with its own limits, 3% flagged by every way: {np.mean(g):.1%} ({min(g):.1%} to {max(g):.1%})")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("count", "test"):
        sys.exit(__doc__)
    count(Path(sys.argv[2])) if sys.argv[1] == "count" else test(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 3)
