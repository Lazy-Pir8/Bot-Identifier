"""
Two judges: the trees alone, and the trees with the phrase book inside. One of them is enough, with stricter limits, so that together
they flag 3% of the random accounts as well. Results: docs/22, section 11.

Usage: python scripts/two_judges.py FOLDER       after scripts/stack_book.py FOLDER learn, also with claude and gemini
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def main(folder: Path) -> None:
    import train_months as T
    from book_on_lab import lab
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import ROUNDS
    late = [(no, w, h["median length"] < SHORT) for no in ROUNDS for _, w, c in lab(no) if (h := habits(c))]
    for name in ("stack_learn", "stack_learn_without_claude", "stack_learn_without_gemini"):
        kept = np.load(folder / f"{name}.npz")
        at, n = kept["at"], len(kept["at"])
        if int(kept["late"]) != len(late):
            sys.exit("the lab accounts do not fit")
        month, b, y = T.MONTH[at], T.B[at], ~T.RND[at]
        short = np.append(T.SHORT[at], [s for *_, s in late])
        one, two = kept["trees"], kept["mixed"]

        def judge(r):
            """who is flagged by either, with the same share q for both, chosen so that 3% of the random accounts r are"""
            f = np.zeros(len(one), bool)
            for g in (short, ~short):
                i = np.flatnonzero(r & g[:n])
                a, z = 0.0, 0.03
                for _ in range(20):
                    q = (a + z) / 2
                    x = (one > np.quantile(one[i], 1 - q)) | (two > np.quantile(two[i], 1 - q))
                    a, z = (q, z) if x[i].mean() < 0.03 else (a, q)
                f |= g & x
            return f

        def single(s, r):
            return s > np.where(short, np.quantile(s[:n][r & short[:n]], .97), np.quantile(s[:n][r & ~short[:n]], .97))
        r = b & ~y
        group = np.array([f"{w}" if no == 4 else "" for no, w, _ in late])
        print(f"\n{name}\n{'':16s} banned Oct / Nov / Dec / mean, random   | round 4: " + " / ".join(sorted(set(group) - {""})))
        for k, f in (("trees", single(one, r)), ("book inside", single(two, r)), ("either", judge(r))):
            m = [f[:n][b & y & (month == x)].mean() for x in sorted(set(month) - {"lab"})]
            print(f"{k:16s} " + " / ".join(f"{x:.1%}" for x in (*m, np.mean(m))) + f", {f[:n][r].mean():.1%}   | " + " / ".join(str(f[n:][group == g].sum()) for g in sorted(set(group) - {""})))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
