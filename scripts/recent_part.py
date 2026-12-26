"""
Bought accounts: does it help to judge the newest part of a history also on its own? A sold account is a person first and a
bot later, and habits over everything mix the two. Development half of half B only. Results: docs/18.

Usage: python scripts/recent_part.py
"""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.models.learned import learned_score

PARTS = {"all": lambda n: n, "newest half": lambda n: n // 2, "newest third": lambda n: n // 3, "newest 15": lambda n: 15}


def margins(c: list[dict]) -> list[float]:
    out = []
    for size in PARTS.values():
        s = learned_score(c[:max(size(len(c)), 12)])
        out.append(s.score if s.measured else np.nan)
    return out


def accounts():
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    h = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16)
    for m in ("2025-10", "2025-12"):
        d = ROOT / "data" / "external" / f"stream_{m}"
        who = [(a, b) for a, b in con.execute("SELECT author, banned FROM read_parquet(?)", [str(d / "table.parquet")]).fetchall() if h(a) % 4 == 1]      # half B, and half of that
        names = [a for a, b in who if not b] + sorted((a for a, b in who if b), key=h)[:1500]
        kind, hist = dict(who), {}
        for a, body, s, t, p, l in con.execute("""SELECT author, body, subreddit, created_utc, parent_id, link_id FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
                QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100 ORDER BY created_utc DESC""", [str(d / "own_kept.parquet"), names]).fetchall():
            hist.setdefault(a, []).append({"body": body, "subreddit": s, "created_utc": float(t), "parent_id": p, "submission_id": l})
        yield from ((bool(kind[a]), c) for a, c in hist.items() if len(c) >= 30)


if __name__ == "__main__":
    from lab_round2_results import histories
    from lab_round2 import kind
    data = list(accounts())
    lab = [(k, c) for k, c in histories().items()]
    with ProcessPoolExecutor(4) as pool:
        m = np.array(list(pool.map(margins, [c for _, c in data], chunksize=40)))
        x = np.array(list(pool.map(margins, [c for _, c in lab])))
    ban = np.array([b for b, _ in data])
    bought = np.array([not w.startswith("real") and kind(int(n)) == "bought account" for (w, n), _ in lab])
    print(ban.sum(), "banned,", (~ban).sum(), "random accounts with 30 comments or more;", bought.sum(), "bought lab accounts")
    top = lambda v, q: np.nanquantile(v[~ban], 1 - q)
    for q in (.02, .03, .05):
        print(f"{q:.0%} of random flagged. banned found / bought lab accounts found")
        for j, name in enumerate(PARTS):
            t = top(m[:, j], q)
            print(f"  {name:22s} alone {np.nanmean(m[ban, j] > t):6.1%} / {(x[bought, j] > t).sum()}", end="")
            if j:       # both together, each with its own limit, so that the two flag q together
                lo = next(p for p in np.linspace(q, 0, 200) if ((m[~ban, 0] > top(m[:, 0], p)) | (m[~ban, j] > top(m[:, j], p))).mean() <= q)
                a, b = top(m[:, 0], lo), top(m[:, j], lo)
                print(f"   with 'all' {((m[ban, 0] > a) | (m[ban, j] > b)).mean():6.1%} / {((x[bought, 0] > a) | (x[bought, j] > b)).sum()}", end="")
            print()
