"""
How many bots are in a crowd, without a verdict on any account: which mixture of people and bots gives the scores of the crowd? Plan and results: docs/10, section 8.

Usage: python scripts/measure_crowd.py test FOLDER NAME      crowds mixed by hand, where the truth is known
       python scripts/measure_crowd.py months FOLDER NAME    July to December 2025
"""
import sys
from pathlib import Path

import numpy as np

MONTHS, OLD, STEPS, DRAWS = [f"2025-{k:02d}" for k in range(7, 13)], "2022-07", 12, 300
SHARES = np.linspace(0, 1, 1001)


def best_share(people: np.ndarray, bots: np.ndarray, crowd: np.ndarray) -> float:
    """scores of one group -> the most likely share of bots in the crowd"""
    edges = np.unique(np.quantile(np.r_[people, bots], np.linspace(0, 1, STEPS + 1)[1:-1]))
    p, q, n = (np.bincount(np.searchsorted(edges, x), minlength=len(edges) + 1).astype(float) for x in (people, bots, crowd))
    p, q = (p + .5) / (p + .5).sum(), (q + .5) / (q + .5).sum()
    return float(SHARES[np.argmax(np.log((1 - SHARES)[:, None] * p + SHARES[:, None] * q) @ n)])


def measure(people, bots, crowd) -> float:
    """each: (scores, groups). The groups are measured apart and added up by their size in the crowd"""
    out = 0.0
    for g in np.unique(crowd[1]):
        part = [s[k == g] for s, k in (people, bots, crowd)]
        if min(len(part[0]), len(part[1])) >= 30:
            out += best_share(*part) * len(part[2]) / len(crowd[0])
    return out


def interval(people, bots, crowd, rng, draws=DRAWS) -> tuple[float, float]:
    again = lambda x: (lambda i: (x[0][i], x[1][i]))(rng.integers(0, len(x[0]), len(x[0])))
    v = [measure(again(people), again(bots), again(crowd)) for _ in range(draws)]
    low, high, here = float(np.quantile(v, .025)), float(np.quantile(v, .975)), measure(people, bots, crowd)
    # a share can't fall below zero, so near zero the redraws are too high. The mirrored interval (basic bootstrap) corrects that, and the wider side of both is taken
    return max(0.0, min(low, 2 * here - high)), max(high, 2 * here - low)


def load(folder: str, name: str, month: str):
    e = np.load(Path(folder) / f"exam_{name}_{month}.npz")
    g = np.minimum(2 * e["other"].astype(int) + e["short"].astype(int), 2)       # ordinary, short, foreign language
    pick = lambda u: (e["scores"][-1][u], g[u])
    y = e["y"].astype(bool)
    return pick(~y), pick(y), e["who"][~y]


def test(folder: str, name: str) -> None:
    people, _, _ = load(folder, name, OLD)
    for text, one, two in (("ruler and crowd with bots of November", "2025-11", "2025-11"), ("ruler with bots of July, crowd with bots of December", "2025-07", "2025-12")):
        print(text)
        mixtures(people, load(folder, name, one)[1], load(folder, name, two)[1], one == two)


def mixtures(people, bots, others, same: bool) -> None:
    rng = np.random.default_rng(2)
    take = lambda x, i: (x[0][i], x[1][i])
    print("truth | mean of 20 mixtures | interval holds the truth | mean width of the interval")
    for truth in (0, .01, .02, .05, .10):
        got, held, width = [], 0, []
        for _ in range(20):
            i, j, o = rng.permutation(len(people[0])), rng.permutation(len(bots[0])), rng.permutation(len(others[0]))
            h, k = len(i) // 2, len(j) // 2
            n = round(h * truth / (1 - truth))
            a, b = take(people, i[h:]), (take(bots, j[k:k + n]) if same else take(others, o[:n]))
            crowd = (np.r_[a[0], b[0]], np.r_[a[1], b[1]])
            ruler = take(people, i[:h]), take(bots, j[:k])
            got.append(measure(*ruler, crowd))
            low, high = interval(*ruler, crowd, rng, 60)
            held += low <= truth <= high
            width.append(high - low)
        print(f"{truth:5.0%} | {np.mean(got):6.2%} (single ones {min(got):.2%} to {max(got):.2%}) | {held} of 20 | {np.mean(width):.2%}", flush=True)


def months(folder: str, name: str) -> None:
    before, _, there = load(folder, name, OLD)
    rng, rulers = np.random.default_rng(1), {m: load(folder, name, m)[1] for m in MONTHS}
    print("hidden bots among accounts with 10 or more comments: lowest to highest value over the bots of six months as rulers [outermost ends of all their 95% intervals]")
    print("month   | crowd | people = July 2022             | people = old accounts of the same month | control: only the old accounts, with the people of July 2022")
    for m in MONTHS:
        crowd, _, who = load(folder, name, m)
        old = np.isin(who, there)
        same, new = (crowd[0][old], crowd[1][old]), (crowd[0][~old], crowd[1][~old])
        cells = []
        for people, what, share in ((before, crowd, 1), (same, new, len(new[0]) / len(who)), (before, same, 1)):      # old accounts are the ruler in the second way, so only the new ones are measured with it
            v = [measure(people, b, what) * share for b in rulers.values()]
            ends = [interval(people, b, what, rng, 60) for b in rulers.values()]
            cells.append(f"{min(v):5.1%} to {max(v):5.1%} [{min(e[0] for e in ends) * share:.1%} to {max(e[1] for e in ends) * share:.1%}]")
        print(f"{m} | {len(who):5d} | " + " | ".join(cells) + f" ({old.sum()} old)", flush=True)


if __name__ == "__main__":
    r = np.random.default_rng(0)
    x, z = r.normal(0, 1, 4000), r.normal(3, 1, 4000)
    assert abs(best_share(x[:2000], z[:2000], np.r_[x[2000:3800], z[2000:2200]]) - .1) < .03 and best_share(x[:2000], z[:2000], x[2000:]) < .02
    if len(sys.argv) != 4 or sys.argv[1] not in ("test", "months"):
        sys.exit(__doc__)
    {"test": test, "months": months}[sys.argv[1]](*sys.argv[2:])
