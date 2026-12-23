"""
Score two trivial rules on benchmark_v2, to see what the full detector adds.

Usage: python scripts/baselines.py   (needs the local archive: botid build-archive)
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.benchmark import BENCHMARK_V2_FILE, _archive_authors, _blind, compute_metrics
from src.collectors.local_archive import get_user_history

AUTHORS = _archive_authors()
if not AUTHORS:
    sys.exit("The local archive is missing. Build it first: botid build-archive")
ACCOUNTS = json.loads(BENCHMARK_V2_FILE.read_text(encoding="utf-8"))["accounts"]
HISTORY = {a["key"]: get_user_history(AUTHORS[a["key"]], 100) for a in ACCOUNTS}


def same_opening(comments: list[dict]) -> float:
    """Share of comments that start with the account's most common first 3 tokens."""
    starts = collections.Counter(tuple(re.findall(r"\w+|[^\w\s]", c["body"])[:3]) for c in comments)
    return starts.most_common(1)[0][1] / len(comments) if comments else 0.0


def show(name: str, is_bot) -> None:
    m = compute_metrics(
        [(a["expected_label"], "BOT" if is_bot(a["key"]) else "HUMAN") for a in ACCOUNTS], False
    )
    print(f"{name:42} recall {m['recall']:.3f}  FPR {m['fpr']:.3f}  "
          f"precision {m['precision']:.3f}  balanced accuracy {m['balanced_accuracy']:.3f}")


show("username contains 'bot'", lambda k: "bot" in AUTHORS[k].lower())
for t in (0.2, 0.3, 0.5):
    show(f"same opening in >= {t:.0%}", lambda k: same_opening(HISTORY[k]) >= t)
    show(f"same opening in >= {t:.0%}, blind", lambda k: same_opening(_blind(HISTORY[k])) >= t)
