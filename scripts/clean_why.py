"""
Why are the bots of the clean exam found so rarely? By age, beside the banned accounts of January of the same age. Results: docs/27, section 16.

Usage: python scripts/clean_why.py FOLDER NAME      after scripts/proof.py on "clean"
"""
import sys
from pathlib import Path

import numpy as np

from team import apply


def main(folder: Path, name: str) -> None:
    got = {}
    for m in ("clean", "2026-01"):
        d, h = apply(folder / "best_team.joblib", folder, name, m), np.load(folder / f"hand_rules_{m}.npz")
        at = dict(zip(h["who"], h["x"][:, 0] == 2))
        k = np.array([a in at for a in d["who"]]) & d["y"].astype(bool)
        now = np.array([at[a] for a in d["who"][k]])
        n = dict(zip((c := np.load(folder / f"count_{m}.npz"))["who"], c["n"]))
        got[m] = d["age"][k], d["argus"][k] & now, d["argus"][k] | now, np.array([n.get(a, 0) for a in d["who"][k]])
    (a, s, b, n), (ja, js, jb, jn) = got["clean"], got["2026-01"]
    print(f"median comments: clean {np.median(n):.0f}, ban list of January {np.median(jn):.0f}")
    print("age in days | clean bots, share, almost surely, with maybe | ban list of January, share, almost surely, with maybe")
    edges, mix = [0, 90, 365, 730, 1825, 1e9], [0, 0]
    for lo, hi in zip(edges, edges[1:]):
        u, w = (a >= lo) & (a < hi), (ja >= lo) & (ja < hi)
        if u.any():
            print(f"{lo:5.0f} to {hi:<6.0f} | {u.sum():3d}, {u.mean():.0%}, {s[u].mean():.1%}, {b[u].mean():.1%} | {w.sum():5d}, {w.mean():.0%}, {js[w].mean():.1%}, {jb[w].mean():.1%}")
            mix = [mix[0] + u.mean() * js[w].mean(), mix[1] + u.mean() * jb[w].mean()]
    print(f"age unknown: clean {np.isnan(a).sum()}, January {np.isnan(ja).sum()}")
    print(f"January's ban list, if it were as old as the clean bots: {mix[0]:.1%} almost surely, {mix[1]:.1%} with maybe. Clean bots: {s.mean():.1%} and {b.mean():.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2])
