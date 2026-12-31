"""
Who answers bots, who posts, and where? The count of scripts/count_comments.py with other weights. Plan and results: docs/10, section 11.

Usage: python scripts/both_ends.py weights FOLDER        writes FOLDER/ends_MONTH.npz
       python scripts/both_ends.py test FOLDER KIND      crowds mixed by hand; KIND: replies, posts, under, large, medium, small
       python scripts/both_ends.py count FOLDER KIND...  mean of the months
       BOUNCER_LIST=... python scripts/both_ends.py known MONTH...     what is on the ban list, counted directly
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import count_comments as C

DATA = C.ROOT / "data" / "external"
STEPS = {"replies": [5, 20, 100], "posts": [2, 5, 20], "under": [20, 200, 2000], "large": [10, 50, 200], "medium": [10, 50, 200], "small": [10, 50, 200]}
PLACES = {"large": (100_000, 1e12), "medium": (10_000, 100_000), "small": (0, 10_000)}


def db():
    import duckdb
    con = duckdb.connect()
    con.execute(f"SET threads = 3; SET memory_limit = '3GB'; SET temp_directory = '{(DATA / 'stream_2026-01').resolve().parent}/temporary_ends'")
    return con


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
        if list(d.glob("crowd_[0-9]*.parquet")):
            con.execute("CREATE OR REPLACE TABLE place AS SELECT lower(subreddit) AS s, sum(comments) AS n FROM read_parquet(?) GROUP BY 1", [str(d / "crowd_[0-9]*.parquet")])
            for k, (a, b) in PLACES.items():
                got[k] = con.execute("SELECT author, count(*) FROM own JOIN place ON s = lower(subreddit) WHERE n >= ? AND n < ? GROUP BY 1", [a, b]).fetchall()
        np.savez(folder / f"ends_{m}.npz", who=np.array(who), **{k: np.array([at.get(a, 0) for a in who], float) for k, v in got.items() for at in [dict(v)]})
        print(m, {k: f"{len(v)} accounts, {sum(n for _, n in v):.0f}" for k, v in got.items()}, flush=True)


def load(folder: Path, m: str, kind: str):
    """(people, bots, names of both), column 2 is the weight, only accounts that have one"""
    e = np.load(folder / f"ends_{m}.npz")
    if kind not in e.files:
        return None
    d = np.load(folder / f"count_{m}.npz")
    assert (e["who"] == d["who"]).all()
    x, y, k = np.column_stack([d["v"], d["before"], e[kind], d["other"]]).astype(float), d["y"], e[kind] > 0
    return x[~y & k], x[y & k], d["who"][~y & k], d["who"][y & k]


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
            q = np.array(list(pool.map(mixture, [(folder, kind, t, s) for s in range(20)])))
            true, got, held = q[:, 0], q[:, 1], int(((q[:, 2] <= q[:, 0]) & (q[:, 0] <= q[:, 3])).sum())
            good &= bool(abs(got.mean() - true.mean()) <= (.015 if t == .10 else .01) and held >= 16)
            lines.append(f"{t:4.0%} | {true.mean():6.2%} | {got.mean():6.2%} ({got.min():.2%} to {got.max():.2%}) | {held} of 20 | {(q[:, 3] - q[:, 2]).mean():.2%}")
    print(f"{kind}\nbots among the accounts | true share, mean | measured, mean (lowest to highest) | interval holds the truth | mean width\n" + "\n".join(lines) + f"\n{kind}: {'PASSED' if good else 'FAILED'}", flush=True)
    return good


def one(job):
    """seed 0: nothing redrawn; an account is drawn with all its months"""
    folder, kind, seed = job
    C.SIZES, rng = STEPS[kind], np.random.default_rng(seed)
    data = {m: q for m in C.MONTHS if (q := load(folder, m, kind))}
    people = load(folder, "2022-07", kind)[0]
    people = people[rng.integers(0, len(people), len(people))] if seed else people

    def drawn(side):
        names, at = np.unique(np.concatenate([q[side + 2] for q in data.values()]), return_inverse=True)
        times = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names)) if seed else np.ones(len(names), int)
        return dict(zip(data, (np.repeat(q[side], times[i], axis=0) for q, i in zip(data.values(), np.split(at, np.cumsum([len(q[side + 2]) for q in data.values()])[:-1])))))
    crowd, bots = drawn(0), drawn(1)
    each = [C.measure(people, bots[m], crowd[m]) for m in data]
    cut = [C.measure(C.quiet(people), C.quiet(bots[m]), C.quiet(crowd[m])) for m in data]
    return [np.mean(each), np.mean(cut), *each]


def count(folder: Path, kind: str) -> None:
    with ProcessPoolExecutor(4) as pool:
        here, *rest = pool.map(one, [(folder, kind, s) for s in range(201)], chunksize=10)
    low, high = np.quantile(rest, [.025, .975], axis=0)
    say = lambda i: f"{here[i]:.2%} ({max(0, min(low[i], 2 * here[i] - high[i])):.2%} to {max(high[i], 2 * here[i] - low[i]):.2%})"
    print(f"{kind}: hidden bots, mean of {len(here) - 2} months {say(0)} | without the busiest 1% {say(1)} | months " + " ".join(f"{q:.1%}" for q in here[2:]), flush=True)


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
        if not list(d.glob("crowd_[0-9]*.parquet")):
            continue
        con.execute("CREATE OR REPLACE TABLE place AS SELECT lower(subreddit) AS s, sum(comments) AS n FROM read_parquet(?) GROUP BY 1", [str(d / "crowd_[0-9]*.parquet")])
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
    elif a[1:2] == ["count"] and len(a) > 3:
        for k in a[3:]:
            count(Path(a[2]), k)
    elif a[1:2] == ["known"] and len(a) > 2:
        known(a[2:])
    else:
        sys.exit(__doc__)
