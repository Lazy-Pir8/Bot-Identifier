"""
Chains with a longer memory: more text, own repeats, lost brackets and quotes. Plan and results: docs/27, section 8.

Usage: python scripts/markov_more.py cheap FOLDER          only the signs that need no GPT-2
       python scripts/markov_more.py all MODEL FOLDER      everything
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

import memory_jumps as J
import memory_test as M
from surprise import auc

SIGNS = ("repeats itself", "lost brackets or quotes")
SHOW = ("Markov, exam", "lab: Markov chain", "own chain 1, exam", "own chain 2, exam", "own chain 3, exam", "lab: copies comments", "random, exam")


def signs(texts: list[str]) -> list[float]:
    runs = []
    for t in texts:
        w = re.findall(r"[\w']+", t.lower())
        runs.append({tuple(w[i:i + 5]) for i in range(len(w) - 4)})
    n = Counter(q for r in runs for q in r)
    some = [t for t in texts if any(q in t for q in '()"“”')]
    lost = [t.count("(") != len(re.findall(r"(?<![:;=8xX][-'])(?<![:;=8xX])\)", t)) or t.count('"') % 2 or t.count("“") != t.count("”") for t in some]
    return [sum(v > 1 for v in n.values()) / len(n) if len(n) >= 30 else np.nan, sum(map(bool, lost)) / len(texts)]


def main(model: str | None, folder: Path) -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    keep = lambda s: not s.startswith("November") and not s.startswith("GPT-2") and (not s.startswith("lab") or s in SHOW)
    sets = {s: v for s, v in J.groups(folder).items() if keep(s)}
    keys = [(s, a) for s, v in sets.items() for a in v]
    s = np.array([k[0] for k in keys])
    cheap = np.array([signs([c["body"] for c in sets[g][a][:48]]) for g, a in keys])
    parts = {"own repeats": cheap[:, :1], "lost brackets": cheap[:, 1:]}
    if model:
        file = folder / "markov_more.npz"
        if not file.exists():
            M.numbers, M.NAMES, M.WORDS = J.numbers, J.NAMES, 1600
            ask, rng = M.reader(model), np.random.default_rng(1)
            np.savez(file, key=np.array(["|".join(k) for k in keys]), x=np.array([ask([c["body"][:300] for c in sets[g][a][:48]], rng) for g, a in keys]))
        z = np.load(file)
        assert list(z["key"]) == ["|".join(k) for k in keys]
        parts["more text"] = z["x"]
    r, teach = s == "random, exam", np.char.endswith(s, "taught")
    y = teach & (s != "random, taught")
    for k, t in enumerate(SIGNS):
        print(f"{t}: " + ", ".join(f"{g} {np.nanmedian(cheap[s == g, k]):.3f} (AUC {auc(np.r_[a, b], np.r_[np.ones(len(a)), np.zeros(len(b))]):.3f})" for g in SHOW for a, b in [(cheap[(s == g) & ~np.isnan(cheap[:, k]), k], cheap[r & ~np.isnan(cheap[:, k]), k])]))
    ways = [(t, x) for t, x in parts.items()] + [("both signs", cheap)]
    if model:
        ways += [("more text + brackets", np.column_stack([parts["more text"], cheap[:, 1]])), ("everything", np.column_stack([parts["more text"], cheap]))]
    print(f"{'':24s} | " + " | ".join(SHOW))
    for t, x in ways:
        weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
        v = np.mean([HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach], y[teach], sample_weight=weight).decision_function(x) for q in range(3)], axis=0)
        f = v > np.quantile(v[r], .99)
        print(f"{t:24s} | " + " | ".join(f"{f[s == g].mean():6.1%}" for g in SHOW))


if __name__ == "__main__":
    q = signs(["one two three four five six (seven", "one two three four five done :)", 'he said "yes" (really)'] + ["w%d x y z a b c d e f g h" % i for i in range(37)])
    assert q[0] > 0 and np.isclose(q[1], 1 / 40)
    if sys.argv[1:2] == ["cheap"] and len(sys.argv) == 3:
        main(None, Path(sys.argv[2]))
    elif sys.argv[1:2] == ["all"] and len(sys.argv) == 4:
        main(sys.argv[2], Path(sys.argv[3]))
    else:
        sys.exit(__doc__)
