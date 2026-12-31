"""
Do the ideas for the next detector hold on a month they have never seen? Results: docs/23, section 9.
Everything learns from half A of October to December and rounds 1 to 3 of the bot lab. The limits come from the random accounts of half B of the same
months (3%, separately for short writers and for other languages). Then the accounts of half B of the unseen month are judged with those limits.
Their account age is not used, for all ways alike. This is a study beside the frozen detector.

Usage: python scripts/unseen_month.py FOLDER MONTH [RUNS]        FOLDER: from scripts/text_net.py prepare; MONTH: such as 2025-09
"""
import os
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
MOST = int(os.environ.get("MOST", "4000"))          # accounts of each kind
WAYS = ("habits alone", "book inside", "two judges")


def one(job):
    from book_on_lab import numbers
    from src.features.habits import habits
    a, comments = job
    comments = [dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id", "score", "edited", "is_submitter"), c)) for c in comments]
    return a, habits(comments), numbers(comments)


def month_accounts(month: str, all_random: bool = False) -> list:
    """(banned, author, habits, text), the same accounts as compare_versions.py takes with "half". all_random: not only one in five of the random ones"""
    import duckdb
    d = ROOT / "data" / "external" / f"stream_{month}"
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
    only = f"author IN (SELECT author FROM read_parquet('{d}/only.parquet'))" if (d / "only.parquet").exists() else "half(author) = 1"      # the clean exam names its accounts itself
    who = dict(con.execute(f"""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE {only} AND ("group" = 'random' AND ({all_random} OR hash(author || 'y') % 5 = 0) OR "group" = 'BotBouncer list, banned')
        QUALIFY row_number() OVER (PARTITION BY "group" ORDER BY hash(author || 'c')) <= {MOST}""", [str(d / "signals.parquet")]).fetchall())
    hist = {}
    for a, *c in con.execute("""SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id, coalesce(score, 0), coalesce(edited, false), is_submitter FROM read_parquet(?)
            WHERE author IN (SELECT unnest(?)) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""", [str(d / "own_kept.parquet"), list(who)]).fetchall():
        hist.setdefault(a, []).append(c)
    with ProcessPoolExecutor(3) as pool:
        return [(who[a], a, h, x) for a, h, x in pool.map(one, hist.items(), chunksize=50) if h]


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    learn, y, w, ask, seed = job
    return HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(learn, y, sample_weight=w).decision_function(ask)


def main(folder: Path, name: str, runs: int = 3) -> None:
    import train_months as T
    from book_on_lab import lab, numbers
    from lab_results import histories
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN, one_book, words
    from text_net import MONTHS, load
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS) or name in MONTHS:
        sys.exit("the training months are not the expected ones")
    row = lambda h: [float(h.get(c, np.nan)) for c in T.NAMES]
    seen = month_accounts(name)
    banned = np.array([b for b, *_ in seen], bool)
    print(f"{name}, half B: {banned.sum()} banned, {(~banned).sum()} random")
    text, _, author, _, month, _ = load(folder)
    place = {f"{a} {m}": i for i, (a, m) in enumerate(zip(author, month))}
    at = np.array([place.get(f"{a} {m}", -1) for a, m in zip(T.AUTHOR[:T.N], T.MONTH[:T.N])])
    real = np.flatnonzero((at >= 0) & (T.BAN | T.RND)[:T.N])
    first = {f"{w}_{n}": numbers(c) for (w, n), c in histories().items()}
    old = np.arange(T.N, len(T.M))
    late = [(h, numbers(c)) for no in (2, 3) for k, w, c in lab(no) if not w.startswith("real") and k not in NEVER_TRAIN and (h := habits(c))]
    x = words(np.concatenate([text[at[real]], np.stack([first[a] for a in T.AUTHOR[old]]), np.stack([t for _, t in late]), np.stack([t for *_, t in seen])]))
    rows, n, k = np.concatenate([real, old]), len(real) + len(old), len(late)
    late_m, seen_m = np.array([row(h) for h, _ in late]), np.array([row(h) for _, _, h, _ in seen])
    age = T.NAMES.index("account age")
    ask = np.vstack([T.M[rows], late_m, seen_m])
    ask[:, age] = np.nan
    learn = np.vstack([T.TRAIN[rows], late_m, seen_m])
    rng = np.random.default_rng(2)
    learn[np.ix_(range(n, n + k), T.OFTEN_MISSING)] = T.TRAIN[rng.choice(np.flatnonzero(T.A & T.RND), k)][:, T.OFTEN_MISSING]
    learn[:, age] = np.nan
    y = np.concatenate([~T.RND[rows], np.ones(k, bool), banned])
    w = np.concatenate([T.WEIGHT[rows], np.full(k, T.LAB_WEIGHT), np.ones(len(seen))])
    a = np.concatenate([(T.A | T.LAB)[rows], np.ones(k, bool), np.zeros(len(seen), bool)])
    fold = np.concatenate([T.FOLD[rows], np.arange(k) % 5, np.full(len(seen), -1)])
    with ProcessPoolExecutor(2) as pool:
        books = list(pool.map(one_book, [(x, y, w, a & (fold != j)) for j in range(5)] + [(x, y, w, a)]))
    book = books[5].copy()
    for j in range(5):
        book[a & (fold == j)] = books[j][a & (fold == j)]
    other = ask[:, T.NAMES.index("English words")] < 0.15
    said = np.where(other, np.nan, book)[:, None]
    short = ask[:, T.NAMES.index("median length")] < SHORT
    group = 2 * other + short
    b = np.concatenate([T.B[rows], np.zeros(k + len(seen), bool)])
    now = np.arange(len(y)) >= n + k
    mon = np.concatenate([T.MONTH[rows], np.full(k + len(seen), "")])
    jobs = [(m[a], y[a], w[a], q, s) for s in range(1, runs + 1) for m, q in ((learn, ask), (np.hstack([learn, said]), np.hstack([ask, said])))]
    with ProcessPoolExecutor(2) as pool:
        scores = list(pool.map(fit, jobs))

    def over(s, share, r):
        return s > np.array([np.quantile(s[r & (group == g)], 1 - share) for g in range(4)])[group]

    def judged(one_, two, r):
        """the limits come from the random accounts r. Outside of English only the habits judge"""
        low, high = 0.0, 0.03
        for _ in range(20):
            q = (low + high) / 2
            f = np.where(other, over(one_, .03, r), over(one_, q, r) | over(two, q, r))
            low, high = (q, high) if f[r].mean() < 0.03 else (low, q)
        return f
    sets = {**{m: b & (mon == m) for m in MONTHS}, name: now, name + " short": now & short, name + " longer": now & ~short, name + " other language": now & other}
    print("\nlimits: 3% of the random accounts of October to December. Banned found / random flagged, mean of", runs, "runs (lowest to highest banned)")
    for title, limit in (("limits from the known months", b & ~y), (f"limits from {name} itself, only to compare", now & ~y)):
        print("\n" + title)
        for i, way in enumerate(WAYS):
            f = []
            for s in range(runs):
                h, t = scores[2 * s], np.where(other, scores[2 * s], scores[2 * s + 1])
                f.append([over(h, .03, limit), over(t, .03, limit), judged(h, t, limit)][i])
            print(f"  {way:13s} " + "  ".join(f"{g}: {np.mean([v[u & y].mean() for v in f]):.1%} / {np.mean([v[u & ~y].mean() for v in f]):.1%}" + (f" ({min(v[u & y].mean() for v in f):.1%} to {max(v[u & y].mean() for v in f):.1%})" if g == name else "") for g, u in sets.items()))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:]))
