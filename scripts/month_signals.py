"""
Every signal of every account in a month read by stream_month.py: the detector's verdict and
all its measurements, plus the conversation habits. One row per account, in signals.parquet.
The 46 habits of the learned model, and its verdict, go to habits.parquet: they are needed to test the
model on this month and to train it again, and cannot be measured once the comments are deleted.

Then the comments of most random accounts are deleted, to make room for the next month.
Kept: labelled accounts, accounts called BOT, SUSPECT or HUMAN, and one in five of the others.

With KEEP_ALL=1 nothing is thrown away, and a file "everything" says so: then every random account can be used.

Usage: python scripts/month_signals.py FOLDER [LEAST]     LEAST comments per account, 10 if not given
       python scripts/month_signals.py FOLDER LEAST look      while the month is still being read: at most 4,000
                                                             accounts of each group, nothing deleted
"""
import asyncio
import dataclasses
import os
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
import conversations
from src.benchmark import isolated_database
from src.collectors.reddit_collector import RedditorProfile, clean_username
from src.db import database as db
from src.features.habits import habits as measure
from src.models.bot_classifier import analyze_user
from src.models import learned
from src.models.learned import learned_score

RANDOM_MOST = 15000     # random accounts analysed per month
NEWEST = 1000           # comments per account
LIMITS_BEFORE = ("0.01", "0.02")   # of the learned model, until question 31. The label with them is saved too, for the December test


def _numbers(prefix: str, detail) -> dict:
    return {f"{prefix}: {f.name}": float(v) for f in dataclasses.fields(detail)
            if isinstance(v := getattr(detail, f.name), (int, float))}


async def _chunk(items) -> list[dict]:
    out = []
    with isolated_database():
        await db.init_db()
        for name, comments, habits in items:
            counts = habits.pop("counts", None)
            judge = lambda: analyze_user(name, bypass_watchlist=True, profile=RedditorProfile(
                username=name, recent_comments=comments, archive_source="given history", history_recovered_via_osint=True, reply_habits=counts))
            r, m = await judge(), learned_score(comments)
            before, now = r.label, (learned.BOT_LIMIT, learned.SUSPECT_LIMIT)
            if m.suspect:       # only then can the limits matter
                learned.BOT_LIMIT, learned.SUSPECT_LIMIT = LIMITS_BEFORE
                before = (await judge()).label
                learned.BOT_LIMIT, learned.SUSPECT_LIMIT = now
            out.append({"author": name, "habits": {"model score": m.score, "model bot": float(m.bot), "model suspect": float(m.suspect), "label before": before,
                                                   **measure(comments)} if m.measured else {}, "label": r.label, "score": r.bot_score, **_numbers("text", r.linguistic_detail),
                        **_numbers("time", r.temporal_detail), **{f"talk: {k}": float(v) for k, v in habits.items()}})
    return out


def _work(items):
    return asyncio.run(_chunk(items))


