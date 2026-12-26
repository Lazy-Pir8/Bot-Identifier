"""
Batches: accounts made in the same hour that write in the same subreddit and behave alike, far more of them than chance gives (docs/18,
sections 14 to 18). data/batches.json lists them as subreddit and hour of creation, without any account. Made by scripts/batch_table.py.
Only months we have read are in it, so no batch says nothing.
"""
import json
from functools import lru_cache
from pathlib import Path

from src.features.account_number import created

LIST = Path(__file__).resolve().parents[2] / "data" / "batches.json"


@lru_cache(maxsize=1)
def _batches() -> dict[str, frozenset[int]]:
    if not LIST.exists():
        return {}
    return {s: frozenset(h) for s, h in json.loads(LIST.read_text(encoding="utf-8"))["places"].items()}


def in_batch(comments: list[dict]) -> str:
    """The subreddit where this account sits in an alike batch, or nothing"""
    # The hour must be the one the table was made with, so it comes from the account number, never from a known creation date
    born = next((t for c in comments if (t := created(c.get("author_fullname")))), None)
    if born is None:
        return ""
    return next((s for s in dict.fromkeys(c.get("subreddit") or "" for c in comments) if int(born // 3600) in _batches().get(s, ())), "")
