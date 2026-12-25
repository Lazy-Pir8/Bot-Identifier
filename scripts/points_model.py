"""
Weights learned from data: points for each habit of src/features/habits.py. Results: docs/17.

Every habit is cut into ranges, and every range gets points, which are simply added. So each verdict can be
explained. Two tables: accounts that write short comments (median under 40 characters) and all others.
Trained on half A of banned and random accounts, limits set on half A, tested on half B and on labelled sets.

Usage: python scripts/points_model.py build FOLDER [JUNE_FOLDER]     measure the habits (stream_month.py folder)
       python scripts/points_model.py test                          train on half A, test, print the points
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.habits import LEAST, habits
from src.features.text_forensics import agreeable_and_even, even_length, plain_and_even
from word_analysis import auc, half

OUT = ROOT / "data" / "external" / "bot_lab" / "habits.parquet"
COLUMNS = ["set", "author", "h", "sub", "old_rules"]


def _one(item):
    key, comments = item
    f = habits(comments)
    if not f:
        return key, None, 0
    t = [c["body"] for c in comments[:100]]
    return key, f, int(even_length(t) or agreeable_and_even(t) or plain_and_even(t))


def build(folder: Path, june: str | None) -> None:
    from lab_results import histories
    from labelled_sets import load
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '5GB'")
    files = [str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]
    con.execute("CREATE TABLE s AS SELECT author, kind, sub FROM read_parquet(?)", [str(OUT.parent / "short.parquet")])
    main = {a: s for a, s in con.execute("SELECT author, sub FROM s").fetchall()}
    rows = []
    def take(items):
        with ProcessPoolExecutor(8) as pool:
            for (group, author), f, old in pool.map(_one, items, chunksize=100):
                if f:
                    rows.append({"set": group, "author": author, "h": half(author), "sub": main.get(author, ""), "old_rules": old, **f})
    for part in range(6):       # in parts, to spare memory
        hist: dict = {}
        for a, k, b, s, t, p, l in con.execute("""SELECT author, kind, body, subreddit, created_utc, parent_id, link_id FROM
                (SELECT DISTINCT ON (id) * FROM read_parquet(?) WHERE abs(hash(author)) % 6 = ?) JOIN s USING (author)
                QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 150 ORDER BY created_utc DESC""", [files, part]).fetchall():
            hist.setdefault((k, a), []).append({"body": b, "subreddit": s, "created_utc": t, "parent_id": p, "link_id": l})
        take(list(hist.items()))
        print("part", part + 1, len(rows), flush=True)
    sets = [((f"{title}, {label}", a), c[:150]) for title, groups in load(june).items() for label, users in groups.items() for a, c in users.items()]
    take(sets + [((f"lab {w.split('_')[0]}", f"{w}_{n}"), c) for (w, n), c in histories().items()])
    names = list(dict.fromkeys(k for r in rows for k in r))
    arrays = {c: [r.get(c) for r in rows] for c in names}
    kinds = {c: "VARCHAR" if c in ("set", "author", "sub") else "INTEGER" if c in ("h", "old_rules") else "DOUBLE" for c in names}
    con.execute("CREATE TABLE f AS SELECT " + ", ".join(f'unnest(?::{kinds[c]}[]) AS "{c}"' for c in names), list(arrays.values()))
    con.execute(f"COPY f TO '{OUT}' (FORMAT parquet)")
    print(con.sql('SELECT "set", count(*) AS n FROM f GROUP BY 1 ORDER BY 2 DESC'))


def ranges(v: np.ndarray, most: int = 7) -> np.ndarray:
    """Edges that cut the values into up to 7 ranges, about equally full"""
    v = v[~np.isnan(v)]
    return np.unique(np.quantile(v, np.linspace(0, 1, most + 1)[1:-1]))


def table(m: np.ndarray, edges: list[np.ndarray]) -> np.ndarray:
    """One column per range. A missing value has no column, so it gives no points"""
    out = []
    for j, e in enumerate(edges):
        v = m[:, j]
        where = np.where(np.isnan(v), -1, np.searchsorted(e, v, "right"))
        out.append((where[:, None] == np.arange(len(e) + 1)).astype(np.float32))
    return np.hstack(out)


def fit(x: np.ndarray, y: np.ndarray, smooth: float = 30.0) -> np.ndarray:
    """Logistic regression, both classes weighing the same, small weights preferred"""
    x = np.hstack([np.ones((len(x), 1), np.float32), x]).astype(float)
    weight = np.where(y == 1, len(y) / 2 / y.sum(), len(y) / 2 / (1 - y).sum())
    w, keep = np.zeros(x.shape[1]), np.r_[0.0, np.full(x.shape[1] - 1, smooth)]
    for _ in range(15):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        step = np.linalg.solve((x * (weight * p * (1 - p))[:, None]).T @ x + np.diag(keep + 1e-6), x.T @ (weight * (p - y)) + keep * w)
        w -= step
        if np.abs(step).max() < 1e-6:
            break
    return w


def test() -> None:
    t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(OUT)]).fetchnumpy()
    names = [c for c in t if c not in COLUMNS]
    m = np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in names])
    group, h, old = np.asarray(t["set"]).astype(str), np.asarray(t["h"]), np.asarray(t["old_rules"]) == 1
    sub = np.asarray(t["sub"]).astype(str)
    short = m[:, names.index("median length")] < 40
    ban, rnd = group == "banned", group == "random"

    def score(cols, train=0):
        s = np.zeros(len(m))
        for part in (short, ~short):
            use = part & (h == train) & (ban | rnd)
            e = [ranges(m[use, j]) for j in cols]
            w = fit(table(m[use][:, cols], e), ban[use].astype(float))
            z = w[0] + table(m[part][:, cols], e) @ w[1:]
            s[part] = z
        return s
    every = list(range(len(names)))
    timing = [j for j, c in enumerate(names) if any(k in c for k in ("gap", "session", "a day"))]
    place = [j for j, c in enumerate(names) if any(k in c for k in ("subreddit", "answers posts"))]
    a, b = h == 0, h == 1
    print("Half B at the limit that flags 1% / 2% / 5% of random accounts of half A")
    for title, cols in (("all habits", every), ("without speed", [j for j in every if j not in timing]), ("speed only", timing),
                        ("without place", [j for j in every if j not in place]), ("text only", [j for j in every if j not in place + timing])):
        s = score(cols)
        line = []
        for part, name in ((short, "short"), (~short, "others")):
            cut = [np.quantile(s[rnd & a & part], 1 - q) for q in (.01, .02, .05)]
            line.append(f"{name}: AUC {auc(s[ban & b & part], s[rnd & b & part]):.3f}, banned " + "/".join(f"{(s[ban & b & part] > c).mean():.0%}" for c in cut) + ", random " + "/".join(f"{(s[rnd & b & part] > c).mean():.1%}" for c in cut))
        print(f"  {title:15s}", "   ".join(line), flush=True)
    s = score(every)
    num = den = 0
    for x in np.unique(sub[ban & b & short]):
        p, q = s[ban & b & short & (sub == x)], s[rnd & b & short & (sub == x)]
        if len(p) >= 3 and len(q) >= 3:
            num, den = num + min(len(p), len(q)) * auc(p, q), den + min(len(p), len(q))
    print(f"  short accounts with the same main subreddit: AUC {num / den:.2f}")
    for q in (.005, .01, .02):
        flag = np.zeros(len(m), bool)
        for part in (short, ~short):
            flag |= part & (s > np.quantile(s[rnd & a & part], 1 - q))
        print(f"\nlimit {q:.1%}: flagged by points / by the rules in force / by either")
        for g in dict.fromkeys(["banned", "random", *sorted(set(group))]):
            u = (group == g) & (b if g in ("banned", "random") else True)
            if u.sum() >= 10:
                print(f"  {g:24s} {u.sum():6d}   {flag[u].mean():6.1%}   {old[u].mean():6.1%}   {(flag | old)[u].mean():6.1%}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"] and len(sys.argv) in (3, 4):
        build(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) == 4 else None)
    elif sys.argv[1:] == ["test"]:
        test()
    else:
        sys.exit(__doc__)