def main(folder: Path, least: int, look: bool = False) -> None:
    most = 4000 if look else RANDOM_MOST
    con = duckdb.connect()
    con.execute(f"SET threads = 4; SET memory_limit = '4GB'; SET temp_directory = '{folder}/temporary'")      # the Linux disk ran full on 2026-12-29
    for t in ("own", "parents", "replies"):
        files = [str(f) for f in sorted(folder.glob(f"{t}_*.parquet"))]
        files = files[:-1] if look else files      # the last one may still be being written
        con.execute(f"CREATE TEMP TABLE {t}_all AS SELECT DISTINCT ON (id) * FROM read_parquet(?)", [files])
    con.execute(f"""CREATE TEMP TABLE chosen AS SELECT author, bool_or(labelled) AS labelled FROM own_all GROUP BY 1 HAVING count(*) >= {least}
                    QUALIFY {"false" if look else "bool_or(labelled)"} OR row_number() OVER (PARTITION BY bool_or(labelled) ORDER BY hash(author || 'x')) <= {most}""")
    authors = con.execute("SELECT author FROM chosen ORDER BY hash(author)").fetchall()
    print(len(authors), "accounts to analyse", flush=True)
    sets = {a: f"BotBouncer list, {outcome or 'no outcome'}" for a, outcome in bouncer_list.names().items()}
    sets |= {a: f"{title}, {label}" for title, groups in conversations_labels().items() for label, users in groups.items() for a in users}
    started, rows = time.time(), []
    with ProcessPoolExecutor(6) as pool:
        for i in range(0, len(authors), 3000):
            some = [a for (a,) in authors[i:i + 3000]]
            con.execute(f"""CREATE OR REPLACE TEMP TABLE own AS SELECT * FROM own_all WHERE author IN (SELECT unnest(?))
                            QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= {NEWEST}""", [some])
            con.execute("CREATE OR REPLACE TEMP TABLE parents AS SELECT * FROM parents_all WHERE id IN (SELECT substr(parent_id, 4) FROM own)")
            con.execute("CREATE OR REPLACE TEMP TABLE replies AS SELECT * FROM replies_all WHERE substr(parent_id, 4) IN (SELECT id FROM own)")
            habits = {r.pop("name"): r for r in conversations.gather(con, dict.fromkeys(some, "all"), least)["all"]}
            # The account number shows the age. Months read before 2026-12-26 lack it
            number = "author_fullname" if any(c == "author_fullname" for c, *_ in con.execute("DESCRIBE own").fetchall()) else "NULL"
            history: dict[str, list[dict]] = {}
            for id_, author, body, subreddit, created, parent, link, score, edited, own_thread, full in con.execute(
                    f"SELECT id, author, body, subreddit, created_utc, parent_id, link_id, score, edited, is_submitter, {number} FROM own ORDER BY created_utc DESC").fetchall():
                history.setdefault(author, []).append({"id": id_, "body": body, "subreddit": subreddit, "created_utc": float(created), "score": score or 0,
                                                       "permalink": "", "submission_id": link, "parent_id": parent, "edited": bool(edited), "is_submitter": own_thread, "author_fullname": full})
            items = []
            for a, comments in history.items():
                try:
                    clean_username(a)
                except ValueError:
                    continue
                items.append((a, comments, habits.get(a, {})))
            for part in pool.map(_work, [items[k::24] for k in range(24) if items[k::24]]):
                rows += part
            print(f"{len(rows)} done, {(time.time() - started) / 60:.0f} min", flush=True)
    for r in rows:
        r["group"] = sets.get(r["author"], "random")
    measured = [{"author": r["author"], "group": r["group"], "label": r["label"], **h} for r in rows if (h := r.pop("habits"))]
    name = "look" if look else "signals"
    _save(con, "habits", measured, folder / ("look_habits.parquet" if look else "habits.parquet"))
    _save(con, "signals", rows, folder / f"{name}.parquet")      # last: read_months.sh takes it as the sign that the month is done
    for g in sorted({r["group"] for r in rows}):
        print(f"{g:28s}", dict(Counter(r["label"] for r in rows if r["group"] == g)))

    if look:
        return

    # Make room. New files are written and counted before the old ones go.
    everything = bool(os.environ.get("KEEP_ALL"))
    con.execute(f"""CREATE TEMP TABLE stay AS SELECT DISTINCT author FROM own_all WHERE {everything} OR labelled OR hash(author || 'y') % 5 = 0
                   OR author IN (SELECT author FROM signals WHERE label IN ('BOT', 'SUSPECT', 'HUMAN'))""")
    con.execute("CREATE TEMP TABLE own_kept AS SELECT * FROM own_all WHERE author IN (SELECT author FROM stay)")
    old = [f for t in ("own", "parents", "replies") for f in folder.glob(f"{t}_[0-9]*.parquet")]
    for t, rule in (("own", "true"), ("parents", "id IN (SELECT substr(parent_id, 4) FROM own_kept)"),
                    ("replies", "substr(parent_id, 4) IN (SELECT id FROM own_kept)")):
        source = "own_kept" if t == "own" else f"{t}_all"
        con.execute(f"COPY (SELECT * FROM {source} WHERE {rule}) TO '{folder}/{t}_kept.parquet' (FORMAT parquet, COMPRESSION zstd)")
        assert con.execute(f"SELECT count(*) FROM read_parquet('{folder}/{t}_kept.parquet')").fetchone()[0] \
            == con.execute(f"SELECT count(*) FROM {source} WHERE {rule}").fetchone()[0]
    for f in old:
        f.unlink()
    if everything:
        (folder / "everything").touch()
    print("everything kept" if everything else "comments of other random accounts deleted", flush=True)


def _save(con, table: str, rows: list[dict], file: Path) -> None:
    columns = list(dict.fromkeys(k for r in rows for k in r))
    text = {"author", "label", "label before", "group"}
    con.execute(f"CREATE TABLE {table} AS SELECT " + ", ".join(f'unnest(?::{"VARCHAR" if c in text else "DOUBLE"}[]) AS "{c}"' for c in columns), [[r.get(c) for r in rows] for c in columns])
    con.execute(f"COPY {table} TO '{file}' (FORMAT parquet, COMPRESSION zstd)")


def conversations_labels() -> dict:
    from labelled_sets import load
    return load()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 10, "look" in sys.argv)
