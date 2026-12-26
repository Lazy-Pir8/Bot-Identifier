"""
Small habits of an account, as numbers: how fast it comments, how long, how varied, where.
The points model (points_model.py) turns them into one score. Chosen and tested in docs/17.

A habit that cannot be measured is NaN and counts for nothing.
"""
import html
import json
import math
import re
import statistics as st
from collections import Counter
from functools import lru_cache
from pathlib import Path

from src.features.account_number import created
from src.features.platform_messages import written_by_the_account
from src.features.text_forensics import _ENGLISH, NOW_AND_THEN, human_words, is_erased, resemblance

LEAST, MOST = 10, 100       # comments: with fewer nothing is measured, only the newest 100 count
SESSION = 3600              # a longer pause ends a session

NAN = float("nan")
_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2764]")
_LINK = re.compile(r"\[([^\[\]]{0,300})\]\([^()\s]{0,500}\)|https?://\S+")
_LONG = re.compile(r"([a-z])\1\1")
_CONTACT = re.compile(r"\b(dm|dms|pm|message me|my profile|check (my )?(bio|profile)|telegram|snap|add me|hit me up|inbox)\b", re.I)
_SELF = re.compile(r"\b(i|my|me|i'm|i've|i'd|i'll)\b", re.I)
_PRAISE = re.compile(r"\b(love|great|amazing|beautiful|awesome|perfect|nice|gorgeous|cute|best|cool|wow|lovely|stunning)\b", re.I)


CROWD = Path(__file__).resolve().parents[2] / "data" / "place_crowd.json"


@lru_cache(maxsize=1)
def _crowd() -> dict[str, list[float]]:
    """{subreddit: [share of young accounts, share of short writers]}, from scripts/place_crowd.py"""
    return json.loads(CROWD.read_text(encoding="utf-8"))["places"] if CROWD.exists() else {}


def crowd(places: list[str]) -> dict[str, float]:
    """The company an account keeps: everybody in the places where it writes, a place counts once per comment"""
    known = [_crowd()[p] for p in places if p in _crowd()]
    enough = len(known) >= max(len(places) / 2, 1)
    return {"young accounts in its places": st.mean(k[0] for k in known) if enough else NAN, "short writers in its places": st.mean(k[1] for k in known) if enough else NAN}


def habits(comments: list[dict]) -> dict[str, float]:
    """comments: newest first. Empty with fewer than 10 usable comments."""
    kept = [c for c in written_by_the_account(comments) if (c.get("body") or "").strip() and not is_erased(c["body"])][:MOST]
    raw = [html.unescape(c["body"]) for c in kept]
    text = [_LINK.sub(r"\1", r).replace("\u2019", "'").strip() for r in raw]
    if len(kept) < LEAST:
        return {}
    n = len(kept)
    length = [len(t) for t in text]
    words = [_WORD.findall(t.lower()) for t in text]
    flat = [w for ws in words for w in ws]
    share = lambda test: sum(map(bool, map(test, text))) / n
    seen = lambda rx: share(re.compile(rx, re.S).search)
    starts = Counter(ws[0] for ws in words if ws)
    middle, mean = st.median(length), st.mean(length)
    out = {
        "median length": middle, "length spread": st.pstdev(length) / mean if mean else NAN,
        "under 15 characters": sum(x < 15 for x in length) / n, "over 200 characters": sum(x > 200 for x in length) / n,
        "longest against the median": max(length) / max(middle, 1),
        "different comments": len({t.lower() for t in text}) / n, "same first word": max(starts.values(), default=0) / n,
        "words per comment that are new": len(set(flat)) / len(flat) if len(flat) >= 30 else NAN,
        "length of words": sum(map(len, flat)) / len(flat) if flat else NAN,
        "emoji": share(_EMOJI.search), "asks for contact": share(_CONTACT.search), "praise": share(_PRAISE.search),
        "speaks of itself": share(_SELF.search), "ends with a mark": seen(r"[.!?\u2026]$"), "exclamation": seen("!"), "question": seen(r"\?"),
        "number": seen(r"\d"), "starts small": seen(r"^[a-z]"), "paragraphs": seen(r"\n\s*\S"), "comma": seen(","), "long dash": seen("[\u2014\u2013]"),
        "link": sum("http" in r for r in raw) / n, "curly apostrophe": sum("\u2019" in r for r in raw) / k if (k := sum("'" in t for t in text)) >= 3 else NAN,
        "never done of ten": sum(not any(p.search(r) for r in raw[:30]) for p in NOW_AND_THEN) if n >= 30 else NAN,
        "words in a sentence": len(flat) / max(sum(len([s for s in re.split(r"(?<=[.!?\u2026])\s+|\n+", t) if s.strip()]) for t in text), 1),
        "brackets": seen(r"\("), "quotes": seen('["\u201c\u201d]'), "dots": seen(r"\.\.|\u2026"), "word in capitals": seen(r"\b[A-Z]{3,}\b"),
        "capital inside": seen(r"[a-z,] [A-Z][a-z]"), "starts with a space": sum(r[:1].isspace() for r in raw) / n, "only emoji or marks": sum(not w for w in words) / n,
        "used once": sum(v == 1 for v in Counter(flat).values()) / len(set(flat)) if flat else NAN,
        "human words": human_words(raw), "resemblance": resemblance(raw),
    }
    out |= _more(kept, text, words, flat, length)
    times = sorted(t for c in kept if (t := float(c.get("created_utc") or 0)) > 0)
    gaps = [b - a for a, b in zip(times, times[1:])]
    inside = [g for g in gaps if g < SESSION]
    if len(gaps) >= LEAST - 1:
        out |= {
            "usual gap in a session": st.median(inside) if len(inside) >= 5 else NAN,
            "gaps under 20 s": sum(g < 20 for g in gaps) / len(gaps), "gaps under 60 s": sum(g < 60 for g in gaps) / len(gaps),
            "gaps of 1 to 5 min": sum(60 <= g < 300 for g in gaps) / len(gaps),
            "variety of gaps": st.pstdev(math.log(g + 1) for g in inside) if len(inside) >= 5 else NAN,
            "comments per session": n / (1 + sum(g >= SESSION for g in gaps)),
            "comments a day": n / max((times[-1] - times[0]) / 86400, 1),
        }
    born = next((t for c in kept if (t := c.get("author_created") or created(c.get("author_fullname")))), None)
    out["account age"] = max(times[-1] - born, 0) / 86400 if born and times else NAN       # days, at the newest comment
    places = [c.get("subreddit") or "" for c in kept]
    if all(places):
        out["subreddits per comment"] = len(set(places)) / n
        out["share in the main subreddit"] = Counter(places).most_common(1)[0][1] / n
        out |= crowd(places)
    posts = [c.get("submission_id") or c.get("link_id") or "" for c in kept]
    if all(posts):
        out["posts per comment"] = len(set(posts)) / n
    parents = [c.get("parent_id") or "" for c in kept]
    if all(parents):
        out["answers posts"] = sum(p.startswith("t3_") for p in parents) / n
    return out


