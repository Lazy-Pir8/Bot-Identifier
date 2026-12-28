"""
src/models/bot_classifier.py — Composite Bot Scoring Engine

Combines all four layer scores into a final bot probability:

  Score_bot = w1*S_meta + w2*S_temporal + w3*S_linguistic + w4*S_network

Also:
  - Applies the label: BOT / SUSPECT by score, HUMAN only with signs of a person, UNSURE otherwise
  - Persists results to the database
  - Handles the case where comment history is fully hidden (weight redistribution)
  - Returns UNKNOWN instead of a verdict when there is too little to go on
"""
import hashlib
import json
import time
from dataclasses import dataclass, field, replace
from typing import Optional

from config.settings import settings
from src.collectors.reddit_collector import RedditorProfile, clean_username, normalize_thing_id
from src.features.metadata_extractor import score_metadata, MetaScoreDetail
from src.features.temporal_analyzer import score_temporal, TemporalScoreDetail
from src.features.conversation_analyzer import never_answers, reply_support, surely_human
from src.features.batches import in_batch
from src.features.platform_messages import written_by_the_account
from src.features.text_forensics import (
    LinguisticScoreDetail,
    has_bot_disclaimer,
    is_erased,
    same_comment_everywhere,
    score_linguistics,
    self_identifies_as_bot,
    set_custom_phrases,
)
from src.models.deckard import deckard_score
from src.models.learned import bot_place, learned_score
from src.features.network_mapper import score_network, NetworkScoreDetail
from src.db import database as db

CHATGPT = 1669766400        # 30 November 2022, the day it came out


@dataclass
class BotAnalysisResult:
    username: str
    bot_score: float           # [0.0, 1.0]
    label: str                 # BOT / SUSPECT / UNSURE / HUMAN / UNKNOWN
    score_meta: float
    score_temporal: float
    score_linguistic: float
    score_network: float
    evidence_tier: str = "TIER_3_BEHAVIORAL_FORENSICS"  # TIER_1_DETERMINISTIC / TIER_2_COMMUNITY_WATCHLIST / TIER_3_BEHAVIORAL_FORENSICS
    meta_detail: Optional[MetaScoreDetail] = None
    temporal_detail: Optional[TemporalScoreDetail] = None
    linguistic_detail: Optional[LinguisticScoreDetail] = None
    network_detail: Optional[NetworkScoreDetail] = None
    history_hidden: bool = False
    history_recovered_via_osint: bool = False
    trigger_comment: Optional[str] = None
    custom_notes: list[str] = field(default_factory=list)
    dynamic_weights: Optional[dict[str, float]] = None
    analyzed_at: float = field(default_factory=time.time)
    verdict_summary: str = ""
    primary_factor: str = ""
    specific_reasons: list[str] = field(default_factory=list)
    evidence_items: int = 0            # comments + posts the verdict is based on
    fetch_error: Optional[str] = None  # set when history could not be retrieved

    @property
    def all_notes(self) -> list[str]:
        notes = list(self.custom_notes)
        for d in [self.meta_detail, self.temporal_detail,
                  self.linguistic_detail, self.network_detail]:
            if d and hasattr(d, 'notes'):
                notes.extend(d.notes)
        return notes


