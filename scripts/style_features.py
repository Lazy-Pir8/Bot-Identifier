"""
Many small writing habits of an account, as numbers. Used to look for new signals.
Results: docs/15.

Usage: python scripts/style_features.py FOLDER     banned against random accounts of a stream_month.py
                                                   folder. Saves data/external/bot_lab/style.parquet
"""
import math
import re
import statistics as st
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.platform_messages import written_by_the_account
from src.features.text_forensics import _LINKS, _kept, human_words, length_spread, resemblance, writing_habits

LEAST, MOST = 15, 100
WORD = re.compile(r"[a-z']+")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿❤]")
COMMON = set("the a an and or but if so of to in on at for with from by as is are was were be been it its this that these those i you he she we they me my your his her our their not no do does did have has had can could will would should just like what when who how all more some than then there here about up out".split())
rate = lambda rx, texts, flags=0: sum(bool(re.search(rx, t, flags)) for t in texts) / len(texts)


def features(raw: list[str]) -> dict[str, float]:
    """raw: newest first, without erased comments and game messages"""
    t = [_LINKS.sub(r"\1", x).replace("’", "'").strip() for x in raw]
    t = [x for x in t if x]
    if len(t) < LEAST:
        return {}
    lengths = [len(x) for x in t]
    words = [WORD.findall(x.lower()) for x in t]
    flat = [w for ws in words for w in ws]
    if len(flat) < 20:
        return {}
    n, count = len(flat), Counter(flat)
    first = Counter(ws[0] for ws in words if ws)
    many = [ws for ws in words if len(ws) >= 4]
    sentences = [[s for s in re.split(r"(?<=[.!?…])\s+|\n+", x) if s.strip()] for x in t]
    logs = [math.log(max(x, 1)) for x in lengths]
    mean, spread = st.mean(logs), st.pstdev(logs)
    neighbours = sum((a - mean) * (b - mean) for a, b in zip(logs, logs[1:])) / (len(logs) * spread ** 2) if spread else 0.0
    sample = flat[:300]
    capital, stop = rate(r"^[^a-z]*[A-Z]", t), rate(r"[.!?…]$", t)
    per100 = lambda rx: 100 * sum(len(re.findall(rx, x)) for x in t) / n
    d_agree, d_self = writing_habits(raw)
    middle = st.median(lengths)
    both = lambda a, b: min(sum(len(re.findall(a, x)) for x in t), sum(len(re.findall(b, x)) for x in t)) / len(t)
    # things people do now and then. How many of them does the account never do in its newest 30 comments?
    things = (r"\d", r"\(", '["“”]', r"\n\s*\S", r"\b[A-Z]{2,}\b", r"\?", r"https?://", r"\.\.|…", r":", r"^.{250,}")
    newest = raw[:30]
    never = sum(not any(re.search(rx, x, re.S) for x in newest) for rx in things)
    return {
        "length: median": st.median(lengths), "length: spread": length_spread(raw), "length: spread of logs": spread,
        "length: under 40": sum(x < 40 for x in lengths) / len(t), "length: one to three words": sum(len(w) <= 3 for w in words) / len(t),
        "length: over 300": sum(x > 300 for x in lengths) / len(t), "length: longest / median": max(lengths) / max(st.median(lengths), 1),
        "length: next to each other alike": neighbours,
        "shape: two or more paragraphs": rate(r"\n\s*\S", t), "shape: one sentence": sum(len(s) == 1 for s in sentences) / len(t),
        "shape: two or three sentences": sum(2 <= len(s) <= 3 for s in sentences) / len(t),
        "shape: words per sentence": st.mean(len(WORD.findall(x.lower())) for s in sentences for x in s) if any(sentences) else 0,
        "shape: first sentence of 1 to 4 words, then more": sum(len(s) > 1 and len(s[0].split()) <= 4 for s in sentences) / len(t),
        "marks: starts with a capital": capital, "marks: capital or not, mixed": 1 - abs(2 * capital - 1),
        "marks: ends with a mark": stop, "marks: end mark or not, mixed": 1 - abs(2 * stop - 1),
        "marks: commas": per100(","), "marks: exclamation": rate("!", t), "marks: question": rate(r"\?", t), "marks: dots ...": rate(r"\.\.|…", t),
        "marks: long dash": rate("—|–", t), "marks: brackets": rate(r"\(", t), "marks: quotes": rate('["“”]', t), "marks: emoji": sum(bool(EMOJI.search(x)) for x in t) / len(t),
        "marks: capitals word": rate(r"\b[A-Z]{3,}\b", t), "marks: number": rate(r"\d", t), "marks: missing apostrophe": per100(r"(?i)\b(dont|cant|im|ive|didnt|doesnt|isnt|wont|thats|youre)\b"),
        "marks: quotes the other": rate(r"^(>|&gt;)", raw, re.M), "marks: link": rate(r"https?://", raw),
        "words: average length": sum(map(len, flat)) / n, "words: different in 300": len(set(sample)) / len(sample) if len(flat) >= 300 else float("nan"),
        "words: used once": sum(c == 1 for c in count.values()) / len(count), "words: very common": sum(w in COMMON for w in flat) / n,
        "words: same first word": first.most_common(1)[0][1] / len(t), "words: first words vary": len(first) / len(t),
        "words: same first two words": max(Counter(" ".join(w[:2]) for w in many).values(), default=0) / max(len(many), 1),
        "words: slang": per100(r"(?i)\b(lol|lmao|lmfao|tbh|imo|idk|ngl|bro|dude|gonna|wanna|gotta|kinda|yeah|nah|yep|u|ur|af|wtf|fr)\b"),
        "words: swearing": per100(r"(?i)\b(fuck\w*|shit\w*|damn|hell|ass|crap|bitch\w*)\b"),
        "words: I": per100(r"(?i)\bi\b"), "words: you": per100(r"(?i)\byou\b"), "words: hedges": per100(r"(?i)\b(maybe|probably|perhaps|might|kind of|sort of|i think|i guess|seems?)\b"),
        "words: praise": per100(r"(?i)\b(love|great|amazing|beautiful|awesome|perfect|nice|gorgeous|cute|best|cool|wow)\b"),
        "words: names inside": per100(r"(?<=[a-z,] )[A-Z][a-z]+"),
        "phrase: starts with a reaction": rate(r"(?i)^\W*(honestly|man|oh|ah|ugh|wow|okay|ok|well|yeah|yep|nah|haha|lol|damn|same|this|exactly|right|true|facts)\b", t),
        "phrase: not X but Y": rate(r"(?i)\b(not (just|only)?\s?\w+[^.]{0,40}\bbut\b|isn't \w+[^.]{0,40}, it's|less \w+[^.]{0,20}more)\b", t),
        "phrase: which / that is the part": rate(r"(?i)\b(the (best|worst|real|hard|funny|wild|crazy) (part|thing)|that's the (part|thing|beauty|whole))\b", t),
        "phrase: like it owes me, as if": rate(r"(?i)\b(like (it|he|she|they|i|you)('s|'re|'m)? \w+|as if|feels like)\b", t),
        "phrase: my (family member, pet, boss)": rate(r"(?i)\bmy (wife|husband|partner|girlfriend|boyfriend|dad|mom|mum|kid|kids|son|daughter|brother|sister|dog|cat|boss|roommate|coworker|uncle|aunt|grandma|grandpa|neighbou?r|buddy|friend)\b", t),
        "phrase: small story (once, last week, years ago)": rate(r"(?i)\b(once|last (week|month|year|night|summer|winter)|\w+ years ago|used to|back in|growing up)\b", t),
        "new: kinds of things never done (of 10)": never if len(newest) == 30 else float("nan"),
        "new: length near the middle": sum(0.5 * middle <= x <= 1.5 * middle for x in lengths) / len(t),
        "new: sloppy and neat mixed": both(r"\bi\b", r"\bI\b") + both(r"(?i)\b(dont|cant|im|ive|didnt|doesnt|isnt|thats)\b", r"(?i)\b(don't|can't|i'm|i've|didn't|doesn't|isn't|that's)\b"),
        "new: empty reactions (this, lol, same)": rate(r"(?i)^\W*(this|lol|lmao|same|yes|yeah|no|nope|nice|wow|true|ok|okay|thanks|thank you|exactly|agreed|haha\w*|yep|cool)\W*$", t),
        "new: compares (like a, as a)": rate(r"(?i)\b(like (a|an|the|some|my)|as \w+ as)\b", t),
        "new: first names inside": rate(r"(?i)\b(my|our|named|called) \w+,? [A-Z][a-z]+\b|\b(named|called) [A-Z][a-z]+\b", t),
        "new: years and exact numbers": rate(r"\b(19|20)\d\d\b|\b\d+ (years?|months?|weeks?|days?|hours?|minutes?|miles?|bucks|dollars|people|times)\b", t),
        "new: joke or verdict at the end": sum(len(s) > 1 and len(s[-1].split()) <= 6 for s in sentences) / len(t),
        "new: letters repeated (sooo)": rate(r"(?i)([a-z])\1\1", t), "new: two spaces or space before mark": rate(r"\S  \S| [,.!?](\s|$)", t),
        "old: human words": human_words(raw), "old: resemblance": resemblance(raw), "old: agrees more": d_agree, "old: speaks of itself": d_self,
    }


