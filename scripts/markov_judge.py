"""
The Markov judge: freezes the judge of scripts/memory_jumps.py, measures it beside the rest of the old-times team, and looks at whom it flags in November 2025. Results: docs/27, section 7.

Usage: python scripts/markov_judge.py FOLDER [show]      show: also a few short pieces of the flagged accounts of November, only on the own screen
"""
import hashlib
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from old_team import text_judge

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
folder = Path(sys.argv[1])
z = np.load(folder / "memory_jumps.npz")
x, s, who = z["x"], np.array([k.split("|")[0] for k in z["key"]]), np.array([k.split("|", 1)[1] for k in z["key"]])
r, teach = s == "random, exam", np.char.endswith(s, "taught") & (s != "GPT-2, taught")
y = teach & (s != "random, taught")
file = folder / "markov_judge.joblib"
if not file.exists():
    weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
    judges = [HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach], y[teach], sample_weight=weight) for q in range(3)]
    joblib.dump({"judges": judges, "limit": float(np.quantile(np.mean([j.decision_function(x) for j in judges], axis=0)[r], .99))}, file, compress=3)
d = joblib.load(file)
hit = np.mean([j.decision_function(x) for j in d["judges"]], axis=0) > d["limit"]
print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")
_, line, s2, who2, score = text_judge(folder)
text = dict(zip(who2, score > line))
h = np.load(folder / "hand_rules_2022-07.npz")
now = {a: v == 2 for a, v, b in zip(h["who"], h["x"][:, 0], h["y"]) if not b}
i = [k for k in np.flatnonzero(r) if who[k] in text and who[k] in now and s2[list(who2).index(who[k])] == "random, exam"]
a, b, c = (np.array(v) for v in ([now[who[k]] for k in i], [text[who[k]] for k in i], hit[i]))
print(f"{len(i)} random accounts of July 2022 judged by all three: detector before {a.mean():.1%}, text judge {b.mean():.1%}, Markov judge {c.mean():.1%}, at least one {(a | b | c).mean():.1%} (without the Markov judge {(a | b).mean():.1%})")
n = s == "November 2025, random"
rng = np.random.default_rng(1)
q = [hit[n][rng.integers(0, n.sum(), n.sum())].mean() for _ in range(2000)]
print(f"November 2025, random: {hit[n].mean():.1%} (95% interval {np.quantile(q, .025):.1%} to {np.quantile(q, .975):.1%})")
real = (x[:, 0] < .4) & (x[:, 4] > .12)
for g in ("Markov, exam", "own chain 2, exam", "random, exam", "November 2025, random", "November 2025, banned"):
    print(f"  long memory helps by less than 0.4 and hurts often: {g} {real[s == g].sum()} of {(s == g).sum()}")
if sys.argv[2:] == ["show"]:
    from one_person import read
    t = read("2025-11", list(who[n & hit]))
    for k in np.flatnonzero(n & hit):
        print(f"helps {x[k, 0]:.2f}, hurts {x[k, 4]:.2f}, short {x[k, 3]:.2f} |", " / ".join(v[:45].replace("\n", " ") for v in t[who[k]][:4]))
