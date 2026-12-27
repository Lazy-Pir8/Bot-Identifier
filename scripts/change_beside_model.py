"""
The signal for a sudden change (scripts/sudden_change.py) beside the trees with the phrase book inside (scripts/stack_book.py):
which accounts does it add, and how many real people does it cost? Results: docs/22, section 9.

Usage: python scripts/change_beside_model.py FOLDER       after scripts/stack_book.py FOLDER
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from stack_book import ROUNDS
from sudden_change import everybody, lab, one


def main(folder: Path) -> None:
    import train_months as T
    from src.features.habits import habits
    from src.models.learned import SHORT
    kept = np.load(folder / "stack.npz")
    at, late, score = kept["at"], int(kept["late"]), kept["mixed"]
    n = len(at)
    b, y, short = T.B[at], ~T.RND[at], T.SHORT[at]
    limit = {q: [np.quantile(score[:n][b & ~y & (short == s)], 1 - q) for s in (False, True)] for q in (.02, .025, .03)}
    place = {f"{a} {m}": i for i, (a, m) in enumerate(zip(T.AUTHOR[at], T.MONTH[at]))}
    # the same order as in stack_book.py
    bots = [(r, k, w, c, h) for r in ROUNDS for k, w, _, c in lab(r) if (h := habits(c))]
    if len(bots) != late:
        sys.exit("the lab accounts do not fit")
    real = [(r, place[f"{r[2]} 2025-12"]) for r in everybody() if f"{r[2]} 2025-12" in place]
    with ProcessPoolExecutor(4) as pool:
        change = np.array([x[3] for x in pool.map(one, [(k, w, "", c) for _, k, w, c, _ in bots] + [r for r, _ in real], chunksize=20)])
    change = np.nan_to_num(change, nan=-9)
    s = np.concatenate([score[n:], score[[i for _, i in real]]])
    sh = np.concatenate([[h["median length"] < SHORT for *_, h in bots], short[[i for _, i in real]]]).astype(int)
    group = np.array([f"round {r}, real people and banned" if w.startswith("real") else f"round {r}, {'bought' if k.startswith('bought') else 'other'} bots" for r, k, w, _, _ in bots]
                     + [f"December, {r[1]}" for r, _ in real])
    names = sorted(set(group))
    print("over the limit: " + " / ".join(f"{g} ({(group == g).sum()})" for g in names))
    for q, change_limit in ((.03, 99), (.03, 5), (.03, 7), (.025, 6), (.025, 7), (.02, 5), (.02, 6)):
        f = (s > np.array(limit[q])[sh]) | (change > change_limit)
        print(f"  model at {q:.1%}, change over {change_limit:2d}: " + " / ".join(f"{f[group == g].mean():.1%}" for g in names))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
