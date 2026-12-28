"""
A partner: another account that writes alike AND was made close in time. No label is used to find one. Who has a partner,
how many groups are behind it, and how many of them does the candidate for the next detector miss? Results: docs/23, section 13.

Usage: python scripts/style_partner.py FOLDER [MONTH ...]      after scripts/writing_style.py all and scripts/next_detector.py test
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.account_number import created
from style_pairs import FIRST


def main(folder: Path, m: str) -> None:
    d = np.load(folder / f"styleall_{m}.npz")
    data = ROOT / "data" / "external" / f"stream_{m}"
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.execute("CREATE TABLE a (author VARCHAR)")
    con.execute("INSERT INTO a SELECT unnest(?)", [list(d["key"])])
    born = {a: created(n) for a, n in con.execute("SELECT author, any_value(author_fullname) FROM read_parquet(?) JOIN a USING (author) GROUP BY 1", [str(data / "own_kept.parquet")]).fetchall()}
    ban = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(data / "signals.parquet")]).fetchall())
    keep = [i for i, a in enumerate(d["key"]) if (born.get(a) or 0) > FIRST and a in ban]
    who, v = d["key"][keep], d["four"][keep][:, :512].astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    t, y = np.array([born[a] for a in who]), np.array([ban[a] for a in who])
    o = np.argsort(t)
    who, v, t, y = who[o], v[o], t[o], y[o]
    # the candidate, 3% of the random accounts of half B flagged, short writers and other languages apart (only accounts of its test)
    own = folder / f"next_detector_{m}.npz"
    n = np.load(own if own.exists() else folder / "next_detector.npz")
    from age_limits import half, tails
    b = (n["month"] == m) & np.array([half(a) == 1 for a in n["who"]])
    runs, at = len(n["scores"]) // len(n["ways"]), list(n["ways"]).index("+ phrase book")
    group = 2 * n["other"] + n["short"]
    found = np.mean([tails(s, group, b & ~n["y"])[b] < .03 for s in n["scores"][at * runs:][:runs]], axis=0)
    score = dict(zip(n["who"][b], found))
    asked = np.array([a in score for a in who])
    got = np.array([score.get(a, 0) for a in who])
    print(f"\n{m}: {y.sum()} banned, {(~y).sum()} random; the candidate was tested on {(asked & y).sum()} and {(asked & ~y).sum()} of them and finds {got[asked & y].mean():.1%} / {got[asked & ~y].mean():.1%}")
    rng = np.random.default_rng(1)
    for hours in (1, 24):
        i, j, s = [], [], []
        for k in range(len(t)):
            e = np.searchsorted(t, t[k] + hours * 3600)
            if e > k + 1:
                q = v[k + 1:e] @ v[k]
                f = np.flatnonzero(q > .85)
                i += [k] * len(f)
                j += list(k + 1 + f)
                s += list(q[f])
        i, j, s = np.array(i, int), np.array(j, int), np.array(s)
        for low in (.85, .9, .95):
            u = s > low
            has = np.zeros(len(t), bool)
            has[i[u]] = has[j[u]] = True
            _, g = connected_components(coo_matrix((np.ones(u.sum()), (i[u], j[u])), shape=(len(t),) * 2), directed=False)
            size = np.bincount(g[has & y]) if (has & y).any() else np.array([0])
            size = np.sort(size[size > 0])[::-1]
            both = asked & has
            miss = (1 - got) * both
            print(f"  within {hours:2d} h, over {low}: partner for {has[y].mean():6.1%} of banned, {has[~y].mean():.2%} of random ({(has & ~y).sum()}) | {len(size)} groups, largest {list(map(int, size[:5]))} | "
                  f"half B: the candidate misses {miss[y].sum():.0f} of {(both & y).sum()} banned with a partner = {miss[y].sum() / max((asked & y).sum(), 1):+.1%} more found, {miss[~y].sum() / max((asked & ~y).sum(), 1):+.2%} more random flagged")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for m in sys.argv[2:] or ("2025-09", "2025-11"):
        main(Path(sys.argv[1]), m)
