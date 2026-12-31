"""
The last round of ideas, measured on Basanos himself at exactly his own false alarms. Plan and results: docs/27, section 16.

Usage: python scripts/last_clues.py FOLDER NAME      FOLDER with team_, hand_rules_, reader_ and words_MONTH.npz
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression

from argus_reads import MONTHS, P, ROOT, learn_books, part, read, table
from new_clue import TEST, clue, flags

KINDS, DOUBT, SHUFFLES = 6, .05, 3


def rhythm(month: str, who: list) -> dict:
    """account -> 12 shares of gap lengths, daily spike, does a long gap follow a long one, how even the hours are, share at second 0"""
    con, out = duckdb.connect(), {}
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    for a, t in con.execute("SELECT author, list(created_utc::BIGINT ORDER BY created_utc) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1",
                            [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), [str(a) for a in who]]).fetchall():
        t = np.array(t)
        g = np.log10(np.diff(t) + 1.0)
        hours = np.bincount(t // 3600 % 24, minlength=24) / len(t)
        even = -(hours[hours > 0] * np.log(hours[hours > 0])).sum() / np.log(min(24, len(t)))
        follow = np.corrcoef(g[1:], g[:-1])[0, 1] if len(g) > 4 and g[1:].std() > 0 and g[:-1].std() > 0 else np.nan
        d = np.diff(t) / 3600
        out[a] = [*np.histogram(np.clip(g, 0, 5.99), 12, (0, 6))[0] / max(len(g), 1), ((d > 23) & (d < 25)).mean(), follow, even, (t % 60 == 0).mean()]
    return out


def folds(fit, x, y, who, z, zwho):
    """every account judged by a judge that didn't learn from it, in no month"""
    p, q, own, other = part(who), part(zwho), np.empty(len(x)), np.empty(len(z))
    for k in range(5):
        ask = fit(x[p != k], y[p != k])
        own[p == k], other[q == k] = ask(x[p == k]), ask(z[q == k])
    return own, other


def trees(x, y):
    t = [P.trees(r).fit(x, y) for r in range(2)]
    return lambda q: np.mean([k.decision_function(q) for k in t], axis=0)


def filled(x):
    middle = np.nan_to_num(np.nanmedian(x, axis=0))
    wide = np.nan_to_num(np.nanstd(x, axis=0)) + 1e-9
    return lambda q: np.clip((np.where(np.isfinite(q), q, middle) - middle) / wide, -5, 5)


def people(x, y):
    ready = filled(x[~y])
    f = IsolationForest(n_estimators=300, max_samples=2048, random_state=0, n_jobs=4).fit(ready(x[~y]))
    return lambda q: -f.score_samples(ready(q))


def specialists(x, y):
    ready = filled(x)
    kind, bots, asks = KMeans(KINDS, n_init=5, random_state=0).fit_predict(ready(x[y])), np.flatnonzero(y), []
    for k in range(KINDS):
        u = np.concatenate([bots[kind == k], np.flatnonzero(~y)])
        w = np.where(y[u], (~y).sum() / max((kind == k).sum(), 1), 1.0)
        asks.append(P.trees(0).fit(x[u], y[u], sample_weight=w))
    return lambda q: np.max([t.decision_function(q) for t in asks], axis=0)


def together(base, y, zbase, own=None, other=None):
    """one common score; the clue (and its square) beside what both judges say"""
    a, b = (base, zbase) if own is None else (np.column_stack([base, own]), np.column_stack([zbase, other]))
    ready = filled(a)
    wide = lambda q: (lambda c: np.column_stack([c, c ** 2]))(ready(q))
    return LogisticRegression(max_iter=3000).fit(wide(a), y).decision_function(wide(b))


