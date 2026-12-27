"""
Trees, phrase book and network added up: does the third one still help? Results: docs/22, section 6.
The weights come from the watched tenth of half A, the test is half B, like in scripts/text_net.py.

Usage: python scripts/three_together.py FOLDER
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from text_net import MONTHS, load

if len(sys.argv) != 2:
    sys.exit(__doc__)
folder = Path(sys.argv[1])
_, _, author, random, month, a = load(folder)
kept = np.load(folder / "trees.npz")
place = {k: i for i, k in enumerate(kept["key"])}
at = np.array([place.get(f"{x} {m}", -1) for x, m in zip(author, month)])
tree, short = kept["score"][at], kept["short"][at]
book, net = np.load(folder / "scores_book_words.npy"), np.load(folder / "scores_12.npy")
ok = (at >= 0) & np.isfinite(tree)
watched = ok & a & np.array([int(hashlib.sha1(x.encode()).hexdigest(), 16) % 10 == 0 for x in author])
weight = np.ones(len(a))
for m in MONTHS:
    u = watched & (month == m)
    weight[u & random] = (u & ~random).sum() / (u & random).sum()
ways = {"trees": tree}
for name, x in (("trees + network", (tree, net)), ("trees + book", (tree, book)), ("all three", (tree, book, net))):
    x = np.column_stack(x)
    add = LogisticRegression().fit(x[watched], ~random[watched], sample_weight=weight[watched])
    ways[name] = add.decision_function(x)
    print(f"{name}: weights " + " / ".join(f"{w:.2f}" for w in add.coef_[0]))
test = ok & ~a
found = lambda s, b, r: float((s[b] > np.quantile(s[r], .97)).mean())
sets = {**{m: month == m for m in MONTHS}, "short comments": short}
sets = {k: (np.flatnonzero(test & u & ~random), np.flatnonzero(test & u & random)) for k, u in sets.items()}
print("\nbanned accounts of half B found at 3% of random ones: " + " / ".join(sets) + " / mean of the months")
for name, s in ways.items():
    f = [found(s, *x) for x in sets.values()]
    print(f"  {name:16s} " + " / ".join(f"{x:.1%}" for x in f) + f" / {np.mean(f[:3]):.1%}")
rng, (_, who) = np.random.default_rng(1), np.unique(author, return_inverse=True)
draws = {k: [] for k in ("trees", "trees + book")}
for _ in range(1000):
    times = rng.multinomial(who.max() + 1, np.full(who.max() + 1, 1 / (who.max() + 1)))[who]
    drawn = [(np.repeat(b, times[b]), np.repeat(r, times[r])) for b, r in list(sets.values())[:3]]
    mean = {k: np.mean([found(ways[k], *x) for x in drawn]) for k in (*draws, "all three")}
    for k in draws:
        draws[k].append(mean["all three"] - mean[k])
for k, d in draws.items():
    print(f"all three minus {k}: 95% interval {np.quantile(d, .025):+.1%} to {np.quantile(d, .975):+.1%}")
