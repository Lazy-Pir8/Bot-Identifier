"""
Two versions of the detector on the same accounts of a finished month. Results: docs/18.
Accounts seen in any other month or in the model's data are left out. All fair random accounts, and MOST banned ones.

With "half" at the end: accounts of half B of that month instead (never used for training or limits).

Usage: python scripts/compare_versions.py run CODE_FOLDER MONTH_FOLDER OUT.json [half]     CODE_FOLDER: the repository, or a git worktree of an older commit
       python scripts/compare_versions.py show OLD.json NEW.json
"""
import asyncio
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

HERE = Path(__file__).resolve().parents[1]
MOST = 4000


def _work(item):
    code, items = item
    sys.path[:0] = [code, code + "/scripts"]
    from month_signals import _chunk
    from src.features.text_forensics import _ANY_WORD, _ENGLISH, _kept
    out = []
    for r, (a, comments, _) in zip(asyncio.run(_chunk(items)), items):
        w = [x for t in _kept([c["body"] for c in comments])[:100] for x in _ANY_WORD.findall(t.lower())]
        kind = "under 60 words" if len(w) < 60 else "other language" if sum(x in _ENGLISH for x in w) < .15 * len(w) else "English"
        places = [c["subreddit"] for c in comments]
        out.append((r["author"], r["label"], kind, float(np.median([len(c["body"]) for c in comments])), len(comments), max(set(places), key=places.count)))
    return out


def run(code: str, folder: Path, out: Path, half_b: bool = False) -> None:
    code = str(Path(code).resolve())
    sys.path[:0] = [code, code + "/scripts"]
    import conversations
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    data = HERE / "data" / "external"
    seen = [str(f) for f in data.glob("stream_2025-*/signals.parquet") if f.parent.resolve() != folder.resolve()] + [str(data / "bot_lab" / "habits.parquet")]
    con.execute("CREATE TEMP TABLE seen AS SELECT DISTINCT author FROM read_parquet(?, union_by_name = true)", [seen])
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")      # as in word_analysis.py
    use = "half(author) = 1" if half_b else "author NOT IN (SELECT author FROM seen)"
    who = con.execute(f"""SELECT author, "group" = 'random' FROM read_parquet(?) WHERE {use} AND ("group" = 'random' AND hash(author || 'y') % 5 = 0 OR "group" = 'BotBouncer list, banned')
                          QUALIFY row_number() OVER (PARTITION BY "group" ORDER BY hash(author || 'c')) <= {MOST}""", [str(folder / "signals.parquet")]).fetchall()
    names, random = [a for a, _ in who], {a for a, r in who if r}
    con.execute("""CREATE TEMP TABLE own AS SELECT * FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
                   QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000""", [str(folder / "own_kept.parquet"), names])
    con.execute("CREATE TEMP TABLE parents AS SELECT * FROM read_parquet(?) WHERE id IN (SELECT substr(parent_id, 4) FROM own)", [str(folder / "parents_kept.parquet")])
    con.execute("CREATE TEMP TABLE replies AS SELECT * FROM read_parquet(?) WHERE substr(parent_id, 4) IN (SELECT id FROM own)", [str(folder / "replies_kept.parquet")])
    habits = {r.pop("name"): r for r in conversations.gather(con, dict.fromkeys(names, "all"), 10)["all"]}
    hist: dict = {}
    # The account number shows the age. Months read before 2026-12-26 lack it
    number = "author_fullname" if any(c == "author_fullname" for c, *_ in con.execute("DESCRIBE own").fetchall()) else "NULL"
    for i, a, b, s, t, p, l, score, ed, own, full in con.execute(f"SELECT id, author, body, subreddit, created_utc, parent_id, link_id, score, edited, is_submitter, {number} FROM own ORDER BY created_utc DESC").fetchall():
        hist.setdefault(a, []).append({"id": i, "body": b, "subreddit": s, "created_utc": float(t), "score": score or 0, "permalink": "", "submission_id": l, "parent_id": p, "edited": bool(ed), "is_submitter": own, "author_fullname": full})
    items = [(a, c, habits.get(a, {})) for a, c in hist.items()]
    with ProcessPoolExecutor(6) as pool:
        got = [x for part in pool.map(_work, [(code, items[k::24]) for k in range(24)]) for x in part]
    out.write_text(json.dumps([(a in random, a, *x) for a, *x in got]))
    print(len(got), "accounts,", sum(a in random for a, *_ in got), "random")


def show(old: Path, new: Path) -> None:
    o, n = ({r[1]: r for r in json.loads(Path(f).read_text())} for f in (old, new))
    names = sorted(set(o) & set(n))
    rnd = np.array([n[a][0] for a in names])
    lo, ln, kind = (np.array([d[a][i] for a in names]) for d, i in ((o, 2), (n, 2), (n, 3)))
    length, count = (np.array([n[a][i] for a in names]) for i in (4, 5))
    rng = np.random.default_rng(1)

    def pct(x) -> str:
        if not len(x):
            return "-"
        d = rng.binomial(len(x), x.mean(), 2000) / len(x)
        return f"{x.mean():6.2%} ({np.quantile(d, .025):.1%} to {np.quantile(d, .975):.1%})"

    print(f"{(~rnd).sum()} banned, {rnd.sum()} random, the same accounts for both versions")
    # One factory can decide the whole result, so the largest places of banned accounts are also shown apart
    place = np.array([n[a][6] for a in names])
    largest = max(set(place[~rnd]), key=lambda p: (place[~rnd] == p).sum())
    for name, u in (("all", rnd | True), (f"only r/{largest}", place == largest), (f"without r/{largest}", place != largest), ("English", kind == "English"), ("other language", kind == "other language"), ("under 60 words", kind == "under 60 words"), ("median under 40 characters", length < 40), ("10 to 14 comments", count < 15), ("15 or more", count >= 15)):
        for g, r in (("banned", ~rnd), ("random", rnd)):
            print(f"  {name:28s} {g} {(u & r).sum():5d}   BOT before {pct(lo[u & r] == 'BOT')}   now {pct(ln[u & r] == 'BOT')}   BOT or SUSPECT before {np.isin(lo[u & r], ('BOT', 'SUSPECT')).mean():.1%}, now {np.isin(ln[u & r], ('BOT', 'SUSPECT')).mean():.1%}")
    for g, r in (("banned", ~rnd), ("random", rnd)):
        a, b = ((lo != "BOT") & (ln == "BOT") & r).sum(), ((lo == "BOT") & (ln != "BOT") & r).sum()
        print(f"  {g}: newly BOT {a}, no longer BOT {b};  HUMAN before {(lo[r] == 'HUMAN').mean():.1%}, now {(ln[r] == 'HUMAN').mean():.1%}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"] and len(sys.argv) in (5, 6):
        run(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5:] == ["half"])
    elif sys.argv[1:2] == ["show"] and len(sys.argv) == 4:
        show(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
