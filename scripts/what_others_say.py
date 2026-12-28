"""
Do the others give a bot away? The replies an account gets, and the comments it chooses to answer. Results: docs/22, section 23.
Phrase books of both learn from half A of four months; trees with Deckard's score learn from half B of the same four months; the fifth month is asked.

Usage: python scripts/what_others_say.py read FOLDER NAME MONTH      (one month, about a minute)
       python scripts/what_others_say.py test FOLDER NAME            (after all months)
       python scripts/what_others_say.py posts FOLDER NAME [shared]  (on top of the posts)
"""
import os
import re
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
from src.features.account_number import created

MONTHS = tuple(os.environ.get("OTHERS_MONTHS", "2025-08,2025-09,2025-10,2025-11,2025-12").split(","))          # half A of October and December lacks the replies of most random accounts
ACCUSED = re.compile(r"\b(bots?|chat ?gpt|ai slop|clankers?|ai[- ](generated|written)|written by ai)\b", re.I)
THANKS = re.compile(r"\b(thanks|thank you|thx|ty)\b", re.I)
WORD = re.compile(r"[a-z']{4,}")
MANY = 40                                                       # texts per account, the newest
NAMES = ["comments with a reply", "replies per comment", "different people who reply", "one person's share of the replies", "minutes until a reply", "length of the replies",
         "score of the replies", "replies with a question", "replies with thanks", "accused of being a bot", "answers somebody's comment", "length of what it answers",
         "minutes until it answers", "words taken from what it answers", "answers itself", "answers the same person again"]
books = HashingVectorizer(ngram_range=(1, 2), n_features=2 ** 18, alternate_sign=False, binary=True, norm="l2")
mid = lambda v: float(np.median(v)) if len(v) else np.nan
share = lambda v: float(np.mean(v)) if len(v) else np.nan


def numbers(own: list, got: list, to: list) -> list:
    """own: number of comments; got: (comment, author, body, minutes, score); to: (author, body, minutes, own body, is itself)"""
    who = [g[1] for g in got]
    return [len({g[0] for g in got}) / own, len(got) / own, len(set(who)) / len(who) if who else np.nan, max(map(who.count, set(who))) / len(who) if who else np.nan,
            mid([g[3] for g in got]), mid([len(g[2]) for g in got]), mid([g[4] for g in got if g[4] is not None]), share(["?" in g[2] for g in got]),
            share([bool(THANKS.search(g[2])) for g in got]), share([bool(ACCUSED.search(g[2])) for g in got]), len(to) / own, mid([len(t[1]) for t in to]), mid([t[2] for t in to]),
            share([len((a := set(WORD.findall(t[3].lower()))) & set(WORD.findall(t[1].lower()))) / len(a) for t in to if WORD.search(t[3].lower())]),
            share([t[4] for t in to]), 1 - len({t[0] for t in to}) / len(to) if to else np.nan]


