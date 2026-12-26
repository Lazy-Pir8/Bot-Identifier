"""
The learned model: 300 small decision trees over the habits of an account (docs/17, docs/18).
Trained by scripts/train_months.py on accounts banned by BotBouncer against random accounts.
Plain Python, no extra package needed.
"""
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from src.features.habits import habits

MODEL = Path(__file__).resolve().parents[2] / "data" / "learned_model.json"
SHORT = 40                              # median characters. Short writers have their own limit
BUSY = 12                               # comments a day. People who comment a lot look more like bots, so they get a stricter limit
OTHER_LANGUAGE = 0.15                   # share of very common English words. Below it people get their own, stricter limit
YOUNG = 180                             # days. New accounts get their own, stricter limit, or many newcomers are flagged (docs/18, section 13)
BOT_LIMIT, SUSPECT_LIMIT = "0.03", "0.05"   # share of random accounts over the limit, in training (question 31, docs/17)
LEANING_LIMIT = "0.08"                  # over this, a text rule or a bot place is enough for BOT (docs/18)


@dataclass
class LearnedScore:
    measured: bool = False      # False with too few comments
    score: float = 0.0          # over 0: more like banned accounts than the BOT limit
    bot: bool = False
    suspect: bool = False
    leaning: bool = False       # over the loosest limit: other signs may now decide
    english: bool = False       # enough words to tell, and they are English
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
    other = found["English words"] < OTHER_LANGUAGE         # not measured (NaN) is not "other"
    few = math.isnan(found["English words"])                 # under 60 words in all
    young = found.get("account age", math.nan) < YOUNG      # unknown (NaN) is not young
    bot, suspect, leaning = (model["limits"][q][group] + busy * model["limits"][q]["busy"] + other * model["limits"][q]["other language"] + young * model["limits"][q].get("young", 0) + few * model["limits"][q].get("few words", 0)
                             for q in (BOT_LIMIT, SUSPECT_LIMIT, LEANING_LIMIT))
    out = LearnedScore(True, round(total - bot, 3), total > bot, total > min(bot, suspect), total > min(bot, suspect, leaning), found["English words"] >= OTHER_LANGUAGE)
    if out.suspect:
        # What matters most: put in the usual value of a random account, and see how far the score falls
        falls = []
        for j, name in enumerate(model["habits"]):
            if not math.isnan(values[j]):
                falls.append((total - _sum([*values[:j], model["typical"][j], *values[j + 1:]]), name, values[j], model["typical"][j]))
        out.reasons = [f"{name} {value:.2f} (usual: {usual:.2f})" for fall, name, value, usual in sorted(falls, reverse=True)[:3] if fall > 0]
    return out


def bot_place(comments: list[dict]) -> str:
    """The subreddit it writes most in, if many more banned than random accounts do so (question 30). Never enough alone. Newest first"""
    count = Counter(c.get("subreddit") or "" for c in comments[:150])
    main = count.most_common(1)[0][0] if count else ""
    return main if main in _model().get("places", ()) else ""
