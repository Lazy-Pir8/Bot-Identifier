"""
Argus with phrase books of the titles and subreddits, fixed fair limits. Results: docs/22, section 33.
The books learn from half A, the trees from half B in five parts by name. For learning and limits each month is read by books that do not know it.

Usage: python scripts/argus_reads.py freeze FOLDER NAME FILE          from all six months, once
       python scripts/argus_reads.py exam FOLDER NAME FILE MONTH
"""
import hashlib
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

MONTHS = ("2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12")
VEC = [HashingVectorizer(ngram_range=(1, 2), n_features=2 ** 20, alternate_sign=False, binary=True), HashingVectorizer(token_pattern=r"\S+", n_features=2 ** 18, alternate_sign=False, binary=True)]
part = lambda who: np.array([int(hashlib.sha256(("five" + a).encode()).hexdigest(), 16) % 5 for a in who])


def read(folder, name, m, teach: bool):
    """(labels and titles/subreddits of half A or None, everything of half B)"""
    d, con = ROOT / "data" / "external" / f"stream_{m}", duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    text = {a: v for a, *v in con.execute("SELECT author, string_agg(left(title, 200), ' \n '), string_agg(DISTINCT lower(subreddit), ' ') FROM (SELECT * FROM read_parquet(?) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100) GROUP BY 1",
                                          [str(d / "posts.parquet")]).fetchall()}
    a = None
    if teach:
        kind = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(d / "signals.parquet")]).fetchall())
        t = [n for n in text if n in kind and P.half(n) == 0]
        a = np.array([kind[n] for n in t]), [v.transform(text[n][i] or "" for n in t) for i, v in enumerate(VEC)]
    who, y, s, g, h, names, _ = P.asked(folder, name, m)
    return a, {"who": who, "y": y, "s": s, "g": g, "h": h, "names": names, "cell": np.where((c := P.crowds(h, names)) > 0, 3 + c, g), "posts": np.array([n in text for n in who]),
               "text": [v.transform((text[n][i] or "") if n in text else "" for n in who) for i, v in enumerate(VEC)]}


def learn_books(A):
    y = np.concatenate([a[0] for a in A])
    return [SGDClassifier(loss="log_loss", alpha=1e-5, random_state=0, class_weight="balanced").fit(vstack([a[1][i] for a in A]), y) for i in range(2)]


def table(b, books, names):
    say = [np.where(b["posts"], k.decision_function(t), np.nan) for k, t in zip(books, b["text"])]
    return np.column_stack([b["s"], b["g"], *[b["h"][:, b["names"].index(k)] if k in b["names"] else np.full(len(b["y"]), np.nan) for k in names], *say])


def judged(judges, x, p):
    v = np.empty(len(x))
    for k in range(5):
        v[p == k] = np.mean([q.decision_function(x[p == k]) for q in judges[k]], axis=0)
    return v


def freeze(folder, name, file):
    if file.exists():
        sys.exit("frozen already")
    R = {m: read(folder, name, m, True) for m in MONTHS}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    x = np.concatenate([table(R[m][1], learn_books([R[k][0] for k in MONTHS if k != m]), names) for m in MONTHS])
    y, p, c = (np.concatenate(v) for v in zip(*[(b["y"], part(b["who"]), b["cell"]) for _, b in R.values()]))
    judges = []
    for k in range(5):
        judges.append([P.trees(r).fit(x[u], y[u]) for r in range(3) if (u := (p != k) & (np.random.default_rng(r).random(len(x)) < .8)).any()])
    v, line = judged(judges, x, p), np.zeros(6)
    for k in (4, 5):
        line[k] = np.quantile(v[~y & (c == k)], .94)
    left = (.03 * (~y).sum() - (~y & (c > 3) & (v > line[c])).sum()) / (~y & (c < 4)).sum()
    for k in range(4):
        line[k] = np.quantile(v[~y & (c == k)], 1 - left)
    joblib.dump({"names": names, "months": MONTHS, "books": learn_books([r[0] for r in R.values()]), "judges": judges, "limits": line}, file, compress=3)
    month = np.concatenate([[m] * len(r[1]["y"]) for m, r in R.items()])
    for m in MONTHS:
        u = month == m
        print(f"  {m}, accounts it has not seen: {(v > line[c])[u & y].mean():.1%} / {(v > line[c])[u & ~y].mean():.1%}")


def exam(folder, name, file, month):
    d = joblib.load(file)
    if month in d["months"]:
        sys.exit("it has learned from this month")
    b = read(folder, name, month, False)[1]
    y, c = b["y"], b["cell"]
    v = judged(d["judges"], table(b, d["books"], d["names"]), part(b["who"]))
    f = v > d["limits"][c]
    for text, u in (("all", y == y), ("everybody else", c < 4), ("20 or more posts", c == 4), ("mostly over 18", c == 5)):
        print(f"{month}, fixed limits, {text}: {(u & y).sum()} / {(u & ~y).sum()} | with books {f[u & y].mean():.1%} / {f[u & ~y].mean():.1%}")
    print(f"equally strict, 3% in each group: {(v > np.array([np.quantile(v[~y & (b['g'] == k)], .97) for k in range(4)])[b['g']])[y].mean():.1%}")


if __name__ == "__main__":
    a = sys.argv
    if not (a[1:2] == ["freeze"] and len(a) == 5 or a[1:2] == ["exam"] and len(a) == 6):
        sys.exit(__doc__)
    where = Path(a[2]) / a[4]
    freeze(Path(a[2]), a[3], where) if a[1] == "freeze" else exam(Path(a[2]), a[3], where, a[5])
    print(f"{where.name}, sha256 {hashlib.sha256(where.read_bytes()).hexdigest()}")
