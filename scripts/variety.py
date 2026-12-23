"""
Does variety separate people from bots? Compares how many subreddits accounts
use, and how much their busiest one dominates, over the newest 20 items each.
Results are in docs/10, section 4.

Usage: python scripts/variety.py
Needs the local archive and data/external/reddit_ira_2018 (see influence_accounts.py)
"""
import collections
import csv
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark import BENCHMARK_V2_FILE, _archive_authors
from src.collectors.local_archive import get_user_history

N = 20
csv.field_size_limit(10**9)
groups = collections.defaultdict(list)  # group -> one list of (time, subreddit) per account

authors = _archive_authors()
for a in json.loads(BENCHMARK_V2_FILE.read_text(encoding="utf-8"))["accounts"]:
    items = [(c["created_utc"], c["subreddit"]) for c in get_user_history(authors[a["key"]], 100)]
    groups["automated bots, 2014" if a["expected_label"] == "BOT" else "humans, 2014"].append(items)

ira = collections.defaultdict(list)
folder = ROOT / "data" / "external" / "reddit_ira_2018"
names = {r["name"] for r in csv.DictReader(open(folder / "users.csv", encoding="utf-8"), skipinitialspace=True)}
for file, col in (("comments.csv", "subreddit.display_name_prefixed"), ("submissions.csv", "subreddit_name_prefixed")):
    for r in csv.DictReader(open(folder / file, encoding="utf-8"), skipinitialspace=True):
        if r["author.name"] in names:
            ira[r["author.name"]].append((float(r["created_utc"]), r[col]))
groups["influence accounts, to 2018"] = list(ira.values())

for name, accounts in groups.items():
    newest = [sorted(x, reverse=True)[:N] for x in accounts if len(x) >= N]
    subs = [len({s for _, s in x}) for x in newest]
    top = [collections.Counter(s for _, s in x).most_common(1)[0][1] / N for x in newest]
    days = [(x[0][0] - x[-1][0]) / 86400 for x in newest]
    print(f"{name}: {len(newest)} accounts | median subreddits {st.median(subs):g} | "
          f"only 1 subreddit {sum(s == 1 for s in subs) / len(subs):.0%} | 5 or more {sum(s >= 5 for s in subs) / len(subs):.0%} | "
          f"median share of top subreddit {st.median(top):.0%} | median days covered {st.median(days):.1f}")
