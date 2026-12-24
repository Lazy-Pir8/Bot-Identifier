"""
Four hidden bots found in June 2014: what the detector says about them, and what they share.
Results are in docs/12, section 5.

Usage: python scripts/hidden_bots.py FOLDER   (folder made by identical_comments.py build)
"""
import asyncio
import sys
from itertools import combinations
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.db import database as db
from src.benchmark import _blind, isolated_database
from src.models.bot_classifier import RedditorProfile, analyze_user

GROUP = ["poslime", "neutlime", "neglime", "PM_ME_YOUR_COCK_"]


async def main(folder: str) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE TEMP TABLE w AS SELECT * FROM read_parquet('{folder}/*.parquet') "
                "WHERE author IN (SELECT unnest(?))", [GROUP])
    con.execute(f"CREATE VIEW full_w AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    replies = dict((a, (n, b)) for a, n, b in con.execute(r"""
        SELECT p.author, count(*), sum(regexp_matches(lower(r.body), '\bbots?\b')::INT)
        FROM full_w r JOIN w p ON r.parent_id = 't1_' || p.id WHERE r.author <> p.author GROUP BY 1""").fetchall())
    with isolated_database():
        await db.init_db()
        for name in GROUP:
            cur = con.execute("SELECT id, author, subreddit, body, created_utc::DOUBLE AS created_utc, 1 AS score, "
                              "'' AS submission_id, parent_id, 'x' AS source, '' AS permalink FROM w WHERE author = ? "
                              "ORDER BY created_utc DESC LIMIT 1000", [name])
            cols = [c[0] for c in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            out = []
            for size, blind in ((100, False), (100, True), (1000, False)):
                shown = "account" if blind else name
                profile = RedditorProfile(username=shown, recent_comments=_blind(rows[:size]) if blind else rows[:size],
                                          archive_source="Local archive", history_recovered_via_osint=True)
                res = await analyze_user(shown, bypass_watchlist=True, profile=profile)
                out.append(f"newest {size}{' blind' if blind else ''} {getattr(res.label, 'value', res.label)} {res.bot_score:.2f}")
            n, mark, subs = con.execute("SELECT count(*), avg(contains(body, chr(65279))::INT), count(DISTINCT subreddit) "
                                        "FROM w WHERE author = ?", [name]).fetchone()
            print(f"{name}: {n} comments, {subs} subreddits, hidden mark in {mark:.0%}, "
                  f"replies {replies[name][0]} of which {replies[name][1]} say 'bot'; detector: {', '.join(out)}")
    for a, b in combinations(GROUP, 2):
        k = con.execute("SELECT count(*) FROM (SELECT DISTINCT body FROM w WHERE author = ? AND length(body) > 25 "
                        "INTERSECT SELECT DISTINCT body FROM w WHERE author = ? AND length(body) > 25)", [a, b]).fetchone()[0]
        print(f"same text over 25 characters, {a} and {b}: {k}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
