"""
Does the phrase book (scripts/phrase_book.py) recognise bots made in rounds 2 and 3 of the bot lab? It never learned from any of them.
With "learn" it learns from the bots of round 1 first, as the trees did. Results: docs/22, section 7.
Limits: over which 3% of the random accounts of half B are, one for short writers and one for the others.

Usage: python scripts/book_on_lab.py FOLDER [learn]
"""
import json
import math
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from phrase_book import main as book
from src.features.habits import habits
from src.models.learned import SHORT, _model, _sum
from text_net import BYTES, LINK, SEEN, USER, load

TREES, BOOK = 0.68, 0.42        # docs/22, section 4


def lab(round_: int) -> list:
    code = ("import json,sys;sys.path[:0]=['scripts'];from lab_round2_results import histories;from lab_round2 import kind;"
            "print(json.dumps([(kind(int(n)),w,c) for (w,n),c in histories().items()]))")
    return json.loads(subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**os.environ, "LAB_ROUND": str(round_)}, capture_output=True, text=True, check=True).stdout)


def numbers(comments: list[dict]) -> np.ndarray:
    t = np.zeros((SEEN, BYTES), np.uint8)
    for i, c in enumerate(comments[:SEEN]):
        b = USER.sub("\x02", LINK.sub("\x01", c["body"])).encode()[:BYTES]
        t[i, :len(b)] = np.frombuffer(b, np.uint8)
    return t


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    rows, text = [], []
    for n in (2, 3):
        for kind, writer, comments in lab(n):
            if not (h := habits(comments)):
                continue
            text.append(numbers(comments))
            rows.append((n, kind, "real " + writer[5:] if writer.startswith("real") else writer, _sum([float(h.get(x, math.nan)) for x in _model()["habits"]]), h["median length"] < SHORT))
    first = []
    if "learn" in sys.argv:
        from lab_results import histories
        first = [numbers(c) for (w, _), c in histories().items() if w.startswith(("claude", "gemini"))]
        print(len(first), "bots of round 1 to learn from")
    page = book(folder, others=np.stack(first + text), bots=len(first))[len(first):]

    _, _, author, random, month, a = load(folder)
    kept = np.load(folder / "trees.npz")
    place = {k: i for i, k in enumerate(kept["key"])}
    at = np.array([place.get(f"{x} {m}", -1) for x, m in zip(author, month)])
    tree, short, words = kept["score"][at], kept["short"][at], np.load(folder / f"scores_book_words{'_lab' * bool(first)}.npy")
    u = (at >= 0) & ~a & random
    over = {}
    for name, real, bots in (("trees", tree, np.array([r[3] for r in rows])), ("book", words, page), ("both", TREES * tree + BOOK * words, TREES * np.array([r[3] for r in rows]) + BOOK * page)):
        line = [np.quantile(real[u & (short == s)], .97) for s in (False, True)]
        over[name] = np.array([b > line[r[4]] for b, r in zip(bots, rows)])
    groups = defaultdict(list)
    for i, (n, kind, writer, *_) in enumerate(rows):
        real = writer.startswith("real")
        groups[f"round {n}, {writer}"].append(i)
        if not real:
            groups[f"round {n}, all bots"].append(i)
            groups[f"round {n}: {kind}"].append(i)
    print(f"{'':46s} accounts  trees  book  both")
    for g in sorted(groups):
        i = groups[g]
        print(f"{g:46s} {len(i):8d}  " + "  ".join(f"{over[k][i].sum():4d}" for k in over))


if __name__ == "__main__":
    main()
