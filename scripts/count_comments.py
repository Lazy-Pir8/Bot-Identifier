"""
Which share of the comments comes from bots, without a verdict on any account? Plan and results: docs/10, section 9.

Usage: python scripts/count_comments.py scores FOLDER NAME MONTH [MONTH ...]    frozen Basanos on the accounts of the exams, writes FOLDER/count_MONTH.npz
       python scripts/count_comments.py test FOLDER                             crowds mixed by hand, where the truth is known
       python scripts/count_comments.py count FOLDER                            the answer for all months (docs/10, section 10)
       python scripts/count_comments.py people FOLDER MONTH                     only the random accounts of MONTH as crowd (docs/27, section 16)
"""
import hashlib
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FROZEN = "00045a45ce1c545d85340f5bc17916674b7f6bb3316762517ea0496737bc92ce"
MONTHS = ("2025-06", "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12", "2026-01")
STEPS, LEAST, SHARES, SIZES = 8, 30, np.linspace(0, 1, 1001), [20, 50, 200]


def scores(folder: Path, name: str, months: list[str]) -> None:
    import duckdb
    import joblib
    from argus_reads import judged, part, read, table
    file = folder / "best_team.joblib"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == FROZEN, "this is not the frozen file"
    d = joblib.load(file)
    for m in months:
        b, h = read(folder, name, m, False)[1], np.load(folder / f"hand_rules_{m}.npz")
        at = dict(zip(h["who"], h["x"][:, 0] == 2))
        con = duckdb.connect()
        con.execute("SET threads = 3; SET memory_limit = '2GB'")
        n = dict(con.execute("SELECT author, count(*) FROM read_parquet(?) GROUP BY 1", [str(ROOT / "data" / "external" / f"stream_{m}" / "own_kept.parquet")]).fetchall())
        k = np.array([a in at and a in n for a in b["who"]])
        v = judged(d["judges"], table(b, d["books"], d["names"]), part(b["who"]))
        who = b["who"][k]
        np.savez(folder / f"count_{m}.npz", who=who, y=b["y"][k].astype(bool), v=v[k], before=np.array([at[a] for a in who]), n=np.array([n[a] for a in who]), other=b["g"][k] >= 2)
        print(f"{m}: {b['y'][k].sum()} banned, {(~b['y'][k].astype(bool)).sum()} random, {(~k).sum()} left out", flush=True)


def best_share(people, bots, crowd) -> float:
    """(score, detector before) of each group -> the most likely share of bots among the accounts of the crowd"""
    edges = np.unique(np.quantile(np.r_[people[0], bots[0]], np.linspace(0, 1, STEPS + 1)[1:-1]))
    p, q, n = (np.bincount(2 * np.searchsorted(edges, s) + f, minlength=2 * len(edges) + 2).astype(float) for s, f in (people, bots, crowd))
    p, q = (p + .5) / (p + .5).sum(), (q + .5) / (q + .5).sum()
    return float(SHARES[np.argmax(np.log((1 - SHARES)[:, None] * p + SHARES[:, None] * q) @ n)])


def measure(people, bots, crowd, accounts=False) -> float:
    """each: rows of (score, detector before, comments, other language). The share of the comments, or of the accounts"""
    group = lambda x: 2 * np.searchsorted(SIZES, x[:, 2], side="right") + x[:, 3].astype(int)
    pair = lambda x: (x[:, 0], x[:, 1].astype(int))
    g, out, size = [group(x) for x in (people, bots, crowd)], 0.0, np.ones(len(crowd)) if accounts else crowd[:, 2]
    for k in np.unique(g[2]):
        rulers = [x[i == k] if (i == k).sum() >= LEAST else x for x, i in zip((people, bots), g)]
        c = crowd[g[2] == k]
        out += best_share(*map(pair, rulers), pair(c)) * size[g[2] == k].sum()
    return out / size.sum()


def interval(people, bots, crowd, rng, draws=200, accounts=False) -> tuple[float, float]:
    again = lambda x: x[rng.integers(0, len(x), len(x))]
    v = [measure(again(people), again(bots), again(crowd), accounts) for _ in range(draws)]
    low, high, here = float(np.quantile(v, .025)), float(np.quantile(v, .975)), measure(people, bots, crowd, accounts)
    return max(0.0, min(low, 2 * here - high)), max(high, 2 * here - low)


def load(folder: Path, m: str):
    d = np.load(folder / f"count_{m}.npz")
    x = np.column_stack([d["v"], d["before"], d["n"], d["other"]]).astype(float)
    return x[~d["y"]], x[d["y"]], d["who"][~d["y"]], d["who"][d["y"]]


def quiet(x):
    """without the busiest 1%"""
    return x[x[:, 2] <= np.quantile(x[:, 2], .99)]


def one_month(job) -> dict:
    """everything about one month; the months run side by side"""
    folder, m, months, old = job
    rng, people = np.random.default_rng(int(m.replace("-", ""))), load(folder, "2022-07")[0]
    crowd, same, who, _ = load(folder, m)
    rulers = {k: load(folder, k)[1] for k in months if k != m} | {"confirmed": load(folder, "clean")[1]}
    was = np.isin(who, old)
    out = {"n": len(crowd), "comments": crowd[:, 2].sum(), "main": (measure(people, same, crowd), *interval(people, same, crowd, rng)),
           "accounts": (measure(people, same, crowd, True), *interval(people, same, crowd, rng, accounts=True)),
           "quiet": (measure(quiet(people), quiet(same), quiet(crowd)), *interval(quiet(people), quiet(same), quiet(crowd), rng)),
           "rulers": {k: measure(people, b, crowd) for k, b in rulers.items()}, "old n": int(was.sum())}
    out["confirmed"] = out["rulers"]["confirmed"], *interval(people, rulers["confirmed"], crowd, rng)
    out["old"] = (measure(people, same, crowd[was]), *interval(people, same, crowd[was], rng)) if was.sum() >= 100 else None
    return out


