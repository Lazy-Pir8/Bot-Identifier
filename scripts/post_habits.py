"""
Do an account's posts give it away, when its comments don't? Results: docs/22, section 20.
Asks accounts that the frozen detector never learned from: small trees get its score, with and without habits of the posts (five folds, no
account is judged by trees that saw it). 3% of the random accounts flagged, short writers and other languages apart.

Usage: python scripts/post_habits.py FOLDER NAME MONTH [RUNS]      after scripts/build_next.py exam and scripts/read_posts.py
"""
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from next_detector import half

WORD = re.compile(r"\w+")


def habits(posts: list[tuple]) -> dict[str, float]:
    """posts: (subreddit, title, score, time, answers, url, over 18, has a flair), any order"""
    posts = sorted(posts, key=lambda p: p[3])
    n = len(posts)
    out = {"posts": n}
    if not n:
        return out
    subs, titles = Counter(p[0] for p in posts), Counter(" ".join(WORD.findall((p[1] or "").lower())) for p in posts)
    hosts = [urlparse(p[5] or "").netloc.removeprefix("www.").removeprefix("old.") for p in posts]
    own = [h in ("reddit.com", "") or h.startswith("self.") for h in hosts]
    media = [h in ("i.redd.it", "v.redd.it", "i.imgur.com", "imgur.com", "redgifs.com", "preview.redd.it") for h in hosts]
    outside = Counter(h for h, a, b in zip(hosts, own, media) if not a and not b)
    size = [len(p[1] or "") for p in posts]
    gap = np.diff([p[3] for p in posts])
    text = " ".join(p[1] or "" for p in posts)
    out |= {"subreddits per post": len(subs) / n, "share of the main subreddit": max(subs.values()) / n, "different titles": len(titles) / n,
            "title length": np.median(size), "spread of title length": np.std(size) / max(np.mean(size), 1), "text or gallery": np.mean(own), "picture or video": np.mean(media),
            "outside links": sum(outside.values()) / n, "share of one website": max(outside.values(), default=0) / n,
            "median score": np.median([p[2] or 0 for p in posts]), "score of 1 or less": np.mean([(p[2] or 0) <= 1 for p in posts]), "median answers": np.median([p[4] or 0 for p in posts]),
            "no answer": np.mean([not p[4] for p in posts]), "over 18": np.mean([bool(p[6]) for p in posts]), "flair": np.mean([bool(p[7]) for p in posts]),
            "question marks": text.count("?") / n, "exclamation marks": text.count("!") / n, "letters outside ASCII": sum(ord(c) > 127 for c in text) / max(len(text), 1),
            "capital letters": sum(c.isupper() for c in text) / max(sum(c.isalpha() for c in text), 1),
            "days with posts": len({p[3] // 86400 for p in posts})}
    if len(gap):
        out |= {"median pause": np.log1p(np.median(gap)), "pauses under 5 minutes": np.mean(gap < 300), "spread of pauses": np.std(gap) / max(np.mean(gap), 1)}
    return out


def main(folder: Path, name: str, month: str, runs: int = 3) -> None:
    d = np.load(folder / f"exam_{name}_{month}.npz")
    who, y, s, g = d["who"], d["y"], d["scores"][-1], 2 * d["other"] + d["short"]
    data, con = ROOT / "data" / "external" / f"stream_{month}", duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    mine = {a: [] for a in who}
    for a, *p in con.execute("SELECT author, subreddit, title, score, created_utc, num_comments, url, over_18, flair FROM read_parquet(?) WHERE author IN (SELECT unnest(?))", [str(data / "posts.parquet"), list(who)]).fetchall():
        mine[a].append(p)
    count = dict(con.execute("SELECT author, \"new: comments\" FROM read_parquet(?)", [str(data / "table.parquet")]).fetchall())
    speed = dict(con.execute("SELECT author, \"comments a day\" FROM read_parquet(?)", [str(data / "table.parquet")]).fetchall())
    h = [habits(mine[a]) for a in who]
    for a, x in zip(who, h):
        x["posts per comment"] = x["posts"] / max(count.get(a) or 0, 1)
    # the same title as known accounts (idea: TrollMagnifier, docs/13). Known: the accounts of half A, nobody of them is asked here
    key = lambda t: " ".join(WORD.findall((t or "").lower()))
    kind = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(data / "signals.parquet")]).fetchall())
    asked, seen = set(who), {True: {}, False: {}}
    for a, t in con.execute("SELECT DISTINCT author, title FROM read_parquet(?)", [str(data / "posts.parquet")]).fetchall():
        if a in kind and half(a) == 0 and a not in asked and len(k := key(t)) >= 15:
            seen[kind[a]].setdefault(k, set()).add(a)
    for a, x in zip(who, h):
        if mine[a]:
            keys = [key(p[1]) for p in mine[a]]
            x["title of a known banned account"] = np.mean([k in seen[True] for k in keys])
            x["title of a known random account"] = np.mean([k in seen[False] for k in keys])
    names = list(dict.fromkeys(k for x in h for k in x))
    m = np.array([[x.get(k, np.nan) for k in names] for x in h], float)
    print(f"{month}: {y.sum()} banned, {(~y).sum()} random. With at least one post: {(m[y, 0] > 0).mean():.1%} / {(m[~y, 0] > 0).mean():.1%}; median posts of those: {np.median(m[y & (m[:, 0] > 0), 0]):.0f} / {np.median(m[~y & (m[:, 0] > 0), 0]):.0f}")
    over = lambda v: v > np.array([np.quantile(v[~y & (g == k)], .97) for k in range(4)])[g]
    base = np.column_stack([s, g])
    n_only, some = names.index("posts"), [names.index("posts"), names.index("posts per comment")]
    ways = {"score alone": base, "+ how many posts": np.column_stack([base, m[:, some]]), "+ all post habits": np.column_stack([base, m]),
            "+ without score and answers": np.column_stack([base, m[:, [i for i, k in enumerate(names) if k not in ("median score", "score of 1 or less", "median answers", "no answer")]]]), "+ all but known titles": np.column_stack([base, m[:, [i for i, k in enumerate(names) if not k.startswith("title of a known")]]]), "post habits alone": m}
    v = np.array([speed.get(a) or np.nan for a in who], float)
    fifth = np.searchsorted(np.nanquantile(v[y], [.2, .4, .6, .8]), v)
    got = {}
    print(f"banned found, mean of {runs} runs (lowest to highest) | by comments a day, quietest to busiest fifth | with and without posts")
    for k, x in ways.items():
        hits = []
        for r in range(runs):
            fold, out = np.random.default_rng(r).integers(0, 5, len(who)), np.zeros(len(who))
            for f in range(5):
                u = fold != f
                out[~u] = HistGradientBoostingClassifier(random_state=r, max_iter=150, max_leaf_nodes=8, learning_rate=.05, min_samples_leaf=40, l2_regularization=10.).fit(x[u], y[u]).decision_function(x[~u])
            hits.append(over(out))
        got[k] = np.mean(hits, axis=0)
        f = [q[y].mean() for q in hits]
        print(f"  {k:28s} {np.mean(f):.1%} ({min(f):.1%} to {max(f):.1%}) | " + " ".join(f"{got[k][y & (fifth == q)].mean():.0%}" for q in range(5)) + f" | {got[k][y & (m[:, 0] > 0)].mean():.0%} {got[k][y & (m[:, 0] == 0)].mean():.0%}", flush=True)
    print(f"  {'the detector itself':28s} {over(s)[y].mean():.1%}")
    rng, i = np.random.default_rng(1), np.flatnonzero(y)
    gain = (got["+ all post habits"] - got["score alone"])[i]
    print("gain, 95% interval (banned accounts drawn again): {:+.1%} to {:+.1%}".format(*np.quantile([rng.choice(gain, len(gain)).mean() for _ in range(1000)], [.025, .975])))
    print("\nsingle habits, accounts with posts: chance that a banned one has more of it than a random one")
    from scipy.stats import rankdata
    for j, k in enumerate(names):
        u = ~np.isnan(m[:, j]) & ((m[:, 0] > 0) | (k in ("posts", "posts per comment")))
        r = rankdata(m[u, j])
        a, b = y[u].sum(), (~y[u]).sum()
        print(f"  {k:28s} {(r[y[u]].sum() - a * (a + 1) / 2) / (a * b):.2f}")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:]))
