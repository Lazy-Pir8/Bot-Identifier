"""
The team for the times before ChatGPT: the detector of now beside the judge for old text bots (surprise and memory of GPT-2). Results: docs/27.

Usage: python scripts/old_team.py FOLDER      after scripts/memory_test.py, scripts/surprise.py old and scripts/ask_hand_rules.py for 2022-07
"""
import sys
from pathlib import Path

import numpy as np


def text_judge(folder: Path):
    """(judges, limit, groups, names, scores): taught by half of the real GPT-2 and Markov bots and random accounts of July 2022, flags 1% of the others"""
    from sklearn.ensemble import HistGradientBoostingClassifier
    z, e = np.load(folder / "memory_old.npz"), np.load(folder / "surprise_old.npz")
    cut = lambda k: k.split("|", 1)[1]
    other = {cut(k): v for k, v in zip(e["key"], e["x"])}
    x = np.column_stack([z["x"], [other[cut(k)] for k in z["key"]]])
    s, who = np.array([k.split("|")[0] for k in z["key"]]), np.array([cut(k) for k in z["key"]])
    teach = np.char.endswith(s, "taught")
    y = teach & (s != "random, taught")
    weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
    judges = [HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach], y[teach], sample_weight=weight) for q in range(3)]
    score = np.mean([j.decision_function(x) for j in judges], axis=0)
    return judges, float(np.quantile(score[s == "random, exam"], .99)), s, who, score


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    _, line, s, who, score = text_judge(folder)
    hit, h = score > line, np.load(folder / "hand_rules_2022-07.npz")
    at = {a: v == 2 for a, v, b in zip(h["who"], h["x"][:, 0], h["y"]) if not b}
    print("exam: " + ", ".join(f"{g} {hit[s == g].mean():.1%} of {(s == g).sum()}" for g in ("GPT-2, exam", "Markov, exam")))
    i = np.array([k for k in np.flatnonzero(s == "random, exam") if who[k] in at])
    now, text = np.array([at[who[k]] for k in i]), hit[i]
    print(f"random accounts of July 2022 that both judged: {len(i)} | detector of now {now.mean():.1%}, text judge {text.mean():.1%}, at least one {(now | text).mean():.1%}, both {(now & text).mean():.1%}")
