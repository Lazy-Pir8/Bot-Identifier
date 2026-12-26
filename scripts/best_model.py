"""
Which settings, weights and data give the best learned model? Results: docs/18.
Strict test: whole main subreddits are left out of training, so that no bot factory is on both sides.
Only half A is used, half B stays for the final test. Banned accounts are also counted per place: every
place counts once at most 20 accounts, so that one large factory cannot decide.

Usage: python scripts/best_model.py
"""
import hashlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_months as T
from train_months import A, BAN, LAB, RND, SHORT, SUB, TRAIN, M
from word_analysis import auc

USE = A & (BAN | RND)
PLACE_FOLD = np.array([int(hashlib.sha1(("p" + s).encode()).hexdigest(), 16) % 5 for s in SUB])
SIZE = Counter(SUB[BAN & A])
FACTORY = np.array([SIZE.get(s, 1) for s in SUB], float)
CAPPED = np.where(BAN, np.minimum(1.0, 20 / np.maximum(FACTORY, 1)), 1.0)      # for counting
BASE = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=60, l2_regularization=10.0, early_stopping=False, max_features=0.5)


def scores(settings: dict, seeds: int = 1, down: float = 0.0, random_weight: float = 3.0, lab_weight: float = 3.0, extra: bool = False) -> np.ndarray:
    w = np.where(RND, random_weight, np.where(LAB, lab_weight, 1.0)) * np.where(BAN, np.maximum(FACTORY, 1) ** -down, 1.0)
    w = np.where(BAN, w * (BAN & A).sum() / w[BAN & A].sum(), w)       # the same total weight for banned accounts
    s = np.full(len(M), np.nan)
    for k in range(5):
        tr, te = (USE & (PLACE_FOLD != k)) | LAB, USE & (PLACE_FOLD == k)
        s[te] = np.mean([HistGradientBoostingClassifier(random_state=i, **{**BASE, **settings}).fit(TRAIN[tr], ~RND[tr], sample_weight=w[tr]).decision_function(M[te]) for i in range(seeds)], axis=0)
        if extra:
            fill = np.nan_to_num(TRAIN, nan=-9)
            p = ExtraTreesClassifier(300, min_samples_leaf=5, max_features=0.3, random_state=1, n_jobs=2).fit(fill[tr], ~RND[tr], sample_weight=w[tr]).predict_proba(np.nan_to_num(M[te], nan=-9))[:, 1]
            p = np.clip(p, 1e-3, 1 - 1e-3)
            s[te] = (s[te] + np.log(p / (1 - p))) / 2
    return s


def line(name: str, s: np.ndarray) -> str:
    out = []
    for q in (.01, .02, .03, .05):
        f = s > np.where(SHORT, *(np.quantile(s[USE & RND & p], 1 - q) for p in (SHORT, ~SHORT)))
        b = USE & BAN
        out.append(f"{f[b].mean():.1%} ({np.average(f[b], weights=CAPPED[b]):.1%})")
    return f"  {name:44s} AUC {auc(s[USE & BAN], s[USE & RND]):.4f}   " + "   ".join(out)


TESTS = [("as it is", {}), ("5 seeds averaged", dict(seeds=5)), ("600 trees, rate 0.03", dict(settings=dict(max_iter=600, learning_rate=0.03))), ("600 trees, rate 0.05", dict(settings=dict(max_iter=600))),
         ("1,000 trees, rate 0.03", dict(settings=dict(max_iter=1000, learning_rate=0.03))), ("31 leaves", dict(settings=dict(max_leaf_nodes=31))), ("8 leaves, 600 trees", dict(settings=dict(max_leaf_nodes=8, max_iter=600))),
         ("20 per leaf at least", dict(settings=dict(min_samples_leaf=20))), ("0.25 of the habits per split", dict(settings=dict(max_features=0.25))),
         ("factories count less (root)", dict(down=0.5)), ("factories count once", dict(down=1.0)), ("random weight 1", dict(random_weight=1.0)), ("random weight 7", dict(random_weight=7.0)),
         ("lab weight 1", dict(lab_weight=1.0)), ("lab weight 10", dict(lab_weight=10.0)), ("with extra trees", dict(extra=True))]


def _one(item) -> str:
    name, how = item
    return line(name, scores(how.pop("settings", {}), **how))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    print("Banned found when 1 / 2 / 3 / 5% of random accounts are flagged, places never seen in training. In brackets: at most 20 accounts per place count")
    print("largest places of banned accounts, half A:", SIZE.most_common(8))
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(_one, TESTS):
            print(r, flush=True)
