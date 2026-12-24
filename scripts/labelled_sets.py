"""
Accounts labelled by other people, from every dataset we could find, in one format:
{set name: {"BOT" or "HUMAN": {account: comments, newest first}}}.

Sources, licences and how each label was made are in docs/13.

  python scripts/labelled_sets.py download    fetch the three public files into data/external/ (about 140 MB)
  python scripts/labelled_sets.py             print the size of each set
"""
import csv
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import palmer_test

EXTERNAL = ROOT / "data" / "external"
ERASED = ("[deleted]", "[removed]", "")
GITHUB = "https://raw.githubusercontent.com/"
FILES = {
    "palmer_2020/Reddit_Bot_Comments_Pre-Clean.csv": "lanapalmer/Reddit_Bot_Classifier/HEAD/Data/Reddit_Bot_Comments_Pre-Clean.csv",
    "palmer_2020/SB_Reddit_NB_Comments_Pre-Clean.csv": "lanapalmer/Reddit_Bot_Classifier/HEAD/Data/SB_Reddit_NB_Comments_Pre-Clean.csv",
    "botsim_24/Users.csv": "QQQQQQBY/BotSim/HEAD/BotSim-24-Dataset/Users.csv",
    "botsim_24/upc.json": "QQQQQQBY/BotSim/HEAD/BotSim-24-Dataset/user_post_comment.json",
    "botbouncer_2026/Users.csv": "batrnak/Reddit-Bot-Detection-Dataset/HEAD/dataset_v2/full/Users.csv",
    "botbouncer_2026/upc.json": "batrnak/Reddit-Bot-Detection-Dataset/HEAD/dataset_v2/full/user_post_comment.json",
}
HUMANS_FIRST = 1907  # BotSim-24: the first 1,907 rows are people, the rest are simulated bots


def _time(value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def _json_set(folder: str, label_of) -> dict:
    users = list(csv.DictReader(open(EXTERNAL / folder / "Users.csv", encoding="utf-8")))
    data = json.loads((EXTERNAL / folder / "upc.json").read_text(encoding="utf-8"))
    out = {"BOT": {}, "HUMAN": {}}
    for i, user in enumerate(users):
        entry = data.get(user["user_id"], {})
        comments = [{
            "id": c["comment_id"], "body": c.get("body") or c.get("comment_body") or "", "subreddit": c.get("subreddit") or "",
            "created_utc": _time(c["created_utc"]), "score": int(c.get("score") or c.get("comment_score") or 0),
            "permalink": "", "submission_id": "", "parent_id": c.get("parent_id") or "",
        } for c in entry.get("comment_1", []) + entry.get("comment_2", [])]
        out[label_of(i, user)][user["name"] or user["user_id"]] = sorted(comments, key=lambda c: -c["created_utc"])
    return out


def load(june: str | None = None) -> dict:
    sets = {}
    if june:
        import outside_labels
        from known_behaviour import PEOPLE_ON_LISTS
        from src.benchmark import account_key
        history, group = outside_labels.load(june)
        sets["June 2014"] = {
            "BOT": {a: c for a, c in history.items() if group[a] != "expert" and account_key(a) not in PEOPLE_ON_LISTS},
            "HUMAN": {a: c for a, c in history.items() if group[a] == "expert"}}
    sets["Palmer 2020"] = palmer_test.load(EXTERNAL / "palmer_2020")
    sets["BotSim-24"] = _json_set("botsim_24", lambda i, u: "HUMAN" if i < HUMANS_FIRST else "BOT")
    sets["BotBouncer 2026"] = _json_set("botbouncer_2026", lambda i, u: "BOT" if u["label"] == "0" else "HUMAN")
    return sets


def enough(users: dict[str, list[dict]], least: int = 20) -> dict[str, list[dict]]:
    """Accounts with enough comments left after leaving out erased ones."""
    return {a: c for a, c in users.items() if sum(x["body"].strip() not in ERASED for x in c) >= least}


def download() -> None:
    for name, source in FILES.items():
        target = EXTERNAL / name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(GITHUB + source, target)
            print("saved", target)


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    for title, groups in load().items():
        for label, users in groups.items():
            print(f"{title:16} {label:6} {len(users):5} accounts, 5+ comments: {len(enough(users, 5)):5}, 20+: {len(enough(users)):5}")
