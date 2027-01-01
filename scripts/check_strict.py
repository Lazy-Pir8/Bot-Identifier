"""
Was the exam of the stricter Argus (Rhadamanthys) done right? Everything after the habits is calculated again with its own code, plus the questions the exam didn't ask. Nothing is adjusted. Results: docs/27, section 18.

Usage: BOUNCER_LIST=... python scripts/check_strict.py FOLDER NAME MONTH
"""
import hashlib
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

from argus_reads import ROOT, read, table
from src.features.account_number import created

folder, name, month = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
team, strict = joblib.load(folder / "best_team.joblib"), joblib.load(folder / "strict_argus.joblib")
b, d = read(folder, name, month, False)[1], ROOT / "data" / "external" / f"stream_{month}"
who, y, con = b["who"], b["y"].astype(bool), duckdb.connect()
con.execute("SET threads = 3; SET memory_limit = '2GB'")

# own calculation: crowd straight from the posts and the comments, scores account by account of each fifth, limits one by one
posts = {a: v for a, *v in con.execute("SELECT author, count(*), avg(over_18::INT) FROM read_parquet(?) GROUP BY 1", [str(d / "posts.parquet")]).fetchall()}
life = {a: (t - born) / 86400 for a, n, t in con.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) GROUP BY 1", [str(d / "own_kept.parquet")]).fetchall() if (born := created(n))}
age, X, v = np.array([life.get(a, np.nan) for a in who]), table(b, team["books"], team["names"]), np.zeros(len(who))
fifth = [int(hashlib.sha256(f"five{a}".encode()).hexdigest(), 16) % 5 for a in who]
for k in range(5):
    u = np.flatnonzero(np.array(fifth) == k)
    for judge in team["judges"][k]:
        v[u] += judge.decision_function(X[u]) / len(team["judges"][k])
L = strict["limits"]
sure, maybe = (np.array([s > L[t][int(c) * 2 + bool(a < strict["new"])] for s, c, a in zip(v, b["cell"], age)]) for t in ("almost surely", "with maybe"))
rate = lambda f, u=slice(None): f"{f[u][y[u]].mean():.1%} / {f[u][~y[u]].mean():.2%}"
h = np.load(folder / f"hand_rules_{month}.npz")
hand = dict(zip(h["who"], h["x"][:, 0]))
now = np.array([hand.get(a, np.nan) for a in who]) == 2
limit = [max([team["limits"][int(c)]] + [team["limits"]["new"]] * bool(a < team["new"])) for c, a in zip(b["cell"], age)]
argus = v > np.array(limit)
print(f"{month}: {y.sum()} banned, {(~y).sum()} random\n1. calculated again: almost surely {rate(sure)}, with maybe {rate(maybe)} | Basanos {rate(argus & now)}, with maybe {rate(argus | now)}")
assert not (sure & ~maybe).any() and len(set(who)) == len(who)
n, x = (np.array([posts.get(a, (0, 0))[i] for a in who], float) for i in (0, 1))
for c, t in ((4, "20 or more posts"), (5, "mostly over 18")):
    u = b["cell"] == c
    print(f"   crowd '{t}': {u.sum()} accounts, posts {n[u].min():.0f} to {n[u].max():.0f}, over 18 share {x[u].min():.2f} to {x[u].max():.2f}")
if (old := folder / f"count_{month}.npz").exists():
    q = np.load(old)
    at = dict(zip(q["who"], q["v"])) if {"who", "v"} <= set(q.files) else {}
    both = [(s, at[a]) for a, s in zip(who, v) if a in at]
    print(f"2. scores saved before the exam ({', '.join(q.files)}): {len(both)} accounts in both, largest difference {max((abs(p - r) for p, r in both), default=float('nan')):.2g}")
known = set()
for m in team["months"]:
    f = ROOT / "data" / "external" / f"stream_{m}" / "signals.parquet"
    known |= {a for a, in con.execute("SELECT author FROM read_parquet(?)", [str(f)]).fetchall()}
seen = np.array([a in known for a in who])
print(f"3. also in June to December 2025: {(seen & y).sum()} banned, {(seen & ~y).sum()} random. Only the others: new {rate(sure, ~seen)}, with maybe {rate(maybe, ~seen)} | Basanos {rate(argus & now, ~seen)}")
last = {a: t for a, t in con.execute("SELECT author, max(created_utc) FROM read_parquet(?) GROUP BY 1", [str(d / "own_kept.parquet")]).fetchall()}
place = dict(con.execute("SELECT author, mode(subreddit) FROM read_parquet(?) GROUP BY 1", [str(d / "own_kept.parquet")]).fetchall())
hour = np.array([(last[a] - life[a] * 86400) // 3600 if a in life else -1 - i for i, a in enumerate(who)])
for t, key in (("made in the same hour", hour), ("same main community", np.array([place.get(a, "") for a in who]))):
    names, count = np.unique(key[y], return_counts=True)
    out = ~np.isin(key, names[np.argsort(-count)[:10]])
    print(f"4. without the ten largest groups '{t}' ({np.sort(count)[::-1][:10].sum()} banned): new {rate(sure, out)} | Basanos {rate(argus & now, out)}")
for k in range(4):
    u = b["g"] == k
    if (u & ~y).sum() >= 30:
        print(f"5. Deckard's group {k} ({(u & y).sum()} banned, {(u & ~y).sum()} random): new {rate(sure, u)}, with maybe {rate(maybe, u)} | Basanos {rate(argus & now, u)}, with maybe {rate(argus | now, u)}")
print("6. is it a leak, or only other accounts? Random accounts hit, known from 2025 | new in this month, inside the same age")
band = np.digitize(np.nan_to_num(age, nan=1e9), [90, 365, 730, 1e8])
weight = {s: [] for s in "kn"}
for k, t in enumerate(("under 90 days", "90 days to 1 year", "1 to 2 years", "over 2 years", "age unknown")):
    p, q = (~y & (band == k) & z for z in (seen, ~seen))
    if p.sum() and q.sum():
        print(f"   {t}: {sure[p].mean():.2%} of {p.sum()} | {sure[q].mean():.2%} of {q.sum()}")
        weight["k"].append(sure[p].mean() * (~y & (band == k)).sum()), weight["n"].append(sure[q].mean() * (~y & (band == k)).sum())
if weight["k"]:
    print(f"   same mixture of ages: {sum(weight['k']) / (~y).sum():.2%} | {sum(weight['n']) / (~y).sum():.2%}")
