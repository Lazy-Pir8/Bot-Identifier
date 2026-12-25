"""
How do accounts behave in conversations? Needs whole threads: what an account answered,
and who answered it. Results: docs/12, section 9.

Usage:
  python scripts/conversations.py 2014 FOLDER      FOLDER made by identical_comments.py build
  python scripts/conversations.py stream FOLDER    FOLDER made by stream_month.py (also while it is still running)
"""
import json
import math
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.benchmark import account_key
from src.features.conversation_analyzer import ReplyHabits

WORD = re.compile(r"[a-z']{4,}")
COMMON = set("that this with have from they your what there would about just like their when been were will them some because than "
             "then more also only even very much could should really don't it's that's you're can't into over which does doing being "
             "people think know want make good time here well still where these those going after other thing things".split())
BOT_WORD = re.compile(r"\b(bots?|ai|chatgpt|gpt|clanker|llm)\b", re.I)
LEAST = 10    # comments an account needs


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower())) - COMMON


def features(own: list[tuple], parents: dict, replies: dict) -> dict:
    """own: (id, body, time, parent_id, subreddit). parents: id -> (author, body, time, length).
    replies: id of an own comment -> [(id, author, body, time)]. The account is own[0][5]."""
    me = own[0][5]
    out = {"comments": len(own)}
    out["starts a thread"] = sum(o[3].startswith("t3_") for o in own) / len(own)
    answered = {o[3][3:] for o in own}
    got = [r for o in own for r in replies.get(o[0], ()) if r[1] != me]
    out["replies received, per comment"] = len(got) / len(own)
    if len(got) >= 5:
        out["answers those who reply to it"] = sum(r[0] in answered for r in got) / len(got)
        out["replies that say bot or AI"] = sum(bool(BOT_WORD.search(r[2])) for r in got) / len(got)
        out["replies that ask something"] = sum("?" in r[2] for r in got) / len(got)
        asked = [r for r in got if "?" in r[2]]
        if len(asked) >= 5:
            out["answers when asked"] = sum(r[0] in answered for r in asked) / len(asked)
    pairs = [(o, parents[o[3][3:]]) for o in own if o[3].startswith("t1_") and o[3][3:] in parents]
    pairs = [(o, p) for o, p in pairs if p[0] != me]
    if len(pairs) >= 5:
        delay = [max(o[2] - p[2], 1) for o, p in pairs]
        out["delay before answering, median minutes"] = st.median(delay) / 60
        out["answers within 30 seconds"] = sum(d <= 30 for d in delay) / len(delay)
        out["answers within 2 minutes"] = sum(d <= 120 for d in delay) / len(delay)
        out["delay varies"] = st.pstdev(map(math.log, delay))
        fit = [len(words(o[1]) & words(p[1])) / max(min(len(words(o[1])), len(words(p[1]))), 1) for o, p in pairs]
        out["shares words with what it answers"] = st.mean(fit)
        out["length compared with what it answers"] = st.median(math.log((len(o[1]) + 1) / (p[3] + 1)) for o, p in pairs)
        out["different people it talks to"] = len({p[0] for _, p in pairs}) / len(pairs)
        ids = {r[0] for r in got}
        out["answers that continue a conversation"] = sum(o[3][3:] in ids for o, _ in pairs) / len(pairs)
    fast = [max(o[2] - parents[o[3][3:]][2], 1) for o in own if o[3][3:] in parents and parents[o[3][3:]][0] != me]
    out["counts"] = ReplyHabits(len(got), sum(r[0] in answered for r in got), len(fast), sum(d <= 30 for d in fast),
                                len({r[1] for r in got if r[0] in answered} - {"[deleted]"}))
    out["answers itself"] = sum(o[3][3:] in {x[0] for x in own} for o in own) / len(own)
    gaps = sorted(o[2] for o in own)
    gaps = [b - a for a, b in zip(gaps, gaps[1:])]
    out["next comment within 60 seconds"] = sum(g <= 60 for g in gaps) / max(len(gaps), 1)
    out["subreddits, per comment"] = len({o[4] for o in own}) / len(own)
    return out


def auc(pos, neg) -> float:
    neg = sorted(neg)
    import bisect
    return sum(bisect.bisect_left(neg, p) + bisect.bisect_right(neg, p) for p in pos) / 2 / len(pos) / len(neg)


def compare(title: str, rows: dict[str, list[dict]], bots: str, people: str) -> None:
    print(f"\n{title}: {len(rows[bots])} {bots}, {len(rows[people])} {people}")
    names = list(dict.fromkeys(k for g in (bots, people) for r in rows[g] for k in r if k not in ("name", "counts")))
    lines = []
    for k in names:
        b, p = ([r[k] for r in rows[g] if k in r] for g in (bots, people))
        if len(b) >= 8 and len(p) >= 8:
            lines.append((auc(b, p), k, st.median(b), st.median(p), st.mean(b), st.mean(p), len(b), len(p)))
    print(f"  {'':40s} AUC   median bot, person   mean bot, person   accounts")
    for a, k, mb, mp, eb, ep, nb, np_ in sorted(lines, key=lambda x: -abs(x[0] - 0.5)):
        print(f"  {k:40s} {a:.2f}  {mb:8.3f} {mp:8.3f}   {eb:8.3f} {ep:8.3f}   {nb}, {np_}")


