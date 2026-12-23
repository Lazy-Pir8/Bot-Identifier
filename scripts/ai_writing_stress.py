"""
Can writing style alone turn a person into a BOT? Takes the 209 benchmark humans,
forces their writing signals to look like AI text, and leaves everything else
(timing, name, subreddits) as it was. Results are in docs/10, section 4.

This is a worst case made by overriding scores. It is not real AI-written text.

Usage: python scripts/ai_writing_stress.py none|tone|tone+phrases
"""
import asyncio
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import BENCHMARK_V2_FILE, _archive_authors, _evaluate, isolated_database
from src.db import database as db
from src.models import bot_classifier

MODE = sys.argv[1] if len(sys.argv) == 2 else ""
if MODE not in ("none", "tone", "tone+phrases"):
    sys.exit(__doc__)
original = bot_classifier.score_linguistics


def ai_like(*args, **kwargs):
    d = original(*args, **kwargs)
    if MODE == "none":
        return d
    d.llm_tone_score, d.readability_score = 1.0, 0.9
    if MODE == "tone+phrases":
        d.phrase_score = 1.0
    # Same formula as score_linguistics
    score = (0.30 * d.phrase_score + 0.25 * d.template_score + 0.20 * d.llm_tone_score
             + 0.15 * d.readability_score + 0.10 * d.generic_score)
    if d.template_score >= 0.85:
        score = max(score, d.template_score * 0.90)
    elif d.phrase_score >= 0.80:
        score = max(score, d.phrase_score * 0.85)
    d.final_score = min(score, 1.0)
    return d


async def main():
    bot_classifier.score_linguistics = ai_like
    authors, out = _archive_authors(), collections.Counter()
    accounts = json.loads(BENCHMARK_V2_FILE.read_text(encoding="utf-8"))["accounts"]
    with isolated_database():
        await db.init_db()
        for a in accounts:
            if a["expected_label"] == "HUMAN":
                out[(await _evaluate(a, authors, use_watchlist=False, blind=False)).label] += 1
    print(MODE, dict(out))


asyncio.run(main())
