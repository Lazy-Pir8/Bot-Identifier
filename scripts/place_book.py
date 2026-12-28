"""
Is a book of the subreddits an account COMMENTS in worth something, on top of Argus with the books of titles and subreddits of its posts? Every month asked once by books and trees that did not learn from it. Results: docs/22, section 37.
Made from scripts/title_book.py.

Usage: python scripts/place_book.py FOLDER NAME
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3:
    sys.exit(__doc__)
folder, name = Path(sys.argv[1]), sys.argv[2]
MONTHS = ("2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12")
VEC = {"titles": HashingVectorizer(ngram_range=(1, 2), n_features=2 ** 20, alternate_sign=False, binary=True), "subreddits": HashingVectorizer(token_pattern=r"\S+", n_features=2 ** 18, alternate_sign=False, binary=True), "places": HashingVectorizer(token_pattern=r"\S+", n_features=2 ** 18, alternate_sign=False, binary=True)}
part = lambda who: np.array([int(hashlib.sha256(("five" + a).encode()).hexdigest(), 16) % 5 for a in who])
A, B = {}, {}
for m in MONTHS:
    d, con = ROOT / "data" / "external" / f"stream_{m}", duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    kind = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(d / "signals.parquet")]).fetchall())
    B[m] = P.asked(folder, name, m)
    text = {a: (t, s) for a, t, s in con.execute("SELECT author, string_agg(left(title, 200), ' \n '), string_agg(DISTINCT lower(subreddit), ' ') FROM (SELECT * FROM read_parquet(?) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100) GROUP BY 1",
                                                 [str(d / "posts.parquet")]).fetchall()}
    places = dict(con.execute("SELECT author, string_agg(DISTINCT lower(subreddit), ' ') FROM read_parquet(?) GROUP BY 1", [str(d / "own_kept.parquet")]).fetchall())
    text = {a: (*text.get(a, ("", "")), places.get(a, "")) for a in {*text, *places}}
    teach = [a for a in text if a in kind and P.half(a) == 0]
    A[m] = np.array([kind[a] for a in teach]), {k: v.transform(text[a][i] or "" for a in teach) for i, (k, v) in enumerate(VEC.items())}
    B[m] = *B[m], {k: v.transform((text[a][i] or "") if a in text else "" for a in B[m][0]) for i, (k, v) in enumerate(VEC.items())}, np.array([a in text for a in B[m][0]])
    print(f"{m}: books learn from {A[m][0].sum()} banned and {(~A[m][0]).sum()} random accounts with posts", file=sys.stderr, flush=True)
common = [n for n in B[MONTHS[0]][5] if all(n in b[5] for b in B.values())]
base = {m: np.column_stack([b[2], b[3], b[4][:, [b[5].index(n) for n in common]]]) for m, b in B.items()}
WAYS = {"Argus that reads": ["titles", "subreddits"], "with places of comments": ["titles", "subreddits", "places"]}
gain = {w: [] for w in WAYS}
for m in MONTHS:
    rest, said = [k for k in MONTHS if k != m], {}
    for k in VEC:
        y = np.concatenate([A[r][0] for r in rest])
        full = np.asarray(vstack([A[r][1][k] for r in rest]).sum(axis=1)).ravel() > 0
        book = SGDClassifier(loss="log_loss", alpha=1e-5, random_state=0, class_weight="balanced").fit(vstack([A[r][1][k] for r in rest])[full], y[full])
        said[k] = {r: np.where(np.asarray(B[r][7][k].sum(axis=1)).ravel() > 0, book.decision_function(B[r][7][k]), np.nan) for r in MONTHS}
    t, p, ask = np.concatenate([B[r][1] for r in rest]), np.concatenate([part(B[r][0]) for r in rest]), part(B[m][0])
    y, g, old = B[m][1], B[m][3], None

    def run(job):
        w, r = job
        table = lambda k: np.column_stack([base[k], *[said[q][k] for q in WAYS[w]]])
        x, z, v = np.concatenate([table(k) for k in rest]), table(m), np.empty(len(y))
        for q in range(5):
            u = (p != q) & (np.random.default_rng(r).random(len(x)) < .8)
            v[ask == q] = P.trees(r).fit(x[u], t[u]).decision_function(z[ask == q])
        return (v > np.array([np.quantile(v[~y & (g == k)], .97) for k in range(4)])[g])[y].mean()

    with ThreadPoolExecutor(2) as pool:
        out = np.array(list(pool.map(run, [(w, r) for w in WAYS for r in range(3)]))).reshape(len(WAYS), 3)
    for w, o in zip(WAYS, out):
        gain[w].append(o.mean() - out[0].mean())
    print(f"{m}: " + " | ".join(f"{w} {o.mean():.1%} ({o.min():.1%} to {o.max():.1%})" for w, o in zip(WAYS, out)), flush=True)
for w in list(WAYS)[1:]:
    print(f"{w}: mean gain {np.mean(gain[w]):+.1%}, months with a gain {sum(v > 0 for v in gain[w])} of {len(MONTHS)}, lowest {min(gain[w]):+.1%}")
