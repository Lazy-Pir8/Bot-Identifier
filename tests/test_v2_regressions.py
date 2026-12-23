"""
Regression tests for the V1 audit findings (docs/08). The id in each test name
or docstring refers to that report.
"""
import asyncio
import json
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
from src.features.temporal_analyzer import score_temporal
from src.features.text_forensics import (
    has_bot_disclaimer, score_single_comment, self_identifies_as_bot, set_custom_phrases,
)
from src.models.bot_classifier import analyze_user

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


def analyze(name, comments, **kwargs):
    async def _run():
        await db.init_db()
        return await analyze_user(
            name, bypass_watchlist=True,
            profile=RedditorProfile(username=name, recent_comments=comments), **kwargs,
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
    assert r.linguistic_detail.template_score == 0.0
    assert r.label == "HUMAN"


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