def _build_score_explanation(
    username: str,
    bot_score: float,
    label: str,
    evidence_tier: str,
    meta_detail: MetaScoreDetail,
    temporal_detail: TemporalScoreDetail,
    linguistic_detail: LinguisticScoreDetail,
    network_detail: NetworkScoreDetail,
    dynamic_weights: dict[str, float],
    custom_notes: list[str],
) -> tuple[str, str, list[str]]:
    """
    Build a comprehensive, specific, and descriptive breakdown of WHY
    the user received this score and the basis on which it was assigned.
    """
    specific_reasons: list[str] = []

    # 1. Primary Factor
    w_m = dynamic_weights.get("meta", 0.25)
    w_t = dynamic_weights.get("temporal", 0.25)
    w_l = dynamic_weights.get("linguistic", 0.30)
    w_n = dynamic_weights.get("network", 0.20)

    contrib_meta = w_m * meta_detail.final_score
    contrib_temp = w_t * temporal_detail.final_score
    contrib_ling = w_l * linguistic_detail.final_score
    contrib_net = w_n * network_detail.final_score

    if evidence_tier == "TIER_1_DETERMINISTIC":
        primary_factor = "Deterministic Bot Disclaimer / Pattern"
    elif evidence_tier == "TIER_2_COMMUNITY_WATCHLIST":
        primary_factor = "Verified Community Watchlist Registry"
    else:
        candidates = [
            ("Temporal Activity & Circadian Dynamics", contrib_temp, temporal_detail.final_score),
            ("Linguistic & Content Forensics", contrib_ling, linguistic_detail.final_score),
            ("Account Metadata & Origin", contrib_meta, meta_detail.final_score),
            ("Network & Coordination Graph", contrib_net, network_detail.final_score),
        ]
        candidates.sort(key=lambda x: x[1], reverse=True)
        if label in ("HUMAN", "UNSURE"):
            primary_factor = "No strong automation signals"
        else:
            primary_factor = candidates[0][0]

    # 2. Specific Reasons
    # --- Timing & Circadian Reasons ---
    if temporal_detail.shift_pattern_score >= 0.65:
        specific_reasons.append(
            "Never Sleeps: Active for two days or more without a long enough break."
            if temporal_detail.never_sleeps else
            "Long Time Without Sleep: Active for well over a day without a 3-hour break."
        )
    elif temporal_detail.sleep_confirmed:
        specific_reasons.append(
            "Daily Rest Gap: A gap of 6+ hours at the same time of day across several days, consistent with sleep."
        )

    if temporal_detail.iat_score >= 0.65:
        specific_reasons.append(
            "Mechanical Pacing: Comment intervals follow rigid timer regularity (low variance, scripted scheduler)."
        )
    elif temporal_detail.iat_measured and temporal_detail.iat_score < 0.30:
        specific_reasons.append(
            "Irregular Pacing: Time between posts varies, with no sign of a fixed timer."
        )

    if temporal_detail.burst_score >= 0.60:
        specific_reasons.append(
            "Fast Posting: Far more comments in a short time than most people write. A weak sign, since some people do this."
        )

    # --- Community & Topic Reasons ---
    if temporal_detail.monomania_score >= 0.60:
        specific_reasons.append(
            "Topical Monomania: Hyper-concentrated activity in a single subreddit (agenda or dedicated single-purpose bot)."
        )
    if temporal_detail.propaganda_risk_score >= 0.60:
        specific_reasons.append(
            "Conflict Subreddit Focus: Disproportionate concentration in high-conflict political/ideological communities."
        )
    if temporal_detail.randomness_score >= 0.65:
        specific_reasons.append(
            "High-Entropy Scatter: Jumps rapidly across unrelated subreddits (automated crawler/scraper pattern)."
        )
    elif temporal_detail.sample_size >= 5 and temporal_detail.monomania_score < 0.40 and temporal_detail.propaganda_risk_score < 0.40:
        specific_reasons.append(
            "Varied Communities: Activity is not concentrated in a single subreddit."
        )

    # --- Linguistic & Phrasing Reasons ---
    if linguistic_detail.phrase_score >= 0.50:
        matched_str = linguistic_detail.matches[0].phrase if linguistic_detail.matches else "bot trigger"
        specific_reasons.append(
            f"Bot Phrase Pattern: Detected automated phrasing or command syntax ('{matched_str[:45]}')."
        )
    if linguistic_detail.resemblance_score >= RESEMBLANCE_STRONG:
        signs = second_signs(temporal_detail, linguistic_detail)
        specific_reasons.append(
            f"Comments Resemble Each Other: {linguistic_detail.resemblance:.2f} of 1, people are usually under 0.50. "
            + (f"Also: {', '.join(signs)}." if signs else "No second sign, so this alone is not called a bot.")
        )
    if linguistic_detail.even_length:
        specific_reasons.append(
            f"Even Comment Length: Nearly all comments are about the same length (spread {linguistic_detail.length_spread:.2f}). People mix short and long ones."
        )
    elif linguistic_detail.agreeable_and_even:
        specific_reasons.append(
            f"Agreeable and Impersonal: Comments of fairly even length that agree more than they disagree, "
            f"and say 'I' in only {linguistic_detail.self_share:.0%} of cases."
        )
    if linguistic_detail.plain_and_even:
        specific_reasons.append(
            f"Plain Style: In 30 comments it never did {linguistic_detail.never_done} of 10 things people do now and then "
            f"(a number, a question, a quote, a paragraph ...), and its comments are of fairly even length."
        )
    if linguistic_detail.llm_tone_score >= 0.30:
        specific_reasons.append(
            "Stylometric LLM Markers: Repetitive diplomatic hedging, formal bulleting, or customer-service tone."
        )

    # --- Metadata & Account Origins ---
    if meta_detail.username_score >= 0.90:
        specific_reasons.append(
            "Explicit Bot Username: Username explicitly declares an automated bot or service identity."
        )
    elif getattr(meta_detail, "is_default_username", False):
        specific_reasons.append(
            "Default Reddit Handle: Standard auto-suggested format (Adjective-Noun-1234), common among mobile & Google signups."
        )
    elif getattr(meta_detail, "is_custom_username", False):
        specific_reasons.append(
            "Custom Username Handle: Organic handle chosen by user."
        )
    if meta_detail.dormancy_score >= 0.60:
        specific_reasons.append(
            "Sleeper Dormancy Gap: Account sat completely idle for months after creation before sudden activation."
        )
    if meta_detail.karma_score >= 0.60:
        specific_reasons.append(
            "Karma Asymmetry: Extreme ratio between link and comment karma or superhuman karma gain velocity."
        )

    # --- Network & Coordination ---
    if getattr(network_detail, "syndication_score", 0.0) >= 0.60:
        specific_reasons.append(
            "External Link Syndication: Repeated posting of external domains, shorteners, or promotional redirects."
        )
    if getattr(network_detail, "swarming_score", 0.0) >= 0.60:
        specific_reasons.append(
            "Temporal Thread Swarming: Repeated synchronized comments within 90s in coordinated threads."
        )
    if getattr(network_detail, "reciprocal_score", 0.0) >= 0.60:
        specific_reasons.append(
            "Reciprocal Echo-Chamber: Mutual back-and-forth validation loop with partner accounts."
        )

    # Include custom notes
    for cn in custom_notes:
        if cn not in specific_reasons and not any(r.startswith(cn[:20]) for r in specific_reasons):
            specific_reasons.append(cn)

    # 3. Verdict Summary
    if label == "BOT":
        if evidence_tier == "TIER_1_DETERMINISTIC":
            verdict_summary = "Confirmed Automated Bot: It says it is a bot, never stops to sleep, or posts the same comment every time."
        elif evidence_tier == "TIER_2_COMMUNITY_WATCHLIST":
            verdict_summary = "Community Verified Bot: Confirmed automated service, financial tipping utility, or moderation bot registered in public watchlists."
        elif temporal_detail.shift_pattern_score >= 0.65:
            verdict_summary = "Automated Bot Profile: Active around the clock with no daily rest gap."
        elif temporal_detail.monomania_score >= 0.65:
            verdict_summary = "Automated Bot Profile: Activity concentrated in a single community, together with other automation signals."
        else:
            verdict_summary = f"Automated Bot Score ({round(bot_score * 100)}%): Primary driver is {primary_factor.lower()} with distinct non-human behavioral anomalies."
    elif label == "SUSPECT":
        verdict_summary = f"Suspicious Activity ({round(bot_score * 100)}%): Some automation signals were found, but not enough to call it a bot. Strongest signal: {primary_factor.lower()}."
    elif label == "UNSURE":
        verdict_summary = f"Not sure ({round(bot_score * 100)}% bot score): No strong sign of a bot, but not enough signs of a person either."
    else:
        if evidence_tier == "TIER_2_COMMUNITY_WATCHLIST":
            verdict_summary = "Verified Authentic Account: Confirmed genuine human user in audited benchmark records."
        else:
            verdict_summary = f"Human ({round(bot_score * 100)}% bot score): It talks like a person, and no strong automation signals were found."

    return verdict_summary, primary_factor, specific_reasons


