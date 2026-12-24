"""Shared helper: run the detector on many given histories, several accounts at a time."""
import asyncio
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.benchmark import _blind, isolated_database, wilson_interval
from src.collectors.reddit_collector import RedditorProfile, clean_username
from src.db import database as db
from src.models.bot_classifier import analyze_user


async def _chunk(items: list[tuple[str, list[dict]]]) -> list[dict]:
    out = []
    with isolated_database():
        await db.init_db()
        for name, comments in items:
            row = {"name": name, "comments": len(comments), "first": comments[0]["body"][:80].replace("\n", " ")}
            for mode in ("visible", "hidden"):
                hide = mode == "hidden"
                shown = "account" if hide else name
                r = await analyze_user(shown, bypass_watchlist=True, profile=RedditorProfile(
                    username=shown, recent_comments=_blind(comments) if hide else comments,
                    archive_source="given history", history_recovered_via_osint=True))
                t, l = r.temporal_detail, r.linguistic_detail
                row[mode] = {"label": r.label, "score": r.bot_score, "never_sleeps": t.never_sleeps,
                             "resemblance": round(l.resemblance, 2), "burst": round(t.burst_score, 2)}
            out.append(row)
    return out


def _work(items):
    return asyncio.run(_chunk(items))


def evaluate(history: dict[str, list[dict]], workers: int = 5) -> list[dict]:
    """history: {account: comments, newest first}. Names Reddit would not allow are skipped."""
    items = []
    for name, comments in history.items():
        try:
            clean_username(name)
        except ValueError:
            continue
        items.append((name, comments))
    items.sort(key=lambda x: -len(x[1]))
    parts = [items[i::workers * 4] for i in range(workers * 4)]
    with ProcessPoolExecutor(workers) as pool:
        return [row for part in pool.map(_work, [p for p in parts if p]) for row in part]


def report(title: str, rows: list[dict]) -> None:
    for mode in ("visible", "hidden"):
        labels = Counter(r[mode]["label"] for r in rows)
        lo, hi = wilson_interval(labels["BOT"], len(rows))
        print(f"{title} ({len(rows)}), names {mode}: {dict(labels)}, BOT {labels['BOT'] / len(rows):.1%} "
              f"(95% CI {lo:.1%} to {hi:.1%}), never sleeps {sum(r[mode]['never_sleeps'] for r in rows)}")


def show(rows: list[dict], wrong) -> None:
    for r in sorted(rows, key=lambda r: r["visible"]["score"]):
        if wrong(r["visible"]["label"]):
            print("  ", r["name"], r["comments"], r["visible"], "|", r["first"])
