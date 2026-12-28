"""
Only the hand rules of the present detector: its learned trees may not say BOT here (src is not changed). Alone, and beside the frozen new detector.
On the old sets and random people of June 2014, and on 1,500 banned and 1,500 random accounts of half B per month. Results: docs/23, section 15.

Usage: python scripts/hand_rules.py FOLDER NAME MONTH ...      after scripts/old_bots.py test and scripts/build_next.py exam
"""
import asyncio
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


FACTS = {"says it is a bot", "never sleeps", "same comment everywhere", "batch", "bot place"}      # always count
CHATGPT = 1669766400                                          # 30 November 2022. The other rules only count for accounts whose newest comment is older


def work(items):
    import evaluate
    import src.models.bot_classifier as c
    from src.models.learned import learned_score
    c.learned_score = lambda comments: replace(learned_score(comments), bot=False, suspect=False)
    seen, real = {}, evaluate.analyze_user

    async def noted(name, **k):
        r = await real(name, **k)
        seen.setdefault(name, why(r))
        return r
    evaluate.analyze_user = noted
    try:
        return [x | {"why": seen[x["name"]]} for x in asyncio.run(evaluate._chunk(items))]
    finally:
        evaluate.analyze_user = real


def why(r) -> list[str]:
    """all rules that alone are enough for BOT, or nearly"""
    text, l = " | ".join([*r.custom_notes, *r.meta_detail.notes]), r.linguistic_detail
    signs = {"says it is a bot": "declares itself a bot" in text, "never sleeps": r.temporal_detail.never_sleeps, "same comment everywhere": "Same Comment Everywhere" in text,
             "never answers anyone": "Never Answers Anyone" in text, "batch": "Batch:" in text, "bot place": "Bot Place:" in text, "even length": l.even_length,
             "agreeable and even": l.agreeable_and_even, "plain and even": l.plain_and_even}
    return [k for k, v in signs.items() if v] or ["only the sum of weaker signs"]


def rules(history: dict, reasons: dict | None = None) -> dict[str, bool]:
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
        rows = [r for part in pool.map(work, [p for p in parts if p]) for r in part]
    if reasons is not None:
        reasons |= {r["name"]: r["why"] for r in rows if r["visible"]["label"] == "BOT"}
    return {r["name"]: r["visible"]["label"] == "BOT" for r in rows}


def show(reasons: dict, bot: dict) -> None:
    """per rule: accounts with BOT where it fired / where it was the only rule / of those not found by the new detector"""
    for k, n in Counter(x for v in reasons.values() for x in v).most_common():
        only = [a for a, v in reasons.items() if v == [k]]
        print(f"      {k:30s}{n:5d}{len(only):5d}{sum(not bot.get(a, False) for a in only):5d}", flush=True)


def calendar(history: dict, bot: dict, reasons: dict) -> dict[str, bool]:
    return {a: b and (bool(FACTS & set(reasons[a])) or max(c["created_utc"] for c in history[a]) < CHATGPT) for a, b in bot.items()}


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
        note: dict = {}
        line(g, rules({a: [{"permalink": "", "submission_id": "", "score": 0} | x for x in c] for a, c in users.items() if a in new[g]}, note), new[g])
        show(note, new[g])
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
            note, found = {}, dict(zip(e["who"][i], bot[i]))
            said = rules(hist, note)
            line(f"{m}, {text}", said, found)
            line("   with the calendar", calendar(hist, said, note), found)
            show(note, found)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3:])
