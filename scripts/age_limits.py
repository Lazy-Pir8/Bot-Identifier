"""
Own limits by account age, on the stored scores of the candidate. Nothing is trained. Results: docs/18, section 27.
Shares are chosen on half B of October to December and tested on September, where they are scaled until 3% of all random
accounts are flagged. The range is a bootstrap over the accounts of September.

Usage: python scripts/age_limits.py FOLDER      after scripts/next_detector.py test and scripts/account_extra.py
"""
import hashlib
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.account_number import created
NEW, TOTAL, CAP = "2025-09", 0.03, 2
EDGES, NAMES = [90, 365, 1825], ["under 3 months", "3 to 12 months", "1 to 5 years", "over 5 years", "age unknown"]
half = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2


def tails(s, group, random):
    """the share of the random accounts of the same group that score higher: 0.03 means stranger than 97% of them"""
    out = np.ones(len(s))
    for g in np.unique(group):
        ref = np.sort(s[random & (group == g)])
        u = group == g
        out[u] = 1 - np.searchsorted(ref, s[u], side="left") / max(len(ref), 1)
    return out


def limits(p, age, random, shares):
    """for every age the limit that flags this share of its random accounts"""
    return np.array([np.quantile(p[random & (age == g)], min(q, 1)) if (random & (age == g)).any() else 0 for g, q in enumerate(shares)])


def scaled(p, age, random, shares):
    low, high = 0.0, 20.0
    for _ in range(40):
        k = (low + high) / 2
        f = p < limits(p, age, random, np.array(shares) * k)[age]
        low, high = (k, high) if f[random].mean() < TOTAL else (low, k)
    return p < limits(p, age, random, np.array(shares) * low)[age]


def best(p, age, random, banned):
    """the shares that find the most banned accounts, none above CAP times the total"""
    grid = np.linspace(0, TOTAL * CAP, 61)
    n = np.array([(random & (age == g)).sum() for g in range(len(NAMES))])
    found = np.array([[(p[banned & (age == g)] < limits(p, age, random, np.full(len(NAMES), q))[g]).sum() for q in grid] for g in range(len(NAMES))])
    low, high = 0.0, 1e4
    for _ in range(60):
        price = (low + high) / 2
        pick = np.argmax(found - price * grid * n[:, None], axis=1)
        low, high = (low, price) if (grid[pick] * n).sum() < TOTAL * n.sum() else (price, high)
    return grid[np.argmax(found - high * grid * n[:, None], axis=1)]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = np.load(Path(sys.argv[1]) / "next_detector.npz")
    who, month, y, ways = d["who"], d["month"], d["y"], list(d["ways"])
    known = {(a, m): v for a, m, v in duckdb.sql(f"SELECT author, month, age FROM read_parquet('{ROOT}/data/external/account_extra.parquet') WHERE age IS NOT NULL").fetchall()}
    # account_extra.parquet was made when September was only partly there, so the ages of September come from the month itself
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    rows = con.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) GROUP BY 1", [str(ROOT / "data" / "external" / f"stream_{NEW}" / "own_kept.parquet")]).fetchall()
    known |= {(a, NEW): max(t - born, 0) / 86400 for a, n, t in rows if (born := created(n))}
    days = np.array([known.get(k, -1) for k in zip(who, month)])
    age = np.where(days < 0, 4, np.digitize(days, EDGES))
    b = np.array([half(a) == 1 for a in who])
    old, new = b & np.char.startswith(month, "2025-1"), b & (month == NEW)
    group = 2 * d["other"] + d["short"]
    runs = len(d["scores"]) // len(ways)
    print("half B     " + "; ".join(f"{n}: {(old & y & (age == g)).sum()} + {(old & ~y & (age == g)).sum()}, September {(new & y & (age == g)).sum()} + {(new & ~y & (age == g)).sum()}" for g, n in enumerate(NAMES)) + "   (banned + random)")
    rng = np.random.default_rng(1)
    for way in ("now", "+ phrase book"):
        print(f"\n{way}, mean of {runs} runs, {TOTAL:.0%} of random accounts flagged in total")
        flags = {"one limit": [], "same share": [], "best shares": []}
        chosen = []
        for s in d["scores"][ways.index(way) * runs:][:runs]:
            q = tails(s, group, old & ~y)
            chosen.append(best(q, age, old & ~y, old & y))
            for name, where in (("known", old), (NEW, new)):
                p = tails(s, group, where & ~y)
                r = where & ~y
                for w, f in (("one limit", p < np.quantile(p[r], TOTAL)), ("same share", scaled(p, age, r, [TOTAL] * 5)), ("best shares", scaled(p, age, r, chosen[-1]))):
                    flags[w].append((name, f))
        print("best shares: " + ", ".join(f"{n} {v:.1%}" for n, v in zip(NAMES, np.mean(chosen, 0))))
        for name, where in (("known", old), (NEW, new)):
            for w, all_ in flags.items():
                f = np.mean([v for n, v in all_ if n == name], axis=0)
                print(f"  {name:8s} {w:12s} banned {f[where & y].mean():.1%}, random {f[where & ~y].mean():.1%} | " + "; ".join(f"{n} {f[where & y & (age == g)].mean():.0%} / {f[where & ~y & (age == g)].mean():.1%}" for g, n in enumerate(NAMES) if (where & (age == g) & ~y).sum() > 20))
        one = np.mean([v for n, v in flags["one limit"] if n == NEW], axis=0)[new & y]
        for w in ("same share", "best shares"):
            diff = np.mean([v for n, v in flags[w] if n == NEW], axis=0)[new & y] - one
            boot = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(2000)]
            print(f"  {NEW} {w} against one limit: {diff.mean():+.1%} ({np.quantile(boot, .025):+.1%} to {np.quantile(boot, .975):+.1%})")
