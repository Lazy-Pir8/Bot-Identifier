"""
Regression tests for the V1 audit findings (docs/08). The id in each test name
or docstring refers to that report.
"""
from datetime import datetime, timezone
import asyncio
import json
import random
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer
from click.testing import CliRunner

from src import server
from src.benchmark import _blind, compute_metrics, wilson_interval
from src.cli import cli
from src.collectors import local_archive, reddit_collector as rc
from src.collectors.reddit_collector import RedditorProfile, clean_username, normalize_thing_id
from src.db import database as db
from src.features.conversation_analyzer import ReplyHabits, never_answers, reply_support, surely_human
from src.features.platform_messages import is_platform_message, written_by_the_account
from src.features.text_forensics import (
    agreeable_and_even, even_length, human_words, is_erased, never_done, other_language, plain_and_even, resemblance, same_comment_everywhere,
)
from src.features.temporal_analyzer import burst_gradient, score_temporal
from src.features.text_forensics import (
    has_bot_disclaimer, score_single_comment, self_identifies_as_bot, set_custom_phrases,
)
from src.features.habits import habits
from src.models.bot_classifier import analyze_user
from src.models.learned import LearnedScore, _model, learned_score

NOW = time.time()
TEXT = [
    "I fixed my bike chain yesterday and it still squeaks when we climb hills, no idea why.",
    "My grandmother used to cook lentils with far more garlic than you would believe.",
    "We drove through Nevada in August, which was a terrible decision on our part.",
    "I think the second season lost me because the villain had no motive.",
    "You can solder that joint again but clean the pad first or it will not stick.",
    "Our landlord finally replaced the boiler after three winters of my complaints.",
    "The library near my office has better chairs than the office does.",
    "I never understood cricket until my roommate explained the follow-on rule.",
]


def comment(i, ts, sub="cooking", body=None):
    return {
        "id": f"abc{i:03d}", "body": body or TEXT[i % len(TEXT)], "subreddit": sub,
        "created_utc": ts, "score": 1, "permalink": "", "submission_id": f"t3_s{i}", "parent_id": "",
    }


def analyze(name, comments, reply_habits=None, **kwargs):
    async def _run():
        await db.init_db()
        return await analyze_user(
            name, bypass_watchlist=True,
            profile=RedditorProfile(username=name, recent_comments=comments, reply_habits=reply_habits), **kwargs,
        )
    return asyncio.run(_run())


# ── B1: the on-page comment is counted once ──────────────────────────────────

@pytest.mark.parametrize("raw", ["t1_abc001", "thing_t1_abc001", "abc001", "T1_ABC001"])
def test_b1_ids_normalize_to_one_form(raw):
    assert normalize_thing_id(raw) == "abc001"


def test_b1_ids_reject_non_ids():
    assert normalize_thing_id("comment-tree-content") is None
    assert normalize_thing_id("") is None


@pytest.mark.parametrize("comment_id", ["t1_abc000", None])
def test_b1_onpage_comment_already_in_history_not_duplicated(comment_id):
    history = [comment(i, NOW - i * 90000) for i in range(6)]
    r = analyze("dup_user", history, trigger_comment_body=TEXT[0], trigger_comment_id=comment_id)
    assert r.evidence_items == 6
    assert r.linguistic_detail.resemblance_score == 0.0
    assert r.label == "UNSURE"


def test_b1_short_history_plus_onpage_comment_is_not_a_bot():
    r = analyze("short_user", [comment(1, NOW - 500000)], trigger_comment_body=TEXT[0], trigger_comment_id="t1_zzz111")
    assert r.evidence_items == 2
    assert r.label == "UNKNOWN"


def test_b1_rescanning_the_same_page_does_not_accumulate():
    for _ in range(4):
        r = analyze("rescan_user", [], trigger_comment_body=TEXT[3])
    assert r.evidence_items == 1


# ── B2: the low-signal cap must not hide strong automation signals ───────────

def test_b2_cap_does_not_apply_to_mechanical_timing():
    hopper = [comment(i, NOW - 86400 - i * 60, sub=f"sub{i}") for i in range(40)]
    r = analyze("hopper_user", hopper)
    assert r.temporal_detail.iat_score >= 0.65
    assert r.bot_score > 0.20
    assert not any("capped" in n for n in r.all_notes)


def test_short_activity_is_not_called_sleep():
    detail = score_temporal([comment(i, NOW - i * 60) for i in range(40)])
    assert detail.sleep_confirmed is False
    assert detail.circadian_score == 0.0


def test_unknown_timestamps_are_ignored_by_timing():
    real = [comment(i, NOW - i * 90000) for i in range(6)]
    fake = comment(99, 0.0, sub="current_page")
    assert score_temporal(real + [fake]).sample_size == 6


# ── B3 / B4 / B5: no data and errors are never verdicts ──────────────────────

def test_b3_no_data_is_unknown_without_invented_reasons():
    r = analyze("ghost_user", [])
    assert r.label == "UNKNOWN"
    text = " ".join([r.verdict_summary, *r.specific_reasons, *r.all_notes]).lower()
    assert "sleep" not in text and "organic" not in text


