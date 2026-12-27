"""
src/features/text_forensics.py — Layer 3: Linguistic & Content Forensics

Scores comments on:
  1. Phrase matching vs bot_phrases DB (exact + fuzzy + regex)
  2. LLM stylometric markers (hedging, uniform structure, formality)
  3. Readability uniformity (humans vary; LLMs are strangely consistent)
  4. Generic/universal comment detection (safe upvote-farming)
  5. Repost/duplicate detection within the captured comment DB

Returns S_linguistic in [0.0, 1.0] — higher = more bot-like.
"""
import math
import re
from collections import Counter
from functools import lru_cache
import statistics
import zlib
from dataclasses import dataclass, field
from typing import Optional

import jellyfish
from rapidfuzz import process
from rapidfuzz.distance import JaroWinkler
import textstat

from data.bot_phrases import EXACT_PHRASES, FUZZY_PHRASES, PATTERN_STRINGS

# Pre-compile all regex patterns once at import time
_COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in PATTERN_STRINGS]

# Similarity thresholds
_EXACT_THRESHOLD = 0.92   # Jaro-Winkler for 'exact' bucket (very close)
_FUZZY_THRESHOLD = 0.88   # Jaro-Winkler for fuzzy bucket

# LLM tone markers (compiled for fast multi-comment scanning)
_LLM_MARKERS = [
    re.compile(r"(?i)great (question|insight|point|observation)"),
    re.compile(r"(?i)hope (this|that) helps"),
    re.compile(r"(?i)feel free to (ask|reach out|dm)"),
    re.compile(r"(?i)happy to help"),
    re.compile(r"(?i)it'?s important to (remember|consider|note)"),
    re.compile(r"(?i)at the end of the day.{0,20}(depends|comes down)"),
    re.compile(r"(?i)while (both|all) (sides?|parties?|arguments?) (have|make)"),
    re.compile(r"(?i)i (completely |fully )?(understand|see) where you'?re coming from"),
    re.compile(r"(?i)let me know if you (have|need) (any )?(more|further)"),
]


# ── Bot self-identification ────────────────────────────────────────────────────
# Full disclaimer wording that automated accounts append to their comments.
# The bare words "I am a bot" are not enough: people joke about it.
_STRONG_DISCLAIMER = re.compile(
    r"\b(?:this|the above) (?:action|comment|message|post|reply|submission|response)"
    r" (?:was|is|has been) (?:performed |posted |made |created |generated |sent |submitted )?"
    r"(?:automatically|by a bot)\b"
    r"|\b(?:action|comment|message|post|reply|submission) was (?:performed|generated|posted|created|removed) automatically\b"
    r"|\bthis is an? (?:automated|automatically generated|automatic) (?:message|comment|response|reply|post|action)\b"
    r"|\bi(?: am|'m) an? (?:automated |automatic )?bot,? and this\b"
    r"|\bi(?: am|'m) a bot whose (?:sole )?purpose\b",
    re.IGNORECASE,
)
# Only counts when an account says it repeatedly (see self_identifies_as_bot).
_WEAK_DISCLAIMER = re.compile(
    r"\bi(?: am|'m) (?:just )?an? (?:\w+ )?(?:ro)?bot\b|\bbeep,? boop\b", re.IGNORECASE
)


