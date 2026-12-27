"""
How much of a result is luck of the training, and does the average of several models do better than one? Results: docs/23, section 7.
The same training data and the same settings every time, only the random number that starts the training differs. Trained on half A, the bots of
rounds 1 to 3 of the lab (without the kinds that never train); tested on half B and round 4.

Usage: python scripts/many_trees.py [HOW MANY]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    file, seed = job
    d = np.load(file)
    return HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(d["learn"], d["y"], sample_weight=d["w"]).decision_function(d["ask"])


def main(many: int) -> None:
    import tempfile

    import train_months as T
    from book_on_lab import lab
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("other months are in the training data now")
    late = [(no, k, w, h) for no in (2, 3, 4) for k, w, c in lab(no) if (h := habits(c))]
    late_m = np.array([[float(h.get(c, np.nan)) for c in T.NAMES] for *_, h in late])
    rng, late_learn, often = np.random.default_rng(2), late_m.copy(), list(T.OFTEN_MISSING)
    late_learn[:, often] = T.TRAIN[rng.choice(np.flatnonzero(T.A & T.RND), len(late))][:, often]
    old = np.flatnonzero(T.A & (T.BAN | T.RND) | T.LAB)
    new = [i for i, (no, k, w, _) in enumerate(late) if no < 4 and not w.startswith("real") and k not in NEVER_TRAIN]
    b = np.flatnonzero(T.B & (T.BAN | T.RND))
    y, mon, n = ~T.RND[b], T.MONTH[b], len(b)
    short = np.append(T.SHORT[b], late_m[:, T.NAMES.index("median length")] < SHORT)
    bots = np.array([no == 4 and not w.startswith("real") for no, _, w, _ in late])
    _, who = np.unique(T.AUTHOR[b], return_inverse=True)

    def result(s, times=None):
        t = np.ones(n, int) if times is None else times[who]
        out = np.zeros(len(s), bool)
        for g in (False, True):
            i = np.flatnonzero(~y & (short[:n] == g))
            out |= (short == g) & (s > np.quantile(np.repeat(s[i], t[i]), .97))
        return [np.average(out[:n][y & (mon == m)], weights=t[y & (mon == m)]) for m in MONTHS], out[n:][bots].sum()

    with tempfile.TemporaryDirectory() as d:
        file = d + "/data.npz"
        np.savez(file, learn=np.vstack([T.TRAIN[old], late_learn[new]]), y=np.append(~T.RND[old], np.ones(len(new), bool)),
                 w=np.append(T.WEIGHT[old], np.full(len(new), T.LAB_WEIGHT)), ask=np.vstack([T.M[b], late_m]))
        with ProcessPoolExecutor(2) as pool:
            scores = np.array(list(pool.map(fit, [(file, s) for s in range(1, many + 1)])))
    print("banned found in half B, 3% of random accounts flagged (short writers apart): " + " / ".join(MONTHS) + f" / mean | round 4 of {bots.sum()}")
    line = lambda name, s: (lambda m, r: print(f"{name:20s} " + " / ".join(f"{x:.1%}" for x in m) + f" / {np.mean(m):.1%} | {r}") or np.mean(m))(*result(s))
    single = [line(f"model {i}", s) for i, s in enumerate(scores, 1)]
    print(f"single models: mean {np.mean(single):.2%}, from {min(single):.2%} to {max(single):.2%}")
    for k in sorted({2, 4, many}):
        line(f"average of {k}", scores[:k].mean(0))
    rng, d = np.random.default_rng(1), []
    for _ in range(300):
        t = np.bincount(rng.integers(0, who.max() + 1, who.max() + 1), minlength=who.max() + 1)
        d.append(np.mean(result(scores.mean(0), t)[0]) - np.mean([np.mean(result(s, t)[0]) for s in scores]))
    print(f"average of {many} minus a usual single model: 95% interval {np.quantile(d, .025):+.2%} to {np.quantile(d, .975):+.2%}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
