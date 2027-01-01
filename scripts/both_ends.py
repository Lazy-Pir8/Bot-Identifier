"""
Who answers bots, who posts, and where? The count of scripts/count_comments.py with other weights. Plan and results: docs/10, section 11.

Usage: python scripts/both_ends.py weights FOLDER        writes FOLDER/ends_MONTH.npz
       python scripts/both_ends.py test FOLDER KIND      crowds mixed by hand; KIND: replies, posts, under, large, medium, small
       BOUNCER_LIST=... python scripts/both_ends.py known MONTH...     what is on the ban list, counted directly; partners MONTH... the same way: whom known bots answer, and their posts
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import count_comments as C

DATA = C.ROOT / "data" / "external"
STEPS = {"comments": [20, 50, 200], "replies": [5, 20, 100], "posts": [2, 5, 20], "under": [20, 200, 2000], "large": [10, 50, 200], "medium": [10, 50, 200], "small": [10, 50, 200]}
PLACES = {"large": (100_000, 1e12), "medium": (10_000, 100_000), "small": (0, 10_000)}


def db():
    import duckdb
    con = duckdb.connect()
    con.execute(f"SET threads = 2; SET memory_limit = '2500MB'; SET temp_directory = '{(DATA / 'stream_2026-01').resolve().parent}/temporary_ends'")
    return con


def places(con, d: Path) -> None:
    """Comments per community, from the small table (scripts/month_places.py) if the large crowd files are only on Kaggle."""
    if (d / "places.parquet").exists():
        con.execute("CREATE OR REPLACE TABLE place AS SELECT s, n FROM read_parquet(?)", [str(d / "places.parquet")])
    else:
        con.execute("CREATE OR REPLACE TABLE place AS SELECT lower(subreddit) AS s, sum(comments) AS n FROM read_parquet(?) GROUP BY 1", [str(d / "crowd_[0-9]*.parquet")])


def weights(folder: Path) -> None:
    con = db()
    for m in ("2022-07", *C.MONTHS):
        if (folder / f"ends_{m}.npz").exists():
            continue
        who, d = [str(a) for a in np.load(folder / f"count_{m}.npz")["who"]], DATA / f"stream_{m}"
        con.execute("CREATE OR REPLACE TABLE w AS SELECT unnest(?) AS author", [who])
        con.execute("CREATE OR REPLACE TABLE own AS SELECT id, o.author, subreddit FROM read_parquet(?) o JOIN w USING (author)", [str(d / "own_kept.parquet")])
        got = {"replies": con.execute("SELECT o.author, count(DISTINCT r.id) FROM read_parquet(?) r JOIN own o ON r.parent_id = 't1_' || o.id WHERE r.author <> o.author GROUP BY 1", [str(d / "replies_kept.parquet")]).fetchall()}
        got["posts"] = con.execute("SELECT author, count(DISTINCT id) FROM read_parquet(?) JOIN w USING (author) GROUP BY 1", [str(d / "posts.parquet")]).fetchall()
        got["under"] = con.execute("SELECT author, sum(coalesce(num_comments, 0)) FROM read_parquet(?) JOIN w USING (author) GROUP BY 1", [str(d / "posts.parquet")]).fetchall()
        if (d / "places.parquet").exists() or list(d.glob("crowd_[0-9]*.parquet")):
            places(con, d)
            for k, (a, b) in PLACES.items():
                got[k] = con.execute("SELECT author, count(*) FROM own JOIN place ON s = lower(subreddit) WHERE n >= ? AND n < ? GROUP BY 1", [a, b]).fetchall()
        np.savez(folder / f"ends_{m}.npz", who=np.array(who), **{k: np.array([at.get(a, 0) for a in who], float) for k, v in got.items() for at in [dict(v)]})
        print(m, {k: f"{len(v)} accounts, {sum(n for _, n in v):.0f}" for k, v in got.items()}, flush=True)


def load(folder: Path, m: str, kind: str):
    """(people, bots, names of both), column 2 is the weight, only accounts that have one"""
    d, e = np.load(folder / f"count_{m}.npz"), dict(np.load(folder / f"ends_{m}.npz"))
    assert (e["who"] == d["who"]).all()
    e["comments"] = d["n"]
    if kind not in e:
        return None
    x, y, k = np.column_stack([d["v"], d["before"], e[kind], d["other"]]).astype(float), d["y"], e[kind] > 0
    return x[~y & k], x[y & k], d["who"][~y & k], d["who"][y & k]


def repaired(people, bots, crowd, _=False) -> float:
    """like count_comments.measure, but small groups borrow from their neighbours, and the cushion looks like all accounts"""
    steps = [np.searchsorted(C.SIZES, x[:, 2], side="right") for x in (people, bots, crowd)]
    out = 0.0
    for b in np.unique(steps[2]):
        for l in (0, 1):
            c = (steps[2] == b) & (crowd[:, 3] == l)
            if not c.any():
                continue
            rulers = []
            for x, s in zip((people, bots), steps):
                u = (s == b) & (x[:, 3] == l)
                low = b
                while u.sum() < 60 and low >= 0:
                    u = (s >= low) & (s <= b)
                    low -= 1
                rulers.append(x[u] if u.sum() >= 60 else x)
            edges = np.unique(np.quantile(np.r_[rulers[0][:, 0], rulers[1][:, 0]], np.linspace(0, 1, C.STEPS + 1)[1:-1]))
            box = lambda x: np.bincount(2 * np.searchsorted(edges, x[:, 0]) + x[:, 1].astype(int), minlength=2 * len(edges) + 2).astype(float)
            p, q = (box(x) + 4 * (box(whole) + .1) / (box(whole) + .1).sum() for x, whole in zip(rulers, (people, bots)))
            p, q = p / p.sum(), q / q.sum()
            out += C.SHARES[np.argmax(np.log((1 - C.SHARES)[:, None] * p + C.SHARES[:, None] * q) @ box(crowd[c]))] * crowd[c, 2].sum()
    return float(out / crowd[:, 2].sum())


C.measure = repaired        # C.interval uses it too


def mixture(job):
    folder, kind, t, seed = job
    C.SIZES, rng = STEPS[kind], np.random.default_rng([seed, int(t * 1000)])
    people, bots = load(folder, "2022-07", kind)[0], load(folder, "2026-01", kind)[1]
    i, j = rng.permutation(len(people)), rng.permutation(len(bots))
    h, k = len(i) // 2, len(j) // 2
    a, b = people[i[h:]], bots[j[k:k + round((len(i) - h) * t / (1 - t))]]
    crowd = np.r_[a, b]
    low, high = C.interval(people[i[:h]], bots[j[:k]], crowd, rng, 60)
    return b[:, 2].sum() / crowd[:, 2].sum(), C.measure(people[i[:h]], bots[j[:k]], crowd), low, high


def test(folder: Path, kind: str) -> bool:
    good, lines = True, []
    with ProcessPoolExecutor(4) as pool:
        for t in (0, .01, .02, .05, .10):
            q = np.array(list(pool.map(mixture, [(folder, kind, t, s) for s in range(200, 220)])))
            true, got, held = q[:, 0], q[:, 1], int(((q[:, 2] <= q[:, 0]) & (q[:, 0] <= q[:, 3])).sum())
            good &= bool(abs(got.mean() - true.mean()) <= (.015 if t == .10 else .01) and held >= 16)
            lines.append(f"{t:4.0%} | {true.mean():6.2%} | {got.mean():6.2%} ({got.min():.2%} to {got.max():.2%}) | {held} of 20 | {(q[:, 3] - q[:, 2]).mean():.2%}")
    print(f"{kind}\nbots among the accounts | true share, mean | measured, mean (lowest to highest) | interval holds the truth | mean width\n" + "\n".join(lines) + f"\n{kind}: {'PASSED' if good else 'FAILED'}", flush=True)
    return good


def partners(months: list[str]) -> None:
    """whom do known bots answer, how often are they answered, how much do they post; and are the same communities full of them in two months?"""
    import bouncer_list
    con, rng = db(), np.random.default_rng(1)
    con.execute("CREATE TABLE banned AS SELECT DISTINCT unnest(?) AS author", [[a for a, o in bouncer_list.names().items() if o == "banned"]])
    for m in months:
        d = DATA / f"stream_{m}"
        # one row per account of the fair 1 in 100: replies written, of these to a known bot; comments, replies received; posts
        rows = con.execute("""WITH o AS (SELECT id, author, parent_id FROM read_parquet(?) WHERE hash(author) % 100 = 0 AND author NOT IN ('[deleted]', 'AutoModerator')),
            a AS (SELECT o.author, count(*) AS n, count(*) FILTER (p.author IN (SELECT author FROM banned)) AS k FROM o JOIN read_parquet(?) p ON 't1_' || p.id = o.parent_id WHERE p.author NOT IN ('[deleted]', o.author) GROUP BY 1),
            g AS (SELECT o.author, count(DISTINCT r.id) AS got FROM o JOIN read_parquet(?) r ON r.parent_id = 't1_' || o.id WHERE r.author <> o.author GROUP BY 1),
            c AS (SELECT author, count(*) AS wrote FROM o GROUP BY 1), s AS (SELECT author, count(DISTINCT id) AS posts FROM read_parquet(?) WHERE hash(author) % 100 = 0 GROUP BY 1)
            SELECT author IN (SELECT author FROM banned), hash(author || 'y') % 5 = 0, coalesce(n, 0), coalesce(k, 0), wrote, coalesce(got, 0), coalesce(posts, 0), author IN (SELECT author FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')) FROM c LEFT JOIN a USING (author) LEFT JOIN g USING (author) LEFT JOIN s USING (author)""",
            [str(d / f"{f}.parquet") for f in ("own_kept", "parents_kept", "replies_kept", "posts", "signals")]).fetchnumpy()
        bot, fifth, n, k, wrote, got, posts, looked = (np.asarray(v, float) for v in rows.values())
        bot, ten = bot > 0, wrote >= 10
        w = np.where(bot, 1.0, 5.0 * fifth)          # ordinary accounts: everywhere the same fifth, times five
        # posts were only looked up for a random part of the accounts with 10 or more comments: each side is scaled up by its own part.
        # In October and December only a fifth of the ordinary accounts is complete, so there only that fifth counts
        whole = np.ones(len(bot), bool) if m not in ("2025-10", "2025-12") else fifth > 0
        seen = ten & (looked > 0) & (bot | whole)
        pw = seen * np.where(bot, (bot & ten).sum() / (bot & seen).sum(), 5 * (~bot & ten & (fifth > 0)).sum() / (~bot & seen).sum())

        def numbers(i):
            b, x, y = bot[i], w[i], lambda v: v[i]
            share = lambda v, u: (y(v) * x * u).sum()
            return [share(k, b) / share(n, b), share(k, ~b) / share(n, ~b), share(got, b) / share(wrote, b), share(got, ~b) / share(wrote, ~b), (posts[i] * pw[i] * b).sum() / (posts[i] * pw[i]).sum()]
        here = numbers(np.arange(len(bot)))
        low, high = np.nanquantile([numbers(rng.integers(0, len(bot), len(bot))) for _ in range(300)], [.025, .975], axis=0)
        say = lambda i, f="{:.2%}": f"{f.format(here[i])} ({f.format(low[i])} to {f.format(high[i])})"
        print(f"{m}: {bot.sum()} known bots in the sample | their replies that answer a known bot {say(0)}, those of others {say(1)} | answers per comment: bots {say(2, '{:.2f}')}, others {say(3, '{:.2f}')} | posts by known bots {say(4)}", flush=True)
    a, b = (DATA / f"stream_{m}" / "known_by_place.parquet" for m in ("2025-11", "2026-01"))
    if b.exists() and a.exists():
        from scipy.stats import spearmanr
        q = con.execute("SELECT a.share, b.share FROM read_parquet(?) a JOIN read_parquet(?) b USING (s)", [str(a), str(b)]).fetchnumpy()
        x, y = q.values()
        print(f"communities in November and January: {len(x)}, rank correlation {spearmanr(x, y).statistic:.2f}")


