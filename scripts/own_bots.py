"""
Our own bots, written by a language model into local files. Nothing is ever posted.
Each bot answers the same real comments that one random real account answered, so subreddit,
topic and time are the same and only the writing differs. Results: docs/12, section 9.

Usage: python scripts/own_bots.py prepare FOLDER       real comments to answer, from a stream_month.py folder
       python scripts/own_bots.py compare              the detector's text signals, bots against the real accounts

Files, in data/external/own_bots (never published, they contain real comments):
  tasks.json          [{"account": 0, "slots": [{"slot": 0, "subreddit": .., "comment": ..}]}]   what a bot sees
  people.json         what the real accounts wrote there. A bot must never see this file
  bots_LEVEL.json     {"account": {"slot": "answer"}}
"""
import json
import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
OUT = ROOT / "data" / "external" / "own_bots"
ACCOUNTS, SLOTS = 8, 15
# Left out: sexual, violent and very personal topics
SKIP = re.compile(r"nsfw|gone ?wild|porn|sex|nude|onlyfans|18\+|fuck|cock|dick|pussy|tits|horny|kink|suicid|self.?harm|rape|abuse|kill|cancer|died|depress|trauma|drug", re.I)


def prepare(folder: Path) -> None:
    import bouncer_list
    files = lambda t: [str(f) for f in sorted(folder.glob(f"{t}_*.parquet"))][:-1]
    rows = duckdb.execute("""SELECT DISTINCT ON (o.id) o.author, o.subreddit, o.body, o.created_utc, o.id, o.parent_id, o.link_id, p.body
                             FROM read_parquet(?) o JOIN read_parquet(?) p ON substr(o.parent_id, 4) = p.id
                             WHERE NOT o.labelled AND p.author <> o.author AND length(p.body) BETWEEN 15 AND 500 AND length(o.body) > 1""",
                          [files("own"), files("parents")]).fetchall()
    reported, by = set(bouncer_list.names()), {}
    for r in rows:
        if r[0].lower() not in reported and not SKIP.search(f"{r[1]} {r[2]} {r[7]}") and r[7] not in ("[deleted]", "[removed]"):
            by.setdefault(r[0], []).append(r)
    english = lambda rs: sum(bool(re.search(r"\b(the|is|and|to|you|it)\b", r[7], re.I)) for r in rs) >= 0.8 * len(rs)
    import hashlib
    chosen = [a for a in sorted(by, key=lambda a: hashlib.sha256(a.encode()).hexdigest())
              if len(by[a]) >= SLOTS and len({r[1] for r in by[a]}) >= 3 and english(by[a])][:ACCOUNTS]
    tasks, people = [], []
    for i, a in enumerate(chosen):
        rs = sorted(by[a], key=lambda r: r[3])[-SLOTS:]
        tasks.append({"account": i, "slots": [{"slot": k, "subreddit": r[1], "comment": r[7]} for k, r in enumerate(rs)]})
        people.append([{"body": r[2], "subreddit": r[1], "created_utc": r[3], "id": r[4], "parent_id": r[5], "submission_id": r[6]} for r in rs])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("tasks", tasks), ("people", people)):
        (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(chosen), "accounts of", len([a for a in by if len(by[a]) >= SLOTS]), "possible;", (OUT / "tasks.json").stat().st_size, "bytes")


def compare() -> None:
    import statistics as st
    from src.features.conversation_analyzer import surely_human  # noqa: F401  (needs threads, not measured here)
    from src.features.text_forensics import length_spread, score_linguistics
    from month_signals import _chunk
    import asyncio
    from word_analysis import auc
    people = json.loads((OUT / "people.json").read_text(encoding="utf-8"))
    sets = {"real accounts": people}
    for f in sorted(OUT.glob("bots_*.json")):
        texts = json.loads(f.read_text(encoding="utf-8"))
        sets[f.stem] = [[{**c, "body": texts[str(i)][str(k)]} for k, c in enumerate(p)] for i, p in enumerate(people)]
    names = ("resemblance", "human_words", "length_spread", "generic_score", "llm_tone_score", "agreement", "self_share", "readability_score")
    rows = {}
    for title, accounts in sets.items():
        items = [(f"writer_{i}", sorted(({"score": 1, "permalink": "", **c} for c in a), key=lambda c: -c["created_utc"]), {}) for i, a in enumerate(accounts)]
        result = asyncio.run(_chunk(items))
        rows[title] = [score_linguistics([c for c in a]) for a in accounts]
        lengths = [len(c["body"]) for a in accounts for c in a]
        print(f"{title:16s} labels {[r['label'] for r in result]}, scores {[round(r['score'], 2) for r in result]}, median length {st.median(lengths):.0f}")
        extra = [c["body"] for a in accounts for c in a]
        share = lambda rx: sum(bool(re.search(rx, t)) for t in extra) / len(extra)
        print(f"{'':16s} starts with a small letter {share(r'^[a-z]'):.0%}, no full stop at the end {share(r'[^.!?…]$'):.0%}, "
              f"question {share(r'[?]'):.0%}, long dash {share('—'):.0%}, two or more paragraphs {share(chr(10) + '.*' + chr(10)):.0%}, "
              f"under 40 characters {sum(len(t) < 40 for t in extra) / len(extra):.0%}")
    print("\nMedians, and AUC against the real accounts (0.5 = no difference)")
    print(f"{'':20s}" + "".join(f"{t:>22s}" for t in sets))
    for n in names:
        real = [getattr(d, n) for d in rows["real accounts"]]
        print(f"{n:20s}" + "".join(f"{st.median(v := [getattr(d, n) for d in rows[t]]):14.2f}" + ("        " if t == "real accounts" else f"  {auc(v, real):.2f}  ") for t in sets))


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"] and len(sys.argv) == 3:
        prepare(Path(sys.argv[2]))
    elif sys.argv[1:] == ["compare"]:
        compare()
    else:
        sys.exit(__doc__)