def clean(comments: list[dict]) -> list[str]:
    """comments: newest first"""
    return _kept([c["body"] for c in written_by_the_account(comments)])[:MOST]


def _one(item):
    return item[0], features(clean(item[1]))


def main(folder: Path) -> None:
    from concurrent.futures import ProcessPoolExecutor
    import duckdb
    import bouncer_list
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    files = [str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]
    con.execute("CREATE TEMP TABLE names AS SELECT unnest(?) AS author, unnest(?) AS outcome", [list(o := bouncer_list.names()), list(o.values())])
    con.execute("CREATE TEMP TABLE own AS SELECT DISTINCT ON (id) id, author, body, subreddit, created_utc, labelled FROM read_parquet(?)", [files])
    con.execute(f"""CREATE TEMP TABLE chosen AS SELECT author, CASE WHEN outcome = 'banned' THEN 'banned' ELSE 'random' END AS kind FROM
        (SELECT author, bool_or(labelled) AS l FROM own GROUP BY 1 HAVING count(*) BETWEEN {LEAST} AND 1500) LEFT JOIN names USING (author)
        WHERE outcome = 'banned' OR (outcome IS NULL AND NOT l) QUALIFY row_number() OVER (PARTITION BY kind ORDER BY hash(author)) <= 5000""")
    kind = dict(con.execute("SELECT author, kind FROM chosen").fetchall())
    history: dict[str, list] = {}
    for a, b, s, c in con.execute("SELECT author, body, subreddit, created_utc FROM own WHERE author IN (SELECT author FROM chosen) ORDER BY created_utc DESC").fetchall():
        if len(h := history.setdefault(a, [])) < 300:
            h.append({"body": b, "subreddit": s, "created_utc": c})
    with ProcessPoolExecutor(5) as pool:
        rows = [(a, kind[a], f) for a, f in pool.map(_one, history.items(), chunksize=100) if f]
    columns = list(rows[0][2])
    con.execute("CREATE TABLE style (author VARCHAR, kind VARCHAR, " + ", ".join(f'"{c}" DOUBLE' for c in columns) + ")")
    con.executemany(f"INSERT INTO style VALUES ({', '.join('?' * (len(columns) + 2))})", [[a, k, *(f[c] for c in columns)] for a, k, f in rows])
    out = ROOT / "data" / "external" / "bot_lab" / "style.parquet"
    con.execute(f"COPY style TO '{out}' (FORMAT parquet)")
    print(Counter(k for _, k, _ in rows), "written to", out.name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
