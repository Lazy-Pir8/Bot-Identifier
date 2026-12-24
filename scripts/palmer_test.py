"""
Test the detector on the 2020 dataset of another researcher (lanapalmer/Reddit_Bot_Classifier):
bots from a public list, people picked and labelled by that author, up to 100 comments each.
No rule or signal was fitted on it. Results are in docs/12, section 9.

Usage: python scripts/palmer_test.py FOLDER [--show]
FOLDER must hold Reddit_Bot_Comments_Pre-Clean.csv and SB_Reddit_NB_Comments_Pre-Clean.csv.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import evaluate, report, show
from src.benchmark import account_key

FILES = {"BOT": "Reddit_Bot_Comments_Pre-Clean.csv", "HUMAN": "SB_Reddit_NB_Comments_Pre-Clean.csv"}


def load(folder: Path) -> dict[str, dict[str, list[dict]]]:
    csv.field_size_limit(10 ** 9)
    data = {}
    for label, name in FILES.items():
        users: dict[str, dict[str, dict]] = {}
        with open(folder / name, encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                try:
                    cid, author, body, sub, score, when = row[:6]
                    users.setdefault(author, {})[cid] = {
                        "id": cid, "body": body, "subreddit": sub, "created_utc": float(when),
                        "score": int(float(score or 0)), "permalink": "", "submission_id": "", "parent_id": ""}
                except ValueError:
                    continue
        data[label] = {u: sorted(c.values(), key=lambda x: -x["created_utc"]) for u, c in users.items() if u != "None"}
    return data


def main(folder: Path, details: bool) -> None:
    benchmark = json.loads((Path(__file__).resolve().parents[1] / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))
    used = {a["key"] for a in benchmark["accounts"]}
    for label, users in load(folder).items():
        enough = {u: c for u, c in users.items() if len(c) >= 20}
        print(f"{label}: {len(users)} accounts, {len(enough)} with 20 or more comments")
        rows = evaluate(enough)
        report(label, rows)
        if label == "BOT":
            report("BOT, not in our benchmark", [r for r in rows if account_key(r["name"]) not in used])
        if details:
            show(rows, lambda got: (got == "BOT") != (label == "BOT"))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), "--show" in sys.argv)
