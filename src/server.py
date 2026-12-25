"""
src/server.py — Local HTTP API Server for the Browser Extension

Runs an async HTTP API on http://127.0.0.1:8000.
Allows browser extensions, userscripts, or desktop apps to scan Reddit
usernames in real-time and retrieve color-coded bot scores and badge data.

Endpoints:
  GET  /api/status          — Server health and version
  GET  /api/scan/<username> — Scan a single user
  POST /api/scan-users      — Batch scan multiple users concurrently

Usage:
    python -m src.server --port 8000
    OR via CLI: botid serve
"""
import asyncio
import json
import time
from typing import Dict, Any
from urllib.parse import urlsplit

from aiohttp import web
from rich.console import Console

from src.collectors.reddit_collector import clean_username, close_shared_session
from src.features.text_forensics import has_bot_disclaimer
from src.models.bot_classifier import (
    BotAnalysisResult,
    analyze_user,
    disclaimer_result,
    watchlist_result,
)
from src.db import database as db

console = Console()

# In-memory cache to make page scans blistering fast (<10ms for known/cached users)
# Key: lowercase username -> (timestamp, result_dict)
_CACHE: Dict[str, tuple[float, Dict[str, Any]]] = {}
CACHE_TTL = 3600  # 1 hour cache
UNKNOWN_TTL = 300  # retry sooner when there was not enough data
UNKNOWN_COLOR = "#71717a"
_WATCHLIST_MAP: Dict[str, Dict[str, Any]] = {}
MAX_BATCH = 50


def _score_to_color(score: float, label: str = "") -> str:
    """Return hex color based on the rich 7-tier score spectrum."""
    if label in ("UNKNOWN", "UNSURE"):   # green would say "human"
        return UNKNOWN_COLOR
    if score >= 0.86:
        return "#ff1744"  # Tier 7: Neon Hot Red (Blatant Bot)
    elif score >= 0.75:
        return "#f43f5e"  # Tier 6: Coral Crimson (Likely Bot)
    elif score >= 0.60:
        return "#f97316"  # Tier 5: Vivid Tangerine Orange (High Suspicion)
    elif score >= 0.45:
        return "#eab308"  # Tier 4: Warm Amber / Gold (Moderate Irregularity)
    elif score >= 0.30:
        return "#06b6d4"  # Tier 3: Vibrant Sky Blue (Mild Inconsistencies)
    elif score >= 0.15:
        return "#14b8a6"  # Tier 2: Teal / Cyan-Green (Normal Human)
    else:
        return "#10b981"  # Tier 1: Pure Emerald Green (Pristine Human)


def _format_result(res: BotAnalysisResult) -> Dict[str, Any]:
    reasons = res.specific_reasons or res.all_notes
    return {
        "username": res.username,
        "score": None if res.label == "UNKNOWN" else res.bot_score,
        "label": res.label,
        "color": _score_to_color(res.bot_score, res.label),
        "evidence_tier": res.evidence_tier,
        "evidence_items": res.evidence_items,
        "verdict_summary": res.verdict_summary,
        "primary_factor": res.primary_factor,
        "specific_reasons": reasons,
        "scores": {
            "meta": res.score_meta,
            "temporal": res.score_temporal,
            "linguistic": res.score_linguistic,
            "network": res.score_network,
        },
        "dynamic_weights": res.dynamic_weights,
        "notes": reasons,
        "history_hidden": res.history_hidden,
        "history_recovered_via_osint": res.history_recovered_via_osint,
        "fetch_error": res.fetch_error,
        "timestamp": res.analyzed_at,
    }


def _format_stored(user: Dict[str, Any]) -> Dict[str, Any]:
    """Rebuild a response from a saved row, using only reasons that were saved."""
    try:
        saved = json.loads(user.get("notes") or "{}")
    except ValueError:
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    label = user["label"]
    reasons = saved.get("specific_reasons") or [
        "Result of an earlier scan. Its detailed reasons were not saved."
    ]
    return {
        "username": user["username"],
        "score": None if label == "UNKNOWN" else user["bot_score"],
        "label": label,
        "color": _score_to_color(user["bot_score"], label),
        "evidence_tier": saved.get("evidence_tier", ""),
        "evidence_items": saved.get("evidence_items"),
        "verdict_summary": saved.get("verdict_summary") or f"{label} in an earlier scan.",
        "primary_factor": saved.get("primary_factor") or "Earlier scan",
        "specific_reasons": reasons,
        "scores": {
            k: user.get(f"score_{k}") for k in ("meta", "temporal", "linguistic", "network")
        },
        "dynamic_weights": saved.get("dynamic_weights"),
        "notes": reasons,
        "history_hidden": bool(user.get("is_hidden", 0)),
        "timestamp": user["last_analyzed"],
    }


def _format_error(username: str, error: Exception) -> Dict[str, Any]:
    """A failed analysis is reported as a failure, never as a verdict."""
    return {
        "username": username,
        "error": str(error) or type(error).__name__,
        "score": None,
        "label": "UNKNOWN",
        "color": UNKNOWN_COLOR,
        "evidence_tier": "",
        "verdict_summary": "Analysis failed, so there is no verdict for this account.",
        "primary_factor": "Analysis error",
        "specific_reasons": [f"Error: {error or type(error).__name__}"],
        "scores": {},
        "notes": [],
        "timestamp": time.time(),
    }


