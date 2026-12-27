"""
src/features/temporal_analyzer.py — Layer 2: Temporal & Activity Dynamics

Scores a user based on WHEN they post:
  1. Time without sleep — bots keep going, humans take a long break every day
  2. Inter-arrival time (IAT) regularity — bots use timers, low variance
  3. Burst gradient — comments per time, over the whole history
  4. Subreddit dispersion speed — context switching too fast to be human

Returns S_temporal in [0.0, 1.0] — higher = more bot-like.
"""
import bisect
import datetime
import math
from dataclasses import dataclass, field
from collections import Counter

import numpy as np


# An hour-of-day gap only says something about sleep if several days were seen.
MIN_SPAN_FOR_SLEEP_HOURS = 72

# Hard rule: active for this many hours without one break of the given length.
# Over a full month and 360,432 accounts: 77 bots, 1 likely person. See docs/12, section 5.
NEVER_SLEEPS_RULE = {3: 48, 5: 96}  # break in hours: hours active

# Staying active this long is normal for people (docs/12, section 5)
AWAKE_NORMAL_HOURS = 24

# Burst gradient (docs/12, section 5): window sizes, and how far above a busy
# person's count the score reaches 1. The fastest likely person reached 10.8 times.
BURST_WINDOWS_HOURS = (1 / 60, 5 / 60, 0.25, 1, 6, 24, 72, 168)
BURST_FULL = 11

KARMA_FARM_SUBREDDITS = {
    "freekarma4u", "karma4free", "freekarma4all", "boostmykarma",
    "freekarma", "getfrekarma", "needkarma", "free_karma", "freekarmaruns",
    "upvote4upvote", "karmafarm", "karma4karma"
}

POLITICAL_ASTROTURF_SUBREDDITS = {
    "politics", "worldnews", "news", "conservative", "politicalcompassmemes",
    "libertarian", "democrats", "republican", "conspiracy", "ukraine",
    "russia", "israel", "palestine", "geopolitics", "europe", "whitepeopletwitter",
    "blackpeopletwitter", "wallstreetbets", "cryptocurrency", "bitcoin", "superstonk"
}


@dataclass
class TemporalScoreDetail:
    circadian_score: float = 0.0        # time without sleep, 24 to 48 hours
    iat_score: float = 0.0
    burst_score: float = 0.0
    dispersion_score: float = 0.0
    randomness_score: float = 0.0
    karma_farm_score: float = 0.0
    monomania_score: float = 0.0        # Single-subreddit hyper-focus / propaganda
    propaganda_risk_score: float = 0.0  # Concentrated in political/astroturf subs
    shift_pattern_score: float = 0.0    # the same signal, strong enough to matter alone
    final_score: float = 0.0
    notes: list[str] = field(default_factory=list)
    sample_size: int = 0
    sleep_confirmed: bool = False       # a daily rest gap seen over several days
    never_sleeps: bool = False          # hard rule, see NEVER_SLEEPS_RULE
    iat_measured: bool = False          # enough close-together comments to judge pacing


def _shannon_entropy(counts: list[int]) -> float:
    """Shannon entropy of a discrete distribution."""
    total = sum(counts)
    if total == 0:
        return 0.0
    probs = [c / total for c in counts if c > 0]
    return -sum(p * math.log2(p) for p in probs)


def longest_stretch_hours(timestamps: list[float], break_hours: float) -> float:
    """Longest time, in hours, with no pause longer than break_hours. Timestamps must be sorted."""
    longest, start = 0.0, None
    for i, t in enumerate(timestamps):
        if start is None or t - timestamps[i - 1] > break_hours * 3600:
            start = t
        longest = max(longest, t - start)
    return longest / 3600


def normal_busy_count(hours: float) -> float:
    """
    Most comments that 99.9% of accounts write within this many hours, for windows
    from a minute to a week: 12 in a minute, 70 in an hour, 275 in a day, 634 in a week.
    """
    return 70 * hours ** 0.43


def burst_gradient(timestamps: list[float]) -> tuple[float, int, float]:
    """
    Fastest posting in the history, as a score from 0 to 1. Each window compares
    its comment count with normal_busy_count: 0 up to that count, rising evenly
    with every doubling, 1 at BURST_FULL times it. Timestamps must be sorted.
    Returns (score, comments, hours) of the most extreme window.
    """
    best = (0.0, 0, 0.0)
    for hours in BURST_WINDOWS_HOURS:
        count = max(
            (bisect.bisect_right(timestamps, t + hours * 3600) - i for i, t in enumerate(timestamps)),
            default=0,
        )
        ratio = count / normal_busy_count(hours)
        score = min(math.log(ratio) / math.log(BURST_FULL), 1.0) if ratio > 1 else 0.0
        best = max(best, (score, count, hours))
    return best


def _duration(hours: float) -> str:
    for size, name in ((24, "day"), (1, "hour")):
        if hours >= size:
            n = round(hours / size)
            break
    else:
        n, name = round(hours * 60), "minute"
    return f"{n} {name}{'s' if n != 1 else ''}"


