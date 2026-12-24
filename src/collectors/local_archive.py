"""
src/collectors/local_archive.py — Offline store of user histories.

A small SQLite file built from public Reddit dumps (see docs/09). It needs no
network, and the same input always gives the same result, which is what the
benchmark relies on. The data can be years old, so live scans only use it when
every online source came back empty.
"""
import sqlite3
from pathlib import Path
from typing import Iterable, Optional

from config.settings import settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id            TEXT PRIMARY KEY,
    author        TEXT NOT NULL COLLATE NOCASE,
    subreddit     TEXT,
    body          TEXT,
    created_utc   REAL,
    score         INTEGER,
    submission_id TEXT,
    parent_id     TEXT,
    source        TEXT
);
CREATE INDEX IF NOT EXISTS idx_history_author ON history(author, created_utc DESC);
"""
_COLUMNS = ("id", "author", "subreddit", "body", "created_utc", "score",
            "submission_id", "parent_id", "source")


def _path(path: Optional[str]) -> Path:
    return Path(path or settings.ARCHIVE_DB_PATH)


def add_history(rows: Iterable[dict], path: Optional[str] = None) -> int:
    """Insert comment rows (dicts with the _COLUMNS keys). Returns rows added."""
    db_path = _path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(_SCHEMA)
        before = con.total_changes
        con.executemany(
            f"INSERT OR IGNORE INTO history ({','.join(_COLUMNS)}) "
            f"VALUES ({','.join('?' * len(_COLUMNS))})",
            (tuple(r.get(c) for c in _COLUMNS) for r in rows),
        )
        con.commit()
        return con.total_changes - before
    finally:
        con.close()


def get_user_history(username: str, limit: int = 0, path: Optional[str] = None) -> list[dict]:
    """Newest comments for a user, or [] if the archive is missing or has none. 0 means no limit."""
    db_path = _path(path)
    if not db_path.exists():
        return []
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "SELECT * FROM history WHERE author = ? ORDER BY created_utc DESC LIMIT ?",
            (username, limit or -1),  # SQLite reads -1 as no limit
        ).fetchall()
    finally:
        con.close()
    return [{**dict(r), "permalink": ""} for r in rows]
