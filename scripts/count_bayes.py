"""
The count of scripts/count_comments.py with a sharper statistic: a Bayesian mixture with uncertain rulers. Plan and results: docs/10, section 12.

Usage: python scripts/count_bayes.py practice FOLDER      crowds mixed by hand, seeds for tuning
       python scripts/count_bayes.py exam FOLDER          once: new crowds, beside the old method
       python scripts/count_bayes.py count FOLDER         all real months
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from count_comments import LEAST, MONTHS, SIZES, STEPS, interval, load, measure

CUSHION = float(os.environ.get('CUSHION', .5))        # accounts in every box before anybody is counted. Chosen on the practice crowds, like the next line
PULL, COMMON, CHAINS, ROUNDS = float(os.environ.get('PULL', 0)), float(os.environ.get('COMMON', 30)), 200, 200        # how hard a group's ruler is pulled to the ruler of all, a group's share to the common share
GRID = ((np.arange(60) + .5) / 60) ** 2                # finer where shares are small, and weighted so that every share is equally likely before
WEIGHT = np.log(np.sqrt(GRID))


def dirichlet(rng, a):
    g = np.maximum(rng.standard_gamma(a), 1e-300)
    return g / g.sum(-1, keepdims=True)


def guesses(people, bots, crowd, rng, chains: int = CHAINS, rounds: int = ROUNDS, accounts: bool = False) -> np.ndarray:
    """rows of (score, detector before, comments, other language) -> one possible share of the comments from each chain"""
    from scipy.special import betaln
    group = lambda x: 2 * np.searchsorted(SIZES, x[:, 2], side="right") + x[:, 3].astype(int)
    gs = [group(x) for x in (people, bots, crowd)]
    P, Q, N, where = [], [], [], []
    for k in np.unique(gs[2]):
        a, b = (x[g == k] if (g == k).sum() >= LEAST else x for x, g in zip((people, bots), gs))
        edges = np.unique(np.quantile(np.r_[a[:, 0], b[:, 0]], np.linspace(0, 1, STEPS + 1)[1:-1]))
        box = lambda x: 2 * np.searchsorted(edges, x[:, 0]) + x[:, 1].astype(int)
        count = lambda x: np.bincount(box(x), minlength=2 * STEPS).astype(float)
        used = np.arange(2 * STEPS) < 2 * len(edges) + 2
        for out, own, whole in ((P, a, people), (Q, b, bots)):
            w = (count(whole) + .5) * used
            out.append(count(own) + PULL * w / w.sum() + CUSHION * used + 1e-9)
        c = crowd[gs[2] == k]
        N.append(count(c)), where.append((box(c), np.ones(len(c)) if accounts else c[:, 2]))
    P, Q, N = np.array(P), np.array(Q), np.array(N, int)
    share, p, q = rng.beta(1, 9, (chains, len(N))), dirichlet(rng, np.repeat(P[None], chains, 0)), dirichlet(rng, np.repeat(Q[None], chains, 0))
    for step in range(rounds):
        u, v = share[..., None] * q, (1 - share[..., None]) * p
        z = rng.binomial(N, u / (u + v))
        if step % 4 == 0:
            fit = WEIGHT[:, None] + (betaln(COMMON * GRID[:, None, None] + z.sum(-1), COMMON * (1 - GRID[:, None, None]) + (N - z).sum(-1)) - betaln(COMMON * GRID, COMMON * (1 - GRID))[:, None, None]).sum(-1)
            fit = np.cumsum(np.exp(fit - fit.max(0)), 0)
            common = GRID[(fit < rng.random(chains) * fit[-1]).sum(0)][:, None]
        share = np.clip(rng.beta(COMMON * common + z.sum(-1), COMMON * (1 - common) + (N - z).sum(-1)), 1e-12, 1 - 1e-12)
        p, q = dirichlet(rng, P + N - z), dirichlet(rng, Q + z)
    got, total = np.zeros(chains), 0.0
    for k, (box, size) in enumerate(where):
        total += size.sum()
        for b in np.unique(box):           # which accounts of a box are the bots: any of them
            s = size[box == b]
            order = np.argsort(rng.random((chains, len(s))), 1)
            got += np.where(np.arange(len(s)) < z[:, k, b][:, None], s[order], 0).sum(1)
    return got / total


def shortest(v, hold: float = .95) -> tuple[float, float]:
    v = np.sort(v)
    n = int(np.ceil(hold * len(v)))
    i = np.argmin(v[n - 1:] - v[:len(v) - n + 1])
    return (0.0 if v[i] < .001 else float(v[i])), float(v[i + n - 1])


def mixture(job) -> list:
    folder, t, seed, other, old = job
    rng = np.random.default_rng([seed, int(t * 1000), other])
    people, now = load(folder, "2022-07")[0], load(folder, "2026-01")
    bots, ruler = now[1], None
    if other:       # nobody is in the ruler and in the crowd
        then = load(folder, "2025-11")
        bots, ruler = bots[~np.isin(now[3], then[3])], then[1]
    i, j = rng.permutation(len(people)), rng.permutation(len(bots))
    h, k = len(i) // 2, 0 if other else len(j) // 2
    a, b = people[i[h:]], bots[j[k:k + round((len(i) - h) * t / (1 - t))]]
    crowd, r = np.r_[a, b], (people[i[:h]], ruler if other else bots[j[:k]])
    v = guesses(*r, crowd, rng)
    return [b[:, 2].sum() / crowd[:, 2].sum(), np.median(v), *shortest(v), *((measure(*r, crowd), *interval(*r, crowd, rng, 60)) if old else (np.nan,) * 3)]


def table(folder: Path, seeds, other: int, old: bool) -> tuple[list, list]:
    print(("ruler of November, bots of January" if other else "bots of January in ruler and crowd") + "\nbots among the accounts | true share, mean | measured, mean (lowest to highest) | holds the truth | width"
          + (" || old method: measured | holds the truth | width" if old else ""), flush=True)
    rows = []
    with ProcessPoolExecutor(4) as pool:
        for t in (0, .01, .02, .05, .10):
            q = np.array(list(pool.map(mixture, [(folder, t, s, other, old) for s in seeds])))
            held = lambda a: int(((q[:, a] <= q[:, 0]) & (q[:, 0] <= q[:, a + 1])).sum())
            rows.append((t, q[:, 1].mean() - q[:, 0].mean(), held(2), (q[:, 3] - q[:, 2]).mean(), (q[:, 6] - q[:, 5]).mean()))
            print(f"{t:4.0%} | {q[:, 0].mean():6.2%} | {q[:, 1].mean():6.2%} ({q[:, 1].min():.2%} to {q[:, 1].max():.2%}) | {held(2)} of {len(q)} | {rows[-1][3]:.2%}"
                  + (f" || {q[:, 4].mean():.2%} | {held(5)} of {len(q)} | {rows[-1][4]:.2%}" if old else ""), flush=True)
    return rows


def exam(folder: Path) -> None:
    a = table(folder, range(1000, 1040), 0, True)
    b = table(folder, range(1000, 1040), 1, False)
    rules = (("1. at most 1 point beside the truth (1.5 at 10%)", all(abs(d) <= (.015 if t == .10 else .01) for t, d, *_ in a)), ("2. holds the truth in at least 36 of 40", all(r[2] >= 36 for r in a)),
             ("3. at least a quarter narrower", np.mean([r[3] for r in a]) <= .75 * np.mean([r[4] for r in a])), ("4. wrong month as ruler: at least 34 of 40", all(r[2] >= 34 for r in b)))
    for t, ok in rules:
        print(f"{'PASSED' if ok else 'FAILED'}  {t}")
    print("THE NEW METHOD MAY BE USED" if all(ok for _, ok in rules) else "THE OLD METHOD STAYS")


def one(job) -> list:
    """all months once, accounts redrawn with all their months: a few guesses of each month"""
    folder, seed, kind = job
    rng = np.random.default_rng([7, seed])
    again = lambda x: x[rng.integers(0, len(x), len(x))]
    data, people, sure = {m: load(folder, m) for m in MONTHS}, again(load(folder, "2022-07")[0]), again(load(folder, "clean")[1])

    def drawn(side):
        names, at = np.unique(np.concatenate([q[side + 2] for q in data.values()]), return_inverse=True)
        times = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names))
        return dict(zip(data, (np.repeat(q[side], times[i], axis=0) for q, i in zip(data.values(), np.split(at, np.cumsum([len(q[side + 2]) for q in data.values()])[:-1])))))
    crowd, bots = drawn(0), drawn(1)
    return np.array([guesses(people, sure if kind == "confirmed" else bots[m], crowd[m], rng, 10, 200, kind == "accounts") for m in MONTHS]).T


def count(folder: Path) -> None:
    say = lambda v: f"{np.median(v):.2%} ({' to '.join(f'{q:.2%}' for q in shortest(v))})"
    with ProcessPoolExecutor(4) as pool:
        for kind in ("comments", "accounts", "confirmed"):
            v = np.concatenate(list(pool.map(one, [(folder, s, kind) for s in range(200)], chunksize=5)))
            print(f"{kind}: mean of the months {say(v.mean(1))} | without June {say(v[:, 1:].mean(1))} | " + ", ".join(f"{m} {say(v[:, i])}" for i, m in enumerate(MONTHS)), flush=True)


if __name__ == "__main__":
    r = np.random.default_rng(0)
    make = lambda n, at, busy: np.column_stack([r.normal(at, 1, n), r.random(n) < (.6 if at else .03), 10 + r.exponential(busy, n), np.zeros(n)])
    c, b = make(3000, 0, 40), make(150, 2.5, 200)
    low, high = shortest(guesses(make(2000, 0, 40), make(2000, 2.5, 200), np.r_[c, b], r, 100, 100))
    assert low - .03 < b[:, 2].sum() / (b[:, 2].sum() + c[:, 2].sum()) < high + .03 and high - low < .1
    assert np.median(guesses(make(2000, 0, 40), make(2000, 2.5, 200), c, r, 100, 100)) < .02
    if len(sys.argv) != 3 or sys.argv[1] not in ("practice", "exam", "count"):
        sys.exit(__doc__)
    f = Path(sys.argv[2])
    {"practice": lambda f: table(f, range(300, 320), 0, False), "exam": exam, "count": count}[sys.argv[1]](f)
