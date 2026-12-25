"""
Comments that stand in a person's name but were not written by them: messages of games and
apps, and similar. They are left out like erased comments (docs/12, section 9).

Two ways to find them:
  1. The list data/platform_messages.csv: texts that many accounts post in very few subreddits.
     Made by scripts/platform_messages.py. Common phrases ("Happy birthday!") are used by many
     accounts too, but all over Reddit.
  2. For texts not on the list: a text repeated in one subreddit only, by an account that
     writes ordinary, varied comments in other places.
"""
import csv
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from src.features.text_forensics import RESEMBLANCE_NORMAL, human_words, resemblance

LIST = Path(__file__).resolve().parents[2] / "data" / "platform_messages.csv"
KEY_LENGTH = 60
READ = 400               # characters read of each comment. Long texts full of brackets are very slow otherwise
KEY_LEAST = 12           # shorter texts say too little to be recognised

REPEATED_LEAST = 5       # way 2: the same text this often, in one subreddit
OTHERS_LEAST = 10        # and this many other comments, all different, elsewhere
OTHERS_HUMAN_WORDS = 0.6 # that read like a person's

_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)|https?://\S+")
_USER = re.compile(r"/?\bu/[\w-]+")
_NUMBER = re.compile(r"\d[\d.,:/]*")


def message_key(text: str) -> str:
    """The text without names, links and numbers, so that only the fixed part is left."""
    return _key(text[:READ])


@lru_cache(maxsize=50000)
def _key(text: str) -> str:
    plain = _NUMBER.sub("0", _USER.sub("USER", _LINK.sub("LINK", text)))
    return " ".join(re.findall(r"\w+", plain.lower()))[:KEY_LENGTH].strip()


@lru_cache(maxsize=1)
def known_messages() -> frozenset[str]:
    if not LIST.exists():
        return frozenset()
    with open(LIST, encoding="utf-8") as f:
        return frozenset(r["key"] for r in csv.DictReader(f) if r["use"] == "yes")


def is_platform_message(text: str) -> bool:
    return message_key(text) in known_messages()


def written_by_the_account(comments: list[dict]) -> list[dict]:
    """The comments without platform messages, in the same order."""
    left = [c for c in comments if not is_platform_message(c.get("body") or "")]
    groups: dict[str, list[dict]] = defaultdict(list)
    for c in left:
        key = message_key(c.get("body") or "")
        if len(key) >= KEY_LEAST:
            groups[key].append(c)
    drop: set[int] = set()
    for same in groups.values():
        places = {c.get("subreddit") for c in same}
        if len(same) < REPEATED_LEAST or len(places) != 1:
            continue
        others: dict[str, str] = {}
        for c in left:
            if c.get("subreddit") not in places and c.get("body"):
                others.setdefault(message_key(c["body"]), c["body"])
                if len(others) == 100:
                    break
        texts = list(others.values())
        # A bot with several templates also has "other comments". They must read like a person's.
        if len(texts) >= OTHERS_LEAST and human_words(texts) >= OTHERS_HUMAN_WORDS and resemblance(texts) < RESEMBLANCE_NORMAL:
            drop |= {id(c) for c in same}
    return [c for c in left if id(c) not in drop]
