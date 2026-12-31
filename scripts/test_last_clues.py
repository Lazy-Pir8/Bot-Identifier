"""
Is the ruler of scripts/last_clues.py blind, or is a weak clue simply worth little? Only made-up clues, whose best possible use is known exactly. Results: docs/27, section 16.

Usage: python scripts/test_last_clues.py FOLDER
"""
import sys
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression

from argus_reads import MONTHS
from last_clues import TEST, together
from new_clue import flags


def main(folder: Path) -> None:
    hand = {m: dict(zip((h := np.load(folder / f"hand_rules_{m}.npz"))["who"], h["x"])) for m in MONTHS}
    out = {}
    for m in TEST:
        d = np.load(folder / f"team_{m}.npz")
        y, ty = d["learned y"].astype(bool), d["tested y"].astype(bool)
        none = [np.nan] * 5
        rules = np.array([hand[k].get(a, none) for k, a in zip(d["learned month"], d["learned who"])], float)
        trules = np.array([hand[m].get(a, none) for a in d["tested who"]], float)
        ok = np.isfinite(rules[:, 0])
        side = lambda v, cell, r: np.column_stack([v, r[:, 0] == 2, r[:, 0] == 1, r[:, 1:], *[cell == k for k in range(1, 6)]]).astype(float)
        a, b = side(d["learned v"], d["learned cell"], rules)[ok], side(d["tested v"], d["tested cell"], trules)
        y = y[ok]
        argus, now = flags(d["learned v"], d["learned y"].astype(bool), d["learned cell"], d["learned age"], d["tested v"], d["tested cell"], d["tested age"]), trules[:, 0] == 2
        rates = [(argus & now)[~ty].mean(), (argus | now)[~ty].mean()]
        found = lambda s: np.array([(s[ty] > np.quantile(s[~ty], 1 - r)).mean() for r in rates]) * 100
        old = together(a, y, b)
        p = np.clip(IsotonicRegression(out_of_bounds="clip").fit(old, ty).predict(old), .001, .999)        # how sure the old score really is, for the best possible use
        for size in (0, .5, 1, 1.5):
            tool, best = [], []
            for seed in range(8):
                g = np.random.default_rng(seed)
                c, tc = g.normal(size=len(y)) + size * y, g.normal(size=len(ty)) + size * ty
                tool.append(found(together(a, y, b, c, tc)) - found(old))
                best.append(found(np.log(p / (1 - p)) + size * tc + 1e-6 * old) - found(old))
            out.setdefault(size, []).append([np.mean(tool, 0), np.mean(best, 0)])
    print("made-up clue (distance bots to people, in standard deviations) | tool: almost surely, with maybe, mean | best possible: almost surely, with maybe, mean")
    for size, v in out.items():
        t, b = np.mean(v, axis=0)
        print(f"{size:3} | {t[0]:+.2f} {t[1]:+.2f} {t.mean():+.2f} | {b[0]:+.2f} {b[1]:+.2f} {b.mean():+.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
