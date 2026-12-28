"""
src/collectors/reddit_collector.py

AsyncPRAW-based Reddit data collector.

Responsibilities:
  - Authenticate with Reddit API (read-only, no login needed)
  - Fetch Redditor profile metadata (karma, age, name)
  - Fetch up to N recent comments from a user (returns [] if hidden/banned)
  - Stream live comments from specified subreddits in real-time

History sources, in order:
  1. Reddit API (AsyncPRAW), only if credentials are configured
  2. Public sources: Reddit public JSON, Arctic Shift, PullPush
  3. Local archive file (offline, may be years old)

A source that fails is different from a source that answers "no history".
Both are recorded on the profile so the caller never mistakes an outage
for a clean account.
"""
import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

import aiohttp
import asyncpraw
import asyncpraw.exceptions

from config.settings import settings
from src.collectors import local_archive

logger = logging.getLogger(__name__)

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,30}$")
_FULLNAME_RE = re.compile(r"t[13]_([a-z0-9]+)", re.IGNORECASE)


def clean_username(raw: str) -> str:
    """Strip a leading u/, /u/ or /user/ and validate. Raises ValueError if invalid."""
    name = re.sub(r"^/?(?:u|user)/", "", raw.strip(), flags=re.IGNORECASE).strip("/ ")
    if not _USERNAME_RE.match(name):
        raise ValueError(f"Invalid Reddit username: {raw!r}")
    return name


def normalize_thing_id(raw: Optional[str]) -> Optional[str]:
    """
    Reduce a Reddit id to its bare form, so 't1_abc', 'thing_t1_abc' and 'abc'
    all compare equal. Returns None if it does not look like a Reddit id.
    """
    if not raw:
        return None
    m = _FULLNAME_RE.search(raw)
    if m:
        return m.group(1).lower()
    return raw.lower() if re.fullmatch(r"[a-z0-9]{4,10}", raw, re.IGNORECASE) else None


def has_api_credentials() -> bool:
    return bool(settings.REDDIT_CLIENT_ID) and settings.REDDIT_CLIENT_ID not in (
        "your_client_id_here",
        "your_client_id_from_under_the_app_name",
    )


@dataclass
class RedditorProfile:
    username: str
    created_utc: float = 0.0          # account creation timestamp, 0.0 = unknown
    comment_karma: Optional[int] = None  # None = unknown
    link_karma: Optional[int] = None     # None = unknown
    is_suspended: bool = False
    is_mod: bool = False
    has_verified_email: Optional[bool] = None  # None = unknown
    history_hidden: bool = False       # True if Reddit hid their history
    history_recovered_via_osint: bool = False  # True if recovered via OSINT/archives
    recent_comments: list[dict] = field(default_factory=list)
    recent_posts: list[dict] = field(default_factory=list)
    archive_source: Optional[str] = None
    fetch_error: Optional[str] = None
    source_errors: list[str] = field(default_factory=list)  # one entry per failed source
    reply_habits: Optional[object] = None  # ReplyHabits, when whole threads are known


@dataclass
class LiveComment:
    id: str
    username: str
    subreddit: str
    body: str
    created_utc: float
    score: int
    permalink: str
    submission_id: str
    parent_id: str          # t1_ = reply to comment, t3_ = top-level


def _make_reddit() -> asyncpraw.Reddit:
    return asyncpraw.Reddit(
        client_id=settings.REDDIT_CLIENT_ID,
        client_secret=settings.REDDIT_CLIENT_SECRET,
        user_agent=settings.REDDIT_USER_AGENT,
    )