def known(months: list[str]) -> None:
    import bouncer_list
    con = db()
    con.execute("CREATE TABLE banned AS SELECT DISTINCT unnest(?) AS author", [[a for a, o in bouncer_list.names().items() if o == "banned"]])
    for m in months:
        d = DATA / f"stream_{m}"
        # a fair 1 in 100 of everybody, banned or not; in October and December only a fifth of the ordinary ones was kept and counts five times
        con.execute("CREATE OR REPLACE TABLE o AS SELECT id, author, subreddit, parent_id, link_id, author IN (SELECT author FROM banned) AS bot, hash(author || 'y') % 5 = 0 AS fifth, hash(author) % 100 = 0 AS fair FROM read_parquet(?) WHERE author NOT IN ('[deleted]', 'AutoModerator')", [str(d / "own_kept.parquet")])
        con.execute("DELETE FROM o WHERE NOT bot AND NOT (fair AND fifth)")
        n, k = con.execute("SELECT 5 * count(*) FILTER (NOT bot) + count(*) FILTER (bot AND fair), count(*) FILTER (bot AND fair) FROM o").fetchone()
        a, b, auto = con.execute("SELECT count(*), count(*) FILTER (p.author IN (SELECT author FROM banned)), count(*) FILTER (p.author = 'AutoModerator') FROM o JOIN read_parquet(?) p ON 't1_' || p.id = o.parent_id WHERE NOT bot AND p.author <> '[deleted]'", [str(d / "parents_kept.parquet")]).fetchone()
        c, e = con.execute("SELECT count(*), count(*) FILTER (o.link_id IN (SELECT 't3_' || id FROM read_parquet(?) WHERE author IN (SELECT author FROM banned))) FROM o WHERE NOT bot", [str(d / "posts.parquet")]).fetchone()
        print(f"{m}: known bots wrote {k / n:.2%} of the comments; {b / a:.2%} of {a:,} replies by others answer one of them (AutoModerator {auto / a:.2%}); {e / c:.2%} of {c:,} comments by others stand under a post of one of them", flush=True)
        if not (d / "places.parquet").exists() and not list(d.glob("crowd_[0-9]*.parquet")):
            continue
        places(con, d)
        con.execute(f"CREATE OR REPLACE TABLE share_{m.replace('-', '_')} AS SELECT s, n, coalesce(k, 0) / n AS share FROM place LEFT JOIN (SELECT lower(subreddit) AS s, count(*) AS k FROM o WHERE bot GROUP BY 1) USING (s) WHERE n >= 10000")
        t = f"share_{m.replace('-', '_')}"
        q = con.execute(f"SELECT count(*), sum(n * share) / sum(n), quantile_cont(share, [.1, .5, .9, .99]), avg((share = 0)::INT), avg((share >= .02)::INT), avg((share >= .05)::INT), avg((share >= .1)::INT), max(share) FROM {t}").fetchone()
        print(f"   {q[0]:,} communities with 10,000 or more comments: together {q[1]:.2%}; 10/50/90/99% of them have at most {' / '.join(f'{v:.2%}' for v in q[2])}; none {q[3]:.1%}, 2% or more {q[4]:.1%}, 5% or more {q[5]:.1%}, 10% or more {q[6]:.1%}, highest {q[7]:.1%}")
        for x, lo, hi in (("large", 100_000, 1e12), ("medium", 10_000, 100_000)):
            print(f"   {x}: {con.execute(f'SELECT sum(n * share) / sum(n) FROM {t} WHERE n >= {lo} AND n < {hi}').fetchone()[0]:.2%}")
        print("   highest among the large ones: " + ", ".join(f"r/{s} {v:.1%}" for s, v in con.execute(f"SELECT s, share FROM {t} WHERE n >= 100000 ORDER BY share DESC LIMIT 12").fetchall()), flush=True)
        con.execute(f"COPY {t} TO '{d}/known_by_place.parquet' (FORMAT parquet)")


if __name__ == "__main__":
    a = sys.argv
    if a[1:2] == ["weights"] and len(a) == 3:
        weights(Path(a[2]))
    elif a[1:2] == ["test"] and len(a) == 4:
        test(Path(a[2]), a[3])
    elif a[1:2] == ["partners"] and len(a) > 2:
        partners(a[2:])
    elif a[1:2] == ["known"] and len(a) > 2:
        known(a[2:])
    else:
        sys.exit(__doc__)
