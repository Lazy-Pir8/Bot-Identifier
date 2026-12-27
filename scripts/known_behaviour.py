"""
Which behaviour separates accounts that other people labelled as bot or person?

For each behaviour: AUC (chance that a random bot scores higher than a random person,
0.5 = useless) and how many bots lie beyond every person. Two separate datasets:
June 2014 after the fitting window (build_june.py) and Palmer 2020 (palmer_test.py).
Results are in docs/12, section 9.

Usage: python scripts/known_behaviour.py JUNE_FOLDER PALMER_FOLDER
"""
import csv
import re
import statistics
import sys
import zlib
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outside_labels
import palmer_test
from outside_labels import ROOT
from src.benchmark import account_key
from src.build_archive import ACCOUNT_KEY_SQL
from src.features.temporal_analyzer import burst_gradient, longest_stretch_hours

# On a bot list, but seven comments show an ordinary person (the last one is unclear)
PEOPLE_ON_LISTS = {"7d59cc27d41f1d28", "6cbed5d87811ce06", "e33fc214b05b38fd",
                   "fc8e37454da34412", "a06e0fbe39d6fc2d", "401dfe4a9f5e32a7"}
SAMPLE = 100
ERASED = ("[deleted]", "[removed]", "")


def shape(text: str) -> str:
    """The layout of a comment without its words: letters, digits and links become one mark."""
    text = re.sub(r"https?://\S+", "L", text)
    text = re.sub(r"[^\W\d_]+", "w", text)
    return re.sub(r"(w[ ,.']*)+", "w ", re.sub(r"\d+", "0", text))


def opening(text: str) -> str:
    return " ".join(re.sub(r"/?u/\S+|\d+", "#", text.lower()).split()[:3])


def behaviour(comments: list[dict]) -> dict[str, float]:
    recent = [c for c in comments if c["body"] not in ERASED][:SAMPLE]
    texts = [c["body"] for c in recent]
    n = len(texts)
    joined = "\n".join(t[:300] for t in texts[:50]).encode()
    alone = sum(len(zlib.compress(t[:300].encode(), 9)) for t in texts[:50])
    words = re.findall(r"[a-z']+", " ".join(texts).lower())[:1000]
    lengths = [len(t) for t in texts]
    times = sorted(c["created_utc"] for c in comments)
    return {
        "same opening words": Counter(map(opening, texts)).most_common(1)[0][1] / n,
        "same layout": Counter(map(shape, texts)).most_common(1)[0][1] / n,
        "comments resemble each other": 1 - len(zlib.compress(joined, 9)) / alone,
        "few different words": -len(set(words)) / max(len(words), 1),
        "has a link": sum("http" in t or "](/" in t for t in texts) / n,
        "similar length": -statistics.pstdev(lengths) / max(statistics.mean(lengths), 1),
        "few subreddits": -len({c["subreddit"] for c in recent}) / n,
        "longest time without 3h break": longest_stretch_hours(times, 3),
        "burst": burst_gradient(times)[0],
    }


def compare(title: str, bots: list[dict], people: list[dict]) -> None:
    print(f"\n{title}: {len(bots)} bots, {len(people)} people")
    for key in bots[0]:
        b, p = np.array([x[key] for x in bots]), np.array([x[key] for x in people])
        auc = np.mean([(v > p).mean() + (v == p).mean() / 2 for v in b])
        print(f"  {key:32} AUC {auc:.3f}   median bot {np.median(b):7.2f} person {np.median(p):7.2f}   "
              f"highest person {p.max():7.2f}   bots above: {(b > p.max()).mean():.0%}")


def usable(comments: list[dict]) -> bool:
    return sum(c["body"] not in ERASED for c in comments) >= 20


def hard_cases(june: str) -> None:
    """The resemblance score on the accounts labelled by Claude: moderators, fast and busy people."""
    labels = {}
    for path in sorted(set((ROOT / "data").glob("review_*.csv")) - {ROOT / "data" / "review_listed_bots.csv"}):
        for row in csv.DictReader(open(path, encoding="utf-8")):
            if row.get("label") in ("bot", "looks_human"):
                labels[row["key"]] = row["label"]
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    key = ACCOUNT_KEY_SQL
    rows = con.execute(f"""SELECT author, body, created_utc::DOUBLE FROM read_parquet('{june}/full_*.parquet')
        WHERE {key} IN (SELECT unnest(?)) AND body NOT IN ('[deleted]', '[removed]')
        QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= {SAMPLE}
        ORDER BY created_utc DESC""", [list(labels)]).fetchall()
    history: dict[str, list[dict]] = {}
    for a, body, t in rows:
        history.setdefault(a, []).append({"body": body, "created_utc": t, "subreddit": ""})
    scores = {"bot": [], "looks_human": []}
    for a, c in history.items():
        if len(c) >= 20:
            scores[labels[account_key(a)]].append((behaviour(c)["comments resemble each other"], a, c[0]["body"][:70].replace("\n", " ")))
    print(f"\nOur own labels, all of June: {len(scores['bot'])} bots, {len(scores['looks_human'])} likely people")
    for limit in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80):
        print(f"  resemblance {limit:.2f} or more: " + ", ".join(f"{sum(s[0] >= limit for s in v)} {k}" for k, v in scores.items()))
    for s in sorted(scores["looks_human"], reverse=True)[:14]:
        print("   ", s)


def main(june: str, palmer: str) -> None:
    history, group = outside_labels.load(june)
    bots = [behaviour(c) for a, c in history.items() if usable(c) and group[a] != "expert" and account_key(a) not in PEOPLE_ON_LISTS]
    people = [behaviour(c) for a, c in history.items() if usable(c) and group[a] == "expert"]
    compare("June 2014", bots, people)
    data = palmer_test.load(Path(palmer))
    compare("Palmer 2020", *([behaviour(c) for c in data[label].values() if usable(c)] for label in ("BOT", "HUMAN")))
    hard_cases(june)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