def _client_call(coro):
    async def _run():
        await db.init_db()
        server._CACHE.clear()
        async with TestClient(TestServer(server.make_app())) as client:
            return await coro(client)
    return asyncio.run(_run())


def test_b4_errors_are_reported_and_not_cached(monkeypatch):
    async def boom(*a, **k):
        raise RuntimeError("network down")
    monkeypatch.setattr(server, "analyze_user", boom)

    async def call(client):
        resp = await client.post("/api/scan-users", json={"usernames": ["erroruser"]})
        return (await resp.json())["results"]["erroruser"]
    out = _client_call(call)
    assert out["label"] == "UNKNOWN" and out["score"] is None
    assert out["error"] == "network down"
    assert "erroruser" not in server._CACHE


def test_b5_saved_result_returns_the_real_reasons():
    r = analyze("stored_user", [comment(i, NOW - i * 90000) for i in range(8)])

    async def call(client):
        resp = await client.get("/api/scan/stored_user")
        return await resp.json()
    out = _client_call(call)
    assert out["specific_reasons"] == r.specific_reasons
    assert out["verdict_summary"] == r.verdict_summary


def test_b5_old_rows_without_reasons_do_not_invent_any():
    async def call(client):
        await db.upsert_user("oldrow", label="BOT", bot_score=0.7, last_analyzed=time.time())
        return await (await client.get("/api/scan/oldrow")).json()
    out = _client_call(call)
    assert out["specific_reasons"] == ["Result of an earlier scan. Its detailed reasons were not saved."]


def test_server_rejects_other_websites():
    async def call(client):
        bad = await client.get("/api/status", headers={"Origin": "https://evil.example"})
        fake = await client.get("/api/status", headers={"Origin": "https://notreddit.com"})
        good = await client.get("/api/status", headers={"Origin": "https://www.reddit.com"})
        return bad.status, fake.status, good.status
    assert _client_call(call) == (403, 403, 200)


# ── B6: disclaimers ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("body", [
    "*I am a bot, and this action was performed automatically.*",
    "^^I ^^am ^^a ^^bot, ^^and ^^this ^^action ^^was ^^performed ^^automatically",
    "*This is an automatically generated comment.*",
    "I am a bot whose sole purpose is to improve the timeliness of posts",
    "This comment was posted by a bot.",
])
def test_b6_full_disclaimers_match(body):
    assert has_bot_disclaimer(body)


@pytest.mark.parametrize("body", [
    "lol why does everyone think I am a bot, I just type fast",
    "I'm a bot apparently",
    "Backups are performed automatically every night",
    "> I am a bot, and this action was performed automatically.\n\nbad bot",
    "&gt; This is an automated message\n\nI hate these",
    "",
    None,
])
def test_b6_jokes_and_quotes_do_not_match(body):
    assert not has_bot_disclaimer(body)


def test_b6_repeated_self_identification():
    assert self_identifies_as_bot(["Here you go. ^I'm ^a ^bot"] * 3 + ["ok"])
    assert not self_identifies_as_bot(["I'm a bot lol"] + TEXT)


# ── B8: unknown profile fields stay unknown ──────────────────────────────────

def _no_network(monkeypatch, results):
    """results: source name -> list of raw items, or an Exception to raise."""
    def make(name):
        async def fetch(session, kind, username, limit):
            value = results[name]
            if isinstance(value, Exception):
                raise value
            return value if kind == "comments" else []
        return fetch
    monkeypatch.setattr(rc, "_PUBLIC_SOURCES", tuple((n, make(n)) for n in results))
    monkeypatch.setattr(rc.settings, "REDDIT_CLIENT_ID", "")


def test_b8_archive_profile_does_not_estimate_age_or_karma(monkeypatch):
    raw = [{"id": "aaaa1", "body": "hello", "created_utc": 1400000000, "score": 5}]
    _no_network(monkeypatch, {"A": rc.SourceError("HTTP 500"), "B": raw})
    p = asyncio.run(rc.fetch_redditor_profile("someone"))
    assert p.archive_source == "B" and p.source_errors == ["A: HTTP 500"]
    assert p.created_utc == 0.0 and p.comment_karma is None and p.has_verified_email is None


def test_a2_outage_differs_from_no_history(monkeypatch):
    _no_network(monkeypatch, {"A": rc.SourceError("HTTP 500"), "B": []})
    assert asyncio.run(rc.fetch_redditor_profile("nobody_x")).fetch_error == "sources_unavailable"
    _no_network(monkeypatch, {"A": [], "B": []})
    assert asyncio.run(rc.fetch_redditor_profile("nobody_x")).fetch_error == "no_history_found"


def test_local_archive_is_the_last_resort(monkeypatch):
    local_archive.add_history([{**comment(1, 1400000000.0), "author": "ArchivedUser", "source": "test"}])
    _no_network(monkeypatch, {"A": rc.SourceError("HTTP 500")})
    p = asyncio.run(rc.fetch_redditor_profile("archiveduser"))
    assert p.archive_source == "Local archive" and len(p.recent_comments) == 1


