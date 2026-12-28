"""
Do an account's posts give it away, when its comments don't? Results: docs/22, section 20.
Asks accounts that the frozen detector never learned from: small trees get its score, with and without habits of the posts (five folds, no
account is judged by trees that saw it). 3% of the random accounts flagged, short writers and other languages apart.

Usage: python scripts/post_habits.py freeze FOLDER NAME MONTH     learns from this month and freezes the judge of the posts
       python scripts/post_habits.py exam FOLDER NAME MONTH [FILE]       asks the frozen judge (or the one in FILE) about another month, only accounts that did not teach it
       python scripts/post_habits.py FOLDER NAME MONTH [RUNS]      the study. All after scripts/build_next.py exam and scripts/read_posts.py
"""
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import duckdb
import joblib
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


def asked(folder: Path, name: str, month: str):
    """(names, banned, score of the detector, group, habits of the posts, their names, comments a day) of the accounts of the exam"""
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
    return who, y, s, g, m, names, np.array([speed.get(a) or np.nan for a in who], float)


def crowds(m, names):
    """1: 20 or more posts, 2: mostly over 18, 0: everybody else"""
    return np.where(m[:, 0] >= 20, 1, np.where(np.nan_to_num(m[:, names.index("over 18")]) > .5, 2, 0))


def fair_share(v, y, g, crowd):
    """3% of the random accounts in all, but of heavy posters and of over 18 posters at most 6%"""
    out, r = np.zeros(len(v), bool), ~y
    for c in (1, 2):
        out |= (crowd == c) & (v > np.quantile(v[r & (crowd == c)], .94))
    left = (.03 * r.sum() - out[r].sum()) / (r & (crowd == 0)).sum()
    for k in range(4):
        u = (crowd == 0) & (g == k)
        if (r & u).any():
            out |= u & (v > np.quantile(v[r & u], 1 - left))
    return out


def trees(r: int):
    return HistGradientBoostingClassifier(random_state=r, max_iter=150, max_leaf_nodes=8, learning_rate=.05, min_samples_leaf=40, l2_regularization=10.)


def freeze(folder: Path, name: str, month: str) -> None:
    """learns from the accounts of the exam of one month (half B, which taught the detector nothing) and is never changed again"""
    who, y, s, g, m, names, _ = asked(folder, name, month)
    file = folder / f"posts_of_{name}.joblib"
    if file.exists():
        sys.exit("frozen already")
    x = np.column_stack([s, g, m])
    joblib.dump({"names": names, "taught": set(who), "month": month, "models": [trees(r).fit(x, y) for r in range(3)]}, file, compress=3)
    print(f"frozen: {file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")


def exam(folder: Path, name: str, month: str, judge_file: str = "") -> None:
    file = folder / (judge_file or f"posts_of_{name}.joblib")
    print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}, exam: {month}")
    d = joblib.load(file)
    who, y, s, g, m, names, _ = asked(folder, name, month)
    new = np.array([a not in d["taught"] for a in who])
    who, y, s, g, m = (v[new] for v in (who, y, s, g, m))
    print(f"without the accounts that taught it: {y.sum()} banned, {(~y).sum()} random")
    crowd = crowds(m, names)
    x = np.column_stack([s, g, *[m[:, names.index(k)] if k in names else np.full(len(m), np.nan) for k in d["names"]]])
    v = [q.decision_function(x) for q in d["models"]]
    v = [*v, np.mean(v, axis=0)]
    over = lambda v, y=y, g=g, crowd=None: v > np.array([np.quantile(v[~y & (g == k)], .97) if (~y & (g == k)).any() else np.inf for k in range(4)])[g]
    for text, judge in (("own limits for heavy and over 18 posters", fair_share), ("without them", over)):
        a, b = judge(s, y, g, crowd), [judge(q, y, g, crowd) for q in v]
        print(f"{text}: the detector {a[y].mean():.1%} / {a[~y].mean():.1%}, with posts {b[-1][y].mean():.1%} / {b[-1][~y].mean():.1%} (single runs {min(q[y].mean() for q in b[:-1]):.1%} to {max(q[y].mean() for q in b[:-1]):.1%})")
        rng, gain, ban, ran = np.random.default_rng(1), [], np.flatnonzero(y), np.flatnonzero(~y)
        for _ in range(300):
            i = np.concatenate([rng.choice(ban, len(ban)), rng.choice(ran, len(ran))])
            gain.append(judge(v[-1][i], y[i], g[i], crowd[i])[y[i]].mean() - judge(s[i], y[i], g[i], crowd[i])[y[i]].mean())
        print("  gain, 95% interval (all accounts drawn again): {:+.1%} to {:+.1%}".format(*np.quantile(gain, [.025, .975])))


