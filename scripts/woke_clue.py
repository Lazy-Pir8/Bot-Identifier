"""
Old accounts that write normally: does it help to be stricter with those that woke up after a long silence? Plan and results: docs/27, section 13.
Argus gets one limit for the ones that woke up and one for the others, the detector before stays beside him.
The limits come from one half of the tested accounts and are used on the other half, and the other way round. The accounts Argus learned from can't be used: they were chosen because they wrote in the other months, so they never woke up.

Usage: python scripts/woke_clue.py FOLDER
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

from team import fair_limits, limit_of

DATA = Path(__file__).resolve().parents[1] / "data" / "external"
BEFORE = {"2025-09": ("2025-06", "2025-07", "2025-08"), "2025-11": ("2025-07", "2025-08", "2025-09")}


def two_limits(v, y, woke, share) -> tuple[float, float]:
    """(limit for the ones that woke up, limit for the others): the same share of random accounts, as many banned ones as possible"""
    r, best = ~y, (-1, 0, 0)
    for part in np.linspace(0, .5, 51):       # the share of random accounts that woke up and get flagged
        a = np.quantile(v[r & woke], 1 - part)
        left = (share * r.sum() - (r & woke & (v > a)).sum()) / (r & ~woke).sum()
        if left < 0:
            break
        b = np.quantile(v[r & ~woke], 1 - left)
        best = max(best, ((v > np.where(woke, a, b))[y].mean(), a, b))
    return best[1:]


def main(folder: Path, fair: bool) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '2GB'")
    good = []
    for m, months in BEFORE.items():
        d, h = np.load(folder / f"team_{m}.npz"), np.load(folder / f"hand_rules_{m}.npz")
        names = [str(a) for a in d["tested who"]]
        size = dict(con.execute("SELECT author, median(length(body)) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1 HAVING count(*) >= 10", [str(DATA / f"stream_{m}" / "own_kept.parquet"), names]).fetchall())
        seen = {a for a, in con.execute("SELECT DISTINCT author FROM read_parquet(?) WHERE author IN (SELECT unnest(?))", [[str(DATA / f"stream_{b}" / "own_kept.parquet") for b in months], names]).fetchall()}
        at = dict(zip(h["who"], h["x"][:, 0] == 2))
        line = fair_limits(*[d[f"learned {q}"] for q in ("v", "y", "cell", "age")])
        who, v, y, cell, age = (d[f"tested {q}"] for q in ("who", "v", "y", "cell", "age"))
        u = np.array([size.get(str(a), 0) >= 40 and a in at for a in who]) & (age >= 730)
        if fair:        # without the protected crowds (20+ posts, mostly over 18), whose limit must not move
            u &= cell <= 3
        now, who, v, y = (v > limit_of(cell, age, line))[u], who[u], v[u], y[u].astype(bool)
        woke, rules = np.array([str(a) not in seen for a in who]), np.array([at[a] for a in who])
        gains, fake = [], []
        for turn in range(20):       # twenty ways to cut the accounts into two halves, because few random accounts woke up
            fold, new = np.random.default_rng(turn).random(len(who)) < .5, np.zeros(len(who), bool)
            for f in (fold, ~fold):
                a, b = two_limits(v[f], y[f], woke[f], now[f & ~y].mean())
                new[~f] = (v > np.where(woke, a, b))[~f]
            one = now | rules, new | rules
            mixed, other = np.random.default_rng(100 + turn).permutation(woke), np.zeros(len(who), bool)      # the control: the mark belongs to anybody
            for f in (fold, ~fold):
                a, b = two_limits(v[f], y[f], mixed[f], now[f & ~y].mean())
                other[~f] = (v > np.where(mixed, a, b))[~f]
            fake.append([((other | rules)[k].mean() - one[0][k].mean()) * 100 for k in (y, ~y)])
            gains.append([(one[1][k].mean() - one[0][k].mean()) * 100 for k in (y, ~y)])
        g = np.array(gains)
        good.append(g[:, 0].mean() >= 2 and g[:, 1].mean() <= .3 and g[:, 0].mean() - np.mean(fake, axis=0)[0] >= 1)      # the last part was added after the first run: better than a shuffled mark
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random; woke up {woke[y].mean():.1%} / {woke[~y].mean():.1%} ({(woke & ~y).sum()} random ones) | with the detector before now: banned {one[0][y].mean():.1%}, random {one[0][~y].mean():.1%}"
              f" | with the clue: banned {g[:, 0].mean():+.2f} points ({g[:, 0].min():+.1f} to {g[:, 0].max():+.1f} over 20 cuts), random {g[:, 1].mean():+.2f} ({g[:, 1].min():+.1f} to {g[:, 1].max():+.1f})")
        c = np.array(fake)
        print(f"   control, the mark shuffled: banned {c[:, 0].mean():+.2f} ({c[:, 0].min():+.1f} to {c[:, 0].max():+.1f}), random {c[:, 1].mean():+.2f}")
        for t, k in (("woke up", woke), ("others", ~woke)):
            print(f"   {t}: Argus above his limit now {now[k & y].mean():.1%} of banned, {now[k & ~y].mean():.1%} of random")
    print("passed" if all(good) else "FAILED")


if __name__ == "__main__":
    r = np.random.default_rng(0)
    y, woke = np.arange(4000) % 2 == 0, np.arange(4000) % 4 < 2
    v = r.normal(size=4000) + y * woke * 2
    a, b = two_limits(v, y, woke, .05)
    assert a < b and abs((v > np.where(woke, a, b))[~y].mean() - .05) < .003
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for fair in (False, True):
        print("\nWITHOUT THE PROTECTED CROWDS (20 or more posts, mostly over 18), whose limit stays" if fair else "EVERYBODY, the protected crowds lose their own limit")
        main(Path(sys.argv[1]), fair)
