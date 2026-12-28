"""
Which banned accounts does the frozen detector still miss, and which random ones does it flag? By group, on a month that is no exam any more.
Results: docs/22, section 19. Prints only numbers, no names.

Usage: python scripts/what_is_missed.py FOLDER NAME MONTH      after scripts/build_next.py exam
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main(folder: Path, name: str, month: str) -> None:
    d = np.load(folder / f"exam_{name}_{month}.npz")
    s, y, g = d["scores"][-1], d["y"], 2 * d["other"] + d["short"]
    hit = s > np.array([np.quantile(s[~y & (g == k)], .97) for k in range(4)])[g]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    t = con.execute(f"SELECT * FROM read_parquet('{ROOT}/data/external/stream_{month}/table.parquet')").fetchnumpy()
    at = {a: i for i, a in enumerate(t["author"])}
    k = np.array([at.get(a, -1) for a in d["who"]])
    print(f"{month}: {y.sum()} banned, {(~y).sum()} random; found {hit[y].mean():.1%} / {hit[~y].mean():.1%}; {(k >= 0).mean():.1%} of them are in the table")
    col = lambda c: np.where(k >= 0, np.ma.filled(t[c].astype(float), np.nan)[k], np.nan)
    print("\nin five equal parts of the banned accounts, low to high: share found / random accounts flagged")
    for c in ("new: comments", "comments a day", "median length", "rules score", "new: English words", "new: days used", "new: in its own thread", "new: score of 1 or less", "new: score of 10 or more"):
        if c not in t:
            continue
        v = col(c)
        e = np.quantile(v[y & ~np.isnan(v)], [.2, .4, .6, .8])
        p = np.where(np.isnan(v), -1, np.searchsorted(e, v))
        print(f"  {c:26s} limits {' '.join(f'{x:.2f}' for x in e):32s} " + "  ".join(f"{hit[y & (p == q)].mean():.0%}/{hit[~y & (p == q)].mean():.1%}" if (y & (p == q)).any() and (~y & (p == q)).any() else "-" for q in range(5)))
    miss = y & ~hit
    r = np.array([(s[i] > s[~y & (g == g[i])]).mean() for i in np.flatnonzero(miss)])
    print("\nhow suspicious are the missed ones? Share of them over that share of the random accounts: " + ", ".join(f"{q:.0%}: {(r > q).mean():.0%}" for q in (.5, .7, .8, .9)))
    sub = np.where(k >= 0, np.ma.filled(t["sub"], "").astype(str)[k], "")
    names, n = np.unique(sub[miss], return_counts=True)
    print(f"main subreddits of the missed ones: {len(names)}, the 20 most common hold {np.sort(n)[-20:].sum() / miss.sum():.0%}; of the found ones "
          f"{np.sort(np.unique(sub[y & hit], return_counts=True)[1])[-20:].sum() / (y & hit).sum():.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
