"""
The candidate after Basanos: Argus alone with two limits per crowd ("almost surely", "maybe"), as strict as Basanos in the months that taught it. Plan and results: docs/27, section 16.

Usage: python scripts/strict_argus.py june FOLDER               a look at June 2025, limits from July to December
       python scripts/strict_argus.py freeze FOLDER NAME FILE   once: the judges of the frozen Basanos, only the limits are new
"""
import hashlib
import sys
from pathlib import Path

import joblib
import numpy as np

from argus_reads import judged, learn_books, part, read, table
from common_score import carried
from proof import FROZEN
from team import NEW, ages, fair_limits, limit_of


def before(folder, months, who):
    hand = {m: dict(zip((h := np.load(folder / f"hand_rules_{m}.npz"))["who"], h["x"][:, 0])) for m in set(months)}
    v = np.array([hand[m].get(a, np.nan) for m, a in zip(months, who)])
    return v == 2, np.isfinite(v)


def june(folder: Path) -> None:
    d = np.load(folder / "team_2025-06.npz")
    a, b = ({k: d[f"{t} {k}"] for k in ("who", "month", "y", "cell", "age", "v")} for t in ("learned", "tested"))
    line = fair_limits(a["v"], a["y"].astype(bool), a["cell"], a["age"])
    for q in (a, b):
        q["now"], ok = before(folder, q["month"], q["who"])
        for k in q:
            q[k] = q[k][ok]
        q["argus"], q["crowd"], q["y"] = q["v"] > limit_of(q["cell"], q["age"], line), q["cell"] * 2 + (q["age"] < NEW), q["y"].astype(bool)
    rng, y = np.random.default_rng(1), b["y"]
    print(f"June 2025: {y.sum()} banned, {(~y).sum()} random")
    for t, f in (("almost surely", np.logical_and), ("with maybe", np.logical_or)):
        old, new = f(b["argus"], b["now"]), carried(a["v"], f(a["argus"], a["now"]), a["crowd"], ~a["y"], b["v"], b["crowd"])
        g = new[y].astype(float) - old[y]
        low, high = np.quantile([g[rng.integers(0, len(g), len(g))].mean() for _ in range(2000)], [.005, .995])
        print(f"  {t:13s} Basanos {old[y].mean():.1%} / {old[~y].mean():.2%} | Argus alone, stricter {new[y].mean():.1%} / {new[~y].mean():.2%} | {g.mean() * 100:+.2f} points (99%: {low * 100:+.2f} to {high * 100:+.2f})"
              f" | heavy posters {old[~y & (b['cell'] == 4)].mean():.1%} -> {new[~y & (b['cell'] == 4)].mean():.1%}")


def freeze(folder: Path, name: str, file: Path) -> None:
    if file.exists():
        sys.exit("frozen already")
    best = folder / "best_team.joblib"
    assert hashlib.sha256(best.read_bytes()).hexdigest() == FROZEN, "this is not the frozen Basanos"
    d = joblib.load(best)
    R = {m: read(folder, name, m, True) for m in d["months"]}
    X = np.concatenate([table(R[m][1], learn_books([R[k][0] for k in R if k != m]), d["names"]) for m in R])
    who, y, cell = (np.concatenate([b[k] for _, b in R.values()]) for k in ("who", "y", "cell"))
    month, y = np.repeat(list(R), [len(b["y"]) for _, b in R.values()]), y.astype(bool)
    age = np.concatenate([[at.get(a, np.nan) for a in R[m][1]["who"]] for m in R for at in [ages(m)]]).astype(float)
    v = judged(d["judges"], X, part(who))                      # every account by trees that do not know it
    argus, (now, ok) = v > limit_of(cell, age, d["limits"], d["new"]), before(folder, month, who)
    crowd, lines = cell * 2 + (age < NEW), {}
    for t, f in (("almost surely", argus & now), ("with maybe", argus | now)):
        lines[t] = {c: float(np.quantile(v[u], 1 - f[u].mean())) if (u := ok & ~y & (crowd == c)).sum() >= 30 else float("inf") for c in range(12)}
        new = v > np.array([lines[t][c] for c in crowd])
        print(f"{t}: Basanos {f[ok & y].mean():.1%} / {f[ok & ~y].mean():.2%}, new {new[ok & y].mean():.1%} / {new[ok & ~y].mean():.2%} | limits " + ", ".join(f"{c} {q:.3f}" for c, q in lines[t].items()))
    joblib.dump({"basanos": FROZEN, "limits": lines, "new": NEW, "crowd": "cell * 2 + (younger than new days)"}, file, compress=3)
    print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["june"] and len(sys.argv) == 3:
        june(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["freeze"] and len(sys.argv) == 5:
        freeze(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        sys.exit(__doc__)