# Resemblance of 0.65 or more (docs/12, section 9)
RESEMBLANCE_STRONG = 0.5


# In any language: comments this alike, with this much text (first 300 characters of the newest 50), are copies.
# None of 6,000 random accounts did it (docs/18)
COPIES, COPIES_CHARACTERS = 0.70, 1000


def nearly_copies(resemblance: float, texts: list[str]) -> bool:
    return resemblance >= COPIES and sum(min(len(t.strip()), 300) for t in [t for t in texts if not is_erased(t)][:50]) >= COPIES_CHARACTERS


def second_signs(temporal: TemporalScoreDetail, linguistic: LinguisticScoreDetail) -> list[str]:
    """Signs that do not come from repeated words. One of them next to strong resemblance means BOT."""
    signs = {
        "links in nearly every comment": linguistic.link_share >= 0.8,
        "comments of nearly the same length": linguistic.length_spread <= 0.45,
        "very little sleep": temporal.circadian_score >= 0.25,
    }
    return [name for name, found in signs.items() if found]


def _apply_label(score: float, human: bool = False) -> str:
    """No sign of a bot is not a sign of a person. HUMAN needs its own evidence."""
    if score >= settings.BOT_THRESHOLD:
        return "BOT"
    elif score >= settings.SUSPECT_THRESHOLD:
        return "SUSPECT"
    else:
        return "HUMAN" if human else "UNSURE"


