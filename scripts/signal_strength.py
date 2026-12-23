"""
How well does each signal separate automated bots from people, on its own?
Uses the dev half of benchmark_v2 only. Results are in docs/12.

AUC: chance that a random bot scores higher than a random human.
0.5 = useless, 1.0 = perfect, below 0.5 = points the wrong way.

Usage: python scripts/signal_strength.py
"""
import asyncio
import dataclasses
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import BENCHMARK_V2_FILE, _archive_authors, _evaluate, isolated_database
from src.db import database as db


def auc(bots: list[float], humans: list[float]) -> float:
    wins = sum((b > h) + 0.5 * (b == h) for b in bots for h in humans)
    return wins / (len(bots) * len(humans))


async def main():
    accounts = [a for a in json.loads(BENCHMARK_V2_FILE.read_text(encoding="utf-8"))["accounts"] if a["split"] == "dev"]
    authors, rows = _archive_authors(), []
    with isolated_database():
        await db.init_db()
        for a in accounts:
            r = await _evaluate(a, authors, use_watchlist=False, blind=False)
            row = {"FINAL SCORE": r.bot_score}
            for layer in ("meta", "temporal", "linguistic", "network"):
                detail = getattr(r, f"{layer}_detail")
                for f in dataclasses.fields(detail):
                    v = getattr(detail, f.name)
                    if f.name.endswith("_score") and isinstance(v, (int, float)):
                        row[f"{layer}.{f.name}"] = float(v)
            rows.append((a["expected_label"], row))
    out = []
    for name in rows[0][1]:
        b = [r[name] for e, r in rows if e == "BOT"]
        h = [r[name] for e, r in rows if e == "HUMAN"]
        out.append((auc(b, h), name, sum(b) / len(b), sum(h) / len(h)))
    print(f"{len(b)} bots, {len(h)} humans\n{'signal':36} AUC   bot mean  human mean")
    for score, name, mb, mh in sorted(out, reverse=True):
        print(f"{name:36} {score:.2f}  {mb:.2f}      {mh:.2f}")


asyncio.run(main())