def _plain_text(body: str) -> str:
    """Drop quoted lines and markdown so a user quoting a bot is not taken for one."""
    text = body.replace("&gt;", ">").replace("&amp;", "&").replace("’", "'")
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(">"))
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[\^*_~`()\[\]]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def has_bot_disclaimer(body: Optional[str]) -> bool:
    """True if the comment carries a full automated-account disclaimer."""
    return bool(body) and bool(_STRONG_DISCLAIMER.search(_plain_text(body)))


def self_identifies_as_bot(bodies: list[str]) -> bool:
    """
    True if the account's own history shows it declaring itself a bot:
    a full disclaimer in at least 20% of comments (minimum 2), or a short
    "I'm a bot" in at least half of them (minimum 3).
    """
    if not bodies:
        return False
    plain = [_plain_text(b) for b in bodies]
    strong = sum(1 for t in plain if _STRONG_DISCLAIMER.search(t))
    any_kind = sum(1 for t in plain if _STRONG_DISCLAIMER.search(t) or _WEAK_DISCLAIMER.search(t))
    n = len(plain)
    return (strong >= 2 and strong / n >= 0.20) or (any_kind >= 3 and any_kind / n >= 0.50)


# ── User-added phrases (CLI: add-phrase) ──────────────────────────────────────
_custom_phrases: dict[str, list] = {"exact": [], "fuzzy": [], "pattern": []}


def set_custom_phrases(rows: list[dict]) -> None:
    """Load phrases saved in the database. Invalid patterns are skipped."""
    loaded: dict[str, list] = {"exact": [], "fuzzy": [], "pattern": []}
    for r in rows:
        kind, phrase = r.get("phrase_type"), r.get("phrase", "")
        if kind == "pattern":
            try:
                loaded["pattern"].append(re.compile(phrase, re.IGNORECASE))
            except re.error:
                continue
        elif kind in loaded and phrase:
            loaded[kind].append(phrase)
    _custom_phrases.update(loaded)


# Measured on accounts labelled by other people (docs/12, section 9). Of 1,120 people
# with 20 or more comments, 16 reach 0.50, 4 reach 0.65 and 1 reaches 0.80.
RESEMBLANCE_NORMAL = 0.50
RESEMBLANCE_FULL = 0.80
RESEMBLANCE_MIN_COMMENTS = 10

# What is left when someone erases a comment. The whole comment must be such a text, so
# that a moderation message ("This comment was removed because ...") still counts.
_ERASED = re.compile(
    r"^[\s.\-_*~]*$"
    r"|^\W*((comment|post|account|message) )?(deleted|removed|erased|redacted|overwritten|gone)( by (the |its )?(user|author|owner|me))?\W*$"
    r"|^\W*(this|my) (comment|post)s? (has been|have been|was|were|is|are) (deleted|removed|erased|redacted|overwritten|edited)"
    r"( by (the |its |its original |original )*(user|author|poster|owner|me))?\W*$"
    r"|^\W*i (posted|said|wrote) nothing\W*$"
    r"|(comment|post)s? (has|have|was|were)( been)? overwritten"
    r"|(power ?delete ?suite|reddit overwrite|shreddit\b.{0,60}(delet|edit|remov))", re.I)


def is_erased(text: str) -> bool:
    return _is_erased(text.strip()[:600])


@lru_cache(maxsize=50000)
def _is_erased(text: str) -> bool:
    return bool(_ERASED.search(text))


# Hard rule: the same comment every time, for a long time (docs/12, section 3)
SAME_COMMENT_MIN = 20
SAME_COMMENT_SHARE = 0.9
SAME_COMMENT_DAYS = 7


def same_comment_everywhere(comments: list[dict]) -> str | None:
    """
    The comment an account posts nearly every time, on 7 or more days, or None.
    Erased comments do not count. Erase tools work by editing, so a repeated text
    that was mostly put there by an edit does not count either, where the source says so.
    """
    groups: dict[str, list[dict]] = {}
    for c in comments:
        if not is_erased(c.get("body") or ""):
            groups.setdefault(" ".join(c["body"].lower().split()), []).append(c)
    total = sum(map(len, groups.values()))
    if total < SAME_COMMENT_MIN:
        return None
    text, same = max(groups.items(), key=lambda g: len(g[1]))
    days = {int(c["created_utc"] // 86400) for c in same if c.get("created_utc")}
    if len(same) / total < SAME_COMMENT_SHARE or len(days) < SAME_COMMENT_DAYS:
        return None
    if sum(bool(c.get("edited")) for c in same) > len(same) / 2:
        return None
    return text


def _kept(texts: list[str]) -> list[str]:
    """Comments that were not erased. Erased ones all look the same, so they must not count."""
    return [t.strip() for t in texts if not is_erased(t)]


def _packed(text: str) -> int:
    return len(zlib.compress(text.encode(), 9))


def resemblance(texts: list[str]) -> float:
    """
    How much the newest 50 comments share, from 0 to 1. Copied parts shrink when the
    comments are compressed together, new thoughts do not. Typical person 0.35, typical
    simple bot 0.83. Bots that write each comment with a language model look like people here.
    """
    sample = [t[:300] for t in _kept(texts)[:50]]
    if len(sample) < RESEMBLANCE_MIN_COMMENTS:
        return 0.0
    return 1 - _packed("\n".join(sample)) / sum(map(_packed, sample))


# Comments of very even length: spread at most this, by number of comments. With few
# comments an even spread happens by chance, so the limit is lower. Among random accounts
# with 20 or more comments about 1.4 people in 1,000 reach it (docs/12, section 9).
EVEN_LENGTH = {20: 0.45, 10: 0.35}
EVEN_LENGTH_MIN_MEAN = 15  # one-word and number comments are even without meaning anything
# Under this mean the comments must also differ: a person may type "I am interested" again and
# again, but not many different comments of the same short length (docs/15)
EVEN_LENGTH_SHORT = 60
EVEN_LENGTH_DIFFERENT = 0.9


def even_length(texts: list[str]) -> bool:
    kept = _kept(texts)
    limit = next((limit for count, limit in EVEN_LENGTH.items() if len(kept) >= count), None)
    if limit is None or length_spread(texts) > limit:
        return False
    mean = statistics.mean(map(len, kept))
    return mean >= EVEN_LENGTH_SHORT or (
        mean >= EVEN_LENGTH_MIN_MEAN and len({t.strip().lower() for t in kept}) >= EVEN_LENGTH_DIFFERENT * len(kept))


# Writing habits of modern bots: they agree, hardly ever disagree, and rarely speak of
# themselves. Weak alone, so it only supports comments of nearly even length.
AGREE = re.compile(r"^\W*(yes|yeah|yep|yup|exactly|absolutely|agreed?|true|totally|definitely|indeed|right|this|same|facts?|"
                   r"so true|for sure|of course|couldn.?t agree more|well said|good point|great point|100 ?%|"
                   r"i (totally |completely |fully |really )?agree|(you.?re|you are|that.?s|thats) (so |absolutely |totally |very )?(right|true|correct))\b", re.I)
DISAGREE = re.compile(r"^\W*(no|nope|nah|wrong|false|incorrect|bullshit|not (really|true|quite|exactly|at all)|"
                      r"(that.?s|thats|this is|you.?re|it.?s) (just |simply |completely |totally )?(not|wrong|false|incorrect|bullshit|nonsense))\b"
                      r"|\b(i (respectfully |strongly |have to )?disagree|that.?s not (true|how|what)|you.?re wrong|citation needed)\b", re.I)
SELF = re.compile(r"\b(i|me|my|i'm|i've)\b", re.I)
AGREEABLE_SPREAD = 0.80
AGREEABLE_MIN_COMMENTS = 15
AGREEABLE_MAX_SELF = 0.25
AGREEABLE_MIN_NET = 0.05
AGREEABLE_PROTECTED = 0.6   # this many human words, or more, and the account is left alone


def writing_habits(texts: list[str]) -> tuple[float, float]:
    """(share of comments that agree minus share that disagree, share that say I, me or my)"""
    kept = _kept(texts)
    if not kept:
        return 0.0, 1.0
    agree, disagree, own = (sum(bool(p.search(t)) for t in kept) for p in (AGREE, DISAGREE, SELF))
    return (agree - disagree) / len(kept), own / len(kept)


# Words that people use more than bots, in every labelled set (scripts/word_analysis.py).
# Per group: the words, and how many of them people typically use per 100 words.
# This only protects people. It never makes an account a bot by itself.
HUMAN_WORDS = {
    "speaks of itself": ("i me my i'm i've i'd i'll myself", 1.4),
    "speaks of the past": ("was were had did didn't wasn't said got went been used", 1.5),
    "weighs things": ("would could wouldn't probably maybe think sure", 0.8),
    "plans and wants": ("have want going do don't can't", 1.4),
    "speaks to the reader": ("you you're your", 0.7),
    "swears": ("fuck fucking shit damn hell crap ass bullshit", 0.14),
}
EXACT = re.compile(r"\d+|[%\"/]|\b[A-Z]{2,}\b")   # numbers, quotes, capitals
EXACT_TYPICAL = 3.2
_HUMAN_WORDS = [(frozenset(words.split()), typical) for words, typical in HUMAN_WORDS.values()]
_LINKS = re.compile(r"\[([^\[\]]{0,300})\]\([^()\s]{0,500}\)|https?://\S+")
_WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?")


def human_words(texts: list[str]) -> float:
    """
    How much an account writes like people do: 0 (none of the habits) to 1 (all of them
    at least as often as a typical person). The mean over the seven groups.
    """
    plain = [_LINKS.sub(r"\1", t) for t in _kept(texts)]
    counts = Counter(w for t in plain for w in _WORDS.findall(t.lower().replace("\u2019", "'")))
    total = sum(counts.values())
    if not total:
        return 0.0
    shares = [min(100 * sum(counts[w] for w in words) / total / typical, 1) for words, typical in _HUMAN_WORDS]
    shares.append(min(100 * sum(len(EXACT.findall(t)) for t in plain) / total / EXACT_TYPICAL, 1))
    return sum(shares) / len(shares)


_ENGLISH = frozenset("the a an and or but if so of to in on at for with from by as is are was be it this that i you he she we they me my your not no do have can will just like what when who how all".split())
_ANY_WORD = re.compile(r"[^\W\d_]+")


def other_language(texts: list[str]) -> bool:
    """
    Written mostly in another language than English. The human words are English, so rules that
    use them would take every such person for a bot (docs/17). With under 60 words nobody can tell.
    """
    words = [w for t in _kept(texts)[:100] for w in _ANY_WORD.findall(t.lower())]
    return len(words) >= 60 and sum(w in _ENGLISH for w in words) < 0.1 * len(words)


def agreeable_and_even(texts: list[str]) -> bool:
    kept = _kept(texts)
    if other_language(texts):
        return False
    if len(kept) < AGREEABLE_MIN_COMMENTS or statistics.mean(map(len, kept)) < EVEN_LENGTH_SHORT:
        return False
    net, own = writing_habits(kept)
    return (
        length_spread(kept) <= AGREEABLE_SPREAD and net >= AGREEABLE_MIN_NET and own <= AGREEABLE_MAX_SELF
        and human_words(kept) < AGREEABLE_PROTECTED
    )


# Things that people do now and then: a number, brackets, quotes, paragraphs, a word in capitals,
# a question, a link, dots, a colon, a long comment. Bots of every kind do fewer of them (docs/15).
NOW_AND_THEN = [re.compile(p, re.S) for p in (
    r"\d", r"\(", '["“”]', r"\n\s*\S", r"\b[A-Z]{2,}\b", r"\?", r"https?://", r"\.\.|…", r":", r"^.{250,}")]
PLAIN_COMMENTS = 30
PLAIN_NEVER = 5             # never does this many of the ten
PLAIN_SPREAD = 0.55         # comments of fairly even length
PLAIN_HUMAN_WORDS = 0.7     # and few words that people use
PLAIN_MIN_MEDIAN = 15


def never_done(texts: list[str]) -> int:
    """How many of the ten things none of the newest 30 comments does. 0 with fewer comments."""
    newest = _kept(texts)[:PLAIN_COMMENTS]
    if len(newest) < PLAIN_COMMENTS:
        return 0
    return sum(not any(thing.search(t) for t in newest) for thing in NOW_AND_THEN)


def plain_and_even(texts: list[str]) -> bool:
    kept = _kept(texts)
    return (not other_language(texts) and never_done(texts) >= PLAIN_NEVER and length_spread(texts) <= PLAIN_SPREAD
            and statistics.median(map(len, kept)) >= PLAIN_MIN_MEDIAN and human_words(texts) < PLAIN_HUMAN_WORDS)


def link_share(texts: list[str]) -> float:
    kept = _kept(texts)
    return sum("http" in t or "](/" in t for t in kept) / len(kept) if kept else 0.0


def length_spread(texts: list[str]) -> float:
    """Spread of comment lengths compared with their mean. Near 0 means all the same length."""
    lengths = [len(t) for t in _kept(texts)]
    return statistics.pstdev(lengths) / statistics.mean(lengths) if len(lengths) >= RESEMBLANCE_MIN_COMMENTS else 1.0


@dataclass
class PhraseMatch:
    phrase: str
    match_type: str   # exact / fuzzy / pattern / llm_marker
    similarity: float
    comment_id: Optional[str] = None


@dataclass
class LinguisticScoreDetail:
    phrase_score: float = 0.0
    llm_tone_score: float = 0.0
    readability_score: float = 0.0
    generic_score: float = 0.0
    resemblance: float = 0.0        # 0 to 1, how much of the text is shared between comments
    resemblance_score: float = 0.0  # the same as a signal: 0 for normal people, 1 for copied text
    link_share: float = 0.0
    length_spread: float = 1.0
    even_length: bool = False       # nearly all comments have the same length
    agreement: float = 0.0          # share of comments that agree, minus share that disagree
    self_share: float = 1.0         # share of comments that say I, me or my
    agreeable_and_even: bool = False
    never_done: int = 0             # of ten things people do now and then, how many it never does
    plain_and_even: bool = False
    human_words: float = 0.0        # 0 to 1, writes like people do. Only protects, never accuses
    final_score: float = 0.0
    matches: list[PhraseMatch] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _normalize(text: str) -> str:
    """Lowercase, collapse whitespace, strip punctuation."""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _jaro(a: str, b: str) -> float:
    """Jaro-Winkler similarity between two strings."""
    return jellyfish.jaro_winkler_similarity(a, b)


def score_single_comment(
    body: str,
    comment_id: Optional[str] = None,
) -> tuple[float, list[PhraseMatch]]:
    """
    Score a single comment body for bot phrase presence.

    Returns:
        (phrase_score [0,1], list of PhraseMatch objects)
    """
    matches: list[PhraseMatch] = []
    body = body.replace("’", "'")
    norm = _normalize(body)
    padded = f" {norm} "  # so phrases only match on whole words

    # ── Exact phrase matching (substring containment) ──────────────────
    for phrase in [*EXACT_PHRASES, *_custom_phrases["exact"]]:
        norm_p = _normalize(phrase)
        if norm_p and f" {norm_p} " in padded:
            matches.append(PhraseMatch(phrase, "exact", 1.0, comment_id))
            break  # one exact match is enough

    # ── Fuzzy phrase matching (windowed / substring similarity) ───────
    if not matches:
        words_body = norm.split()
        windows: dict[int, list[str]] = {}
        for phrase in [*FUZZY_PHRASES, *_custom_phrases["fuzzy"]]:
            norm_p = _normalize(phrase)
            if not norm_p:
                continue
            if f" {norm_p} " in padded:
                matches.append(PhraseMatch(phrase, "fuzzy", 1.0, comment_id))
                break
            # If not exact substring, check sliding window of similar length
            p_len = len(norm_p)
            if p_len > 10 and len(norm) >= p_len:
                words_p = norm_p.split()
                w_len = len(words_p)
                if w_len not in windows:
                    windows[w_len] = [" ".join(words_body[i:i + w_len]) for i in range(max(len(words_body) - w_len + 1, 1))]
                # Fast first look at all windows at once. Only a phrase that can match goes on.
                if process.extractOne(norm_p, windows[w_len], scorer=JaroWinkler.similarity, score_cutoff=_FUZZY_THRESHOLD - 0.01) is None:
                    continue
                for window in windows[w_len]:
                    sim = _jaro(window, norm_p)
                    if sim >= _FUZZY_THRESHOLD:
                        matches.append(PhraseMatch(phrase, "fuzzy", sim, comment_id))
                        break
            if matches:
                break

    # ── Regex pattern matching ─────────────────────────────────────────
    for pattern in [*_COMPILED_PATTERNS, *_custom_phrases["pattern"]]:
        m = pattern.search(body)
        if m:
            matches.append(
                PhraseMatch(m.group(0)[:80], "pattern", 1.0, comment_id)
            )
            break

    # ── LLM marker matching ────────────────────────────────────────────
    llm_hits = sum(1 for p in _LLM_MARKERS if p.search(body))
    if llm_hits >= 2:
        matches.append(
            PhraseMatch(
                f"{llm_hits} LLM tone markers", "llm_marker", min(llm_hits / 4, 1.0), comment_id
            )
        )

    # Derive phrase score for this single comment
    if not matches:
        return 0.0, []
    best_sim = max(m.similarity for m in matches)
    return min(best_sim, 1.0), matches


def score_linguistics(
    comments: list[dict],
    new_comment_body: Optional[str] = None,
    new_comment_id: Optional[str] = None,
) -> LinguisticScoreDetail:
    """
    Compute the full linguistic bot score for a user.

    Args:
        comments: Historical comment dicts, newest first.
                  Each must have at minimum: {'body': str, 'id': str}
        new_comment_body: The triggering real-time comment (may not be in comments yet).
        new_comment_id: ID of the triggering comment.

    Returns:
        LinguisticScoreDetail with component scores and a final [0,1] score.
    """
    detail = LinguisticScoreDetail()

    all_bodies: list[tuple[str, Optional[str]]] = [
        (c["body"], c.get("id")) for c in comments if c.get("body")
    ]
    # Add the triggering comment only if it is not already in the history.
    # Counting it twice makes any comment look like a repeated template.
    if new_comment_body and not any(
        (new_comment_id and cid == new_comment_id) or body.strip() == new_comment_body.strip()
        for body, cid in all_bodies
    ):
        all_bodies.insert(0, (new_comment_body, new_comment_id))

    if not all_bodies:
        return detail

    # ── 1. Phrase matching across all comments ─────────────────────────
    phrase_scores = []
    for body, cid in all_bodies:
        s, matches = score_single_comment(body, cid)
        phrase_scores.append(s)
        detail.matches.extend(matches)

    # Weighted: most-recent triggering comment counts more
    if phrase_scores:
        # Exponential decay weight — first (most recent) weighs most
        weights = [math.exp(-0.1 * i) for i in range(len(phrase_scores))]
        total_w = sum(weights)
        detail.phrase_score = sum(
            s * w for s, w in zip(phrase_scores, weights)
        ) / total_w
    if detail.phrase_score > 0.5:
        detail.notes.append(
            f"Bot phrase matched in {sum(1 for s in phrase_scores if s > 0)} "
            f"of {len(phrase_scores)} comments"
        )

    # ── 2. LLM tone score ─────────────────────────────────────────────
    # Count how many comments have ≥2 LLM markers → fraction
    llm_flagged = 0
    for body, _ in all_bodies:
        hits = sum(1 for p in _LLM_MARKERS if p.search(body))
        if hits >= 2:
            llm_flagged += 1
    detail.llm_tone_score = llm_flagged / max(len(all_bodies), 1)
    if detail.llm_tone_score > 0.3:
        detail.notes.append(
            f"LLM tone markers in {llm_flagged}/{len(all_bodies)} comments"
        )

    # ── 3. Readability uniformity ─────────────────────────────────────
    # Humans vary wildly in readability; LLMs stay in a narrow band.
    # Using Flesch Reading Ease — humans range 0–100, LLMs cluster ~60-70.
    readability_score = 0.0
    if len(all_bodies) >= 5:
        scores_fre = []
        for body, _ in all_bodies[:50]:  # cap at 50 for speed
            try:
                fre = textstat.flesch_reading_ease(body)
                if 0 <= fre <= 100:
                    scores_fre.append(fre)
            except Exception:
                pass
        if len(scores_fre) >= 5:
            std_fre = statistics.stdev(scores_fre)
            # Human std typically 20-40; LLMs often < 8
            if std_fre < 5:
                readability_score = 0.9
                detail.notes.append(
                    f"Suspiciously uniform readability scores (std={std_fre:.1f})"
                )
            elif std_fre < 10:
                readability_score = 0.5
    detail.readability_score = readability_score

    # ── 4. Generic/universal comment detection ─────────────────────────
    # Short comments that could apply anywhere are scored higher.
    generic_count = 0
    for body, _ in all_bodies:
        stripped = body.strip()
        # Very short AND no personal pronouns → likely generic karma bait
        if (
            len(stripped) < 80
            and not re.search(r"\b(i|my|me|we|our|you|your)\b", stripped, re.I)
            and not re.search(r"\b(but|because|however|although)\b", stripped, re.I)
        ):
            generic_count += 1
    detail.generic_score = generic_count / max(len(all_bodies), 1)
    if detail.generic_score > 0.6:
        detail.notes.append(
            f"High proportion of generic short comments: {generic_count}/{len(all_bodies)}"
        )

    # ── 5. Resemblance between comments ──────────────────────────────
    texts = [b for b, _ in all_bodies]
    detail.resemblance = resemblance(texts)
    detail.resemblance_score = min(max(
        (detail.resemblance - RESEMBLANCE_NORMAL) / (RESEMBLANCE_FULL - RESEMBLANCE_NORMAL), 0.0), 1.0)
    if detail.resemblance_score > 0:
        detail.notes.append(f"Comments resemble each other: {detail.resemblance:.2f} (people are usually under {RESEMBLANCE_NORMAL})")
    detail.link_share, detail.length_spread = link_share(texts), length_spread(texts)
    detail.even_length = even_length(texts)
    detail.agreement, detail.self_share = writing_habits(texts)
    detail.agreeable_and_even = agreeable_and_even(texts)
    detail.never_done = never_done(texts)
    detail.plain_and_even = plain_and_even(texts)
    detail.human_words = human_words(texts)
    if detail.agreeable_and_even:
        detail.notes.append(f"Agrees more than it disagrees ({detail.agreement:+.0%}), rarely speaks of itself ({detail.self_share:.0%})")
    if detail.even_length:
        detail.notes.append(f"Comments of nearly the same length (spread {detail.length_spread:.2f}, people are usually near 1)")

    # ── Final weighted average for S_linguistic ────────────────────────
    base_linguistic = (
        0.30 * detail.phrase_score
        + 0.25 * detail.resemblance_score
        + 0.20 * detail.llm_tone_score
        + 0.15 * detail.readability_score
        + 0.10 * detail.generic_score
    )

    # Resemblance is a strong signal, so it may lead this layer. So may a very clear phrase match.
    base_linguistic = max(base_linguistic, detail.resemblance_score * 0.90)
    if detail.phrase_score >= 0.80:
        base_linguistic = max(base_linguistic, detail.phrase_score * 0.85)

    detail.final_score = min(base_linguistic, 1.0)
    return detail
