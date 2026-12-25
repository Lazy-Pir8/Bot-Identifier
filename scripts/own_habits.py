"""
Conversation habits that need only an account's own comments, on the labelled modern sets.
Results: docs/12, section 9.

Usage: python scripts/own_habits.py
"""
import statistics as st
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from conversations import auc
from labelled_sets import enough, load
from src.features.text_forensics import _kept
from word_analysis import half


def habits(comments: list[dict]) -> dict:
    times = sorted(c["created_utc"] for c in comments)
    gaps = [b - a for a, b in zip(times, times[1:])]
    parents = Counter(c["parent_id"] for c in comments)
    own = {c["id"].removeprefix("t1_") for c in comments}
    texts = _kept([c["body"] for c in comments])
    return {
        "starts a thread": sum(c["parent_id"].startswith("t3_") for c in comments) / len(comments),
        "answers itself": sum(c["parent_id"][3:] in own for c in comments) / len(comments),
        "answers the same comment twice": 1 - len(parents) / len(comments),
        "asks a question": sum("?" in t for t in texts) / len(texts),
        "says you or your": sum(" you" in f" {t.lower()}" for t in texts) / len(texts),
        "subreddits, per comment": len({c["subreddit"] for c in comments}) / len(comments),
        "share in its main subreddit": Counter(c["subreddit"] for c in comments).most_common(1)[0][1] / len(comments),
        "next comment within 60 seconds": sum(g <= 60 for g in gaps) / max(len(gaps), 1),
        "next comment within 5 minutes": sum(g <= 300 for g in gaps) / max(len(gaps), 1),
        "median hours between comments": st.median(gaps) / 3600 if gaps else 0,
        "score, median": st.median(c["score"] for c in comments),
        "comments with score 1": sum(c["score"] == 1 for c in comments) / len(comments),
    }


if __name__ == "__main__":
    data = load()
    for title in ("BotBouncer 2026", "BotSim-24", "Palmer 2020"):
        rows = {(l, h): [habits(c[:100]) for a, c in enough(data[title][l], 10).items() if half(a) == h] for l in ("BOT", "HUMAN") for h in (0, 1)}
        print(f"\n{title}   AUC half A, half B   median bot, person   shares: never / always, bot and person")
        for k in rows["BOT", 0][0]:
            b, p = ([r[k] for h in (0, 1) for r in rows[l, h]] for l in ("BOT", "HUMAN"))
            a = [auc([r[k] for r in rows["BOT", h]], [r[k] for r in rows["HUMAN", h]]) for h in (0, 1)]
            print(f"  {k:32s} {a[0]:.2f} {a[1]:.2f}   {st.median(b):8.3f} {st.median(p):8.3f}")
        for low in (0.7, 0.8, 0.9, 1.0):
            print(f"  starts a thread in {low:.0%} or more:", *(f"{l} {sum(r['starts a thread'] >= low for h in (0, 1) for r in rows[l, h])}/{sum(len(rows[l, h]) for h in (0, 1))}" for l in ("BOT", "HUMAN")))
