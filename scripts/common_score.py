"""
One common score of both judges instead of "both / one of them", as strict as Basanos in every single crowd. Plan and results: docs/27, section 16.

Usage: python scripts/common_score.py FOLDER      FOLDER with team_MONTH.npz and hand_rules_MONTH.npz; short at the end: without the intervals
"""
import sys
from pathlib import Path

import numpy as np

from argus_reads import MONTHS, part
from last_clues import together
from team import NEW, fair_limits, limit_of

REAL = ((.012, .02), (.058, .07))      # share of all random accounts, most of a protected crowd


def as_strict(v, flag, crowd, r):
    """flags by the score v that hit exactly as many random accounts (r) in every crowd as flag does"""
    out = np.zeros(len(v), bool)
    for c in np.unique(crowd):
        u = crowd == c
        k = int((flag & r & u).sum())
        s = np.sort(v[r & u])[::-1]
        out[u] = v[u] > (s[k] if k < len(s) else -np.inf)      # a crowd without any person has no limit to compare
        if not len(s):
            out[u] = flag[u]
    return out


def carried(own, flag, crowd, r, v, vcrowd):
    """limits that hit people (r) of each crowd as often as flag did in the learned months, used on the scores v of a new month"""
    line = {c: np.quantile(own[u], 1 - flag[u].mean()) if (u := r & (crowd == c)).sum() >= 30 else np.inf for c in range(12)}
    return v > np.array([line[c] for c in vcrowd])


def main(folder: Path) -> None:
    hand = {m: dict(zip((h := np.load(folder / f"hand_rules_{m}.npz"))["who"], h["x"])) for m in MONTHS}
    keep, life, g = {}, {}, np.random.default_rng(3)
    for m in MONTHS:
        d, none = np.load(folder / f"team_{m}.npz"), [np.nan] * 5
        a, b = ({k: d[f"{t} {k}"] for k in ("who", "month", "y", "cell", "age", "v")} for t in ("learned", "tested"))
        for q in (a, b):
            q["x"] = np.array([hand[k].get(w, none) for k, w in zip(q["month"], q["who"])], float)
            ok = np.isfinite(q["x"][:, 0])
            for k in q:
                q[k] = q[k][ok]
            q["y"] = q["y"].astype(bool)
        side = lambda q, x: np.column_stack([q["v"], x[:, 0] == 2, x[:, 0] == 1, x[:, 1:], *[q["cell"] == k for k in range(1, 6)]]).astype(float)

        def score(ax, bx):
            """(learned accounts, judged without themselves; tested accounts)"""
            A, B, p, own = side(a, ax), side(b, bx), part(a["who"]), np.empty(len(a["y"]))
            for k in range(5):
                own[p == k] = together(A[p != k], a["y"][p != k], A[p == k])
            return own, together(A, a["y"], B)

        argus = b["v"] > limit_of(b["cell"], b["age"], fair_limits(d["learned v"], d["learned y"].astype(bool), d["learned cell"], d["learned age"]))
        now, r = b["x"][:, 0] == 2, ~b["y"]
        s = {"N1 Argus alone": (a["v"], b["v"]), "N2 common score": score(a["x"], b["x"]), "N2 shuffled": score(a["x"][g.permutation(len(a["x"]))], b["x"][g.permutation(len(b["x"]))])}
        crowd = b["cell"] * 2 + (b["age"] < NEW)
        old = argus & now, argus | now
        mine = a["v"] > limit_of(a["cell"], a["age"], fair_limits(d["learned v"], d["learned y"].astype(bool), d["learned cell"], d["learned age"]))
        before, acrowd = a["x"][:, 0] == 2, a["cell"] * 2 + (a["age"] < NEW)
        past = mine & before, mine | before
        life[m] = {}
        keep[m] = b["y"], crowd, old, {k: v[1] for k, v in s.items()}
        young = b["age"] < NEW
        rate = lambda f: "/".join(f"{f[r & u].mean():.1%}" if (r & u).sum() >= 30 else "-" for u in (b["cell"] == 4, b["cell"] == 5, young))
        print(f"\n{m}: {(~r).sum()} banned, {r.sum()} random. In brackets: random heavy posters / over 18 / newcomers flagged")
        for i, t in enumerate(("almost surely", "with maybe")):
            print(f"  {t:13s} Basanos {old[i][~r].mean():.1%} / {old[i][r].mean():.2%} ({rate(old[i])})")
            for k, (own, v) in s.items():
                f, w = as_strict(v, old[i], crowd, r), v > limit_of(b["cell"], b["age"], fair_limits(own, a["y"], a["cell"], a["age"], *REAL[i]))
                print(f"    {k:15s} as strict {f[~r].mean():.1%} / {f[r].mean():.2%} | limits from the other months {w[~r].mean():.1%} / {w[r].mean():.2%} ({rate(w)})", flush=True)
                n = carried(own, past[i], acrowd, ~a["y"], v, crowd)
                life[m][i, k] = [n[~r].mean() - old[i][~r].mean(), n[r].mean() - old[i][r].mean()]
                print(f"    {'':15s} N3: as strict as Basanos in the other months {n[~r].mean():.1%} / {n[r].mean():.2%} ({rate(n)})")
    print("\nN3, limits carried over from the other months, points more than Basanos: banned | random (July to December, then the mean)")
    for i, t in enumerate(("almost surely", "with maybe")):
        for k in ("N1 Argus alone", "N2 common score", "N2 shuffled"):
            z = np.array([life[m][i, k] for m in MONTHS]) * 100
            print(f"  {t:13s} {k:15s} " + " ".join(f"{q:+.1f}" for q in z[:, 0]) + f" mean {z[:, 0].mean():+.2f} | " + " ".join(f"{q:+.2f}" for q in z[:, 1]) + f" mean {z[:, 1].mean():+.2f}")
    if "short" in sys.argv:
        return
    print("\nas strict as Basanos in every crowd, points of banned accounts more than Basanos, mean of six months")
    rng = np.random.default_rng(1)
    for i, t in enumerate(("almost surely", "with maybe")):
        for k in ("N1 Argus alone", "N2 common score", "N2 shuffled"):
            def gain(y, c, old, s, pick=None):
                pick = np.arange(len(y)) if pick is None else pick
                f = as_strict(s[k][pick], old[i][pick], c[pick], ~y[pick])
                return f[y[pick]].mean() - old[i][pick][y[pick]].mean()
            each = [gain(*q) for q in keep.values()]
            draws = [np.mean([gain(*q, rng.integers(0, len(q[0]), len(q[0]))) for q in keep.values()]) for _ in range(500)]
            low, high = np.quantile(draws, [.005, .995])
            print(f"  {t:13s} {k:15s} {np.mean(each) * 100:+.2f} (99%: {low * 100:+.2f} to {high * 100:+.2f}), months: " + " ".join(f"{e * 100:+.1f}" for e in each), flush=True)


if __name__ == "__main__":
    q = np.random.default_rng(0)
    v, c, r = q.normal(size=4000), q.integers(0, 4, 4000), q.random(4000) < .5
    f = v + q.normal(size=4000) > 1.5
    same = as_strict(v, f, c, r)
    assert all((same & r & (c == k)).sum() == (f & r & (c == k)).sum() for k in range(4)), "not equally strict"
    if len(sys.argv) != 2 and sys.argv[2:] != ["short"]:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
