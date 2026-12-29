"""
Markov bots that stitch long pieces of real sentences: at the jumps the long memory of GPT-2 hurts. Plan and results: docs/27, section 7.

Usage: python scripts/memory_jumps.py MODEL FOLDER [ACCOUNTS PER GROUP]
"""
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

import memory_test as M
from lab_old_times import pool
from one_person import read
from surprise import auc, old_sets

NAMES = ("long memory helps", "helps how often", "helps late", "likely, short memory", "hurts by 1", "hurts by 2", "worst tenth", "varies", "helps by 2")


def numbers(full, short, place) -> np.ndarray:
    d = full - short
    return np.array([d.mean(), (d > 0).mean(), d[place >= 20].mean() if (place >= 20).sum() >= 20 else np.nan, short.mean(),
                     (d < -1).mean(), (d < -2).mean(), np.sort(d)[:max(1, len(d) // 10)].mean(), d.std(), (d > 2).mean()])


def chain(follow: dict, order: int, r: random.Random) -> str:
    out, last = [], ("",) * order
    while len(out) < 60 and (w := r.choice(follow[last])):
        out.append(w)
        last = (*last, w)[1:]
    return " ".join(out)


def own_bots() -> dict:
    """{group: {name: comments}}: 90 to teach, 90 for the exam, from different subreddits"""
    by, *_ = pool()
    subs, out = sorted(by), {}
    for role in (0, 1):
        mine = subs[role::2]
        for order in (1, 2, 3):
            for k in range(30):
                r, comments = random.Random(f"jumps {role} {order} {k}"), []
                for s in r.sample(mine, min(4, len(mine))):
                    follow = defaultdict(list)
                    for t in by[s]:
                        w = [""] * order + t.split() + [""]
                        for j in range(len(w) - order):
                            follow[tuple(w[j:j + order])].append(w[j + order])
                    comments += [{"body": chain(follow, order, r)} for _ in range(12)]
                r.shuffle(comments)
                out.setdefault(f"own chain {order}, {('taught', 'exam')[role]}", {})[f"chain{role}{order}{k:02d}"] = comments
    return out


def groups(folder: Path) -> dict:
    from next_detector import half
    sets = old_sets()
    markov = sets.pop("Markov, exam")
    for a, c in markov.items():
        sets.setdefault("Markov, taught" if half(a) == 0 else "Markov, exam", {})[a] = c
    sets["random, exam"], sets["random, taught"] = (dict(list(sets[k].items())[:n]) for k, n in (("random, exam", 700), ("random, taught", 500)))
    sets |= own_bots()
    e = np.load(folder / "exam_next_1_2025-11.npz")
    y, rng = e["y"].astype(bool), np.random.default_rng(1)
    for kind, u in (("November 2025, banned", y), ("November 2025, random", ~y)):
        texts = read("2025-11", [str(a) for a in e["who"][rng.permutation(np.flatnonzero(u))[:1500]]])
        sets[kind] = {a: [{"body": t} for t in c] for a, c in list(texts.items())[:500]}
    return sets


def main(model: str, folder: str, most: int = 10 ** 6) -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    begun, sets = time.time(), groups(Path(folder))
    keys = [(s, a) for s, v in sets.items() for a in list(v)[:most]]
    print(f"{len(keys)} accounts, ready after {time.time() - begun:.0f} s", flush=True)
    file = Path(folder) / f"memory_jumps{'' if most == 10 ** 6 else f'_{most}'}.npz"
    if not file.exists():
        M.numbers, M.NAMES = numbers, NAMES
        ask, rng = M.reader(model), np.random.default_rng(1)
        np.savez(file, key=np.array(["|".join(k) for k in keys]), x=np.array([ask([c["body"][:300] for c in sets[s][a][:M.COMMENTS]], rng) for s, a in keys]))
    z = np.load(file)
    x, s = z["x"], np.array([k.split("|")[0] for k in z["key"]])
    r, teach = s == "random, exam", np.char.endswith(s, "taught") & (s != "GPT-2, taught")
    y = teach & (s != "random, taught")
    found = {}
    for w, cols in (("as in section 2", slice(0, 4)), ("with the jumps", slice(None))):
        weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
        score = np.mean([HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach][:, cols], y[teach], sample_weight=weight).decision_function(x[:, cols]) for q in range(3)], axis=0)
        found[w] = score > np.quantile(score[r], .99)
    print(f"medians: {', '.join(NAMES)}\n{'':28s} accounts | {' | '.join(found)}")
    for g in sorted(set(s)):
        u = s == g
        print(f"{g:28s} {u.sum():8d} | " + " | ".join(f"{f[u].mean():6.1%}" for f in found.values()) + " | " + " ".join(f"{v:6.2f}" for v in np.nanmedian(x[u], axis=0)))
    for g in ("own chain 1, exam", "own chain 2, exam", "own chain 3, exam", "lab: Markov chain", "Markov, exam"):
        print(f"AUC against random, {g}: " + " ".join(f"{auc(np.r_[a, b], np.r_[np.ones(len(a)), np.zeros(len(b))]):.3f}" for k in range(len(NAMES)) for a, b in [(x[(s == g) & ~np.isnan(x[:, k]), k], x[r & ~np.isnan(x[:, k]), k])]))


if __name__ == "__main__":
    n = numbers(np.array([-1., -5.] * 30), np.array([-3., -1.] * 30), np.arange(60))
    assert np.isclose(n[0], -1) and np.isclose(n[5], .5) and np.isclose(n[6], -4)
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:]))