def compute_dynamic_weights(
    meta_detail: MetaScoreDetail,
    temporal_detail: TemporalScoreDetail,
    linguistic_detail: LinguisticScoreDetail,
    network_detail: NetworkScoreDetail,
    history_hidden: bool,
    comment_count: int,
) -> tuple[float, float, float, float, list[str]]:
    """
    Context-Aware Dynamic Weighting Engine.

    Dynamically adjusts factor weights based on the observed anomaly profile:
      1. Linguistic Decoupling: When text is clean/human-like (LLM generated or
         human-assisted spam/troll farms) but temporal, metadata, or network
         indicators are distinctly anomalous, the text weight is slashed so
         natural grammar cannot shield bot behavior.
      2. Monomania / Agenda / Political Propaganda: Hyper-focus on single subreddits
         or political conflict clusters boosts temporal and metadata weighting.
      3. Subreddit Scatter: High entropy / random posting boosts temporal velocity weights.
      4. Sleep Trough Absence: 24/7 continuous activity elevates temporal weight.
      5. Coordinated Networks: High co-occurrence or reply clustering elevates network weight.
      6. Data Sparsity: Sparse or hidden history shifts weight to observable metadata + text.
      7. Missing Network Data: Zeroed network weight is redistributed proportionally.
    """
    w_meta = settings.WEIGHT_META          # default 0.25
    w_temporal = settings.WEIGHT_TEMPORAL  # default 0.25
    w_linguistic = settings.WEIGHT_LINGUISTIC # default 0.30
    w_network = settings.WEIGHT_NETWORK    # default 0.20
    dynamic_notes: list[str] = []

    has_network_data = (
        network_detail.cooccurrence_score > 0
        or network_detail.reply_pair_score > 0
        or network_detail.known_bot_association > 0
        or getattr(network_detail, "syndication_score", 0.0) > 0
        or getattr(network_detail, "swarming_score", 0.0) > 0
        or getattr(network_detail, "reciprocal_score", 0.0) > 0
    )

    # 1. Sparse / Hidden History Handling
    if history_hidden and comment_count < 5:
        w_meta = 0.40
        w_temporal = 0.05
        w_linguistic = 0.45
        w_network = 0.10 if has_network_data else 0.0
        dynamic_notes.append("Dynamic weighting: sparse history, prioritizing observable text forensics & metadata")
        s = w_meta + w_temporal + w_linguistic + w_network
        return round(w_meta / s, 4), round(w_temporal / s, 4), round(w_linguistic / s, 4), round(w_network / s, 4), dynamic_notes

    # 2. Linguistic Decoupling (The "Clean Grammar" Bot & Human Astroturfer Shield Breaker)
    # When text scores very low (natural English), but behavioral flags are distinctly anomalous.
    # CRITICAL: Decouple ONLY if strong, confirmed behavioral anomalies exist, preventing
    # mild metadata noise (like a default Reddit username) from decoupling human text.
    s_ling = linguistic_detail.final_score
    s_temp = temporal_detail.final_score
    s_meta = meta_detail.final_score
    s_net = network_detail.final_score
    non_ling_max = max(s_temp, s_meta, s_net)

    has_confirmed_automation_flag = (
        temporal_detail.shift_pattern_score >= 0.65       # 24/7 superhuman operation
        or temporal_detail.dispersion_score >= 0.80      # rapid sub hopping
        or getattr(network_detail, "syndication_score", 0.0) >= 0.70  # link syndication
        or (s_temp >= 0.65 and s_meta >= 0.60)           # multiple corroborating flags
    )

    if s_ling < 0.25 and non_ling_max >= 0.70 and has_confirmed_automation_flag:
        # Natural text, but behavioral timeline or account origin screams bot/spammer/sleeper
        w_linguistic = 0.08
        w_temporal = 0.45
        w_meta = 0.32
        w_network = 0.15 if has_network_data else 0.0
        dynamic_notes.append(
            "Dynamic weighting: linguistic decoupling applied (natural text with confirmed behavioral/temporal anomalies)"
        )
    else:
        # 3. Monomania & Political / Astroturfing Cluster Boost
        if temporal_detail.monomania_score >= 0.60 or temporal_detail.propaganda_risk_score >= 0.60:
            w_temporal += 0.12
            w_meta += 0.08
            w_linguistic = max(w_linguistic - 0.15, 0.10)
            dynamic_notes.append(
                "Dynamic weighting: agenda/propaganda focus adjustment (elevated weight on timeline & community monomania)"
            )

        # 4. High Subreddit Randomness / Scatter Crawler
        elif temporal_detail.randomness_score >= 0.65:
            w_temporal += 0.10
            w_meta += 0.05
            w_linguistic = max(w_linguistic - 0.10, 0.12)
            dynamic_notes.append(
                "Dynamic weighting: subreddit scatter adjustment (elevated weight on multi-sub dispersion dynamics)"
            )

        # 5. Sleep Trough Absence / Superhuman 24-7 Activity
        if temporal_detail.shift_pattern_score >= 0.65:
            w_temporal += 0.10
            w_linguistic = max(w_linguistic - 0.08, 0.10)
            dynamic_notes.append(
                "Dynamic weighting: 24/7 activity adjustment (elevated weight on circadian rhythm and rest gaps)"
            )

        # 6. Coordinated Network Astroturfing Ring
        if s_net >= 0.50 and has_network_data:
            w_network += 0.15
            w_linguistic = max(w_linguistic - 0.10, 0.10)
            dynamic_notes.append(
                "Dynamic weighting: coordination ring adjustment (elevated weight on co-occurrence & reply patterns)"
            )

    # 7. Absence of Network Data Redistribution
    if not has_network_data:
        w_network = 0.0

    # 8. Strict Normalization to 1.0
    total = w_meta + w_temporal + w_linguistic + w_network
    if total > 0:
        w_meta /= total
        w_temporal /= total
        w_linguistic /= total
        w_network /= total
    else:
        w_meta, w_temporal, w_linguistic, w_network = 0.25, 0.25, 0.30, 0.20

    return round(w_meta, 4), round(w_temporal, 4), round(w_linguistic, 4), round(w_network, 4), dynamic_notes


