"""
Find messages that games and apps post in people's names: the same text, apart from names,
links and numbers, from many accounts in very few subreddits. Results: docs/12, section 9.

Writes data/platform_messages.csv. New texts are added, and known ones updated. The column
"use" is "yes" when the text is left out by the detector. Set it to "no" by hand to keep a text.

Usage: python scripts/platform_messages.py FOLDER [FOLDER ...]   (folders made by stream_month.py)
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.features.platform_messages import KEY_LEAST, LIST, message_key
from src.features.text_forensics import is_erased

ACCOUNTS = 8         # from at least this many accounts of our sample of 1 in 100
ACCOUNTS_ALL = 60    # or this many of all accounts, where the month was searched as a whole
SUBREDDITS = 3       # in at most this many subreddits
FIELDS = ["key", "use", "accounts", "comments", "subreddits", "main_subreddit", "seen_in"]


def main(folders: list[Path]) -> None:
    accounts, places = defaultdict(set), defaultdict(Counter)
    for folder in folders:
        files = [str(f) for f in sorted(folder.glob("own_*.parquet"))]
        files = files[:-1] or files
        rows = duckdb.execute("SELECT author, body, subreddit FROM read_parquet(?)", [files])
        while some := rows.fetchmany(50000):
            for author, body, subreddit in some:
                key = message_key(body)
                if len(key) >= KEY_LEAST and not is_erased(body):
                    accounts[key].add(author)
                    places[key][subreddit] += 1
    everyone = defaultdict(lambda: [0, set(), Counter()])      # found by searching all comments
    for f in (f for folder in folders for f in sorted(folder.glob("shared_*.parquet"))[:-1]):
        for key, n, who, subreddits in duckdb.execute("SELECT key, comments, accounts, subreddits FROM read_parquet(?)", [str(f)]).fetchall():
            entry = everyone[key]
            entry[0] += n
            entry[1] |= set(who)
            entry[2].update(subreddits)
    old = {r["key"]: r for r in csv.DictReader(open(LIST, encoding="utf-8"))} if LIST.exists() else {}
    for key, who in accounts.items():
        if len(who) >= ACCOUNTS and len(places[key]) <= SUBREDDITS:
            old[key] = {"key": key, "use": old.get(key, {}).get("use", "yes"), "accounts": len(who), "comments": sum(places[key].values()),
                        "subreddits": len(places[key]), "main_subreddit": places[key].most_common(1)[0][0],
                        "seen_in": " ".join(f.name.removeprefix("stream_") for f in folders)}
    for key, (n, who, subreddits) in everyone.items():
        if len(who) >= ACCOUNTS_ALL and len(subreddits) <= SUBREDDITS and not is_erased(key):
            old[key] = {"key": key, "use": old.get(key, {}).get("use", "yes"), "accounts": len(who), "comments": n, "subreddits": len(subreddits),
                        "main_subreddit": subreddits.most_common(1)[0][0], "seen_in": " ".join(f.name.removeprefix("stream_") for f in folders)}
    with open(LIST, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, FIELDS, lineterminator="\n")
        out.writeheader()
        out.writerows(sorted(old.values(), key=lambda r: -int(r["accounts"])))
    many = [k for k, who in accounts.items() if len(who) >= ACCOUNTS]
    print(f"{len(many)} texts from {ACCOUNTS}+ accounts, {len(old)} of them in {SUBREDDITS} subreddits or fewer")
    print("nearly on the list:", [(k, len(accounts[k]), len(places[k])) for k in many if SUBREDDITS < len(places[k]) <= len(accounts[k]) / 3][:12])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main([Path(f) for f in sys.argv[1:]])