def score_temporal(comments: list[dict], history: list[dict] | None = None) -> TemporalScoreDetail:
    """
    Compute temporal bot score from a list of comment dicts.
    Each dict must have at minimum: {'created_utc': float, 'subreddit': str}

    Args:
        comments: List of comment dicts, sorted by created_utc (any order).
        history: The full history, for the never-sleeps rule. Defaults to comments.
            The other signals count events, so on a long history they fire on
            ordinary busy people (docs/12, section 5).

    Returns:
        TemporalScoreDetail with component scores and final [0,1] score.
    """
    detail = TemporalScoreDetail()

    # On-page comments have no known posting time; a made-up one would distort
    # every measurement below.
    comments = [
        c for c in comments
        if (c.get("created_utc") or 0) > 0 and c.get("subreddit") != "current_page"
    ]

    if len(comments) < 3:
        detail.notes.append("Too few comments for temporal analysis (<3)")
        return detail  # all scores remain 0

    timestamps = sorted(c["created_utc"] for c in comments)
    detail.sample_size = len(timestamps)

    all_times = timestamps if history is None else sorted(
        c["created_utc"] for c in history if (c.get("created_utc") or 0) > 0
    )
    for break_hours, limit in NEVER_SLEEPS_RULE.items():
        stretch = longest_stretch_hours(all_times, break_hours)
        if stretch >= limit:
            detail.never_sleeps = True
            detail.notes.append(
                f"Never sleeps: active for {stretch:.0f} hours without a {break_hours}-hour break"
            )
            break

    # ── 1. Time without sleep ──────────────────────────────────────────
    # Longest time without a 3-hour break, over the whole history: 0 at 24 hours,
    # 1 at 48 hours, where the hard rule takes over.
    awake = longest_stretch_hours(all_times, 3)
    detail.circadian_score = min(max((awake - AWAKE_NORMAL_HOURS) / AWAKE_NORMAL_HOURS, 0.0), 1.0)
    if detail.circadian_score >= 0.25:
        detail.shift_pattern_score = 0.90 * detail.circadian_score
        detail.notes.append(f"Active for {awake:.0f} hours without a 3-hour break (24/7 pattern)")

    # A gap at the same hours of the day, over several days, looks like sleep
    hour_buckets = [0] * 24
    for ts in timestamps:
        hour = datetime.datetime.fromtimestamp(ts, datetime.UTC).hour
        hour_buckets[hour] += 1

    extended_hours = hour_buckets + hour_buckets
    max_sleep_window = 0
    current_gap = 0
    for h in extended_hours:
        if h == 0:
            current_gap += 1
            max_sleep_window = max(max_sleep_window, current_gap)
        else:
            current_gap = 0
    max_sleep_window = min(max_sleep_window, 24)

    observed_hours = (timestamps[-1] - timestamps[0]) / 3600
    if max_sleep_window >= 6 and observed_hours >= MIN_SPAN_FOR_SLEEP_HOURS and detail.sample_size >= 8:
        detail.sleep_confirmed = True
        detail.notes.append(f"Daily rest: no comments during the same {max_sleep_window} hours of the day")

    # ── 2. Inter-arrival time (IAT) regularity ────────────────────────
    # If a bot sleeps for exactly N seconds between actions, IAT std dev is tiny.
    iat_score = 0.0
    if len(timestamps) >= 5:
        iats = np.diff(timestamps)  # seconds between consecutive comments
        # Filter out long gaps (>6 hours) which are normal sleep/work breaks
        active_iats = iats[iats < 21600]
        if len(active_iats) >= 4:
            detail.iat_measured = True
            mean_iat = float(np.mean(active_iats))
            std_iat = float(np.std(active_iats))
            # Coefficient of variation: low CV = suspiciously regular
            cv = std_iat / mean_iat if mean_iat > 0 else 1.0
            if cv < 0.15:
                iat_score = 0.95
                detail.notes.append(
                    f"Extremely regular posting interval: mean={mean_iat:.1f}s, "
                    f"std={std_iat:.1f}s, CV={cv:.3f}"
                )
            elif cv < 0.30:
                iat_score = 0.65
                detail.notes.append(
                    f"Very regular posting interval (CV={cv:.3f})"
                )
            elif cv < 0.50:
                iat_score = 0.30
    detail.iat_score = iat_score

    # ── 3. Burst detection ────────────────────────────────────────────
    # Speed over the whole history: many comments are fine over a long time,
    # not over a short one.
    detail.burst_score, count, hours = burst_gradient(all_times)
    if detail.burst_score >= 0.5:
        detail.notes.append(f"Very fast posting: {count} comments within {_duration(hours)}")

    # ── 4. Subreddit dispersion speed ─────────────────────────────────
    # Switching between completely different subreddits within seconds
    dispersion_score = 0.0
    if len(comments) >= 5:
        sorted_comments = sorted(comments, key=lambda c: c["created_utc"])
        rapid_switches = 0
        for i in range(1, len(sorted_comments)):
            prev = sorted_comments[i - 1]
            curr = sorted_comments[i]
            time_diff = curr["created_utc"] - prev["created_utc"]
            sub_changed = prev["subreddit"] != curr["subreddit"]
            if sub_changed and time_diff < 120:  # different sub within 2 mins
                rapid_switches += 1

        rate = rapid_switches / max(len(comments) - 1, 1)
        if rate > 0.5:
            dispersion_score = 0.85
            detail.notes.append(
                f"Rapid subreddit switching: {rapid_switches} switches in "
                f"{len(comments)} comments"
            )
        elif rate > 0.25:
            dispersion_score = 0.45
    detail.dispersion_score = dispersion_score

    # ── 5. Subreddit Randomness & Topical Coherence ──────────────────
    subs = [c.get("subreddit", "").lower() for c in comments if c.get("subreddit") and c.get("subreddit") != "current_page"]
    if len(subs) >= 5:
        # Karma-farming subreddits check
        farm_hits = set(subs).intersection(KARMA_FARM_SUBREDDITS)
        if farm_hits:
            detail.karma_farm_score = 0.95
            detail.notes.append(
                f"Karma-farming subreddit activity detected: r/{', r/'.join(sorted(farm_hits))}"
            )

        unique_subs = set(subs)
        diversity_ratio = len(unique_subs) / len(subs)

        sub_counts = Counter(subs)
        sub_entropy = _shannon_entropy(list(sub_counts.values()))
        max_sub_entropy = math.log2(len(unique_subs)) if len(unique_subs) > 1 else 1.0
        entropy_ratio = sub_entropy / max_sub_entropy if max_sub_entropy > 0 else 0.0

        # Highly scattered crawler posting: dumping single comments across many random subreddits rapidly
        span_hours = (max(timestamps) - min(timestamps)) / 3600.0 if len(timestamps) >= 2 else 999.0
        if diversity_ratio >= 0.85 and len(subs) >= 10 and span_hours < 48:
            detail.randomness_score = min(entropy_ratio * 0.90, 1.0)
            detail.notes.append(
                f"High rapid subreddit scatter: {len(unique_subs)} unique subreddits in {span_hours:.1f}h"
            )
        elif diversity_ratio >= 0.65 and len(subs) >= 12 and span_hours < 72:
            detail.randomness_score = min(entropy_ratio * 0.60, 1.0)
            detail.notes.append(
                f"Moderate subreddit scatter crawler: {len(unique_subs)} unique subreddits in {span_hours:.1f}h"
            )
        else:
            # Normal human multi-community participation
            detail.randomness_score = 0.0

        # ── 6. Monomania & Political / Astroturfing Cluster Detection ────────
        top_sub, top_count = sub_counts.most_common(1)[0]
        top_ratio = top_count / len(subs)
        is_top_political = top_sub in POLITICAL_ASTROTURF_SUBREDDITS

        if top_ratio >= 0.80 and len(subs) >= 8:
            detail.monomania_score = 0.90 if is_top_political else 0.70
            detail.notes.append(
                f"Hyper-focused single-topic agenda: {top_ratio*100:.0f}% of activity in r/{top_sub}"
                + (" (political/astroturf sub)" if is_top_political else "")
            )
        elif top_ratio >= 0.65 and len(subs) >= 6 and is_top_political:
            detail.monomania_score = 0.60
            detail.notes.append(
                f"Concentrated agenda pushing: {top_ratio*100:.0f}% of comments in r/{top_sub}"
            )

        # Ideological / Political Brigade Cluster Check
        political_comments = [s for s in subs if s in POLITICAL_ASTROTURF_SUBREDDITS]
        political_ratio = len(political_comments) / len(subs)
        if political_ratio >= 0.80 and len(subs) >= 6:
            detail.propaganda_risk_score = 0.85
            detail.notes.append(
                f"Ideological/propaganda cluster: {political_ratio*100:.0f}% of comments in political conflict subreddits"
            )
        elif political_ratio >= 0.60 and len(subs) >= 5:
            detail.propaganda_risk_score = 0.50

    # ── Final score for S_temporal ─────────────────────────────────────
    base_score = (
        0.25 * detail.circadian_score
        + 0.20 * detail.iat_score
        + 0.15 * detail.burst_score
        + 0.15 * detail.dispersion_score
        + 0.10 * detail.randomness_score
        + 0.15 * max(detail.monomania_score, detail.propaganda_risk_score)
    )
    if detail.shift_pattern_score > 0:
        base_score = max(base_score, detail.shift_pattern_score * 0.85)
    if detail.karma_farm_score > 0:
        base_score = max(base_score, detail.karma_farm_score * 0.85)

    # A burst never overrides: most of the fastest accounts are people
    if detail.dispersion_score >= 0.8:
        base_score = max(base_score, detail.dispersion_score * 0.85)

    detail.final_score = min(base_score, 1.0)
    return detail
