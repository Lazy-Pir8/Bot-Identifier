"""
Cost of "never answers anyone": how many random accounts of 2025 meet it, and how often do
accounts only start threads? Results: docs/12, section 9.

Usage: python scripts/never_answers.py FOLDER [--read]   (folder made by stream_month.py, also while it runs)
"""
import sys
from pathlib import Path

import duckdb

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from labelled_sets import load
from src.features.conversation_analyzer import never_answers, starts_threads
from src.features.text_forensics import agreeable_and_even, even_length

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    files = [str(f) for f in sorted(Path(sys.argv[1]).glob("own_*.parquet"))]
    files = files[:-1] or files      # the last one may still be being written
    bouncer = load()["BotBouncer 2026"]
    history: dict[tuple, list[dict]] = {}
    for author, labelled, body, parent, t in duckdb.execute(
            "SELECT author, labelled, body, parent_id, created_utc FROM read_parquet(?) ORDER BY created_utc DESC", [files]).fetchall():
        group = "random" if not labelled else next((l for l in bouncer if author in bouncer[l]), None)
        if group:
            history.setdefault((group, author), []).append({"body": body, "parent_id": parent, "created_utc": t})
    for group in ("random", "BOT", "HUMAN"):
        some = [c[:100] for (g, _), c in history.items() if g == group and len(c) >= 10]
        only = sum(starts_threads(c)[0] == 1 for c in some)
        found = [c for c in some if never_answers(c)]
        texts = [[x["body"] for x in c] for c in some]
        print(f"{group}: {len(some)} accounts with 10+ comments; only start threads {only} ({only / max(len(some), 1):.1%}); rule {len(found)}; "
              f"even length {sum(map(even_length, texts))}; agreeing {sum(map(agreeable_and_even, texts))}")
        if "--read" in sys.argv and group == "random":
            for c in found:
                print("  ", len(c), " || ".join(x["body"][:90].replace("\n", " ") for x in c[:3]))