def main(folder: Path, name: str) -> None:
    R = {m: read(folder, name, m, True) for m in MONTHS}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    extra, hand = [clue(k, folder) for k in ("reader", "words")], {}
    for m in MONTHS:
        h = np.load(folder / f"hand_rules_{m}.npz")
        hand[m] = dict(zip(h["who"], h["x"]))
    size = [len(next(iter(c[TEST[0]].values()))) for c in extra]
    more = {m: np.array([np.concatenate([c.get(m, {}).get(a, np.full(n, np.nan)) for c, n in zip(extra, size)]) for a in R[m][1]["who"]]) for m in MONTHS}
    beat = {m: (lambda r: np.array([r.get(a, [np.nan] * 16) for a in R[m][1]["who"]], float))(rhythm(m, R[m][1]["who"])) for m in MONTHS}
    S, B, Y = {}, {}, {}
    for m in TEST:
        rest, d = [k for k in MONTHS if k != m], np.load(folder / f"team_{m}.npz")
        X = {k: table(R[k][1], learn_books([R[q][0] for q in rest if q != k]), names) for k in [*rest, m]}
        x, who, y, e, b = (np.concatenate([t[k] for k in rest]) for t in (X, {k: R[k][1]["who"] for k in rest}, {k: R[k][1]["y"].astype(bool) for k in rest}, more, beat))
        month, tw, ty = np.repeat(rest, [len(X[k]) for k in rest]), d["tested who"], d["tested y"].astype(bool)
        assert (who == d["learned who"]).all() and (month == d["learned month"]).all() and (R[m][1]["who"] == tw).all()
        rules = np.array([hand[k].get(a, [np.nan] * 5) for k, a in zip(month, who)], float)
        trules = np.array([hand[m].get(a, [np.nan] * 5) for a in tw], float)
        ok = np.isfinite(rules[:, 0])                   # half of July was never asked by the detector before
        side = lambda v, cell, r: np.column_stack([v, r[:, 0] == 2, r[:, 0] == 1, r[:, 1:], *[cell == k for k in range(1, 6)]]).astype(float)
        base, tbase = side(d["learned v"], d["learned cell"], rules), side(d["tested v"], d["tested cell"], trules)
        argus = flags(d["learned v"], y, d["learned cell"], d["learned age"], d["tested v"], d["tested cell"], d["tested age"])
        now = trules[:, 0] == 2
        sure, any_ = argus & now, argus | now
        clash = lambda q: np.column_stack([q[:, 0] * q[:, 1], q[:, 0] * q[:, 3]])
        g = np.random.default_rng(3)

        def shuffled(v):
            i = np.arange(len(v))
            for k in rest:
                i[month == k] = g.permutation(i[month == k])
            return v[i]

        score = lambda own=None, other=None: together(base[ok], y[ok], tbase, None if own is None else own[ok], other)
        s = {"J without": score(), "J": score(clash(base), clash(tbase)),
             "useless": np.array([score(g.normal(size=len(y)), g.normal(size=len(ty))) for _ in range(SHUFFLES)]),
             "true": np.array([score(g.normal(size=len(y)) + y, g.normal(size=len(ty)) + ty) for _ in range(SHUFFLES)])}
        made = {"P": folds(people, x, y, who, X[m], tw), "S": folds(specialists, x, y, who, X[m], tw), "R": folds(trees, b, y, who, beat[m], tw),
                "M": folds(trees, np.column_stack([x, e]), y, who, np.column_stack([X[m], more[m]]), tw)}
        p, plain = part(who), d["learned v"]
        bad = np.where(y, plain < np.quantile(plain[y], DOUBT), plain > np.quantile(plain[~y], 1 - DOUBT))

        def without(out):
            q, own, other = part(tw), np.empty(len(y)), np.empty(len(ty))
            for k in range(5):
                ask = trees(x[(p != k) & ~out], y[(p != k) & ~out])
                own[p == k], other[q == k] = ask(x[p == k]), ask(X[m][q == k])
            return own, other
        made["L"] = without(bad)
        fake = {k: [score(shuffled(own), g.permutation(other)) for _ in range(SHUFFLES)] for k, (own, other) in made.items() if k in "PSR"}
        fake["M"] = [score(*folds(trees, np.column_stack([x, shuffled(e)]), y, who, np.column_stack([X[m], g.permutation(more[m])]), tw)) for _ in range(SHUFFLES)]
        fake["L"] = []
        for _ in range(SHUFFLES):
            out = np.zeros(len(y), bool)
            for u in (y, ~y):
                out[g.choice(np.flatnonzero(u), (bad & u).sum(), replace=False)] = True
            fake["L"].append(score(*without(out)))
        for k, v in made.items():
            s[k] = score(*v)
        every, tevery = (np.column_stack([v[i] for v in made.values()]) for i in (0, 1))
        s["Z"] = score(np.column_stack([clash(base), every]), np.column_stack([clash(tbase), tevery]))
        fake["Z"] = [score(np.column_stack([clash(base), shuffled(every)]), np.column_stack([clash(tbase), g.permutation(tevery)])) for _ in range(SHUFFLES)]
        S[m], B[m], Y[m] = s | {k + " shuffled": np.array(v) for k, v in fake.items()}, (sure, any_), ty
        from word_analysis import auc
        print(f"{m}: Basanos almost surely {sure[ty].mean():.1%} / {sure[~ty].mean():.2%}, with maybe {any_[ty].mean():.1%} / {any_[~ty].mean():.2%}. AUC alone: Argus {auc(d['tested v'][ty], d['tested v'][~ty]):.3f}, "
              + ", ".join(f"{k} {auc(v[1][ty], v[1][~ty]):.3f}" for k, v in made.items()), flush=True)

    def found(m, v, line, i, r):
        """banned found if exactly as many random accounts are hit as Basanos hits"""
        rate = B[m][line][r].mean()
        return np.mean([(q[i] > np.quantile(q[r], 1 - rate)).mean() for q in np.atleast_2d(v)])

    def gain(k, against, rng=None):
        out = []
        for m in TEST:
            i, r = np.flatnonzero(Y[m]), np.flatnonzero(~Y[m])
            if rng is not None:
                i, r = rng.choice(i, len(i)), rng.choice(r, len(r))
            out.append(np.mean([found(m, S[m][k], n, i, r) - (B[m][n][i].mean() if against == "Basanos" else found(m, S[m][against], n, i, r)) for n in (0, 1)]))
        return np.array(out)

    def line(k, against):
        rng, g = np.random.default_rng(1), gain(k, against)
        low, high = np.quantile([gain(k, against, rng).mean() for _ in range(1000)], [.005, .995])
        print(f"{k:14s} against {against:11s}: {g.mean() * 100:+.2f} points (99%: {low * 100:+.2f} to {high * 100:+.2f}) | September {g[0] * 100:+.2f}, November {g[1] * 100:+.2f}", flush=True)
        return g.mean(), g.mean() >= .02 and low > 0 and g.min() > 0

    np.savez(folder / "last_clues.npz", **{f"{m} {k}": v for m in TEST for k, v in (S[m] | {"banned": Y[m], "sure": B[m][0], "any": B[m][1]}).items()})
    print("\nTool check with made-up clues")
    a, b = line("useless", "J without")[0], line("true", "J without")[0]
    if not (abs(a) <= .01 and b >= .02):
        sys.exit("THE TOOL IS NOT GOOD ENOUGH, nothing gets read")
    print("the tool works\n")
    line("J without", "Basanos")
    for k in "JPSRMLZ":
        good = [line(k, "Basanos")[1], line(k, "J without")[1], *([] if k == "J" else [line(k, k + " shuffled")[1]])]
        print(f"   {k}: {'PASSED' if all(good) else 'FAILED'}")
    for m in TEST:
        i, r = np.flatnonzero(Y[m]), np.flatnonzero(~Y[m])
        print(f"{m}, banned found, almost surely / with maybe: Basanos {B[m][0][i].mean():.1%} / {B[m][1][i].mean():.1%}, " + ", ".join(f"{k} {found(m, S[m][k], 0, i, r):.1%} / {found(m, S[m][k], 1, i, r):.1%}" for k in ("J without", *"JPSRMLZ")))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2])