async def fetch_redditor_profile(
    username: str,
    max_comments: int = 0,
) -> RedditorProfile:
    """
    Fetch a Redditor's public profile and recent comment history.
    Handles suspended, shadowbanned, or history-hidden accounts gracefully.
    max_comments=0 reads everything the source offers.
    """
    profile = RedditorProfile(username=username)
    if not has_api_credentials():
        return await _fetch_from_public_archives(username, max_comments)

    reddit = _make_reddit()
    try:
        redditor = await reddit.redditor(username)
        # Force fetch — raises NotFound for shadowbanned/deleted
        await redditor.load()

        profile.created_utc = getattr(redditor, "created_utc", 0.0)
        profile.comment_karma = getattr(redditor, "comment_karma", 0)
        profile.link_karma = getattr(redditor, "link_karma", 0)
        profile.is_suspended = getattr(redditor, "is_suspended", False)
        profile.has_verified_email = getattr(redditor, "has_verified_email", None)

        # Try fetching comment history
        comments = []
        try:
            async for comment in redditor.comments.new(limit=max_comments or None):
                comments.append({
                    "id": comment.id,
                    "body": comment.body,
                    "edited": bool(getattr(comment, "edited", False)),
                    "is_submitter": getattr(comment, "is_submitter", None),
                    "author_created": profile.created_utc or None,
                    "subreddit": str(comment.subreddit),
                    "created_utc": comment.created_utc,
                    "score": comment.score,
                    "permalink": comment.permalink,
                    "submission_id": comment.link_id,
                    "parent_id": comment.parent_id,
                })
        except Exception:
            # History is hidden, private, or throttled
            profile.history_hidden = True

        profile.recent_comments = comments

        # Also try fetching submissions/posts
        posts = []
        try:
            async for sub in redditor.submissions.new(limit=max_comments or None):
                posts.append({
                    "id": sub.id,
                    "title": sub.title,
                    "body": f"{sub.title}\n{sub.selftext}".strip() if getattr(sub, "selftext", None) else sub.title,
                    "subreddit": str(sub.subreddit),
                    "created_utc": sub.created_utc,
                    "score": sub.score,
                    "permalink": sub.permalink,
                    "submission_id": f"t3_{sub.id}",
                    "parent_id": "",
                    "is_post": True,
                    "over_18": getattr(sub, "over_18", None),
                })
        except Exception:
            pass

        profile.recent_posts = posts

        # Fallback to public OSINT archives if history is hidden or empty
        if profile.history_hidden or (not profile.recent_comments and not profile.recent_posts):
            archive_profile = await _fetch_from_public_archives(username, max_comments)
            if archive_profile.recent_comments or archive_profile.recent_posts:
                profile.recent_comments = archive_profile.recent_comments
                profile.recent_posts = archive_profile.recent_posts
                profile.archive_source = archive_profile.archive_source
                profile.history_recovered_via_osint = True
                profile.history_hidden = False
            else:
                profile.fetch_error = archive_profile.fetch_error
                profile.source_errors = archive_profile.source_errors

    except asyncpraw.exceptions.InvalidURL:
        profile.fetch_error = "invalid_username"
    except Exception as e:
        err = str(e).lower()
        if "404" in err or "not found" in err:
            profile.fetch_error = "not_found_or_shadowbanned"
        elif "403" in err or "forbidden" in err:
            profile.history_hidden = True
            profile.fetch_error = "forbidden"
            # Fall back to public OSINT archives
            archive_profile = await _fetch_from_public_archives(username, max_comments)
            if archive_profile.recent_comments or archive_profile.recent_posts:
                profile.recent_comments = archive_profile.recent_comments
                profile.recent_posts = archive_profile.recent_posts
                profile.archive_source = archive_profile.archive_source
                profile.history_recovered_via_osint = True
                profile.history_hidden = False
        else:
            # Fall back to public archives
            return await _fetch_from_public_archives(username, max_comments)
    finally:
        try:
            await reddit.close()
        except Exception:
            pass

    return profile


ARCHIVE_HEADERS = {"User-Agent": settings.REDDIT_USER_AGENT}

_SHARED_SESSION: Optional[aiohttp.ClientSession] = None


async def get_shared_session() -> aiohttp.ClientSession:
    global _SHARED_SESSION
    if _SHARED_SESSION is None or _SHARED_SESSION.closed:
        connector = aiohttp.TCPConnector(limit=100, ttl_dns_cache=300, keepalive_timeout=75)
        _SHARED_SESSION = aiohttp.ClientSession(connector=connector)
    return _SHARED_SESSION


async def close_shared_session() -> None:
    global _SHARED_SESSION
    if _SHARED_SESSION is not None and not _SHARED_SESSION.closed:
        await _SHARED_SESSION.close()
    _SHARED_SESSION = None


class SourceError(Exception):
    """A history source failed to answer. Not the same as answering 'no history'."""


# A source that has just failed is skipped for a while, so that one dead archive
# does not add its full timeout to every user on a page.
SOURCE_COOLDOWN_SECONDS = 120
_source_down_until: dict[str, float] = {}