def _onpage_id(username: str, body: str) -> str:
    """Stable id for an on-page comment whose real id is unknown."""
    return "onpage_" + hashlib.sha1(f"{username.lower()}\n{body.strip()}".encode()).hexdigest()[:16]


def explanation_to_json(result: BotAnalysisResult) -> str:
    """The explanation as stored in users.notes, so later reads show the real reasons."""
    return json.dumps({
        "evidence_tier": result.evidence_tier,
        "verdict_summary": result.verdict_summary,
        "primary_factor": result.primary_factor,
        "specific_reasons": result.specific_reasons,
        "dynamic_weights": result.dynamic_weights,
        "evidence_items": result.evidence_items,
    })


def watchlist_result(username: str, entry: dict) -> BotAnalysisResult:
    """Tier 2 result. No behaviour was measured, so the layer scores stay at 0."""
    label = entry["list_type"].upper()
    note = entry.get("notes") or f"Listed as {label}"
    return BotAnalysisResult(
        username=username,
        bot_score=float(entry["score"]),
        label=label,
        evidence_tier="TIER_2_COMMUNITY_WATCHLIST",
        score_meta=0.0, score_temporal=0.0, score_linguistic=0.0, score_network=0.0,
        custom_notes=[note],
        verdict_summary=f"On the watchlist as {label}. Behaviour was not analysed.",
        primary_factor="Watchlist entry",
        specific_reasons=[f"Watchlist category: {entry.get('category') or 'uncategorised'}", note],
    )


def disclaimer_result(username: str, body: str) -> BotAnalysisResult:
    """Tier 1 result: the visible comment carries a full bot disclaimer."""
    reason = "The comment on this page contains a full automated-account disclaimer"
    return BotAnalysisResult(
        username=username,
        bot_score=0.98,
        label="BOT",
        evidence_tier="TIER_1_DETERMINISTIC",
        score_meta=0.0, score_temporal=0.0, score_linguistic=0.0, score_network=0.0,
        trigger_comment=body,
        custom_notes=[reason],
        verdict_summary="Self-declared bot. Behaviour was not analysed.",
        primary_factor="Bot disclaimer in comment",
        specific_reasons=[reason],
        evidence_items=1,
    )


async def save_result(
    result: BotAnalysisResult,
    profile: Optional[RedditorProfile] = None,
    detail: Optional[dict] = None,
) -> None:
    """Persist a result of any tier."""
    fields = {}
    if profile is not None:
        fields = {
            "account_created": profile.created_utc or None,
            "comment_karma": profile.comment_karma,
            "link_karma": profile.link_karma,
        }
    measured = result.evidence_tier == "TIER_3_BEHAVIORAL_FORENSICS" or profile is not None
    scores = {
        "meta": result.score_meta, "temporal": result.score_temporal,
        "linguistic": result.score_linguistic, "network": result.score_network,
    }
    await db.upsert_user(
        result.username,
        label=result.label,
        bot_score=result.bot_score,
        **{f"score_{k}": (v if measured else None) for k, v in scores.items()},
        last_analyzed=result.analyzed_at,
        is_hidden=int(result.history_hidden),
        notes=explanation_to_json(result),
        analysis_count=await _increment_analysis_count(result.username),
        **fields,
    )
    await db.log_analysis(
        username=result.username,
        bot_score=result.bot_score,
        label=result.label,
        scores=scores,
        detail={"notes": result.all_notes, "tier": result.evidence_tier, **(detail or {})},
        trigger_comment=result.trigger_comment[:200] if result.trigger_comment else None,
    )


