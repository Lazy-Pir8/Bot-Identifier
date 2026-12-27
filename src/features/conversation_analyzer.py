"""How an account behaves in conversations. Measurements and limits: docs/12, section 9."""
import statistics
from dataclasses import dataclass

from src.features.text_forensics import _kept, human_words, length_spread

# "Never answers anyone" is the sign. 1 in 100 ordinary accounts does it too, so it needs a
# second one (fairly even length), and accounts with human words are left alone.
NEVER_ANSWERS_MIN_COMMENTS = 10
NEVER_ANSWERS_SPREAD = 0.70
NEVER_ANSWERS_MIN_MEAN = 40
NEVER_ANSWERS_PROTECTED = 0.5


def starts_threads(comments: list[dict]) -> tuple[float, int]:
    """(share of comments that answer a post and not a person, comments where this is known)"""
    parents = [p for c in comments if (p := str(c.get("parent_id") or "")).startswith(("t1_", "t3_"))]
    return (sum(p.startswith("t3_") for p in parents) / len(parents) if parents else 0.0), len(parents)


def never_answers(comments: list[dict]) -> bool:
    share, known = starts_threads(comments)
    if known < NEVER_ANSWERS_MIN_COMMENTS or share < 1:
        return False
    texts = _kept([c.get("body") or "" for c in comments])
    return (
        len(texts) >= NEVER_ANSWERS_MIN_COMMENTS
        and statistics.mean(map(len, texts)) >= NEVER_ANSWERS_MIN_MEAN
        and length_spread(texts) <= NEVER_ANSWERS_SPREAD
        and human_words(texts) < NEVER_ANSWERS_PROTECTED
    )


# Does it answer, and how fast? Strong for old, simple bots. Bots banned in 2025 answer as
# often and as slowly as people, so this only adds to a score that other signals already
# raised. It never decides alone, and answering people never lowers a score.
REPLY_NEEDS_SCORE = 0.25
IGNORED_LEAST = 10         # replies received
IGNORED_SHARE = 0.05       # answers fewer than this share of them
FAST_LEAST = 5             # answers given
FAST_SHARE = 0.5           # at least this share within 30 seconds


@dataclass
class ReplyHabits:
    """Needs whole threads, so it is only known for data read by scripts/stream_month.py and the like."""
    replies_received: int = 0
    replies_answered: int = 0
    answers: int = 0                    # comments that answer another person, where the time of that person's comment is known
    answers_within_30_seconds: int = 0
    people_answered: int = 0            # different accounts among those whose replies it answered


def reply_support(habits: ReplyHabits | None, score: float) -> tuple[float, str]:
    """(what to add to the score, reason)"""
    if habits is None or score < REPLY_NEEDS_SCORE:
        return 0.0, ""
    ignores = habits.replies_received >= IGNORED_LEAST and habits.replies_answered < IGNORED_SHARE * habits.replies_received
    fast = habits.answers >= FAST_LEAST and habits.answers_within_30_seconds >= FAST_SHARE * habits.answers
    if ignores and fast:
        return 0.40, f"Replies Like a Machine: Answers within 30 seconds, and ignores the {habits.replies_received} replies it got."
    if fast:
        return 0.30, "Replies Like a Machine: Gives most of its answers within 30 seconds."
    if ignores:
        return 0.25, f"Ignores Replies: Answered {habits.replies_answered} of the {habits.replies_received} replies it got."
    return 0.0, ""


# Surely a person (docs/12, section 9, question 28). Both signs are needed: the comments do not
# resemble each other, and the account answers people who reply to it. Anything that was not
# measured counts as missing, never as a sign of a person.
HUMAN_RESEMBLANCE = 0.33       # below this. 0 means too few comments to measure
HUMAN_REPLIES_LEAST = 5
HUMAN_ANSWERED_SHARE = 0.2
HUMAN_PEOPLE_LEAST = 2         # so that two bots talking to each other do not pass


def surely_human(habits: ReplyHabits | None, resemblance: float) -> tuple[bool, str]:
    """(is it, what was seen or what is missing)"""
    if habits is None:
        return False, "Whole threads were not available, so nobody can see whether it answers people"
    if resemblance <= 0:
        return False, "Too few comments to compare them with each other"
    if habits.replies_received < HUMAN_REPLIES_LEAST:
        return False, "Too few people replied to it to see whether it answers"
    if resemblance >= HUMAN_RESEMBLANCE:
        return False, "Its comments are not different enough from each other"
    if habits.replies_answered < HUMAN_ANSWERED_SHARE * habits.replies_received or habits.people_answered < HUMAN_PEOPLE_LEAST:
        return False, "It answers few of the people who reply to it"
    return True, (f"Talks Like a Person: Its comments differ from each other, and it answered "
                  f"{habits.replies_answered} of the {habits.replies_received} replies it got.")
