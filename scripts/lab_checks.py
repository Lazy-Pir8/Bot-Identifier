"""
Attempts to break the good result of lab_models.py, part B. Results: docs/15.

1. Places: the kind AND every bot on the same accounts are left out of the training, so no topic is shared.
2. Length of history: only the newest 15, 25, 40 or 60 comments of each account, bots and people alike.
3. Places again: the real accounts whose places the bots took are treated as "bots". If that works
   too, it recognises the places and not the writing.
4. Which real accounts write most like the bots? Prints a few for reading (never for the report).

Usage: python scripts/lab_checks.py FOLDER     a stream_month.py folder
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_results import LAB, histories
from style_features import clean, features
from sure_humans import fit
from word_analysis import half


def ranks(base, m):
    out = [np.ones(len(m))]
    for j, b in enumerate(base):
        v = m[:, j]
        r = np.where(np.isnan(v), 0, (np.searchsorted(b, v, "left") + np.searchsorted(b, v, "right")) / 2 / max(len(b), 1) - 0.5)
        out += [r, r * r]
    return np.column_stack(out)


def _one(item):
    key, texts = item
    return key, {n: features(texts[:n]) for n in (15, 25, 40, 60, 100)}


def main(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("CREATE TABLE k AS SELECT author, kind FROM read_parquet(?) QUALIFY row_number() OVER (PARTITION BY kind ORDER BY hash(author)) <= 2500", [str(LAB / "style.parquet")])
    hist: dict = {}
    for a, k, b, s in con.execute("SELECT author, kind, body, subreddit FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?)) JOIN k USING (author) ORDER BY created_utc DESC",
                                  [[str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]]).fetchall():
        hist.setdefault((k, a), []).append({"body": b, "subreddit": s})
    items = [(k, clean(c[:300])) for k, c in hist.items()] + [(("lab", *k), clean(c)) for k, c in histories().items()]
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(_one, items, chunksize=60))
    names = list(next(f[100] for _, f in done if f[100]))
    for n in (100, 60, 40, 25, 15):
        full = [(k, f[n]) for k, f in done if len(f[n]) and (n == 100 or len(dict(items)[k]) >= n)] if n == 100 else [(k, f[n]) for k, f in done if f[n]]
        m = np.array([[f[c] for c in names] for _, f in full])
        kind = np.array([k[0] for k, _ in full])
        h = np.array([half(k[1]) if k[0] != "lab" else -1 for k, _ in full])
        writer = np.array([k[1] if k[0] == "lab" else "" for k, _ in full]).astype(str)
        place = np.array([k[2] if k[0] == "lab" else "" for k, _ in full]).astype(str)
        a, b, ban = (kind == "random") & (h == 0), (kind == "random") & (h == 1), kind == "banned"
        base = [np.sort(v[~np.isnan(v)]) for v in m[a].T]
        x = ranks(base, m)
        claude, gemini = np.char.startswith(writer, "claude"), writer == "gemini"

        def model(use):
            w = fit(np.vstack([np.repeat(x[use], 5, 0), x[a]]), np.r_[np.ones(use.sum() * 5), np.zeros(a.sum())])
            return w, np.quantile(x[a] @ w, 0.99)
        found = total = 0
        for g in range(10):      # groups of four places
            here = np.isin(place, [f"{i:02d}" for i in range(4 * g, 4 * g + 4)])
            w, cut = model(claude & ~here)
            s = x[claude & here] @ w
            found, total = found + (s > cut).sum(), total + len(s)
        w, cut = model(claude)
        f = lambda use: f"{(x[use] @ w > cut).mean():.1%} of {use.sum()}"
        print(f"newest {n:3d} comments: Claude bots on places never seen {found}/{total};  random B {f(b)}, banned {f(ban)}, Gemini {f(gemini)}", flush=True)
        if n == 100:
            for r in ("real random", "real banned"):
                use = writer == r
                hit = 0
                for p in np.unique(place[use]):
                    w2, c2 = model(use & (place != p))
                    hit += (x[use & (place == p)] @ w2 > c2).sum()
                print(f"   the same with the {r} accounts of these places as 'bots', one left out: {hit}/{use.sum()}")
            s = x @ w
            for g in ("banned", "random"):
                print(f"   {g} accounts that write most like the bots:")
                for i in [i for i in np.argsort(-s) if kind[i] == g][:9]:
                    c = hist[full[i][0]]
                    print(f"     {s[i] - cut:5.1f} r/{c[0]['subreddit']}:", " | ".join(q["body"][:110].replace("\n", " ") for q in c[1:4]))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
