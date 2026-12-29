"""
Old accounts that were silent and then wrote a lot: the usual picture of a bought account. Banned against random ones. Results: docs/27, section 11.
An account is old if it was made two years before the month, awake with 10 or more comments, and it woke up if it wrote nothing at all in three earlier months.
October and December 2025 are left out: their random sample is five times smaller and has no account numbers, so accounts would look silent that are not.

Usage: python scripts/woke_up.py
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from src.features.account_number import created      # noqa: E402

MONTHS = [f"2025-{k:02d}" for k in (6, 7, 8, 9, 11)]
con, seen, rng = duckdb.connect(), {}, np.random.default_rng(1)
con.execute("SET threads = 2; SET memory_limit = '3GB'")
for m in MONTHS:
    d = ROOT / "data" / "external" / f"stream_{m}"
    seen[m] = {a: r for a, *r in con.execute("""SELECT author, count(*), max(created_utc)::BIGINT, any_value(author_fullname), median(length(body)), hash(author) % 100 = 0
        FROM read_parquet(?) WHERE author NOT IN ('[deleted]', 'AutoModerator') GROUP BY 1""", [str(d / "own_kept.parquet")]).fetchall()}
    seen[m, "banned"] = {a for a, in con.execute("""SELECT author FROM read_parquet(?) WHERE "group" LIKE 'BotBouncer list, banned%'""", [str(d / "signals.parquet")]).fetchall()}
number = {a: r[2] for m in MONTHS for a, r in seen[m].items() if r[2]}
for i, m in enumerate(MONTHS[3:], 3):
    before = MONTHS[i - 3:i]
    for kind in ("random", "banned", "banned, only from the fixed 1 in 100 that every month keeps"):
        rows = []
        for a, (n, t, _, length, sample) in seen[m].items():
            if n < 10 or (kind != "random") != (a in seen[m, "banned"]) or (kind != "banned" and not sample):
                continue
            born = created(number.get(a))
            if born and (t - born) / 86400 >= 730:
                rows.append((not any(a in seen[b] for b in before), n, length >= 40))
        w, n, long = (np.array(v) for v in zip(*rows))
        q = [np.mean(rng.choice(w, len(w))) for _ in range(1000)]
        print(f"{m}, silent in {', '.join(before)}, {kind}: {len(w)} old accounts, woke up {w.mean():.1%} ({np.quantile(q, .025):.1%} to {np.quantile(q, .975):.1%}), their share of the comments of these accounts {n[w].sum() / n.sum():.1%}, among those with longer comments {w[long].mean():.1%}")
