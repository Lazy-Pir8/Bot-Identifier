"""
The exam of the candidate: stricter Argus alone against the frozen Basanos, on the same accounts. Rules: docs/27, sections 16 and 17.

Usage: BOUNCER_LIST=... python scripts/february_exam.py FOLDER NAME MONTH      after the same steps as scripts/proof.py
"""
import hashlib
import sys
from pathlib import Path

import joblib
import numpy as np

from proof import FROZEN
from strict_argus import before
from team import apply

CANDIDATE = "f8ba495ba1fe06a7806bd6424b4268febb8e063ad2eb79db1be56ae618db7b68"
CROWDS = ("20 or more posts", "mostly over 18", "under 90 days")


def rules(y, old, new, crowds, draws: int = 2000) -> list[tuple[str, bool, str]]:
    """old and new: (almost surely, almost surely or maybe)"""
    rng, b, r = np.random.default_rng(1), np.flatnonzero(y), np.flatnonzero(~y)
    gain, hit, more = [], [], []
    for _ in range(draws):
        i, j = b[rng.integers(0, len(b), len(b))], r[rng.integers(0, len(r), len(r))]
        gain.append(new[0][i].mean() - old[0][i].mean()), hit.append(new[0][j].mean()), more.append(new[1][i].mean() - old[1][i].mean())
    q = lambda v: np.quantile(v, [.025, .975])
    g, (low, high), top = new[0][b].mean() - old[0][b].mean(), q(gain), q(hit)[1]
    m, x = new[1][b].mean() - old[1][b].mean(), new[1][r].mean() - old[1][r].mean()
    worse = {t: new[0][r][u[r]].mean() - old[0][r][u[r]].mean() for t, u in crowds.items() if u[r].sum() >= 30}
    worst = max(worse, key=worse.get)
    return [("1. almost surely finds at least 2 points more", g >= .02 and low > 0, f"{g * 100:+.2f} ({low * 100:+.2f} to {high * 100:+.2f})"),
            ("2. almost surely hits at most 1.5% of random accounts, upper end", top <= .015, f"{new[0][r].mean():.2%}, upper end {top:.2%} (Basanos {old[0][r].mean():.2%})"),
            ("3. with maybe not fewer, at most 0.5 points more random", m >= 0 and x <= .005, f"banned {m * 100:+.2f} ({q(more)[0] * 100:+.2f} to {q(more)[1] * 100:+.2f}), random {x * 100:+.2f}"),
            ("4. no protected crowd over 2 points worse", worse[worst] <= .02, ", ".join(f"{t} {v * 100:+.2f}" for t, v in worse.items()))]


def main(folder: Path, name: str, month: str) -> None:
    team, limits = folder / "best_team.joblib", folder / "strict_argus.joblib"
    for f, want in ((team, FROZEN), (limits, CANDIDATE)):
        assert hashlib.sha256(f.read_bytes()).hexdigest() == want, f"{f.name} is not the frozen file"
    c = joblib.load(limits)
    assert c["basanos"] == FROZEN
    d = apply(team, folder, name, month)
    now, ok = before(folder, np.full(len(d["who"]), month), d["who"])
    y, argus, cell, age, v, now = (x[ok] for x in (d["y"].astype(bool), d["argus"], d["cell"], d["age"], d["v"], now))
    crowd = cell * 2 + (age < c["new"])
    new = [v > np.array([c["limits"][t][k] for k in crowd]) for t in ("almost surely", "with maybe")]
    old = [argus & now, argus | now]
    print(f"{month}: {y.sum()} banned and {(~y).sum()} random accounts, {(~ok).sum()} not asked, because the detector before has no verdict for them")
    print(f"{'':26s} | Basanos: banned / random | candidate: banned / random")
    for t, a, b in zip(("almost surely", "almost surely or maybe"), old, new):
        print(f"{t:26s} | {a[y].mean():.1%} / {a[~y].mean():.2%} | {b[y].mean():.1%} / {b[~y].mean():.2%}")
    crowds = {"20 or more posts": cell == 4, "mostly over 18": cell == 5, "under 90 days": age < 90}
    for t, u in (crowds | {"over two years": age >= 730}).items():
        say = lambda f: f"{f[u & y].mean():.1%} / {f[u & ~y].mean():.2%}"
        print(f"  almost surely, {t} ({(u & y).sum()} banned, {(u & ~y).sum()} random): {say(old[0])} -> {say(new[0])}")
    got = rules(y, old, new, crowds)
    print("\nThe four rules:")
    for t, passed, text in got:
        print(f"  {'PASSED' if passed else 'FAILED'}  {t}: {text}")
    print("THE CANDIDATE REPLACES BASANOS" if all(p for _, p, _ in got) else "BASANOS STAYS")


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    y = np.arange(4000) < 2000
    a, none = np.where(y, rng.random(4000) < .5, rng.random(4000) < .008), np.zeros(4000, bool)
    b = a | (y & (rng.random(4000) < .1))
    crowds = {"20 or more posts": ~y & (np.arange(4000) % 9 == 0)}
    assert all(p for _, p, _ in rules(y, (a, a), (b, b), crowds, 200)) and not rules(y, (a, a), (a, a), crowds, 200)[0][1]
    bad = a | (~y & (rng.random(4000) < .06))
    assert [p for _, p, _ in rules(y, (a, a), (bad, bad), crowds, 200)] == [False, False, False, False]
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