@pytest.mark.parametrize("raw,clean", [("u/Some_User", "Some_User"), ("/user/a-b", "a-b"), ("sofu/x", None), ("a&limit=9", None)])
def test_username_cleaning(raw, clean):
    if clean is None:
        with pytest.raises(ValueError):
            clean_username(raw)
    else:
        assert clean_username(raw) == clean


# ── C2 / C3 / C4: commands ───────────────────────────────────────────────────

def test_c2_added_phrases_are_used():
    assert CliRunner().invoke(cli, ["add-phrase", "zorbly wumpus deal"]).exit_code == 0
    history = [comment(i, NOW - i * 90000, body=f"get the zorbly wumpus deal {TEXT[i]}") for i in range(6)]
    try:
        assert analyze("phrase_user", history).linguistic_detail.phrase_score == 1.0
    finally:
        set_custom_phrases([])


def test_c2_invalid_pattern_is_refused():
    assert CliRunner().invoke(cli, ["add-phrase", "(", "--type", "pattern"]).exit_code != 0


def test_c3_json_output_is_valid_json():
    out = CliRunner().invoke(cli, ["scan", "spez", "--json-out"])
    assert json.loads(out.stdout)["label"] == "HUMAN"


def test_c4_list_bots_label_filter():
    async def _run():
        await db.init_db()
        await db.upsert_user("listed_human", label="HUMAN", bot_score=0.1, score_meta=0.2, last_analyzed=NOW)
        return await db.list_bots(limit=500, label="human"), await db.list_bots(limit=500)
    humans, default = asyncio.run(_run())
    row = next(r for r in humans if r["username"] == "listed_human")
    assert row["score_meta"] == 0.2
    assert all(r["label"] in ("BOT", "SUSPECT") for r in default)


def test_phrases_match_whole_words_and_curly_apostrophes():
    assert score_single_comment("This is a skill issue.")[0] == 1.0
    assert score_single_comment("Your upskill issues are noted")[0] == 0.0
    assert score_single_comment("It’s important to note that this fails")[0] == 1.0


# ── A1: benchmark arithmetic ─────────────────────────────────────────────────

def test_a1_unknown_lowers_coverage_not_accuracy():
    pairs = [("BOT", "BOT"), ("BOT", "UNKNOWN"), ("HUMAN", "HUMAN"), ("HUMAN", "SUSPECT")]
    strict, lenient = compute_metrics(pairs, False), compute_metrics(pairs, True)
    assert strict["coverage"] == 0.75
    assert (strict["recall"], strict["fpr"]) == (1.0, 0.0)
    assert (lenient["recall"], lenient["fpr"]) == (1.0, 0.5)


def test_a1_no_verdicts_gives_no_rates():
    m = compute_metrics([("BOT", "UNKNOWN"), ("HUMAN", "UNKNOWN")], True)
    assert m["accuracy"] is None and m["recall"] is None and m["coverage"] == 0.0


def test_wilson_interval_known_value():
    lo, hi = wilson_interval(0, 200)
    assert lo == 0.0 and abs(hi - 0.0188) < 0.001


def test_blind_mode_drops_bot_lines_only():
    body = "both of us sat at the bottom\nI am RemindMeBot\nbeep, I'm a bot."
    assert _blind([{"body": body}]) == [{"body": "both of us sat at the bottom"}]


# ── Hard rule: never sleeps (docs/12, section 5) ─────────────────────────────

def varied(i):
    """A different comment each time, of a different length, as people write."""
    rng = random.Random(i)
    words = ["".join(rng.choices("etaoinshrdlucmfwypvbgk", k=rng.randint(2, 9))) for _ in range(rng.choice([1, 3, 6, 12, 25, 45, 70]))]
    return " ".join(words).capitalize() + rng.choice([".", "?", " (" + str(i) + ").", "..."])


def steady(hours, gap, sleep_every=None, sleep=0.0):
    """Varied comments every `gap` hours, with an optional pause of `sleep` hours."""
    t, awake, out = NOW - 400 * 3600, 0.0, []
    end = t + hours * 3600
    while t <= end:
        out.append(comment(len(out), t, sub=f"sub{len(out) % 9}", body=varied(len(out))))
        awake += gap
        step = gap
        if sleep_every and awake >= sleep_every:
            step, awake = sleep, 0.0
        t += step * 3600
    return out


@pytest.mark.parametrize("hours,gap", [(50, 2.5), (100, 4.5)])
def test_never_sleeps_is_bot(hours, gap):
    result = analyze(f"awake_{hours}", steady(hours, gap))
    assert result.temporal_detail.never_sleeps and result.label == "BOT"


@pytest.mark.parametrize("comments", [
    steady(45, 2.5), steady(90, 4.5),
    steady(240, 1, sleep_every=17, sleep=7), steady(240, 1, sleep_every=40, sleep=5.5),
])
def test_people_who_sleep_or_stay_up_late_are_not_flagged(comments):
    assert not score_temporal(comments).never_sleeps


