"""
The complete detector before and after Deckard moved in, on the same accounts. Deckard's scores come from the exam (checked with scripts/deckard_same.py). Results: docs/22, section 32.

Usage: python scripts/whole_detector.py FOLDER NAME MONTH [ACCOUNTS]
If argus_reads.joblib is in FOLDER and did not learn from MONTH, Argus who reads titles takes part too (docs/22, section 41).
"""
import asyncio
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def work(job):
    import evaluate
    import src.models.bot_classifier as c
    items, said = job
    c.deckard_score = lambda name, comments, posts: said.get(name)
    evaluate._blind = lambda comments: comments[:1]          # the run with hidden names is not needed here
    return [(r["name"], r["visible"]["label"]) for r in asyncio.run(evaluate._chunk(items))]


def history(data: Path, who: list[str]) -> dict:
    """The newest 1,000 comments of each account, as the detector wants them"""
    hist: dict = {}
    has = {r[0] for r in duckdb.execute("DESCRIBE SELECT * FROM read_parquet(?)", [str(data / "own_kept.parquet")]).fetchall()}
    number = "author_fullname" if "author_fullname" in has else "NULL"      # October and December 2025 were read without it
    for a, *c in duckdb.execute(f"""SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id, coalesce(score, 0), coalesce(edited, false), is_submitter, {number} FROM read_parquet(?)
            WHERE author IN (SELECT unnest(?)) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""", [str(data / "own_kept.parquet"), who]).fetchall():
        hist.setdefault(a, []).append(dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id", "score", "edited", "is_submitter", "author_fullname"), c)) | {"permalink": ""})
    return hist


def main(folder: Path, name: str, month: str, n: int = 1500) -> None:
    from src.collectors.reddit_collector import clean_username
    from src.models.deckard import verdict
    d, fair = joblib.load(folder / f"{name}.joblib")["limits"], json.loads((folder / "deckard_fair.json").read_text())
    e, data = np.load(folder / f"exam_{name}_{month}.npz"), ROOT / "data" / "external" / f"stream_{month}"
    group = 2 * e["other"].astype(int) + e["short"]
    i = np.concatenate([np.random.default_rng(1).permutation(np.flatnonzero(u))[:n] for u in (e["y"], ~e["y"])])
    who = list(e["who"][i])
    posts = {a: (k, o) for a, k, o in duckdb.execute("SELECT author, count(*), avg(over_18::INT) > .5 FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1", [str(data / "posts.parquet"), who]).fetchall()}
    hist = history(data, who)
    say = {}
    for k in i:
        a = e["who"][k]
        say[a] = verdict(float(e["scores"][-1][k]), float(e["scores"][1][k]), group[k], d, fair, *posts.get(a, (0, False)))
    loose = {a: verdict(float(e["scores"][-1][k]), float(e["scores"][1][k]), group[k], d, fair, 0, False) for k in i if (a := e["who"][k])}
    ways = [("before", {}), ("Deckard, fair limits", say), ("Deckard, one limit", loose)]
    if (folder / "argus_reads.joblib").exists() and month not in (g := joblib.load(folder / "argus_reads.joblib"))["months"]:
        from argus_reads import judged, part, read, table
        b = read(folder, name, month, False)[1]
        flag = dict(zip(b["who"], judged(g["judges"], table(b, g["books"], g["names"]), part(b["who"])) > g["limits"][b["cell"]]))
        ways.append(("Argus who reads", {a: replace(v, bot=bool(flag[a]), suspect=v.bot or v.suspect, held_back=False) for a, v in loose.items()}))
    items = []
    for a in who:
        try:
            clean_username(a)
            items.append((a, hist[a]))
        except ValueError:
            pass
    banned, label = dict(zip(e["who"][i], e["y"][i])), {}
    with ProcessPoolExecutor(5) as pool:
        for text, said in ways:
            label[text] = dict(r for part in pool.map(work, [(items[j::20], said) for j in range(20)]) for r in part)
            for kind, u in (("banned", True), ("random", False)):
                q = [label[text][a] for a, _ in items if banned[a] == u]
                c = Counter(q)
                heavy = [label[text][a] == "BOT" for a, _ in items if banned[a] == u and posts.get(a, (0, 0))[0] >= 20]
                print(f"{month}, {text:22s} {kind} {len(q)}: BOT {c['BOT'] / len(q):.1%}, SUSPECT {c['SUSPECT'] / len(q):.1%} | heavy posters {len(heavy)}: BOT {np.mean(heavy) if heavy else 0:.1%}", flush=True)
    rng = np.random.default_rng(1)
    for text in list(label)[1:]:
        for kind, u in (("banned", True), ("random", False)):
            x = np.array([(label[text][a] == "BOT") - float(label["before"][a] == "BOT") for a, _ in items if banned[a] == u])
            v = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
            print(f"{text} minus before, {kind}: {x.mean():+.1%} (95% interval {np.quantile(v, .025):+.1%} to {np.quantile(v, .975):+.1%})")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:]))