async def _get_json(session, source: str, url: str, params: dict, timeout: float) -> dict:
    """GET a JSON object. Raises SourceError on any failure. 404 means no such user."""
    if time.monotonic() < _source_down_until.get(source, 0.0):
        raise SourceError("skipped after a recent failure")
    try:
        async with session.get(
            url, params=params, headers=ARCHIVE_HEADERS,
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as resp:
            if resp.status == 404:
                return {}
            if resp.status != 200:
                raise SourceError(f"HTTP {resp.status}")
            payload = await resp.json(content_type=None)
            if not isinstance(payload, dict) or payload.get("error"):
                raise SourceError("unexpected response")
            return payload
    except SourceError:
        _source_down_until[source] = time.monotonic() + SOURCE_COOLDOWN_SECONDS
        raise
    except Exception as e:
        _source_down_until[source] = time.monotonic() + SOURCE_COOLDOWN_SECONDS
        raise SourceError(type(e).__name__) from e


def _to_comment(c: dict) -> dict:
    return {
        "id": c.get("id", ""),
        "body": c.get("body", ""),
        "subreddit": c.get("subreddit", ""),
        "created_utc": float(c.get("created_utc") or 0.0),
        "score": int(c.get("score") or 0),
        "permalink": c.get("permalink", ""),
        "submission_id": c.get("link_id", ""),
        "parent_id": c.get("parent_id", ""),
        "edited": bool(c.get("edited")),
        "is_submitter": c.get("is_submitter"),
        "author_fullname": c.get("author_fullname"),
    }


def _to_post(p: dict) -> dict:
    title, selftext = p.get("title", ""), p.get("selftext", "")
    return {
        "id": p.get("id", ""),
        "title": title,
        "body": f"{title}\n{selftext}".strip(),
        "subreddit": p.get("subreddit", ""),
        "created_utc": float(p.get("created_utc") or 0.0),
        "score": int(p.get("score") or 0),
        "permalink": p.get("permalink", ""),
        "submission_id": f"t3_{p.get('id', '')}",
        "parent_id": "",
        "is_post": True,
        "over_18": p.get("over_18"),
    }


async def _read_pages(get_page, limit: int) -> list[dict]:
    """
    Collect pages, newest first, until the history ends, `limit` items are in
    (0 = no limit) or the time limit passes. If a later page fails, the earlier
    ones are kept. get_page(last item or None) returns the next page.
    """
    items: dict[str, dict] = {}
    deadline = time.monotonic() + settings.HISTORY_TIME_LIMIT_SECONDS
    last = None
    while True:
        try:
            page = await get_page(last)
        except SourceError as e:
            if not items:
                raise
            logger.warning("History cut short after %d items: %s", len(items), e)
            break
        fresh = [x for x in page if x.get("id") and x["id"] not in items]
        items.update((x["id"], x) for x in fresh)
        if not fresh or (limit and len(items) >= limit) or time.monotonic() > deadline:
            break
        last = fresh[-1]
    found = list(items.values())
    return found[:limit] if limit else found


def _older_than(item: Optional[dict]) -> dict:
    """Paging parameter. One second of overlap, so comments sharing a second are not lost."""
    return {"before": int(float(item["created_utc"])) + 1} if item else {}


async def _from_reddit_json(session, kind: str, username: str, limit: int) -> list[dict]:
    path = "comments" if kind == "comments" else "submitted"
    prefix = "t1_" if kind == "comments" else "t3_"

    async def page(last):
        payload = await _get_json(
            session, "Reddit Public JSON",
            f"https://www.reddit.com/user/{username}/{path}.json",
            {"limit": 100, **({"after": prefix + last["id"]} if last else {})}, timeout=2.0,
        )
        return [c.get("data") or {} for c in (payload.get("data") or {}).get("children", [])]
    return await _read_pages(page, limit)


async def _from_arctic_shift(session, kind: str, username: str, limit: int) -> list[dict]:
    async def page(last):
        payload = await _get_json(
            session, "Arctic Shift",
            f"https://arctic-shift.photon-reddit.com/api/{kind}/search",
            {"author": username, "limit": 100, "sort": "desc", **_older_than(last)}, timeout=6.0,
        )
        return payload.get("data") or []
    return await _read_pages(page, limit)


async def _from_pullpush(session, kind: str, username: str, limit: int) -> list[dict]:
    path = "comment" if kind == "comments" else "submission"

    async def page(last):
        payload = await _get_json(
            session, "PullPush",
            f"https://api.pullpush.io/reddit/search/{path}/",
            {"author": username, "size": 100, "sort": "desc", "sort_type": "created_utc",
             **_older_than(last)}, timeout=6.0,
        )
        return payload.get("data") or []
    return await _read_pages(page, limit)


_PUBLIC_SOURCES = (
    ("Reddit Public JSON", _from_reddit_json),
    ("Arctic Shift", _from_arctic_shift),
    ("PullPush", _from_pullpush),
)


async def _fetch_kind(session, kind: str, username: str, limit: int):
    """Try each public source in turn. Returns (items, source name, errors)."""
    errors: list[str] = []
    for name, fetch in _PUBLIC_SOURCES:
        try:
            raw = await fetch(session, kind, username, limit)
        except SourceError as e:
            errors.append(f"{name}: {e}")
            continue
        if kind == "comments":
            items = [_to_comment(c) for c in raw if c.get("body")]
        else:
            items = [_to_post(p) for p in raw if p.get("title") or p.get("selftext")]
        if items:
            return items, name, errors
    return [], None, errors


async def _fetch_from_public_archives(username: str, max_comments: int = 0) -> RedditorProfile:
    """
    Fetch history without API credentials. Comments and posts are requested in
    parallel. Account age, karma and email status are not available this way and
    stay unknown; they are never estimated.
    """
    profile = RedditorProfile(username=username)
    session = await get_shared_session()

    (comments, c_source, c_errors), (posts, p_source, p_errors) = await asyncio.gather(
        _fetch_kind(session, "comments", username, max_comments),
        _fetch_kind(session, "posts", username, max_comments),
    )
    profile.source_errors = sorted(set(c_errors + p_errors))

    if not comments and not posts:
        comments = local_archive.get_user_history(username, max_comments)
        if comments:
            c_source = "Local archive"

    profile.recent_comments = comments
    profile.recent_posts = posts
    profile.archive_source = c_source or p_source

    if comments or posts:
        profile.history_recovered_via_osint = True
    else:
        profile.history_hidden = True
        profile.fetch_error = (
            "sources_unavailable" if profile.source_errors else "no_history_found"
        )
    return profile


async def stream_subreddit_comments(
    subreddits: str = "all",
    skip_existing: bool = True,
) -> AsyncIterator[LiveComment]:
    """
    Yields LiveComment objects in real-time.
    Uses AsyncPRAW if configured; otherwise seamlessly streams from Arctic Shift.
    """
    names = [s.strip() for s in subreddits.split(",") if s.strip()] or ["all"]

    if has_api_credentials():
        try:
            reddit = _make_reddit()
            subreddit = await reddit.subreddit("+".join(names))
            async for comment in subreddit.stream.comments(
                skip_existing=skip_existing, pause_after=0
            ):
                if comment is None:
                    await asyncio.sleep(0.1)
                    continue
                author = comment.author
                if author is None:
                    continue
                yield LiveComment(
                    id=comment.id,
                    username=str(author),
                    subreddit=str(comment.subreddit),
                    body=comment.body,
                    created_utc=comment.created_utc,
                    score=comment.score,
                    permalink=comment.permalink,
                    submission_id=comment.link_id,
                    parent_id=comment.parent_id,
                )
            await reddit.close()
            return
        except Exception as e:
            logger.warning("Reddit API stream failed (%s), falling back to Arctic Shift", e)

    # ── Fallback: poll Arctic Shift (no credentials needed) ────────────
    base_url = "https://arctic-shift.photon-reddit.com/api/comments/search"
    targets = [None] if "all" in names else names
    seen_ids: dict[str, None] = {}  # insertion-ordered, oldest dropped first
    failing = False

    async with aiohttp.ClientSession(headers=ARCHIVE_HEADERS) as session:
        while True:
            for target in targets:
                params = {"limit": 25}
                if target:
                    params["subreddit"] = target
                try:
                    async with session.get(
                        base_url, params=params, timeout=aiohttp.ClientTimeout(total=6)
                    ) as resp:
                        if resp.status != 200:
                            raise SourceError(f"HTTP {resp.status}")
                        items = (await resp.json()).get("data") or []
                    failing = False
                except Exception as e:
                    if not failing:
                        logger.warning("Arctic Shift stream unavailable: %s. Retrying.", e or type(e).__name__)
                    failing = True
                    continue
                for item in reversed(items):
                    cid = item.get("id")
                    author = item.get("author")
                    if not cid or cid in seen_ids:
                        continue
                    seen_ids[cid] = None
                    while len(seen_ids) > 5000:
                        seen_ids.pop(next(iter(seen_ids)))
                    if not author or author in ("[deleted]", "[removed]"):
                        continue
                    yield LiveComment(
                        id=cid,
                        username=author,
                        subreddit=item.get("subreddit", ""),
                        body=item.get("body", ""),
                        created_utc=float(item.get("created_utc") or time.time()),
                        score=int(item.get("score") or 0),
                        permalink=item.get("permalink", ""),
                        submission_id=item.get("link_id", ""),
                        parent_id=item.get("parent_id", ""),
                    )
            await asyncio.sleep(30.0 if failing else 2.0)