async def _save_onpage_comment(username: str, body: str, comment_id: str, is_bot: bool = False) -> None:
    """Store a visible comment. Its posting time is unknown, so it is saved as 0."""
    await db.save_comment(
        comment_id=comment_id, username=username, subreddit="current_page",
        body=body, created_utc=0.0, score=1, is_bot_phrase=is_bot,
    )


async def analyze_user(
    username: str,
    trigger_comment_body: Optional[str] = None,
    trigger_comment_id: Optional[str] = None,
    bypass_watchlist: bool = False,
    profile: Optional[RedditorProfile] = None,
) -> BotAnalysisResult:
    """
    Full pipeline:
      Tier 2: watchlist lookup (skipped with bypass_watchlist=True)
      Tier 1: full bot disclaimer in the visible comment
      Tier 3: behavioural forensics on the account's history
    Returns UNKNOWN when there is too little history for Tier 3.
    Pass a profile to analyse a given history instead of fetching one.
    """
    username = clean_username(username)
    comment_id = normalize_thing_id(trigger_comment_id)
    if trigger_comment_body and not comment_id:
        comment_id = _onpage_id(username, trigger_comment_body)

    # ── Tier 2: Community Watchlist ───────────────────────────────────────────
    if not bypass_watchlist:
        entry = await db.get_watchlist_entry(username)
        if entry:
            result = watchlist_result(username, entry)
            result.trigger_comment = trigger_comment_body
            await save_result(result)
            return result

    # ── Tier 1: Visible comment carries a bot disclaimer ──────────────────────
    if has_bot_disclaimer(trigger_comment_body):
        result = disclaimer_result(username, trigger_comment_body)
        await _save_onpage_comment(username, trigger_comment_body, comment_id, is_bot=True)
        await save_result(result)
        return result

    # ── Step 1: Fetch profile from API / public archives ──────────────────────
    if profile is None:
        profile = await db_or_api_profile(username)

    # ── Step 2: Merge fetched history, stored comments and the visible comment ─
    # Every item is keyed by its bare Reddit id, so nothing is counted twice.
    db_comments = await db.get_user_comments(username)
    merged: dict[str, dict] = {}
    for c in [*profile.recent_comments, *profile.recent_posts, *db_comments]:
        key = normalize_thing_id(c.get("id")) or c.get("id")
        # An on-page copy (no posting time) may duplicate a fetched comment
        if c.get("subreddit") == "current_page" and any(
            m["body"].strip() == (c.get("body") or "").strip() for m in merged.values()
        ):
            continue
        merged.setdefault(key, {**c, "id": key})

    if trigger_comment_body:
        already_known = comment_id in merged or any(
            m["body"].strip() == trigger_comment_body.strip() for m in merged.values()
        )
        if not already_known:
            merged[comment_id] = {
                "id": comment_id, "body": trigger_comment_body,
                "subreddit": "current_page", "created_utc": 0.0, "score": 1,
                "permalink": "", "submission_id": "", "parent_id": "",
            }
            await _save_onpage_comment(username, trigger_comment_body, comment_id)

    # Newest first; the visible comment (unknown time) leads
    merged_comments = sorted(
        merged.values(), key=lambda c: c.get("created_utc") or float("inf"), reverse=True
    )
    evidence_items = len(merged_comments)
    # Messages of games and apps are left out like erased comments. Times still count.
    written = written_by_the_account(merged_comments)
    left_to_judge = sum(not is_erased(c.get("body") or "") for c in written)
    post_ids = {normalize_thing_id(p.get("id")) or p.get("id") for p in profile.recent_posts}
    same_comment = same_comment_everywhere([c for c in written if c["id"] not in post_ids])
    recent = merged_comments[:settings.RECENT_WINDOW]

    custom_notes: list[str] = []
    if profile.history_recovered_via_osint:
        custom_notes.append(
            f"History source: {profile.archive_source} ({len(profile.recent_comments)} comments, "
            f"{len(profile.recent_posts)} posts)"
        )

    # ── Step 3: Run Tier 3 Feature Layers ─────────────────────────────────────
    set_custom_phrases(await db.get_db_phrases())
    meta_detail = score_metadata(profile)
    temporal_detail = score_temporal(recent, history=merged_comments)
    recent_written = written[:settings.RECENT_WINDOW]
    linguistic_detail = score_linguistics(recent_written)
    network_detail = await score_network(username, recent)

    # ── Step 4: Context-Aware Dynamic Weight Redistribution ───────────────────
    w_meta, w_temporal, w_linguistic, w_network, dyn_notes = compute_dynamic_weights(
        meta_detail=meta_detail,
        temporal_detail=temporal_detail,
        linguistic_detail=linguistic_detail,
        network_detail=network_detail,
        history_hidden=profile.history_hidden,
        comment_count=evidence_items,
    )
    custom_notes.extend(dyn_notes)

    raw_score = (
        w_meta * meta_detail.final_score
        + w_temporal * temporal_detail.final_score
        + w_linguistic * linguistic_detail.final_score
        + w_network * network_detail.final_score
    )
    bot_score = raw_score

    # ── Tier 1 Deterministic Verification & Bayesian Boosts ───────────────────
    evidence_tier = "TIER_3_BEHAVIORAL_FORENSICS"

    is_self_identified = self_identifies_as_bot([c.get("body") or "" for c in recent_written])
    is_repeating_bot = (
        linguistic_detail.resemblance_score >= RESEMBLANCE_STRONG
        and bool(second_signs(temporal_detail, linguistic_detail))
    )

    boost_factor = 0.0
    if is_self_identified:
        boost_factor = max(boost_factor, 0.85)
        evidence_tier = "TIER_1_DETERMINISTIC"
        meta_detail.notes.append("Tier 1: Account repeatedly declares itself a bot in its comments")
    if temporal_detail.never_sleeps:
        boost_factor = max(boost_factor, 0.90)
        evidence_tier = "TIER_1_DETERMINISTIC"
    if same_comment:
        boost_factor = max(boost_factor, 0.90)
        evidence_tier = "TIER_1_DETERMINISTIC"
        custom_notes.append(f"Same Comment Everywhere: Posts the same comment nearly every time, for a week or more ('{same_comment[:60]}').")
    talks_to_nobody = never_answers([c for c in recent_written if c["id"] not in post_ids])
    if talks_to_nobody:
        custom_notes.append("Never Answers Anyone: Every comment starts a new thread, with fairly even length and few of the words people use.")
    # Weights learned from real banned and random accounts (docs/17). Only dated comments, no posts
    dated = [c for c in merged_comments if c["id"] not in post_ids and c.get("created_utc") and c.get("subreddit") != "current_page"]
    learned = learned_score(dated)
    # Deckard takes the place of the old trees where it is installed (docs/22, section 32)
    deckard = deckard_score(username, dated, profile.recent_posts)
    if deckard:
        learned = replace(learned, bot=deckard.bot, suspect=deckard.bot or deckard.suspect)
        if learned.suspect:
            custom_notes.append(f"{'Writes and Behaves Like Banned Accounts' if learned.bot else 'Somewhat Like Banned Accounts'} (Deckard)."
                                + (" Posts so much, or mostly over 18, that a stricter limit counts." if deckard.held_back else ""))
    elif learned.suspect:
        custom_notes.append(f"{'Writes and Behaves Like Banned Accounts' if learned.bot else 'Somewhat Like Banned Accounts'}: mostly because of {'; '.join(learned.reasons)}.")
    # The text rules were made with English comments and are unfair to other languages and very few words (docs/18).
    # There they need the learned model to lean the same way.
    rules_count = learned.english or learned.leaning or not learned.measured
    if is_repeating_bot and (rules_count or nearly_copies(linguistic_detail.resemblance, [c.get("body") or "" for c in recent_written])):
        boost_factor = max(boost_factor, 0.70)
    text_rule = linguistic_detail.even_length or linguistic_detail.agreeable_and_even or linguistic_detail.plain_and_even or talks_to_nobody
    place = bot_place(dated) if learned.leaning else ""
    if place:
        custom_notes.append(f"Bot Place: Writes mostly in r/{place}, where many banned accounts write. Only counts next to other signs.")
    batch = in_batch([c for c in merged_comments if c["id"] not in post_ids])
    if batch:
        custom_notes.append(f"Batch: Made in the same hour as several other accounts that write in r/{batch} and behave alike.")
    if learned.bot or batch or (text_rule and rules_count) or place:
        # Just enough for BOT. Finds modern bots, whose comments do not resemble each other
        boost_factor = max(boost_factor, settings.BOT_THRESHOLD)

    if boost_factor > 0:
        bot_score = raw_score + (1.0 - raw_score) * boost_factor
    else:
        # ── Low-signal cap ────────────────────────────────────────────────────
        # Keeps weak signals from adding up against ordinary users. It must not
        # apply when any layer found strong evidence of automation.
        no_automation_signals = (
            linguistic_detail.final_score <= 0.20
            and linguistic_detail.phrase_score == 0.0
            and linguistic_detail.resemblance_score < 0.35
            and temporal_detail.shift_pattern_score == 0.0
            and temporal_detail.iat_score < 0.65
            and temporal_detail.dispersion_score < 0.80
            and network_detail.syndication_score < 0.60
        )
        if no_automation_signals and bot_score > 0.20:
            bot_score = 0.20
            custom_notes.append("Score capped at 20%: no strong automation signal in any layer")

        # Strong resemblance without a second sign stays below BOT
        elif linguistic_detail.resemblance_score >= RESEMBLANCE_STRONG:
            bot_score = min(max(bot_score, settings.SUSPECT_THRESHOLD), settings.BOT_THRESHOLD - 0.01)

        if learned.suspect:
            bot_score = max(bot_score, settings.SUSPECT_THRESHOLD)

    added, why = reply_support(profile.reply_habits, bot_score)
    if added:
        bot_score += added
        custom_notes.append(why)

    # Rules about the text were made for the time before ChatGPT. Beside Deckard they alone no longer say BOT for newer accounts (docs/23, section 15)
    facts = is_self_identified or temporal_detail.never_sleeps or same_comment or batch or place
    if deckard and not deckard.bot and not facts and dated[0]["created_utc"] >= CHATGPT:
        bot_score = min(bot_score, settings.BOT_THRESHOLD - 0.01)

    bot_score = round(min(max(bot_score, 0.0), 1.0), 4)
    human, seen = surely_human(profile.reply_habits, linguistic_detail.resemblance)
    label = _apply_label(bot_score, human)
    if label in ("HUMAN", "UNSURE"):
        custom_notes.append(seen if human else f"Not called human: {seen}.")

    too_little = (
        left_to_judge < settings.MIN_EVIDENCE_ITEMS and evidence_tier != "TIER_1_DETERMINISTIC"
    )
    if too_little:
        label = "SUSPECT" if batch else "UNKNOWN"      # a batch says something even about an account with one comment

    result = BotAnalysisResult(
        username=username,
        bot_score=bot_score,
        label=label,
        evidence_tier=evidence_tier,
        score_meta=round(meta_detail.final_score, 4),
        score_temporal=round(temporal_detail.final_score, 4),
        score_linguistic=round(linguistic_detail.final_score, 4),
        score_network=round(network_detail.final_score, 4),
        meta_detail=meta_detail,
        temporal_detail=temporal_detail,
        linguistic_detail=linguistic_detail,
        network_detail=network_detail,
        history_hidden=profile.history_hidden,
        history_recovered_via_osint=profile.history_recovered_via_osint,
        trigger_comment=trigger_comment_body,
        custom_notes=custom_notes,
        dynamic_weights={
            "meta": w_meta,
            "temporal": w_temporal,
            "linguistic": w_linguistic,
            "network": w_network,
        },
        evidence_items=evidence_items,
        fetch_error=profile.fetch_error,
    )

    if too_little:
        result.verdict_summary = (
            f"Not enough data: {evidence_items} item(s) found, "
            f"at least {settings.MIN_EVIDENCE_ITEMS} needed for a verdict."
        )
        result.primary_factor = "Insufficient data"
        result.specific_reasons = (
            ["History sources did not respond, so this may work later"]
            + [f"Source failed: {e}" for e in profile.source_errors]
            if profile.fetch_error == "sources_unavailable"
            else ["Too few public comments or posts were found for this account"]
        )
    else:
        result.verdict_summary, result.primary_factor, result.specific_reasons = _build_score_explanation(
            username=username,
            bot_score=bot_score,
            label=label,
            evidence_tier=evidence_tier,
            meta_detail=meta_detail,
            temporal_detail=temporal_detail,
            linguistic_detail=linguistic_detail,
            network_detail=network_detail,
            dynamic_weights=result.dynamic_weights,
            custom_notes=custom_notes,
        )

    # ── Step 5: Persist to DB ──────────────────────────────────────────
    await save_result(result, profile, detail={
        "history_hidden": profile.history_hidden,
        "fetch_error": profile.fetch_error,
        "source_errors": profile.source_errors,
        "comment_count_api": len(profile.recent_comments),
        "comment_count_db": len(db_comments),
        "phrase_matches": [
            {"phrase": m.phrase, "type": m.match_type, "sim": m.similarity}
            for m in linguistic_detail.matches
        ],
    })
    return result


async def db_or_api_profile(username: str) -> RedditorProfile:
    """Fetch the profile and history from whichever source answers."""
    from src.collectors.reddit_collector import fetch_redditor_profile
    return await fetch_redditor_profile(username, settings.MAX_COMMENT_HISTORY)


async def _increment_analysis_count(username: str) -> int:
    user = await db.get_user(username)
    return (user.get("analysis_count") or 0) + 1 if user else 1
