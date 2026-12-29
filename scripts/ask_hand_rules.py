"""
What the complete detector of now says about the accounts of the exams, as numbers that Argus can learn from. Plan: docs/22, section 42.

Usage: python scripts/ask_hand_rules.py FOLDER NAME ACCOUNTS MONTH [MONTH ...]      up to ACCOUNTS banned and as many random ones; writes FOLDER/hand_rules_MONTH.npz
"""
import asyncio
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from whole_detector import ROOT, history

CLUES = ("BOT 2, SUSPECT 1", "score", "never sleeps", "alike", "bursts")


def work(items):
    import evaluate
    import src.models.bot_classifier as c
    c.deckard_score = lambda *_: None            # the detector of now, without Deckard
    evaluate._blind = lambda comments: comments[:1]
    return [(r["name"], [{"BOT": 2, "SUSPECT": 1}.get(v["label"], 0), v["score"], v["never_sleeps"], v["resemblance"], v["burst"]]) for r in asyncio.run(evaluate._chunk(items)) for v in [r["visible"]]]


def main(folder: Path, name: str, n: int, months: list[str]) -> None:
    from src.collectors.reddit_collector import clean_username
    for month in months:
        begun, e = time.time(), np.load(folder / f"exam_{name}_{month}.npz")
        y, rng = e["y"].astype(bool), np.random.default_rng(1)
        who = [str(a) for u in (y, ~y) for a in e["who"][rng.permutation(np.flatnonzero(u))[:n]]]
        known, said = dict(zip(e["who"], y)), {}
        with ProcessPoolExecutor(6) as pool:
            for j in range(0, len(who), 1200):         # in parts, so that the memory stays small
                hist, items = history(ROOT / "data" / "external" / f"stream_{month}", who[j:j + 1200]), []
                for a, c in hist.items():
                    try:
                        clean_username(a)
                        items.append((a, c))
                    except ValueError:
                        pass
                said |= dict(r for part in pool.map(work, [items[k::12] for k in range(12)]) for r in part)
        names, x = np.array(list(said)), np.array(list(said.values()), float)
        b = np.array([known[a] for a in names])
        np.savez(folder / f"hand_rules_{month}.npz", who=names, x=x, y=b)
        print(f"{month}: {b.sum()} banned, {(~b).sum()} random | BOT {(x[b, 0] == 2).mean():.1%} / {(x[~b, 0] == 2).mean():.1%} | {time.time() - begun:.0f} s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:])
