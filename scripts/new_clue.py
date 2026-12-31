"""
Does a new clue beside Argus's score find more bots than the same clue shuffled? Plan and results: docs/27, section 14.

Usage: python scripts/new_clue.py reader FOLDER         after scripts/reader.py
       python scripts/new_clue.py marks FOLDER          share of comments with a flair, and marked controversial
       python scripts/new_clue.py words FOLDER          behaviour as words; places FOLDER: the marks compared with the place (both after scripts/behaviour_words.py); together FOLDER: reader, words and places
       ... trees at the end: with the first tool, which turned out to do harm; blind: only checks the tool with shuffled clues
       python scripts/new_clue.py mixed FOLDER NAME     reader and behaviour words inside Argus's trees (docs/27, section 16)
       python scripts/new_clue.py teachers FOLDER NAME  Argus without the doubtful accounts among his teachers, against as many random other banned ones left out
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

from argus_reads import MONTHS, P, ROOT, judged, learn_books, part, read, table
from team import fair_limits, limit_of

TEST, SHUFFLES, DATA = ("2025-09", "2025-11"), 5, ROOT / "data" / "external"


def clue(kind: str, folder: Path) -> dict:
    """month -> account -> numbers"""
    if kind == "reader":
        return {m: dict(zip(d["who"], d["v"][:, None])) for m in ("2025-09", "2025-10", "2025-11", "2025-12") for d in [np.load(folder / f"reader_{m}.npz")]}
    if kind in ("words", "places"):
        return {m: dict(zip(d["who"], d["v"])) for m in (*TEST, *(("2025-10", "2025-12") if kind == "words" else ("2025-07", "2025-08"))) for d in [np.load(folder / f"{kind}_{m}.npz")]}
    if kind == "together":
        c = [clue(k, folder) for k in ("reader", "words", "places")]
        wide = [len(next(iter(next(iter(q.values())).values()))) for q in c]
        return {m: {a: np.concatenate([q.get(m, {}).get(a, np.full(w, np.nan)) for q, w in zip(c, wide)]) for a in c[0][m]} for m in c[0]}
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    return {m: {a: np.array(v, float) for a, *v in con.execute("SELECT author, avg((flair IS NOT NULL AND flair::VARCHAR NOT IN ('', 'false'))::INT), avg((controversiality > 0)::INT) FROM read_parquet(?) GROUP BY 1",
            [str(DATA / f"stream_{m}" / "own_kept.parquet")]).fetchall()} for m in ("2025-07", "2025-08", "2025-09", "2025-11")}


def judge(x, y, who, z):
    """(scores of the learned accounts by trees that don't know them, scores of the tested ones by all trees)"""
    p, own, other = part(who), np.empty(len(y)), np.zeros(len(z))
    for k in range(5):
        for r in range(3):
            t = P.trees(r).fit(x[p != k], y[p != k])
            own[p == k] = (own[p == k] if r else 0) + t.decision_function(x[p == k]) / 3
            other += t.decision_function(z) / 15
    return own, other


def judge_line(x, y, who, z):
    """the same with a logistic regression: Argus's score keeps its order, the clue only shifts it. x and z: score, group of the account, clue"""
    from sklearn.linear_model import LogisticRegression
    middle, wide = np.nanmean(x[:, 2:], axis=0), np.nanstd(x[:, 2:], axis=0) + 1e-9

    def ready(q):
        c = np.clip(np.nan_to_num((q[:, 2:] - middle) / wide), -5, 5)
        return np.column_stack([q[:, 0], *[q[:, 1] == k for k in range(1, 6)], c, c ** 2])
    a, b, p, own = ready(x), ready(z), part(who), np.empty(len(y))
    fit = lambda u: LogisticRegression(max_iter=2000).fit(a[u], y[u])
    for k in range(5):
        own[p == k] = fit(p != k).decision_function(a[p == k])
    return own, fit(np.ones(len(y), bool)).decision_function(b)


def flags(v, y, cell, age, tv, tcell, tage):
    return tv > limit_of(tcell, tage, fair_limits(v, y, cell, age))


def report(rows: dict, doubt: set, blind: bool = False) -> None:
    """rows: month -> (names, banned, age, detector before, flags before, flags with the clue, list of flags with the control)"""
    rng, gains, good, real = np.random.default_rng(1), [], [], []
    if blind:           # is the measuring tool harmless? Only shuffled clues, the real one is not shown
        off = {m: (np.mean(fake, axis=0)[y].mean() - old[y].mean(), np.mean(fake, axis=0)[~y].mean() - old[~y].mean()) for m, (_, y, _, _, old, _, fake) in rows.items()}
        print("shuffled clue against Argus alone: " + ", ".join(f"{m} banned {a * 100:+.2f}, random {b * 100:+.2f}" for m, (a, b) in off.items()))
        ok = all(abs(off[m][0]) <= .01 and abs(off[m][1]) <= .003 for m in TEST)
        print("the tool is harmless" if ok else "THE TOOL DOES HARM, no test with it")
        sys.exit(0 if ok else 1)
    for m, (who, y, age, rules, old, new, fake) in rows.items():
        d = np.array([a in doubt for a in who])
        f = np.mean(fake, axis=0)
        for t, u in (("all", np.ones(len(y), bool)), ("over two years", age >= 730), ("without the doubtful", ~(d & y))):
            print(f"{m}, {t}: banned {old[u & y].mean():.1%} before, {new[u & y].mean():.1%} with the clue, {f[u & y].mean():.1%} control | random {old[u & ~y].mean():.2%}, {new[u & ~y].mean():.2%}, {f[u & ~y].mean():.2%}"
                  f" | almost surely {(old & rules)[u & y].mean():.1%} / {(old & rules)[u & ~y].mean():.2%} -> {(new & rules)[u & y].mean():.1%} / {(new & rules)[u & ~y].mean():.2%}"
                  f" | with maybe {(old | rules)[u & y].mean():.1%} / {(old | rules)[u & ~y].mean():.2%} -> {(new | rules)[u & y].mean():.1%} / {(new | rules)[u & ~y].mean():.2%}")
        if m in TEST:
            g = new[y] - f[y]
            gains.append(g)
            real.append(new[y].astype(float) - old[y])
            good.append(g.mean() > 0 and new[~y].mean() - f[~y].mean() <= .003)
    for text, all_ in (("the control", gains), ("Argus alone", real)):
        b = [np.mean([g[rng.integers(0, len(g), len(g))].mean() for g in all_]) for _ in range(2000)]
        mean, low, high = np.mean([g.mean() for g in all_]), *np.quantile(b, [.025, .975])
        good.append(mean >= .02 and low > 0)
        print(f"mean of September and November against {text}: {mean * 100:+.2f} points ({low * 100:+.2f} to {high * 100:+.2f})")
    print("PASSED" if all(good) else "FAILED")


def rules_of(folder, m, who):
    h = np.load(folder / f"hand_rules_{m}.npz")
    at = dict(zip(h["who"], h["x"][:, 0] == 2))
    return np.array([at.get(a, False) for a in who])


def beside(kind: str, folder: Path, judge=judge_line) -> dict:
    c, out = clue(kind, folder), {}
    wide = len(next(iter(next(iter(c.values())).values())))
    for m in c:
        if kind in ("marks", "places") and m not in TEST:
            continue
        d = np.load(folder / f"team_{m}.npz")
        u = np.isin(d["learned month"], [k for k in c if k != m])
        who, month, y, cell, age, v = (d[f"learned {q}"][u] for q in ("who", "month", "y", "cell", "age", "v"))
        tw, ty, tcell, tage, tv = (d[f"tested {q}"] for q in ("who", "y", "cell", "age", "v"))
        none, y, ty = np.full(wide, np.nan), y.astype(bool), ty.astype(bool)
        x, z = np.array([c[k].get(a, none) for k, a in zip(month, who)]), np.array([c[m].get(a, none) for a in tw])
        run = lambda x, z: (lambda s: flags(s[0], y, cell, age, s[1], tcell, tage))(judge(np.column_stack([v, cell, x]), y, who, np.column_stack([tv, tcell, z])))
        fake = []
        for r in range(SHUFFLES):
            g, i = np.random.default_rng(10 + r), np.arange(len(x))
            for k in np.unique(month):
                i[month == k] = g.permutation(i[month == k])
            fake.append(run(x[i], z[g.permutation(len(z))]))
        out[m] = tw, ty, tage, rules_of(folder, m, tw), flags(v, y, cell, age, tv, tcell, tage), run(x, z), fake
        print(m, "done", flush=True)
    return out


def teachers(folder: Path, name: str, doubt: set) -> dict:
    R, out = {m: read(folder, name, m, True) for m in MONTHS}, {}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    for m in TEST:
        rest, d = [k for k in MONTHS if k != m], np.load(folder / f"team_{m}.npz")
        x = {k: table(R[k][1], learn_books([R[q][0] for q in rest if q != k]), names) for k in [*rest, m]}
        X, who, y = (np.concatenate(q) for q in ([x[k] for k in rest], [R[k][1]["who"] for k in rest], [R[k][1]["y"].astype(bool) for k in rest]))
        assert (who == d["learned who"]).all() and (R[m][1]["who"] == d["tested who"]).all()
        cell, age, tcell, tage, p, tw = d["learned cell"], d["learned age"], d["tested cell"], d["tested age"], part(who), d["tested who"]

        def run(stay):
            judges = [[P.trees(r).fit(X[u], y[u]) for r in range(3) if (u := stay & (p != k) & (np.random.default_rng(r).random(len(X)) < .8)).any()] for k in range(5)]
            return flags(judged(judges, X, p), y, cell, age, judged(judges, x[m], part(tw)), tcell, tage)

        bad, fake = np.array([a in doubt for a in who]) & y, []
        for r in range(SHUFFLES):
            i = np.random.default_rng(r).choice(np.flatnonzero(y & ~bad), bad.sum(), replace=False)
            fake.append(run(~np.isin(np.arange(len(y)), i)))
        print(m, bad.sum(), "of", y.sum(), "banned teachers left out", flush=True)
        out[m] = tw, d["tested y"].astype(bool), tage, rules_of(folder, m, tw), flags(d["learned v"], y, cell, age, d["tested v"], tcell, tage), run(~bad), fake
    return out


def mixed(folder: Path, name: str) -> dict:
    """reader and behaviour words inside Argus's own trees, next to all his habits"""
    c = [clue(k, folder) for k in ("reader", "words")]
    months, out = sorted(c[0]), {}
    R = {m: read(folder, name, m, True) for m in MONTHS}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    more = {m: np.array([np.concatenate([q[m][a] for q in c]) for a in R[m][1]["who"]]) for m in months}
    for m in TEST:
        rest, d = [k for k in months if k != m], np.load(folder / f"team_{m}.npz")
        x = {k: table(R[k][1], learn_books([R[q][0] for q in MONTHS if q not in (k, m)]), names) for k in [*rest, m]}
        X, who, y, e = (np.concatenate(q) for q in ([x[k] for k in rest], [R[k][1]["who"] for k in rest], [R[k][1]["y"].astype(bool) for k in rest], [more[k] for k in rest]))
        u = np.isin(d["learned month"], rest)
        assert (who == d["learned who"][u]).all() and (R[m][1]["who"] == d["tested who"]).all()
        cell, age, tcell, tage, p, tw, ty = d["learned cell"][u], d["learned age"][u], d["tested cell"], d["tested age"], part(who), d["tested who"], d["tested y"].astype(bool)

        def run(a, b):
            q, z = np.column_stack([X, a]), np.column_stack([x[m], b])
            judges = [[P.trees(r).fit(q[u], y[u]) for r in range(3) if (u := (p != k) & (np.random.default_rng(r).random(len(q)) < .8)).any()] for k in range(5)]
            return flags(judged(judges, q, p), y, cell, age, judged(judges, z, part(tw)), tcell, tage)

        old, g = run(np.empty((len(y), 0)), np.empty((len(ty), 0))), np.random.default_rng(5)
        for t, s in (("useless", 0), ("weak but true", .5)):
            made = run(g.normal(size=len(y)) + s * y, g.normal(size=len(ty)) + s * ty)
            print(f"{m}, made-up clue, {t}: banned {(made[ty].mean() - old[ty].mean()) * 100:+.2f}, random {(made[~ty].mean() - old[~ty].mean()) * 100:+.2f}", flush=True)
        fake = [run(e[np.random.default_rng(r).permutation(len(e))], more[m][np.random.default_rng(r).permutation(len(ty))]) for r in range(3)]
        out[m] = tw, ty, tage, rules_of(folder, m, tw), old, run(e, more[m]), fake
    return out


if __name__ == "__main__":
    a = sys.argv
    how = a.pop() if a[-1] in ("trees", "blind") else ""
    if not (len(a) == 3 and a[1] in ("reader", "marks", "words", "places", "together") or len(a) == 4 and a[1] in ("teachers", "mixed")):
        sys.exit(__doc__)
    old = {q for q, in duckdb.execute("SELECT DISTINCT author FROM read_parquet(?)", [str(DATA / "stream_2022-07" / "own_kept.parquet")]).fetchall()}
    report(mixed(Path(a[2]), a[3]) if a[1] == "mixed" else teachers(Path(a[2]), a[3], old) if a[1] == "teachers" else beside(a[1], Path(a[2]), judge if how == "trees" else judge_line), old, how == "blind")
