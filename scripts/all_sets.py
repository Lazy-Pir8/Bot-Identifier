"""
Run the detector on every set of accounts labelled by other people, names visible and hidden.

June 2014 and Palmer 2020 were used to choose the resemblance limits. BotSim-24 and
BotBouncer 2026 were not. Results are in docs/12, section 9.

Usage: python scripts/all_sets.py [--june FOLDER] [--few] [--show]
--few takes accounts with 10 to 19 comments instead of 20 or more   (first: labelled_sets.py download)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import evaluate, report, show
from labelled_sets import enough, load

if __name__ == "__main__":
    june = sys.argv[sys.argv.index("--june") + 1] if "--june" in sys.argv else None
    for title, groups in load(june).items():
        for label, users in groups.items():
            chosen = enough(users)
            if "--few" in sys.argv:
                chosen = {a: c for a, c in enough(users, 10).items() if a not in chosen}
            if not chosen:
                continue
            rows = evaluate({a: c[:1000] for a, c in chosen.items()})
            report(f"{title}, {label}", rows)
            if "--show" in sys.argv:
                show(rows, lambda got: (got == "BOT") != (label == "BOT"))
