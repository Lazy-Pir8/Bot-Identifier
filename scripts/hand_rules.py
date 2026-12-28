"""
Only the hand rules of the present detector: its learned trees may not say BOT here (src is not changed). Alone, and beside the frozen new detector.
On the old sets and random people of June 2014, and on 1,500 banned and 1,500 random accounts of half B per month. Results: docs/23, section 15.

Usage: python scripts/hand_rules.py FOLDER NAME MONTH ...      after scripts/old_bots.py test and scripts/build_next.py exam
"""
import asyncio
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def work(items):
    import evaluate
    import src.models.bot_classifier as c
    from src.models.learned import learned_score
    c.learned_score = lambda comments: replace(learned_score(comments), bot=False, suspect=False)
    return asyncio.run(evaluate._chunk(items))


def rules(history: dict) -> dict[str, bool]:
    from src.collectors.reddit_collector import clean_username
    items = []
    for a, c in history.items():
        try:
            clean_username(a)
            items.append((a, c))
        except ValueError:
            pass
    parts = [items[i::20] for i in range(20)]
    with ProcessPoolExecutor(4) as pool:
        return {r["name"]: r["visible"]["label"] == "BOT" for part in pool.map(work, [p for p in parts if p]) for r in part}


def line(text: str, a: dict, b: dict) -> None:
    who = [w for w in a if w in b]
    x, y = np.array([a[w] for w in who]), np.array([b[w] for w in who])
    print(f"{text:30s} {len(who):5d} | hand rules {x.mean():6.1%} | new detector {y.mean():6.1%} | one of them {(x | y).mean():6.1%}", flush=True)


def main(folder: Path, name: str, months: list[str]) -> None:
    import duckdb
    import joblib
    from old_bots import groups
    new = json.loads((folder / f"old_bots_{name}.json").read_text(encoding="utf-8"))
    for g, users in groups().items():
        line(g, rules({a: [{"permalink": "", "submission_id": "", "score": 0} | x for x in c] for a, c in users.items() if a in new[g]}), new[g])
    limit = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])
    for m in months:
        e = np.load(folder / f"exam_{name}_{m}.npz")
        bot = e["scores"][-1] > limit[2 * e["other"] + e["short"]]
        for text, u in (("banned", e["y"]), ("random", ~e["y"])):
            i = np.random.default_rng(1).permutation(np.flatnonzero(u))[:1500]
            hist: dict = {}
            for a, *c in duckdb.execute("""SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id, coalesce(score, 0), coalesce(edited, false), is_submitter, author_fullname FROM read_parquet(?)
                    WHERE author IN (SELECT unnest(?)) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""",
                                        [str(ROOT / "data" / "external" / f"stream_{m}" / "own_kept.parquet"), list(e["who"][i])]).fetchall():
                hist.setdefault(a, []).append(dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id", "score", "edited", "is_submitter", "author_fullname"), c)) | {"permalink": ""})
            line(f"{m}, {text}", rules(hist), dict(zip(e["who"][i], bot[i])))


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3:])