NO_APOSTROPHE = "dont cant im ive didnt doesnt isnt wont thats whats youre".split()


def _more(kept: list[dict], text: list[str], words: list[list[str]], flat: list[str], length: list[int]) -> dict[str, float]:
    """Found with October and December 2025 (docs/18): repeated beginnings and shapes, hours and days, own threads, language"""
    n, many, count = len(kept), len(flat) >= 60, Counter(flat)
    top = lambda c: max(c.values(), default=0) / n
    three = Counter(g for ws in words for g in {" ".join(ws[i:i + 3]) for i in range(len(ws) - 2)})
    shape = Counter(re.sub(r"\w+", "w", t)[:40] for t in text)
    order = sorted(length)
    says_i = sum(bool(re.search(r"\bi\b", x, re.I)) for x in text)
    varied = n >= 15 and len(set(length[:-1])) > 1 and len(set(length[1:])) > 1
    known = lambda key: sum(bool(c[key]) for c in kept) / n if all(c.get(key) is not None for c in kept) else NAN
    out = {
        "English words": sum(count[w] for w in _ENGLISH) / len(flat) if many else NAN,
        "letters outside ASCII": sum(ord(c) > 127 and c.isalpha() for x in text for c in x) / max(sum(length), 1),
        "same first two words": top(Counter(" ".join(ws[:2]) for ws in words if len(ws) >= 2)), "same last word": top(Counter(ws[-1] for ws in words if ws)),
        "three words used again": sum(v >= 2 for v in three.values()) / len(three) if len(three) >= 30 else NAN,
        "same shape": top(shape), "different shapes": len(shape) / n,
        "in its own thread": known("is_submitter"), "edited": known("edited"),
        "length follows the last": st.correlation(length[:-1], length[1:]) if varied else NAN,
        "spread of middle lengths": (order[3 * n // 4] - order[n // 4]) / max(st.median(length), 1),
        "letters repeated (soooo)": sum(bool(_LONG.search(x.lower())) for x in text) / n,
        "small i": sum(bool(re.search(r"\bi\b", x)) for x in text) / says_i if says_i >= 3 else NAN,
        "no apostrophe (dont)": sum(count[w] for w in NO_APOSTROPHE) / max(len(flat), 1) if many else NAN,
    }
    times = [t for c in kept if (t := float(c.get("created_utc") or 0)) > 0]
    if len(times) >= LEAST - 1:
        hours, days = Counter(int(t // 3600 % 24) for t in times), Counter(int(t // 86400) for t in times)
        out |= {
            "hours used": -sum(v / len(times) * math.log(v / len(times)) for v in hours.values()),
            "busiest 8 hours": max(sum(hours[(h + k) % 24] for k in range(8)) for h in range(24)) / len(times),
            "days used": len(days) / max((max(times) - min(times)) / 86400, 1), "busiest day": max(days.values()) / len(times),
        }
    return out
