"""
Does one copied comment find bots that the team misses? Plan and results: docs/27, section 8.

Usage: python scripts/copied_clue.py FOLDER MONTH       one month, writes FOLDER/copied_MONTH.npz
       python scripts/copied_clue.py FOLDER             the table over all months
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

from team import MONTHS, fair_limits, limit_of

ROOT = Path(__file__).resolve().parents[1]
KEY = "left(regexp_replace(lower(left(body, 150)), '[^a-z0-9]+', ' ', 'g'), 120)"


def month(folder: Path, m: str) -> None:
    d = ROOT / "data" / "external" / f"stream_{m}"
    con = duckdb.connect()
    con.execute(f"SET threads = 3; SET memory_limit = '3000MB'; SET temp_directory = '{folder.parent / 'tmp'}'")
    who = [str(a) for a in np.load(folder / f"team_{m}.npz")["tested who"]]
    con.execute("CREATE TABLE asked AS SELECT unnest(?) AS author", [who])
    con.execute("""CREATE TABLE marked AS SELECT author FROM asked UNION SELECT author FROM read_parquet(?) WHERE "group" <> 'random'""", [str(d / "signals.parquet")])
    con.execute(f"""CREATE TABLE pool AS SELECT id, any_value(author) AS author, min(created_utc::BIGINT) AS t, hash(any_value(k)) AS k FROM (
        {' UNION ALL '.join(f"SELECT id, author, created_utc, {KEY} AS k FROM read_parquet('{d / f}.parquet') WHERE length(body) >= 80" for f in ('own_kept', 'replies_kept', 'parents_kept'))}) WHERE length(k) >= 60 GROUP BY id""")
    con.execute("""CREATE TABLE seen AS SELECT k, min(t) AS first, min(t) FILTER (author NOT IN (SELECT author FROM marked)) AS clean FROM pool WHERE author <> '[deleted]' GROUP BY k HAVING count(DISTINCT author) BETWEEN 2 AND 4""")
    n = {a: (c, x, y) for a, c, x, y in con.execute("""SELECT p.author, count(*), count(*) FILTER (p.t > s.first), count(*) FILTER (p.t > s.clean) FROM pool p JOIN asked USING (author) LEFT JOIN seen s USING (k) GROUP BY 1""").fetchall()}
    np.savez(folder / f"copied_{m}.npz", who=np.array(who), n=np.array([n.get(a, (0, 0, 0)) for a in who]))
    print(m, len(who), "accounts, with a copy:", sum(v[1] > 0 for v in n.values()), "| from somebody unmarked:", sum(v[2] > 0 for v in n.values()), flush=True)


def table(folder: Path) -> None:
    out, rng = {}, np.random.default_rng(1)
    for m in MONTHS:
        d, h, e, c = (np.load(folder / f"{f}_{m}.npz") for f in ("team", "hand_rules", "exam_next_1", "copied"))
        at, short, cp = dict(zip(h["who"], h["x"][:, 0] == 2)), dict(zip(e["who"], e["short"].astype(bool))), dict(zip(c["who"], c["n"]))
        k = np.array([a in at for a in d["tested who"]])
        y, cell, age, v = (d[f"tested {q}"][k] for q in ("y", "cell", "age", "v"))
        y, who = y.astype(bool), d["tested who"][k]
        now = (v > limit_of(cell, age, fair_limits(*[d[f"learned {q}"] for q in ("v", "y", "cell", "age")]))) | np.array([at[a] for a in who])
        s, n = np.array([short[a] for a in who]), np.array([cp[a] for a in who])
        for way, col in (("from anybody", 1), ("from somebody unmarked", 2)):
            clue = n[:, col] > 0
            for g, u in (("all", np.ones(len(y), bool)), ("longer, over two years old", ~s & (age >= 730))):
                if (u & y).sum() >= 30:
                    out.setdefault((way, g), []).append((m, now[u & y].mean(), (now | clue)[u & y].mean(), now[u & ~y].mean(), (now | clue)[u & ~y].mean(), clue[u & y].mean(), clue[u & ~y].mean()))
    for (way, g), r in out.items():
        q = np.array([x[1:] for x in r])
        a, b = q[:, 1] - q[:, 0], q[:, 3] - q[:, 2]
        lo, hi = np.quantile([a[rng.integers(0, len(a), len(a))].mean() for _ in range(2000)], [.025, .975])
        print(f"{way}, {g} ({len(r)} months): clue fires for {q[:, 4].mean():.2%} of banned, {q[:, 5].mean():.2%} of random | banned {q[:, 0].mean():.1%} -> {q[:, 1].mean():.1%} (+{a.mean() * 100:.2f}, over months {lo * 100:.2f} to {hi * 100:.2f}) | random {q[:, 2].mean():.1%} -> {q[:, 3].mean():.1%} (+{b.mean() * 100:.2f})")
        print("   by month: " + ", ".join(f"{x[0]} +{v * 100:.2f}/+{w * 100:.2f}" for x, v, w in zip(r, a, b)))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        month(Path(sys.argv[1]), sys.argv[2])
    elif len(sys.argv) == 2:
        table(Path(sys.argv[1]))
    else:
        sys.exit(__doc__)