# ── Full histories (docs/12, section 5) ──────────────────────────────────────

def fake_archive(monkeypatch, total, fail_after=None):
    """Arctic Shift with `total` comments, two per second, that may break after some pages."""
    data = [{"id": f"p{i:05d}", "body": f"text {i}", "created_utc": 10_000 - i // 2} for i in range(total)]
    calls = []

    async def get_json(session, source, url, params, timeout):
        calls.append(params)
        if fail_after is not None and len(calls) > fail_after:
            raise rc.SourceError("HTTP 500")
        before = params.get("before", float("inf"))
        return {"data": [d for d in data if d["created_utc"] < before][:100]}
    monkeypatch.setattr(rc, "_get_json", get_json)
    return data


@pytest.mark.parametrize("limit,fail_after,expected", [(0, None, 1234), (250, None, 250), (0, 3, None)])
def test_history_is_read_page_by_page(monkeypatch, limit, fail_after, expected):
    data = fake_archive(monkeypatch, 1234, fail_after)
    got = asyncio.run(rc._from_arctic_shift(None, "comments", "someone", limit))
    ids = [g["id"] for g in got]
    assert ids == [d["id"] for d in data][:len(ids)]  # in order, none lost or repeated
    assert len(ids) == expected if expected else 200 < len(ids) <= 300


def test_history_failure_on_first_page_is_an_error(monkeypatch):
    fake_archive(monkeypatch, 10, fail_after=0)
    with pytest.raises(rc.SourceError):
        asyncio.run(rc._from_arctic_shift(None, "comments", "someone", 0))


def test_sleep_rule_sees_the_whole_history():
    old = steady(60, 0.1)  # 600 comments; the newest 100 cover only 10 hours
    result = analyze("busy_bot", old)
    assert result.evidence_items == len(old) and result.label == "BOT"
    assert not score_temporal(old[-100:]).never_sleeps


# ── Burst gradient (docs/12, section 5) ──────────────────────────────────────

@pytest.mark.parametrize("count,hours,low,high", [
    (1000, 30 * 24, 0.0, 0.01),  # spread over a month: normal
    (1000, 7 * 24, 0.1, 0.25),   # a week: people do this
    (1000, 24, 0.5, 0.6),        # a day: unusual
    (5000, 24, 1.0, 1.0),        # faster than any person seen
    (5, 1 / 60, 0.0, 0.0), (300, 1 / 12, 1.0, 1.0),
])
def test_burst_depends_on_comments_per_time(count, hours, low, high):
    times = [NOW + i * hours * 3600 / count for i in range(count)]
    assert low <= burst_gradient(times)[0] <= high


def test_burst_is_found_deep_in_the_history_but_is_weak_alone():
    quiet = steady(240, 1, sleep_every=16, sleep=8)
    burst = [comment(1000 + i, NOW - 900 * 3600 + i / 2, body=varied(1000 + i)) for i in range(300)]
    result = analyze("old_burst", quiet + burst)
    assert result.temporal_detail.burst_score == 1.0 and result.label == "UNSURE"


def test_bot_like_name_changes_little():
    history = steady(240, 1, sleep_every=16, sleep=8)
    named, plain = analyze("roger_bot", history), analyze("roger_smith", history)
    assert named.label == plain.label == "UNSURE"
    assert named.bot_score - plain.bot_score <= 0.10


def with_bodies(make):
    return [{**c, "body": make(i)} for i, c in enumerate(steady(240, 6, sleep_every=12, sleep=12))]


def test_resemblance_needs_a_second_sign(rules_only):
    # Same words with links every time: a bot
    linked = analyze("alpha", with_bodies(lambda i: f"Here is the mirror of your video: https://example.com/{i * 7919}"))
    # The same phrase around very different lengths, no links, normal sleep: not enough alone
    line = "thanks for reading my story and have a lovely day everyone out there. "
    phrase = analyze("beta", with_bodies(lambda i: line * (1 + i % 4 * 2)))
    assert linked.linguistic_detail.resemblance > 0.65 and linked.label == "BOT"
    assert phrase.linguistic_detail.resemblance > 0.65 and phrase.label != "BOT"


def test_erased_comments_do_not_resemble_each_other():
    erased = analyze("gamma", with_bodies(lambda i: varied(i) if i % 3 == 0 else "[deleted]"))
    assert erased.linguistic_detail.resemblance_score == 0.0 and erased.label == "UNSURE"
    assert resemblance(["[deleted]"] * 50) == 0.0


def test_varied_text_does_not_resemble():
    assert resemblance([varied(i) for i in range(50)]) < 0.5


@pytest.fixture
def rules_only(monkeypatch):
    """Tests of one rule, without the learned model, which has its own opinion on invented texts"""
    monkeypatch.setattr("src.models.bot_classifier.learned_score", lambda comments: LearnedScore())


def fresh(i, words):
    """New text every time, always with the same number of words."""
    rng = random.Random(i)
    words = (" ".join("".join(rng.choices("etaoinshrdlucmfwypvbgk", k=rng.randint(3, 7))) for _ in range(words))).split()
    return " ".join("the" if n % 5 == 4 else w for n, w in enumerate(words))     # some English, or it counts as another language


def test_even_length_finds_short_comments_that_all_differ():
    assert even_length([fresh(i, 5) for i in range(30)])     # until 2026-12-26 this was ignored (docs/15)


def test_even_length_finds_bots_that_never_repeat_themselves():
    result = analyze("delta", with_bodies(lambda i: fresh(i, 20)))
    assert result.linguistic_detail.resemblance_score == 0.0 and result.label == "BOT"


@pytest.mark.parametrize("make,count", [
    (lambda i: fresh(i, 4 + i * 7 % 40), 30),  # short and long
    (lambda i: fresh(i, 2), 30),               # one or two words
    (lambda i: "I am interested" + "!" * (i % 3), 30),  # the same short text
    (lambda i: fresh(i, 20), 9),               # too few to tell
])
def test_people_do_not_get_even_length(make, count):
    assert not even_length([make(i) for i in range(count)])


def agreeing(i, start="Exactly, "):
    """Fairly even length, always new text. Every fifth comment opens with `start`."""
    return (start if i % 5 == 0 else "") + fresh(i, 4 + i * 11 % 37)


def test_agreeable_impersonal_and_fairly_even_is_a_bot():
    result = analyze("epsilon", with_bodies(agreeing))
    assert not result.linguistic_detail.even_length and result.label == "BOT"


@pytest.mark.parametrize("make", [
    lambda i: agreeing(i, "Politely, I disagree. "),       # an AI-polished person who still says no
    lambda i: agreeing(i) + (" I think" if i % 3 == 0 else ""),  # speaks of themselves
    lambda i: ("Exactly, " if i % 5 == 0 else "") + fresh(i, 2 + (i * 7 % 10) ** 2),  # agrees, but short and long
])
def test_agreeing_alone_is_not_enough(make, rules_only):
    assert analyze("zeta", with_bodies(make)).label == "UNSURE"


# ── The same comment everywhere (docs/12, section 3) ─────────────────────────

def days_of(body, count=30, gap_days=0.5, **extra):
    return [{**comment(i, NOW - i * gap_days * 86400, sub=f"sub{i % 9}", body=body), **extra} for i in range(count)]


def test_same_comment_for_a_long_time_is_a_bot():
    result = analyze("same_words", days_of("Valvelujah!"))
    assert result.label == "BOT" and result.evidence_tier == "TIER_1_DETERMINISTIC"


@pytest.mark.parametrize("body", [".", "[deleted]", "*Removed.*", "This comment has been deleted by the user", "I posted nothing...",
                                  "This comment has been overwritten by an open source script to protect this user's privacy."])
def test_erased_comments_are_not_the_same_comment(body):
    result = analyze("eraser", days_of(body))
    assert result.label == "UNKNOWN"  # nothing is left to judge
    left = days_of(body) + [comment(100 + i, NOW - i * 90000, body=varied(i)) for i in range(12)]
    assert analyze("eraser_two", left).label == "UNSURE"


@pytest.mark.parametrize("comments", [
    days_of("Added", gap_days=0.1),                 # three days only
    days_of("Added", count=15, gap_days=1),         # too few
    days_of("I like turtles.", edited=True),        # put there by an edit
])
def test_same_comment_rule_leaves_people_alone(comments):
    assert same_comment_everywhere(comments) is None


@pytest.mark.parametrize("body", [
    "This comment was automatically removed for violating the rules.", "Your post has been removed as it is not tagged correctly.",
    "ಠ◡ಠ", "✔", "He was gone", "I deleted my account once",
])
def test_real_comments_are_not_erased(body):
    assert not is_erased(body)


# ── Human words protect people (docs/12, section 9) ──────────────────────────

def test_human_words_tell_people_from_impersonal_text():
    person = ["I was going to say it would probably take you 2 days, but shit, we didn't have time"] * 10
    assert human_words(person) > 0.8
    assert human_words([fresh(i, 20) for i in range(10)]) == 0.0
    assert human_words([]) == 0.0


def test_human_words_protect_from_the_agreeing_signal():
    texts = [agreeing(i) + (" was would have you 7" if i % 2 else "") for i in range(30)]
    assert human_words(texts) >= 0.6
    assert agreeable_and_even([agreeing(i) for i in range(30)]) and not agreeable_and_even(texts)


def test_human_words_do_not_protect_from_hard_rules():
    body = "I was going to say you would probably have 7 of them, shit"
    assert human_words([body]) > 0.8
    assert analyze("same_words_two", days_of(body)).label == "BOT"


# ── Never answers anyone (docs/12, section 9) ────────────────────────────────

def threads(make, parent=lambda i: "t3_post", count=20):
    return [{**comment(i, NOW - i * 40000, sub=f"sub{i % 5}", body=make(i)), "parent_id": parent(i)} for i in range(count)]


def uneven(i):
    return fresh(i, 4 + i * 11 % 37)


def test_never_answering_with_a_second_sign_is_a_bot():
    result = analyze("eta", threads(uneven))
    assert not result.linguistic_detail.even_length and result.label == "BOT"


@pytest.mark.parametrize("comments", [
    threads(uneven, parent=lambda i: "t1_someone" if i == 7 else "t3_post"),    # answered one person
    threads(uneven, parent=lambda i: ""),                                       # we do not know
    threads(uneven, count=9),                                                   # too few
    threads(lambda i: uneven(i) + " I was told you would have 3"),              # human words protect
    threads(lambda i: fresh(i, 2 + (i * 7 % 10) ** 2)),                         # short and long
])
def test_never_answering_is_not_enough_alone(comments):
    assert not never_answers(comments)


# ── Messages of games and apps (docs/12, section 9) ──────────────────────────

def mission(i):
    return f"New mission discovered by u/player_{i}: [Path number {i}](https://redd.it/1n{i})"


def test_game_messages_are_not_written_by_the_player():
    assert is_platform_message(mission(1)) and is_platform_message(mission(77))
    assert not is_platform_message("New mission discovered, this game is great")
    assert not is_platform_message("Happy birthday!")
    # only game messages: nothing to judge
    assert analyze("player_one", threads(mission)).label == "UNKNOWN"
    # an ordinary person who also plays
    assert analyze("player_two", threads(mission) + [comment(500 + i, NOW - i * 70000, body=varied(i)) for i in range(15)]).label == "UNSURE"


def test_unknown_game_is_recognised_from_the_rest_of_the_history():
    game = [comment(i, NOW - i * 5000, sub="NewGame", body=f"Dungeon cleared in {i} turns by u/me, loot sent") for i in range(30)]
    elsewhere = [comment(500 + i, NOW - i * 70000, sub=f"sub{i % 6}",
                         body=f"I was going to say {fresh(i, 5 + i * 7 % 23)}, but you would probably want {i} of them, damn") for i in range(15)]
    other_templates = [comment(500 + i, NOW - i * 70000, sub=f"sub{i % 6}", body=f"Your post {fresh(i, 2)} in r/sub{i % 6} was removed, see the rules")
                       for i in range(15)]
    assert len(written_by_the_account(game + other_templates)) == 45     # a bot with two templates
    assert len(written_by_the_account(game + elsewhere)) == 15
    assert len(written_by_the_account(game)) == 30               # nothing else to go by: a tool stays a tool
    everywhere = [{**c, "subreddit": f"sub{i % 7}"} for i, c in enumerate(game)]
    assert len(written_by_the_account(everywhere + elsewhere)) == 45   # spam in many places stays


# ── Replies: does it answer, and how fast (docs/12, section 9) ───────────────

def test_replies_only_add_to_a_score_that_others_raised():
    ignores, fast = ReplyHabits(40, 0, 20, 0), ReplyHabits(0, 0, 20, 19)
    assert reply_support(ignores, 0.40)[0] == 0.25 and reply_support(fast, 0.40)[0] == 0.30
    assert reply_support(ReplyHabits(40, 0, 20, 19), 0.30)[0] == 0.40
    for habits in (ignores, fast):
        assert reply_support(habits, 0.20)[0] == 0.0        # nothing else is suspicious
    # answers like people do, too few to say, not known: never lowers and never raises
    for habits in (ReplyHabits(40, 12, 20, 1), ReplyHabits(9, 0, 4, 4), None):
        assert reply_support(habits, 0.60) == (0.0, "")


def test_long_texts_full_of_brackets_are_fast():
    import time
    start = time.perf_counter()
    for text in ("[" * 10000, "[a](" * 2500, "[a] " * 2500):
        is_platform_message(text)
        human_words([text])
        is_erased(text)
    assert time.perf_counter() - start < 1


GOOD = dict(replies_received=10, replies_answered=4, answers=10, answers_within_30_seconds=0, people_answered=4)


@pytest.mark.parametrize("change, resemblance, expected", [
    ({}, 0.30, True),
    ({}, 0.0, False),                          # not measured is not a sign of a person
    ({}, 0.33, False),
    ({"replies_received": 4}, 0.30, False),    # too few replies to know
    ({"replies_answered": 1}, 0.30, False),
    ({"people_answered": 1}, 0.30, False),     # two bots talking to each other
])
def test_human_needs_every_sign(change, resemblance, expected):
    assert surely_human(ReplyHabits(**{**GOOD, **change}), resemblance)[0] is expected
    assert surely_human(None, resemblance)[0] is False


def _own_words(count):
    rng = random.Random(4)
    letters = "abcdefghijklmnopqrstuvwxyz"
    return [comment(i, NOW - i * 70000, sub=f"sub{i % 6}",
                    body=" ".join("".join(rng.choices(letters, k=rng.randint(2, 9))) for _ in range(rng.choice([2, 3, 5, 12, 40, 60])))) for i in range(count)]


def test_three_answers():
    own = _own_words(30)
    assert analyze("no_threads", own).label == "UNSURE"
    person = analyze("talks", own, reply_habits=ReplyHabits(**GOOD))
    assert person.label == "HUMAN" and any("Talks Like a Person" in r for r in person.specific_reasons)
    ignores = analyze("ignores", own, reply_habits=ReplyHabits(**{**GOOD, "replies_answered": 0, "people_answered": 0}))
    assert ignores.label == "UNSURE" and any("Not called human" in r for r in ignores.specific_reasons)
    assert analyze("too_few", _own_words(8), reply_habits=ReplyHabits(**GOOD)).label == "UNSURE"


def test_signs_of_a_person_never_clear_a_bot():
    same = [comment(i, NOW - i * 70000, body="Join our server today and win a prize for free") for i in range(30)]
    assert analyze("same_text", same, reply_habits=ReplyHabits(**GOOD)).label == "BOT"


def test_not_sure_is_never_shown_as_human():
    assert server._score_to_color(0.05, "UNSURE") == server.UNKNOWN_COLOR != server._score_to_color(0.05, "HUMAN")


def test_metrics_count_firm_human_answers():
    m = compute_metrics([("HUMAN", "HUMAN"), ("HUMAN", "UNSURE"), ("BOT", "HUMAN"), ("BOT", "UNSURE"), ("BOT", "BOT")], False)
    assert (m["people_called_human"], m["bots_called_human"], m["unsure"], m["tp"], m["fp"]) == (1, 1, 2, 1, 0)


def _plain(i):
    return fresh(i, (4, 9, 12, 16, 25)[i % 5])      # new words every time, 4 to 25 of them, nothing else


def test_plain_and_fairly_even_text_is_a_bot():
    texts = [_plain(i) for i in range(40)]
    assert never_done(texts) == 10 and not even_length(texts) and plain_and_even(texts)
    history = [{**c, "body": _plain(i)} for i, c in enumerate(steady(480, 6, sleep_every=12, sleep=12))]
    assert len(history) >= 30 and analyze("plain_one", history).label == "BOT"


@pytest.mark.parametrize("texts", [
    [_plain(i) for i in range(29)],                                             # too few to tell
    [_plain(i) + " (or 3?)\n\nsee: \"" + "x" * (i % 3) + "\"" for i in range(40)],   # numbers, questions, quotes ...
    [f"I was there, I think you would want to have my damn dog, I said. {_plain(i)}" if i % 5 else "my dog, damn" for i in range(40)],   # words people use
])
def test_plain_text_needs_every_part(texts):
    assert not plain_and_even(texts)


def test_agreeing_still_needs_comments_of_normal_length():
    """The limit for even length was lowered, and this rule used the same number by mistake."""
    short = [("Yes, " if i % 2 else "") + fresh(i, 3 + i * 7 % 9) for i in range(16)]
    assert not agreeable_and_even(short)


# ── The learned model (docs/17) ──────────────────────────────────────────────

PRAISE = ["Beautiful", "So pretty", "Love it", "Wow", "Gorgeous babe", "Perfect", "Yes please", "Stunning view", "nice", "So hot"]


def _rapid_praise(n):
    """Many tiny comments of praise, 12 to 40 seconds apart, all on new posts"""
    times = [NOW - 86400 * (i // 10) - (i % 10) * (12 + i * 7 % 28) for i in range(n)]
    return [{**comment(i, t, body=PRAISE[i * 7 % 10] + (" 😍" if i % 2 else "")), "parent_id": f"t3_{i}", "submission_id": f"t3_{i}", "subreddit": f"pics{i % 9}"} for i, t in enumerate(times)]


def test_learned_model_suspects_rapid_short_praise_and_says_why():
    found = learned_score(_rapid_praise(100))
    assert found.suspect and 1 <= len(found.reasons) <= 3
    result = analyze("rapid_praise", _rapid_praise(100))
    assert result.label in ("SUSPECT", "BOT") and any("Banned Accounts" in n for n in result.custom_notes)


def test_learned_model_is_stricter_with_people_who_comment_a_lot():
    busy = [{**c, "created_utc": NOW - (NOW - c["created_utc"]) / 8} for c in _rapid_praise(100)]
    assert habits(busy)["comments a day"] >= 12 > habits(_rapid_praise(100))["comments a day"]
    assert all(v["busy"] >= 0 for v in _model()["limits"].values()) and _model()["limits"]["0.01"]["busy"] > 0


@pytest.mark.parametrize("bot, label", [(True, "BOT"), (False, "SUSPECT")])
def test_learned_model_sets_the_label(monkeypatch, bot, label):
    monkeypatch.setattr("src.models.bot_classifier.learned_score", lambda comments: LearnedScore(True, 0.5, bot, True, ["a reason"]))
    assert analyze("someone", steady(240, 1, sleep_every=16, sleep=8)).label == label


def test_learned_model_is_silent_with_few_comments_or_missing_fields():
    assert not learned_score(_rapid_praise(9)).measured and not learned_score([]).measured
    bare = [{"body": c["body"]} for c in _rapid_praise(40)]
    assert learned_score(bare).measured and "gaps under 60 s" not in habits(bare)


def test_learned_model_knows_only_habits_that_are_measured():
    model = _model()
    assert set(model["habits"]) <= set(habits(_rapid_praise(100)))  | {"curly apostrophe", "words per comment that are new"}
    assert len(model["typical"]) == len(model["habits"]) and all(m[a] < m[b] for m in ({k: v["others"] for k, v in model["limits"].items()},) for a, b in (("0.02", "0.01"), ("0.01", "0.005")))


def test_rules_on_english_words_leave_other_languages_alone():
    german = ["Das finde ich auch wirklich sehr schön und gut gemacht, vielen Dank dafür an alle Leute hier im Forum"[: 60 + i * 7 % 40] for i in range(40)]
    assert other_language(german) and not agreeable_and_even(german) and not plain_and_even(german)
    assert not other_language(["Wow"] * 40) and not other_language(["I think that is the best one of all"] * 20)


@pytest.mark.parametrize("english, leaning, label", [(True, False, "BOT"), (False, False, "UNSURE"), (False, True, "BOT")])
def test_text_rules_need_the_model_when_the_text_is_not_english(monkeypatch, english, leaning, label):
    monkeypatch.setattr("src.models.bot_classifier.learned_score", lambda comments: LearnedScore(True, -1.0, False, False, leaning, english))
    monkeypatch.setattr("src.models.bot_classifier.never_answers", lambda comments: True)
    assert analyze("some_writer", _own_words(30)).label == label


def test_a_bot_place_only_supports(monkeypatch):
    monkeypatch.setattr("src.models.bot_classifier.bot_place", lambda comments: "somewhere")
    for leaning, label in ((False, "UNSURE"), (True, "BOT")):
        monkeypatch.setattr("src.models.bot_classifier.learned_score", lambda comments: LearnedScore(True, -1.0, False, False, leaning, True))
        assert analyze("some_writer", _own_words(30)).label == label


def test_copies_count_in_every_language():
    from src.models.bot_classifier import nearly_copies
    text = ["dieser lange Text steht in jedem Kommentar und ist immer derselbe"] * 30
    assert nearly_copies(0.9, text) and not nearly_copies(0.6, text) and not nearly_copies(0.9, ["ok"] * 50)


def test_a_missing_field_does_not_make_a_bot():
    """The first model of docs/18 took a missing field for a sign of a bot"""
    people = [{**c, "created_utc": c["created_utc"] - 5000 * i} for i, c in enumerate(_own_words(40))]
    known = learned_score([{**c, "is_submitter": False, "edited": False} for c in people])
    assert abs(known.score - learned_score([{k: v for k, v in c.items() if k not in ("is_submitter", "edited")} for c in people]).score) < 1


def test_learned_model_has_a_strict_limit_for_bot_and_a_looser_one_for_suspect():
    """Question 31: 3% of random accounts in training for BOT, 5% for SUSPECT. Both limits must exist in the model file."""
    from src.models.learned import BOT_LIMIT, SUSPECT_LIMIT
    assert (BOT_LIMIT, SUSPECT_LIMIT) == ("0.03", "0.05")
    bot, suspect = (_model()["limits"][q] for q in (BOT_LIMIT, SUSPECT_LIMIT))
    assert all(suspect[g] < bot[g] for g in ("short", "others"))
    assert all(suspect[g] + suspect["busy"] < bot[g] + bot["busy"] for g in ("short", "others"))


def test_account_number_gives_the_creation_date():
    from src.features.account_number import created
    day = lambda y, m, d=1: datetime(y, m, d, tzinfo=timezone.utc).timestamp()
    assert created(None) is None and created("None") is None and created("t2_") is None and created("t1_abc") is None
    assert created("t2_1ywod204km") == day(2025, 10)
    assert created("t2_abc") == day(2018, 7)                                # older than the table
    assert day(2025, 10) < created("t2_20abcdefgh") < day(2025, 11)
    assert created("t2_2434ej8le2") > day(2025, 12)                         # newer than the table


def test_an_alike_batch_counts_even_with_one_comment(monkeypatch):
    from src.features import batches
    from src.features.account_number import created
    number = "t2_1zzzzzzzzz"
    hour = int(created(number) // 3600)
    monkeypatch.setattr(batches, "_batches", lambda: {"cats": frozenset({hour})})
    mine = [{**c, "subreddit": "cats", "author_fullname": number} for c in _own_words(30)]
    assert batches.in_batch(mine) == "cats"
    assert not batches.in_batch([{**c, "subreddit": "dogs"} for c in mine])
    assert not batches.in_batch([{**c, "author_fullname": None} for c in mine])
    assert analyze("some_writer", mine).label == "BOT" and analyze("some_writer", mine[:1]).label == "SUSPECT"
