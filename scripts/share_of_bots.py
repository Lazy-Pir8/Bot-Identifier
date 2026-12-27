"""
A first estimate of how many accounts are bots (goal 2). Results: docs/10, section 7.
Accounts with 10 or more comments in the month.
1. Known: the share on the list of banned accounts, in the 1 in 100 sample of all accounts (the same rule for everybody, so a fair sample).
2. Hidden, at most: a part f of the known bots scores over a line, and a part r of the random accounts does. If hidden bots look like known ones, then
   at most r / f of the random accounts are hidden bots. The line where this is smallest counts (as in learning from positive and unlabelled examples).
   The line is chosen on one part of half B and the share measured on the other, or the smallest value would be luck.

Usage: python scripts/share_of_bots.py FOLDER        after scripts/next_detector.py test
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def known(month: str) -> tuple[float, int, float, float]:
    """(accounts of the sample, banned ones, their comments, comments of banned ones). In October and December only a fair fifth of the ordinary
    accounts was kept, so in every month that fifth is counted and taken five times. Banned accounts were all kept"""
    import duckdb

    import bouncer_list
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '2GB'")
    con.execute("CREATE TABLE banned AS SELECT unnest(?) AS author", [[a for a, o in bouncer_list.names().items() if o == "banned"]])
    n, k, c, kc = con.execute("""SELECT count(*) FILTER (NOT b AND fifth), count(*) FILTER (b), sum(n) FILTER (NOT b AND fifth), sum(n) FILTER (b)
        FROM (SELECT author, count(*) AS n, author IN (SELECT author FROM banned) AS b, hash(author || 'y') % 5 = 0 AS fifth
        FROM read_parquet(?) WHERE hash(author) % 100 = 0 GROUP BY 1 HAVING count(*) >= 10)""", [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet")]).fetchone()
    return 5 * n + k, k, 5 * float(c) + float(kc), float(kc)


def hidden(bots: np.ndarray, people: np.ndarray, rng) -> tuple[float, float, float]:
    """(share at most, part of the known bots over the line, part of the random accounts)"""
    pick = lambda n: rng.random(n) < 0.5
    i, j = pick(len(bots)), pick(len(people))
    lines = np.quantile(people[j], 1 - np.array([.002, .003, .005, .0075, .01, .015, .02, .03, .05, .1]))
    best = min(lines, key=lambda t: (people[j] > t).mean() / max((bots[i] > t).mean(), 1e-9))
    f, r = (bots[~i] > best).mean(), (people[~j] > best).mean()
    return r / f, f, r


def main(folder: Path) -> None:
    import hashlib
    d = np.load(folder / "next_detector.npz")
    who, mon, y, ways = d["who"], d["month"], d["y"], list(d["ways"])
    b = np.array([int(hashlib.md5(a.encode()).hexdigest(), 16) % 2 == 1 for a in who])
    s = d["scores"][3 * ways.index("+ phrase book"):3 * ways.index("+ phrase book") + 3].mean(0)
    for m in ("2025-10", "2025-11", "2025-12", "2025-09"):
        n, k, c, kc = known(m)
        half = 1.96 * (k / n * (1 - k / n) / n) ** .5
        print(f"{m}: about {n:,} accounts in the 1% sample, {k} on the ban list = {k / n:.2%} (+-{half:.2%}); they wrote {kc / c:.2%} of the comments of these accounts")
        u = b & (mon == m)
        rng = np.random.default_rng(1)
        got = []
        for _ in range(400):
            draw = lambda v: v[rng.integers(0, len(v), len(v))]
            got.append(hidden(draw(s[u & y]), draw(s[u & ~y]), rng))
        q = np.array(got)
        print(f"  hidden ones that look like known ones, at most: {np.median(q[:, 0]):.1%} of the other accounts (95% of the draws: {np.quantile(q[:, 0], .025):.1%} to {np.quantile(q[:, 0], .975):.1%}); "
              f"at the line {np.median(q[:, 1]):.0%} of the known bots and {np.median(q[:, 2]):.2%} of the random accounts")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