def read(folder: Path, name: str, month: str) -> None:
    d, con = ROOT / "data" / "external" / f"stream_{month}", duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1500MB'; SET preserve_insertion_order = false")
    e = np.load(folder / f"exam_{name}_{month}.npz")
    kind = dict(con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned') ORDER BY hash(author)""", [str(d / "signals.parquet")]).fetchall())
    a = [n for n in kind if P.half(n) == 0]
    teach = [n for n in a if kind[n]][:4000] + [n for n in a if not kind[n]][:4000]
    who = teach + list(e["who"])
    assert len(set(who)) == len(who), "an account in both halves"
    con.execute("CREATE TEMP TABLE w AS SELECT unnest(?) author", [who])
    con.execute(f"""CREATE TEMP TABLE o AS SELECT author, id, parent_id, created_utc t, left(body, 400) body FROM read_parquet('{d}/own_kept.parquet') WHERE author IN (SELECT author FROM w)
                    QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 200""")
    count = dict(con.execute("SELECT author, count(*) FROM o GROUP BY 1").fetchall())
    got, to = {n: [] for n in who}, {n: [] for n in who}
    for n, *g in con.execute(f"""SELECT o.author, o.id, r.author, left(r.body, 400), (r.created_utc - o.t) / 60, r.score FROM read_parquet('{d}/replies_kept.parquet') r JOIN o ON r.parent_id = 't1_' || o.id
            WHERE r.author <> o.author AND NOT regexp_matches(lower(r.author), 'automoderator|bot$|^bot|\\[deleted\\]|modteam') AND NOT contains(lower(r.body), 'bot-bouncer')
            QUALIFY row_number() OVER (PARTITION BY o.author ORDER BY o.t DESC, r.id) <= {MANY}""").fetchall():
        got[n].append(g)
    for n, *g in con.execute(f"""SELECT o.author, p.author, left(p.body, 400), (o.t - p.created_utc) / 60, o.body, p.author = o.author FROM o JOIN read_parquet('{d}/parents_kept.parquet') p ON o.parent_id = 't1_' || p.id
            WHERE p.body IS NOT NULL QUALIFY row_number() OVER (PARTITION BY o.author ORDER BY o.t DESC) <= {MANY}""").fetchall():
        to[n].append(g)
    has_age = "author_fullname" in [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{d}/own_kept.parquet')").fetchall()]      # October and December do not have it
    m = np.array([numbers(max(count.get(n, 0), 1), got[n], to[n]) for n in who], float)
    joblib.dump({"who": np.array(who), "teach": np.arange(len(who)) < len(teach), "y": np.concatenate([[kind[n] for n in teach], e["y"]]).astype(bool), "numbers": m,
                 "replies": books.transform(" \n ".join(g[2] for g in got[n]) for n in who), "answered": books.transform(" \n ".join(g[1] for g in to[n]) for n in who),
                 "age": {a: (t - b) / 86400 for a, f, t in con.execute(f"SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet('{d}/own_kept.parquet') WHERE author IN (SELECT author FROM w) GROUP BY 1").fetchall() if (b := created(f))} if has_age else {}}, folder / f"others_{month}.joblib")
    y = np.concatenate([[kind[n] for n in teach], e["y"]]).astype(bool)
    print(month, len(teach), "teach,", len(e["who"]), "asked. Median (share for yes/no clues) of banned / random:")
    for i, n in enumerate(NAMES):
        f = np.nanmean if "accused" in n or "itself" in n else np.nanmedian
        print(f"  {n:36s}{f(m[y, i]):10.3f}{f(m[~y, i]):10.3f}")


def test(folder: Path, name: str) -> None:
    D = {m: joblib.load(folder / f"others_{m}.joblib") for m in MONTHS}
    E = {m: np.load(folder / f"exam_{name}_{m}.npz") for m in MONTHS}
    ways = {"numbers": 0, "numbers without accusations": 1, "phrase books": 2, "all": 3}
    gains = {w: [] for w in ways}
    old = []
    for m in MONTHS:
        rest = [k for k in MONTHS if k != m]
        said = {k: [] for k in MONTHS}
        for part in ("replies", "answered"):
            x, y = vstack([D[k][part][D[k]["teach"]] for k in rest]), np.concatenate([D[k]["y"][D[k]["teach"]] for k in rest])
            full = np.asarray(x.sum(axis=1)).ravel() > 0
            book = SGDClassifier(loss="log_loss", alpha=1e-5, random_state=0, class_weight="balanced").fit(x[full], y[full])
            for k in MONTHS:
                z = D[k][part][~D[k]["teach"]]
                said[k].append(np.where(np.asarray(z.sum(axis=1)).ravel() > 0, book.decision_function(z), np.nan))
        g = {k: 2 * E[k]["other"] + E[k]["short"] for k in MONTHS}
        base = {k: np.column_stack([E[k]["scores"][-1], g[k]]) for k in MONTHS}
        no = {k: D[k]["numbers"][~D[k]["teach"]] for k in MONTHS}
        mild = [i for i, n in enumerate(NAMES) if "accused" not in n]
        cols = {"numbers": lambda k: [base[k], no[k]], "numbers without accusations": lambda k: [base[k], no[k][:, mild]], "phrase books": lambda k: [base[k], np.column_stack(said[k])],
                "all": lambda k: [base[k], no[k], np.column_stack(said[k])]}
        taught = set(np.concatenate([D[k]["who"] for k in rest]))
        new = np.array([a not in taught for a in E[m]["who"]])
        y, gg, s = E[m]["y"][new], g[m][new], E[m]["scores"][-1][new]
        over = lambda v: v > np.array([np.quantile(v[~y & (gg == q)], .97) if (~y & (gg == q)).any() else np.inf for q in range(4)])[gg]
        b, text = over(s), []
        for w in ways:
            x, t = np.concatenate([np.column_stack(cols[w](k)) for k in rest]), np.concatenate([E[k]["y"] for k in rest])
            runs = []
            for r in range(3):
                u = np.random.default_rng(r).random(len(x)) < .8
                runs.append(over(P.trees(r).fit(x[u], t[u]).decision_function(np.column_stack(cols[w](m))[new])))
            f = np.mean([q[y].mean() for q in runs])
            gains[w].append(f - b[y].mean())
            text.append(f"{w} {f:.1%} ({min(q[y].mean() for q in runs):.1%} to {max(q[y].mean() for q in runs):.1%})")
        age = np.array([D[m]["age"].get(a) or np.nan for a in E[m]["who"][new]], float)
        aged = ""
        if np.isfinite(age[y]).any():
            o = y & (age > np.nanquantile(age[y], .7))
            old.append(np.mean([q[o].mean() for q in runs]) - b[o].mean())
            aged = f" | oldest 30% of the banned: {b[o].mean():.1%} -> {np.mean([q[o].mean() for q in runs]):.1%}"
        print(f"{m}, {y.sum()} banned, {(~y).sum()} random | detector {b[y].mean():.1%} | " + " | ".join(text) + aged, flush=True)
    for w, v in gains.items():
        print(f"{w}: mean gain {np.mean(v):+.1%}, months with a gain {sum(x > 0 for x in v)} of {len(v)}")
    print(f"all, only the oldest 30% of the banned: mean gain {np.mean(old):+.1%} ({len(old)} months)")


def posts(folder: Path, name: str, kind: str = "others") -> None:
    """do the numbers still add something when the posts are there already? The same way, with fair limits for heavy and over 18 posters"""
    A = {m: P.asked(folder, name, m) for m in MONTHS}
    common = [n for n in A[MONTHS[0]][5] if all(n in a[5] for a in A.values())]
    one = {m: np.column_stack([a[2], a[3], a[4][:, [a[5].index(n) for n in common]]]) for m, a in A.items()}
    two = {}
    for m in MONTHS:
        d = joblib.load(folder / f"{kind}_{m}.joblib")
        assert list(d["who"][~d["teach"]]) == list(A[m][0])
        two[m] = np.column_stack([one[m], d["numbers"][~d["teach"]]])
    gain = []
    for m in MONTHS:
        who, y, s, g, h, n, _ = A[m]
        rest = [k for k in MONTHS if k != m]
        new = ~np.isin(who, np.concatenate([A[k][0] for k in rest]))
        t, crowd, out = np.concatenate([A[k][1] for k in rest]), P.crowds(h, n), []
        for table in (one, two):
            x = np.concatenate([table[k] for k in rest])
            out.append([])
            for r in range(3):
                u = np.random.default_rng(r).random(len(x)) < .8
                v = P.trees(r).fit(x[u], t[u]).decision_function(table[m])[new]
                out[-1].append(P.fair_share(v, y[new], g[new], crowd[new])[y[new]].mean())
        gain.append(np.mean(out[1]) - np.mean(out[0]))
        print(f"{m}: with posts {np.mean(out[0]):.1%} ({min(out[0]):.1%} to {max(out[0]):.1%}), with posts and the new numbers {np.mean(out[1]):.1%} ({min(out[1]):.1%} to {max(out[1]):.1%})", flush=True)
    print(f"mean gain {np.mean(gain):+.1%}, months with a gain {sum(x > 0 for x in gain)} of {len(gain)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["read"] and len(sys.argv) == 5:
        read(Path(sys.argv[2]), *sys.argv[3:])
    elif sys.argv[1:2] == ["test"] and len(sys.argv) == 4:
        test(Path(sys.argv[2]), sys.argv[3])
    elif sys.argv[1:2] == ["posts"] and len(sys.argv) in (4, 5):
        posts(Path(sys.argv[2]), *sys.argv[3:])
    else:
        sys.exit(__doc__)
