"""
Do the lab bots only get caught because of their made-up pauses? The frozen detector on a round of the lab, with everything about time and place hidden,
or only with the text judges changed to "unknown". Results: docs/15, section 20.

Usage: python scripts/lab_without_time.py FOLDER NAME ROUND
"""
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from book_on_lab import numbers
from build_next import ask_book, closeness, groups
from next_detector import lab_accounts
from outside_bots import UNKNOWN
from src.features.habits import habits
from stack_book import words

if len(sys.argv) != 4:
    sys.exit(__doc__)
folder, name, no = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
d, e = joblib.load(folder / f"{name}.joblib"), np.load(folder / "style_labs.npz")
of_lab = dict(zip(e["key"], e["four"][:, :512]))
code = lambda no, k, w, c: hashlib.sha1(json.dumps([no, k, w, [x["body"] for x in c]]).encode()).hexdigest()
rows = [(*r, h) for r in lab_accounts() if r[0] == no and code(*r) in of_lab and (h := habits(r[3]))]
m = np.array([[np.nan if (v := r[4].get(c)) is None else float(v) for c in d["names"]] for r in rows])
m[:, d["names"].index("account age")] = np.nan
k, said = groups(m, d["names"]), ask_book(d["book"], words(np.stack([numbers(r[3]) for r in rows])))
said[k >= 2] = np.nan
near = closeness(np.array([of_lab[code(*r[:4])] for r in rows]), np.array([f"asked {i}" for i in range(len(rows))]), d["known"])
blind = m.copy()
blind[:, [d["names"].index(c) for c in UNKNOWN if c in d["names"]]] = np.nan
line = np.array(d["limits"]["book"][.03])[k]
bot = lambda x: np.mean([q.decision_function(x) for q in d["models"]["book"]], axis=0) > line
ways = {"everything": bot(np.column_stack([m, near, said])), "no time and place": bot(np.column_stack([blind, near, said])),
        "no phrase book": bot(np.column_stack([m, near, said * np.nan])), "no writing style": bot(np.column_stack([m, near * np.nan, said]))}
who = np.array([r[2] for r in rows])
print(f"{name}, round {no}, BOT with its frozen limits\n{'':26s}" + "".join(f"{w:>20s}" for w in ways))
for w in sorted(set(who)):
    print(f"{w:26s}" + "".join(f"{f'{v[who == w].sum()} of {(who == w).sum()}':>20s}" for v in ways.values()) + f"   phrase book, median {np.nanmedian(said[who == w]):.1f}")