def main(folder: Path, name: str, month: str, runs: int = 3) -> None:
    who, y, s, g, m, names, v = asked(folder, name, month)
    adult, many, crowd = np.nan_to_num(m[:, names.index("over 18")]) > .5, m[:, 0], crowds(m, names)
    fair = lambda q: fair_share(q, y, g, crowd)
    over = lambda v: v > np.array([np.quantile(v[~y & (g == k)], .97) for k in range(4)])[g]
    base = np.column_stack([s, g])
    some = [names.index("posts"), names.index("posts per comment")]
    ways = {"score alone": base, "+ how many posts": np.column_stack([base, m[:, some]]), "+ all post habits": np.column_stack([base, m]),
            "+ without score and answers": np.column_stack([base, m[:, [i for i, k in enumerate(names) if k not in ("median score", "score of 1 or less", "median answers", "no answer")]]]), "+ all but known titles": np.column_stack([base, m[:, [i for i, k in enumerate(names) if not k.startswith("title of a known")]]]), "+ all but over 18": np.column_stack([base, m[:, [i for i, k in enumerate(names) if k != "over 18"]]]), "post habits alone": m}
    fifth = np.searchsorted(np.nanquantile(v[y], [.2, .4, .6, .8]), v)
    got, just = {}, {}
    print(f"banned found, mean of {runs} runs (lowest to highest) | by comments a day, quietest to busiest fifth | with and without posts")
    for k, x in ways.items():
        hits, even = [], []
        for r in range(runs):
            fold, out = np.random.default_rng(r).integers(0, 5, len(who)), np.zeros(len(who))
            for f in range(5):
                u = fold != f
                out[~u] = trees(r).fit(x[u], y[u]).decision_function(x[~u])
            hits.append(over(out))
            even.append(fair(out))
        got[k], just[k] = np.mean(hits, axis=0), even
        f = [q[y].mean() for q in hits]
        print(f"  {k:28s} {np.mean(f):.1%} ({min(f):.1%} to {max(f):.1%}) | " + " ".join(f"{got[k][y & (fifth == q)].mean():.0%}" for q in range(5)) + f" | {got[k][y & (m[:, 0] > 0)].mean():.0%} {got[k][y & (m[:, 0] == 0)].mean():.0%}", flush=True)
    print(f"  {'the detector itself':28s} {over(s)[y].mean():.1%}")
    rng, i = np.random.default_rng(1), np.flatnonzero(y)
    gain = (got["+ all post habits"] - got["score alone"])[i]
    print("gain, 95% interval (banned accounts drawn again): {:+.1%} to {:+.1%}".format(*np.quantile([rng.choice(gain, len(gain)).mean() for _ in range(1000)], [.025, .975])))
    print("\nwho is flagged: score alone, then with all post habits (random accounts flagged | banned accounts found)")
    for k, u in {"no posts": many == 0, "1 to 4 posts": (many > 0) & (many < 5), "5 to 19 posts": (many >= 5) & (many < 20), "20 or more posts": many >= 20, "mostly over 18": adult, "posts, not over 18": (many > 0) & ~adult}.items():
        print(f"  {k:20s} {(u & ~y).sum():5d} random {got['score alone'][u & ~y].mean():5.1%} {got['+ all post habits'][u & ~y].mean():5.1%} | {(u & y).sum():5d} banned {got['score alone'][u & y].mean():5.1%} {got['+ all post habits'][u & y].mean():5.1%}")
    print("\nheavy posters (20 or more) and over 18 posters flagged at most twice as often as everybody: banned found | random flagged, heavy, over 18")
    for k, e in just.items():
        f = [q[y].mean() for q in e]
        print(f"  {k:28s} {np.mean(f):.1%} ({min(f):.1%} to {max(f):.1%}) | {np.mean([q[~y].mean() for q in e]):.1%}, {np.mean([q[~y & (crowd == 1)].mean() for q in e]):.1%}, {np.mean([q[~y & adult].mean() for q in e]):.1%}")
    print(f"  {'the detector itself':28s} {fair(s)[y].mean():.1%}")
    print("\nsingle habits, accounts with posts: chance that a banned one has more of it than a random one")
    from scipy.stats import rankdata
    for j, k in enumerate(names):
        u = ~np.isnan(m[:, j]) & ((m[:, 0] > 0) | (k in ("posts", "posts per comment")))
        r = rankdata(m[u, j])
        a, b = y[u].sum(), (~y[u]).sum()
        print(f"  {k:28s} {(r[y[u]].sum() - a * (a + 1) / 2) / (a * b):.2f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["exam"] and len(sys.argv) == 6:
        exam(Path(sys.argv[2]), *sys.argv[3:])
        sys.exit()
    if sys.argv[1:2] in (["freeze"], ["exam"]) and len(sys.argv) == 5:
        (freeze if sys.argv[1] == "freeze" else exam)(Path(sys.argv[2]), sys.argv[3], sys.argv[4])
        sys.exit()
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:]))