def count(folder: Path, old=None) -> dict:
    """the answer, month by month. Plan: docs/10, section 10"""
    from concurrent.futures import ProcessPoolExecutor
    if old is None:
        import duckdb
        old = np.array([a for a, in duckdb.execute("SELECT DISTINCT author FROM read_parquet(?)", [str(ROOT / "data" / "external" / "stream_2022-07" / "own_kept.parquet")]).fetchall()])
    months = [m for m in MONTHS if (folder / f"count_{m}.npz").exists()]
    with ProcessPoolExecutor(4) as pool:
        all_ = dict(zip(months, pool.map(one_month, [(folder, m, months, old) for m in months])))
    say = lambda v: f"{v[0]:.2%} ({v[1]:.2%} to {v[2]:.2%})" if v else "too few"
    print("hidden bots beyond July 2022, 95% intervals\nmonth | accounts | SHARE OF THE COMMENTS | lowest to highest ruler | without the busiest 1% | confirmed bots as ruler | share of the accounts | control: there since 2022, about 0")
    for m, o in all_.items():
        v = [o["main"][0], *o["rulers"].values()]
        print(f"{m} | {o['n']} | {say(o['main'])} | {min(v):.2%} to {max(v):.2%} | {say(o['quiet'])} | {say(o['confirmed'])} | {say(o['accounts'])} | {say(o['old'])}, {o['old n']} accounts")
    sure, then = load(folder, "clean")[0], load(folder, "2022-07")[0]
    b = load(folder, months[-1])[1]
    print(f"July 2022, rough look with {len(sure)} checked people as ruler: {say((measure(sure, b, then), *interval(sure, b, then, np.random.default_rng(1))))}")
    print("what if the accounts with fewer than 10 comments (11.8% of all comments) hold as many bots, twice or five times as many: share of all comments")
    for m, o in all_.items():
        print(f"{m} | " + " | ".join(f"{.882 * o['main'][0] + .118 * min(1, k * o['main'][0]):.2%}" for k in (0, 1, 2, 5)))
    return all_


def test(folder: Path) -> None:
    people, now, then = load(folder, "2022-07")[0], load(folder, "2026-01"), load(folder, "2025-11")
    twice = np.isin(now[3], then[3])      # nobody is in the ruler and in the crowd
    for text, bots, ruler, cut, exam in (("bots of January in ruler and crowd", now[1], None, False, True), ("ruler with bots of November, crowd with bots of January", now[1][~twice], then[1], False, False), ("like the first, without the busiest 1%", now[1], None, True, False)):
        rng, good = np.random.default_rng(2), True
        print(f"{text}\nbots among the accounts | true share of the comments, mean | measured, mean (lowest to highest) | interval holds the truth | mean width", flush=True)
        for t in (0, .01, .02, .05, .10):
            true, got, held, width = [], [], 0, []
            for _ in range(20):
                i, j = rng.permutation(len(people)), rng.permutation(len(bots))
                h, k = len(i) // 2, 0 if ruler is not None else len(j) // 2
                a, b = people[i[h:]], bots[j[k:k + round((len(i) - h) * t / (1 - t))]]
                crowd = np.r_[np.c_[a, np.zeros(len(a))], np.c_[b, np.ones(len(b))]]
                crowd = quiet(crowd) if cut else crowd
                r = people[i[:h]], bots[j[:k]] if ruler is None else ruler
                true.append((crowd[:, 2] * crowd[:, 4]).sum() / crowd[:, 2].sum())
                got.append(measure(*r, crowd[:, :4]))
                low, high = interval(*r, crowd[:, :4], rng, 60)
                held += low <= true[-1] <= high
                width.append(high - low)
            good &= abs(np.mean(got) - np.mean(true)) <= (.015 if t == .10 else .01) and held >= 16
            print(f"{t:4.0%} | {np.mean(true):6.2%} | {np.mean(got):6.2%} ({min(got):.2%} to {max(got):.2%}) | {held} of 20 | {np.mean(width):.2%}", flush=True)
        if exam:
            print("PASSED" if good else "FAILED")


if __name__ == "__main__":
    r = np.random.default_rng(0)
    make = lambda n, at, busy: np.column_stack([r.normal(at, 1, n), r.random(n) < (.6 if at else .03), 10 + r.exponential(busy, n), np.zeros(n)])
    c, b = make(6000, 0, 40), make(300, 2.5, 200)
    assert abs(measure(make(4000, 0, 40), make(4000, 2.5, 200), np.r_[c, b]) - b[:, 2].sum() / (b[:, 2].sum() + c[:, 2].sum())) < .04
    assert measure(make(4000, 0, 40), make(4000, 2.5, 200), c) < .02
    if sys.argv[1:2] == ["people"] and len(sys.argv) == 4:       # checked people of today: does the count say about 0%?
        f = Path(sys.argv[2])
        ruler, bots, crowd = load(f, "2022-07")[0], load(f, "2026-01")[1], load(f, sys.argv[3])[0]
        print(f"{len(crowd)} people, {crowd[:, 2].sum():.0f} comments, share measured as bots: {measure(ruler, bots, crowd):.2%}, 95% {' to '.join(f'{q:.2%}' for q in interval(ruler, bots, crowd, np.random.default_rng(2)))}")
    elif sys.argv[1:2] == ["scores"] and len(sys.argv) >= 5:
        scores(Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
    elif sys.argv[1:2] == ["count"] and len(sys.argv) == 3:
        count(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["test"] and len(sys.argv) == 3:
        test(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
