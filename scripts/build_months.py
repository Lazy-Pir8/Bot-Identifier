"""
One table from finished months, to find new signals and train again. Results: docs/18.
Accounts: all banned ones and the fair one in five of the random ones (all of them if the month kept everything), with 10 or
more comments. Columns: the 46 habits (NaN pieces as usual, now from 10 comments), new candidate signals, the
parts of the text rules, the conversation habits of signals.parquet, language, main subreddit.

Usage: python scripts/build_months.py FOLDER     writes FOLDER/table.parquet, about 3 minutes
"""
import math
import re
import statistics as st
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import src.features.habits as H
from src.features import text_forensics as tf
from src.features.conversation_analyzer import never_answers
from src.features.platform_messages import written_by_the_account
from word_analysis import half

NAN = float("nan")
FUNCTION = """the a an and or but if so of to in on at for with from by as is are was were be been it its it's this that these those i you he she we they me him her us them my your his our their not no
do does did have has had can could will would should just like what when who how why all some any more most very really too also even still only now then there here than about up out one get got go know think
because honestly literally actually maybe probably though yeah lol""".split()
PARTS = 6


def candidates(comments: list[dict]) -> dict[str, float]:
    """Signals the model does not have yet. Newest first, at most 100 usable comments"""
    kept = [c for c in written_by_the_account(comments) if (c.get("body") or "").strip() and not tf.is_erased(c["body"])][:100]
    n = len(kept)
    if n < 10:
        return {}
    text = [H._LINK.sub(r"\1", c["body"]).replace("\u2019", "'").strip() for c in kept]
    words = [H._WORD.findall(t.lower()) for t in text]
    flat = [w for ws in words for w in ws]
    many = len(flat) >= 60
    chars = sum(map(len, text))
    count = Counter(flat)
    two = Counter(" ".join(ws[:2]) for ws in words if len(ws) >= 2)
    last = Counter(ws[-1] for ws in words if ws)
    three = Counter(g for ws in words for g in {" ".join(ws[i:i + 3]) for i in range(len(ws) - 2)})
    shape = Counter(re.sub(r"\w+", "w", t)[:40] for t in text)
    t = sorted(float(c["created_utc"]) for c in kept if c.get("created_utc"))
    hours = Counter(int(x // 3600 % 24) for x in t)
    days = Counter(int(x // 86400) for x in t)
    ent = lambda c: -sum(v / sum(c.values()) * math.log(v / sum(c.values())) for v in c.values())
    scores = [c.get("score") or 0 for c in kept]
    length = [len(x) for x in text]
    lag = lambda v: st.correlation(v[:-1], v[1:]) if len(set(v[:-1])) > 1 and len(set(v[1:])) > 1 else NAN
    out = {
        "new: English words": sum(count[w] for w in tf._ENGLISH) / len(flat) if many else NAN,
        "new: letters outside ASCII": sum(ord(c) > 127 and c.isalpha() for x in text for c in x) / max(chars, 1),
        "new: same first two words": max(two.values(), default=0) / n, "new: same last word": max(last.values(), default=0) / n,
        "new: three words used again": sum(v >= 2 for v in three.values()) / len(three) if len(three) >= 30 else NAN,
        "new: same shape": max(shape.values()) / n, "new: different shapes": len(shape) / n,
        "new: hours used": ent(hours), "new: hours at night, busiest 8 hours": max(sum(hours[(h + k) % 24] for k in range(8)) for h in range(24)) / max(len(t), 1),
        "new: days used": len(days) / max((t[-1] - t[0]) / 86400, 1) if t else NAN, "new: busiest day": max(days.values()) / len(t) if t else NAN,
        "new: score of 1 or less": sum(s <= 1 for s in scores) / n, "new: score of 10 or more": sum(s >= 10 for s in scores) / n, "new: score under 0": sum(s < 0 for s in scores) / n,
        "new: in its own thread": sum(bool(c.get("is_submitter")) for c in kept) / n, "new: edited": sum(bool(c.get("edited")) for c in kept) / n,
        "new: length follows the last": lag(length) if n >= 15 else NAN,
        "new: spread of middle lengths": (sorted(length)[3 * n // 4] - sorted(length)[n // 4]) / max(st.median(length), 1),
        "new: letters repeated (soooo)": sum(bool(re.search(r"([a-z])\1\1", x.lower())) for x in text) / n,
        "new: small i": sum(bool(re.search(r"\bi\b", x)) for x in text) / k if (k := sum(bool(re.search(r"\bi\b", x, re.I)) for x in text)) >= 3 else NAN,
        "new: no apostrophe (dont)": sum(count[w] for w in "dont cant im ive didnt doesnt isnt wont thats whats youre".split()) / max(len(flat), 1) if many else NAN,
        "new: comments": float(len(comments)),
    }
    if many:
        out |= {f"word: {w}": count[w] / len(flat) for w in FUNCTION}
    return out


def _one(item):
    author, comments = item
    texts = [c["body"] for c in comments[:100]]
    H.LEAST = 10
    h = H.habits(comments)
    if not h:
        return author, None
    rules = {"rule: resemblance": tf.resemblance(texts), "rule: spread": tf.length_spread(texts), "rule: links": tf.link_share(texts), "rule: even length": float(tf.even_length(texts)),
             "rule: agreeable": float(tf.agreeable_and_even(texts)), "rule: plain": float(tf.plain_and_even(texts)), "rule: never answers": float(never_answers(comments[:100])),
             "rule: characters": float(sum(min(len(t), 300) for t in tf._kept(texts)[:50])), "rule: usable": float(len(tf._kept(texts)))}
    return author, h | candidates(comments) | rules


def main(folder: Path) -> None:
    con = duckdb.connect()
    con.execute(f"SET temp_directory = '{folder.resolve().parent / 'temporary_build_months'}'")      # beside the data, where there is space
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    con.execute(f"""CREATE TEMP TABLE who AS SELECT *, "group" = 'BotBouncer list, banned' AS banned FROM read_parquet(?)
                   WHERE "group" = 'BotBouncer list, banned' OR "group" = 'random' AND ({(folder / "everything").exists()} OR hash(author || 'y') % 5 = 0)""", [str(folder / "signals.parquet")])
    rows = []
    with ProcessPoolExecutor(6) as pool:
        for part in range(PARTS):
            hist: dict = {}
            for a, b, s, t, p, l, score, sub, ed in con.execute(f"""SELECT author, body, subreddit, created_utc, parent_id, link_id, score, is_submitter, edited FROM read_parquet(?) JOIN (SELECT author FROM who) USING (author)
                    WHERE hash(author || 'p') % {PARTS} = {part} QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 150 ORDER BY created_utc DESC""",
                    [str(folder / "own_kept.parquet")]).fetchall():
                hist.setdefault(a, []).append({"body": b, "subreddit": s, "created_utc": float(t), "parent_id": p, "link_id": l, "score": score, "is_submitter": sub, "edited": ed})
            main_sub = {a: Counter(c["subreddit"] for c in cs).most_common(1)[0][0] for a, cs in hist.items()}
            rows += [{"author": a, "h": half(a), "sub": main_sub[a], **f} for a, f in pool.map(_one, hist.items(), chunksize=50) if f]
            print("part", part + 1, len(rows), flush=True)
    names = list(dict.fromkeys(k for r in rows for k in r))
    kind = {"author": "VARCHAR", "sub": "VARCHAR", "h": "INTEGER"}
    con.execute("CREATE TABLE f AS SELECT " + ", ".join(f'unnest(?::{kind.get(c, "DOUBLE")}[]) AS "{c}"' for c in names), [[r.get(c) for r in rows] for c in names])
    talk = ", ".join(f'w."{c}"' for (c, *_) in con.execute("DESCRIBE who").fetchall() if c.startswith("talk:"))
    con.execute(f"COPY (SELECT f.*, w.banned, w.label, w.score AS \"rules score\", w.\"time: circadian_score\", {talk} FROM f JOIN who w USING (author)) TO '{folder}/table.parquet' (FORMAT parquet, COMPRESSION zstd)")
    print(con.execute(f"SELECT banned, count(*) FROM read_parquet('{folder}/table.parquet') GROUP BY 1").fetchall())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
