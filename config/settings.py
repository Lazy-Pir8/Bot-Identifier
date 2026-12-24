"""
config/settings.py — Central configuration loader.
Reads .env and exposes typed settings used across all modules.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Settings:
    # ── Reddit API ──────────────────────────────────────────────────
    REDDIT_CLIENT_ID: str = os.getenv("REDDIT_CLIENT_ID", "")
    REDDIT_CLIENT_SECRET: str = os.getenv("REDDIT_CLIENT_SECRET", "")
    REDDIT_USER_AGENT: str = os.getenv(
        "REDDIT_USER_AGENT", "reddit-bot-identifier/1.0"
    )

    # ── Database ────────────────────────────────────────────────────
    DB_PATH: str = os.getenv("DB_PATH", "./data/botdb.sqlite")

    # ── Scoring Weights ─────────────────────────────────────────────
    WEIGHT_META: float = float(os.getenv("WEIGHT_META", "0.25"))
    WEIGHT_TEMPORAL: float = float(os.getenv("WEIGHT_TEMPORAL", "0.25"))
    WEIGHT_LINGUISTIC: float = float(os.getenv("WEIGHT_LINGUISTIC", "0.30"))
    WEIGHT_NETWORK: float = float(os.getenv("WEIGHT_NETWORK", "0.20"))

    # ── Thresholds ──────────────────────────────────────────────────
    BOT_THRESHOLD: float = float(os.getenv("BOT_SCORE_THRESHOLD", "0.65"))
    SUSPECT_THRESHOLD: float = float(os.getenv("SUSPECT_SCORE_THRESHOLD", "0.40"))

    # Fewer items than this (comments + posts) gives UNKNOWN instead of a verdict
    MIN_EVIDENCE_ITEMS: int = int(os.getenv("MIN_EVIDENCE_ITEMS", "5"))

    # ── Local archive (offline copy of histories, see docs/09) ──────
    ARCHIVE_DB_PATH: str = os.getenv("ARCHIVE_DB_PATH", "./data/archive.sqlite")

    # ── Monitoring ──────────────────────────────────────────────────
    MONITOR_SUBREDDITS: str = os.getenv("MONITOR_SUBREDDITS", "all")
    # Comments to read per account. 0 means no limit.
    MAX_COMMENT_HISTORY: int = int(os.getenv("MAX_COMMENT_HISTORY", "0"))
    # Stop asking a source for older pages after this long, and use what arrived
    HISTORY_TIME_LIMIT_SECONDS: float = float(os.getenv("HISTORY_TIME_LIMIT_SECONDS", "20"))
    # Signals fitted on short histories only see this many of the newest items (docs/12, section 5)
    RECENT_WINDOW: int = int(os.getenv("RECENT_WINDOW", "100"))


settings = Settings()

