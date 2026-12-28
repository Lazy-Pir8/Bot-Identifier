"""
Deckard: decision trees over the habits, the writing style beside known accounts, and a phrase book (docs/22, sections 18, 28 and 32).
Its file holds names of accounts, so it is not in the repository. DECKARD_FOLDER has to point to a folder with next_1.joblib, deckard_fair.json and the model of
the writing style (luar_mud), DECKARD_PACKAGES to the folders with PyTorch and transformers if they are not installed. Without it the detector uses the old learned trees.
"""
import json
import logging
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEW = 10                # comments. With fewer it never learned anything
HEAVY = 20              # posts in 30 days
log = logging.getLogger(__name__)


@dataclass
class DeckardScore:
    score: float        # over 0: over its limit for BOT
    bot: bool
    suspect: bool
    held_back: bool     # BOT for everybody else, but this account posts a lot or mostly over 18, where many real people are over the limit


@lru_cache(maxsize=1)
def _load():
    folder = os.environ.get("DECKARD_FOLDER")
    if not folder:
        return None
    try:
        sys.path += [p for p in [str(ROOT / "scripts"), *os.environ.get("DECKARD_PACKAGES", "").split(os.pathsep)] if p and p not in sys.path]
        os.environ.setdefault("STYLE_ON", "cpu")
        import joblib
        from writing_style import styles
        folder = Path(folder)
        return joblib.load(folder / "next_1.joblib"), json.loads((folder / "deckard_fair.json").read_text(encoding="utf-8")), styles(str(folder / "luar_mud"))
    except Exception:       # a missing package or file must not stop the detector, but it has to be seen
        log.exception("Deckard could not be loaded, the old learned trees are used")
        return None


def raw_scores(accounts: list[tuple[str, list[dict]]], loaded) -> list[tuple[dict, float, float, int]]:
    """(name, comments newest first) -> habits, score with everything, score of the habits alone, group. The same steps as scripts/build_next.py exam"""
    import numpy as np
    from book_on_lab import numbers
    from build_next import ask_book, closeness, groups
    from src.features.habits import habits
    from stack_book import words
    d, _, ask = loaded
    found = [habits(c) for _, c in accounts]
    m = np.array([[np.nan if (v := h.get(k)) is None else float(v) for k in d["names"]] for h in found])
    m[:, d["names"].index("account age")] = np.nan
    g = groups(m, d["names"])
    said = ask_book(d["book"], words(np.stack([numbers(c) for _, c in accounts])))
    said[g >= 2] = np.nan
    style = ask([[x["body"] for x in c][:48] for _, c in accounts])[:, :512]
    full = np.column_stack([m, closeness(style, np.array([a for a, _ in accounts]), d["known"]), said])
    book, alone = (np.mean([q.decision_function(x) for q in d["models"][k]], axis=0) for k, x in (("book", full), ("habits", m)))
    return [(h, float(a), float(b), int(k)) for h, a, b, k in zip(found, book, alone, g)]


def verdict(book: float, alone: float, group: int, limits: dict, fair: dict, posts: int, adult: bool) -> DeckardScore:
    line = limits["book"][.03][group]
    own = max(line, fair["20 or more posts"] if posts >= HEAVY else fair["mostly over 18"] if adult else line)
    return DeckardScore(round(book - own, 3), book > own, book > limits["book"][.05][group] or alone > limits["habits"][.03][group], line < book <= own)


def deckard_score(name: str, comments: list[dict], posts: list[dict]) -> DeckardScore | None:
    """comments: dated, newest first. None: Deckard is not here, or there is too little to read"""
    if len(comments) < FEW or not (loaded := _load()):
        return None
    from src.features.habits import habits
    if not habits(comments):
        return None
    _, book, alone, group = raw_scores([(name, comments[:1000])], loaded)[0]
    newest = max(float(c["created_utc"]) for c in comments)
    recent = [p for p in posts if float(p.get("created_utc") or 0) > newest - 30 * 86400]
    adult = [bool(p.get("over_18")) for p in recent if p.get("over_18") is not None]
    return verdict(book, alone, group, loaded[0]["limits"], loaded[1], len(recent), bool(adult) and sum(adult) * 2 > len(adult))
