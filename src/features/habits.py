"""
Small habits of an account, as numbers: how fast it comments, how long, how varied, where.
The points model (points_model.py) turns them into one score. Chosen and tested in docs/17.

A habit that cannot be measured is NaN and counts for nothing.
"""
import html
import math
import re
import statistics as st
from collections import Counter

from src.features.platform_messages import written_by_the_account
from src.features.text_forensics import NOW_AND_THEN, human_words, is_erased, resemblance

LEAST, MOST = 15, 100       # comments: with fewer nothing is measured, only the newest 100 count
SESSION = 3600              # a longer pause ends a session

NAN = float("nan")
_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2764]")
_LINK = re.compile(r"\[([^\[\]]{0,300})\]\([^()\s]{0,500}\)|https?://\S+")
_CONTACT = re.compile(r"\b(dm|dms|pm|message me|my profile|check (my )?(bio|profile)|telegram|snap|add me|hit me up|inbox)\b", re.I)
_SELF = re.compile(r"\b(i|my|me|i'm|i've|i'd|i'll)\b", re.I)
_PRAISE = re.compile(r"\b(love|great|amazing|beautiful|awesome|perfect|nice|gorgeous|cute|best|cool|wow|lovely|stunning)\b", re.I)


def habits(comments: list[dict]) -> dict[str, float]:
    """comments: newest first. Empty with fewer than 15 usable comments."""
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
    places = [c.get("subreddit") or "" for c in kept]
    if all(places):
        out["subreddits per comment"] = len(set(places)) / n
        out["share in the main subreddit"] = Counter(places).most_common(1)[0][1] / n
    posts = [c.get("submission_id") or c.get("link_id") or "" for c in kept]
    if all(posts):
        out["posts per comment"] = len(set(posts)) / n
    parents = [c.get("parent_id") or "" for c in kept]
    if all(parents):
        out["answers posts"] = sum(p.startswith("t3_") for p in parents) / n
    return out