def gather(con, group: dict[str, str], least: int = LEAST) -> dict[str, list[dict]]:
    """Reads the tables own, parents and replies. group: account -> group name."""
    own, replies = defaultdict(list), defaultdict(list)
    for r in con.execute("SELECT id, body, created_utc, parent_id, subreddit, author FROM own ORDER BY created_utc").fetchall():
        if r[5] in group:
            own[r[5]].append(r)
    parents = {r[0]: r[1:] for r in con.execute("SELECT id, author, body, created_utc, size FROM parents").fetchall()}
    for r in con.execute("SELECT substr(parent_id, 4), id, author, body, created_utc FROM replies").fetchall():
        replies[r[0]].append(r[1:])
    rows = defaultdict(list)
    for a, comments in own.items():
        if len(comments) >= least:
            rows[group[a]].append(features(comments[-3000:], parents, replies))
            rows[group[a]][-1]["name"] = a
    return rows


def labels_2014(con) -> dict[str, str]:
    import csv
    from known_behaviour import PEOPLE_ON_LISTS
    listed = {r["username"].lower() for r in csv.DictReader(open(ROOT / "data" / "bot_candidates.csv", encoding="utf-8"))}
    known = {a["key"]: a["expected_label"] for a in json.loads((ROOT / "data" / "benchmark_v2.json").read_text(encoding="utf-8"))["accounts"]}
    experts = {a for (a,) in con.execute(f"SELECT DISTINCT author FROM read_parquet('{ROOT}/data/external/june_2014/experts_*.parquet')").fetchall()}
    group = {}
    for (a,) in con.execute(f"SELECT author FROM w GROUP BY 1 HAVING count(*) >= {LEAST}").fetchall():
        k = account_key(a)
        if k in known:
            group[a] = known[k]
        elif a in experts:
            group[a] = "HUMAN"
        elif a.lower() in listed and k not in PEOPLE_ON_LISTS:
            group[a] = "BOT"
    return group


def main() -> None:
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '4GB'")
    if sys.argv[1] == "2014":
        con.execute(f"CREATE VIEW w AS SELECT * FROM read_parquet('{sys.argv[2]}/*.parquet')")
        group = labels_2014(con)
        con.execute("CREATE TEMP TABLE own AS SELECT * FROM w WHERE author IN (SELECT unnest(?))", [list(group)])
        con.execute("CREATE TEMP TABLE parents AS SELECT *, length(body) AS size FROM w WHERE id IN (SELECT substr(parent_id, 4) FROM own)")
        con.execute("CREATE TEMP TABLE replies AS SELECT * FROM w WHERE substr(parent_id, 4) IN (SELECT id FROM own)")
        compare("June 2014", gather(con, group), "BOT", "HUMAN")
        return
    from labelled_sets import load
    folder = Path(sys.argv[2])
    done = sorted(folder.glob("parents_[0-9]*.parquet"))[:-1]      # the last piece may still be being written
    done = done or [folder / "parents_kept.parquet"]
    for t in ("own", "parents", "replies"):
        files = [str(folder / f"{t}_{f.stem.split('_')[1]}.parquet") for f in done]
        con.execute(f"CREATE TEMP TABLE {t} AS SELECT DISTINCT ON (id) * FROM read_parquet(?)", [files])
    data = load()
    group = {a: "random" for (a,) in con.execute("SELECT DISTINCT author FROM own WHERE NOT labelled").fetchall()}
    for title in ("BotBouncer 2026",):
        group |= {a: label for label, users in data[title].items() for a in users}
    rows = gather(con, group)
    print({g: len(r) for g, r in rows.items()}, "accounts with", LEAST, "or more comments;", con.execute(
        "SELECT to_timestamp(min(created_utc))::VARCHAR || ' to ' || to_timestamp(max(created_utc))::VARCHAR FROM own").fetchone()[0])
    print("\nAccounts that meet a limit, of those where it can be measured")
    A, B, F, R = "answers those who reply to it", "comments", "answers within 2 minutes", "replies received, per comment"
    for g in ("BOT", "HUMAN", "random"):
        some = [r for r in rows[g] if A in r and r[B] * r[R] >= 9.99]
        fast = [r for r in rows[g] if F in r]
        print(f"  {g:7s} answers under 5% of 10+ replies: {sum(r[A] < 0.05 for r in some)}/{len(some)}; "
              f"half of its answers within 2 minutes: {sum(r[F] >= 0.5 for r in fast)}/{len(fast)}; within 30 seconds: "
              f"{sum(r['answers within 30 seconds'] >= 0.5 for r in fast)}/{len(fast)}")
    compare("BotBouncer accounts", rows, "BOT", "HUMAN")
    compare("Banned accounts against random accounts", rows, "BOT", "random")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main()
