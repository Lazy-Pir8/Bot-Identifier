"""
Were accounts that write alike also made together? Pairs of accounts of one month by the likeness of their writing style (LUAR),
against how often two accounts of the same kind are made within an hour or a day of each other anyway. The style model knows no
creation times, so this is evidence from outside. Results: docs/23, section 13. No names are printed.

Usage: python scripts/style_pairs.py FOLDER [MONTH ...]      after scripts/writing_style.py all; months with account numbers only
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.account_number import _SEEN, created

STEPS = [-1, .5, .6, .7, .8, .85, .9, .95]
WITHIN = {"1 hour": 3600, "1 day": 86400, "7 days": 7 * 86400}
FIRST = created("t2_" + _SEEN[0][1]) + 1      # older accounts have no known date


def month(folder: Path, m: str) -> None:
    d = np.load(folder / f"styleall_{m}.npz")
    data = ROOT / "data" / "external" / f"stream_{m}"
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.execute("CREATE TABLE a (author VARCHAR)")
    con.execute("INSERT INTO a SELECT unnest(?)", [list(d["key"])])
    rows = con.execute("SELECT author, any_value(author_fullname), list(DISTINCT subreddit) FROM read_parquet(?) JOIN a USING (author) GROUP BY 1", [str(data / "own_kept.parquet")]).fetchall()
    born, subs = {a: created(n) for a, n, _ in rows}, {a: s for a, _, s in rows}
    ban = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(data / "signals.parquet")]).fetchall())
    keep = [i for i, a in enumerate(d["key"]) if (born.get(a) or 0) > FIRST and a in ban]
    who = d["key"][keep]
    v = d["four"][keep][:, :512].astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    t, y = np.array([born[a] for a in who]), np.array([ban[a] for a in who])
    place = {s: k for k, s in enumerate({s for a in who for s in subs[a]})}
    at = [(i, place[s]) for i, a in enumerate(who) for s in subs[a]]
    p = csr_matrix((np.ones(len(at), np.int32), np.array(at).T), shape=(len(who), len(place)))
    print(f"\n{m}: {y.sum()} banned and {(~y).sum()} random accounts with a known date")
    for name, u in (("banned", np.flatnonzero(y)), ("random", np.flatnonzero(~y))):
        count = np.zeros((2, len(STEPS), 1 + len(WITHIN)), np.int64)      # all pairs / no shared subreddit
        involved = np.zeros((len(STEPS), len(u)), bool)
        for j in range(0, len(u), 1000):
            s = v[u[j:j + 1000]] @ v[u].T
            later = np.arange(len(u))[None] > np.arange(j, min(j + 1000, len(u)))[:, None]      # every pair once
            gap = np.abs(t[u[j:j + 1000], None] - t[u][None])
            apart = np.asarray((p[u[j:j + 1000]] @ p[u].T).todense()) == 0
            for k, low in enumerate(STEPS):
                near = later & (s > low)
                for c, x in enumerate((near, near & apart)):
                    count[c, k] += [x.sum(), *((x & (gap < w)).sum() for w in WITHIN.values())]
                if low > 0:
                    a, b = np.nonzero(near & apart & (gap < 86400))
                    involved[k, a + j] = involved[k, b] = True
        for c, what in enumerate(("all pairs", "no shared subreddit")):
            print(f"  {name}, {what}")
            for k, low in enumerate(STEPS):
                n, *w = count[c, k]
                base = count[c, 0, 1:] / count[c, 0, 0]
                if n:
                    print(f"    {'any likeness' if low < 0 else f'over {low}':13s} {n:12,d} pairs, made within " + ", ".join(f"{q} {x / n:.3%} ({x}, {x / n / b if b else float('nan'):.1f} times)" for q, x, b in zip(WITHIN, w, base))
                          + (f"; accounts with a partner of the same day {involved[k].mean():.1%}" if c and low > 0 else ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for m in sys.argv[2:] or ("2025-09", "2025-11"):
        month(Path(sys.argv[1]), m)