def _ttl(label: str) -> int:
    return UNKNOWN_TTL if label == "UNKNOWN" else CACHE_TTL


def _cached(username: str) -> Dict[str, Any] | None:
    entry = _CACHE.get(username.lower())
    if entry and time.time() - entry[0] < _ttl(entry[1]["label"]):
        return entry[1]
    return None


def _remember(username: str, formatted: Dict[str, Any]) -> Dict[str, Any]:
    _CACHE[username.lower()] = (time.time(), formatted)
    return formatted


async def _scan(username: str, comment_body: str = "", comment_id: str = "") -> Dict[str, Any]:
    """Resolve one user: cache, watchlist, disclaimer, saved result, then full analysis."""
    cached = _cached(username)
    if cached and not (cached["label"] == "UNKNOWN" and comment_body):
        return cached

    entry = _WATCHLIST_MAP.get(username.lower())
    if entry:
        return _remember(username, _format_result(watchlist_result(username, entry)))

    if has_bot_disclaimer(comment_body):
        return _remember(username, _format_result(disclaimer_result(username, comment_body)))

    saved = await db.get_user(username)
    if saved and saved.get("last_analyzed"):
        if time.time() - saved["last_analyzed"] < _ttl(saved["label"]):
            return _remember(username, _format_stored(saved))

    try:
        result = await analyze_user(
            username,
            trigger_comment_body=comment_body or None,
            trigger_comment_id=comment_id or None,
        )
    except Exception as e:
        return _format_error(username, e)  # not cached, so the next request retries
    return _remember(username, _format_result(result))


# ─── CORS Middleware ──────────────────────────────────────────────────────────
def _origin_allowed(origin: str) -> bool:
    """Only Reddit pages and browser extensions may call this local server."""
    if origin.startswith(("chrome-extension://", "moz-extension://")):
        return True
    host = urlsplit(origin).hostname or ""
    return host == "reddit.com" or host.endswith(".reddit.com")


@web.middleware
async def cors_middleware(request, handler):
    origin = request.headers.get("Origin")
    if origin and not _origin_allowed(origin):
        return web.json_response({"error": "Origin not allowed"}, status=403)

    if request.method == "OPTIONS":
        response = web.Response(status=204)
    else:
        try:
            response = await handler(request)
        except web.HTTPException as ex:
            response = ex

    if origin:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


# ─── Request Handlers ─────────────────────────────────────────────────────────
async def handle_status(request: web.Request) -> web.Response:
    stats = await db.get_stats()
    return web.json_response({
        "status": "online",
        "service": "reddit-bot-identifier-api",
        "version": "1.0",
        "cache_entries": len(_CACHE),
        "db_stats": stats,
    })


async def handle_scan_single(request: web.Request) -> web.Response:
    try:
        username = clean_username(request.match_info.get("username", ""))
    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    result = await _scan(username)
    return web.json_response(result, status=500 if "error" in result else 200)


async def handle_scan_batch(request: web.Request) -> web.Response:
    """
    Analyze up to 50 users in parallel. Accepts
    {"users": [{"username", "comment_body", "comment_id"}]} or {"usernames": [...]}.
    """
    try:
        payload = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON payload"}, status=400)
    if not isinstance(payload, dict):
        return web.json_response({"error": "Invalid JSON payload"}, status=400)

    items = payload.get("users") or [{"username": u} for u in payload.get("usernames") or []]
    wanted: Dict[str, tuple[str, str, str]] = {}
    for item in items if isinstance(items, list) else []:
        raw = item.get("username") if isinstance(item, dict) else None
        if not isinstance(raw, str):
            continue
        try:
            name = clean_username(raw)
        except ValueError:
            continue
        wanted[raw] = (name, str(item.get("comment_body") or ""), str(item.get("comment_id") or ""))

    sem = asyncio.Semaphore(20)

    async def _bounded(args):
        async with sem:
            return await _scan(*args)

    keys = list(wanted)[:MAX_BATCH]
    out = await asyncio.gather(*(_bounded(wanted[k]) for k in keys))
    return web.json_response({"results": dict(zip(keys, out))})


async def _on_cleanup(app: web.Application) -> None:
    await close_shared_session()


def make_app() -> web.Application:
    app = web.Application(middlewares=[cors_middleware])
    app.router.add_get("/api/status", handle_status)
    app.router.add_get("/api/scan/{username}", handle_scan_single)
    app.router.add_post("/api/scan-users", handle_scan_batch)
    app.on_cleanup.append(_on_cleanup)
    return app


def start_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the API server synchronously."""
    global _WATCHLIST_MAP

    async def _init():
        await db.init_db()
        return await db.load_all_watchlists()

    _WATCHLIST_MAP = asyncio.run(_init())
    app = make_app()
    console.print(
        f"[bold green]Starting Reddit Bot Identifier Local API Server...[/bold green]\n"
        f"URL: [cyan]http://{host}:{port}[/cyan]\n"
        f"Tier 2 Watchlists: [bold cyan]{len(_WATCHLIST_MAP)}[/bold cyan] accounts pre-loaded for instant O(1) lookups\n"
        f"Browser Extension Ready! (Press Ctrl+C to stop)"
    )
    web.run_app(app, host=host, port=port, print=None)


if __name__ == "__main__":
    start_server()

