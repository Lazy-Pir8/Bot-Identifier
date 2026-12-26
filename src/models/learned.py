"""
The learned model: 300 small decision trees over the habits of an account (docs/17).
Trained by scripts/train_trees.py on accounts banned by BotBouncer against random accounts.
Plain Python, no extra package needed.
"""
import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from src.features.habits import habits

MODEL = Path(__file__).resolve().parents[2] / "data" / "learned_model.json"
SHORT = 40                              # median characters. Short writers have their own limit
BUSY = 12                               # comments a day. People who comment a lot look more like bots, so they get a stricter limit
BOT_LIMIT, SUSPECT_LIMIT = "0.03", "0.05"   # share of random accounts over the limit, in training (question 31, docs/17)


@dataclass
class LearnedScore:
    measured: bool = False      # False with too few comments
    score: float = 0.0          # over 0: more like banned accounts than the BOT limit
    bot: bool = False
    suspect: bool = False
    reasons: list[str] = field(default_factory=list)


@lru_cache(maxsize=1)
def _model() -> dict:
    return json.loads(MODEL.read_text(encoding="utf-8"))


def _sum(values: list[float]) -> float:
    model = _model()
    total = model["start"]
    for tree in model["trees"]:
        node = tree[0]
        while node[0] >= 0:
            v = values[node[0]]
            left = node[2] if math.isnan(v) else v <= node[1]
            node = tree[node[3] if left else node[4]]
        total += node[1]
    return total


def learned_score(comments: list[dict]) -> LearnedScore:
    """comments: only comments, not posts, newest first"""
    found = habits(comments)
    if not found:
        return LearnedScore()
    model = _model()
    values = [float(found.get(name, math.nan)) for name in model["habits"]]
    group = "short" if found["median length"] < SHORT else "others"
    total = _sum(values)
    busy = found.get("comments a day", 0) >= BUSY
    bot, suspect = (model["limits"][q][group] + busy * model["limits"][q]["busy"] for q in (BOT_LIMIT, SUSPECT_LIMIT))
    out = LearnedScore(True, round(total - bot, 3), total > bot, total > min(bot, suspect))
    if out.suspect:
        # What matters most: put in the usual value of a random account, and see how far the score falls
        falls = []
        for j, name in enumerate(model["habits"]):
            if not math.isnan(values[j]):
                falls.append((total - _sum([*values[:j], model["typical"][j], *values[j + 1:]]), name, values[j], model["typical"][j]))
        out.reasons = [f"{name} {value:.2f} (usual: {usual:.2f})" for fall, name, value, usual in sorted(falls, reverse=True)[:3] if fall > 0]
    return out
