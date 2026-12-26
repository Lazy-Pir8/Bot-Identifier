"""
Two questions after later_month_test.py. Results: docs/17.
1. Place as support as first tested on October: with the 10% limit of the learned model.
2. Who flags people of other languages: the learned model or the text rules? Random accounts, fair fifth.

Usage: python scripts/later_month_more.py FOLDER     a finished month
"""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_trees as T
from habits_language import COMMON
from place_support import places
from train_trees import A, BUSY, CHOSEN, OUT, RND, SHORT


def main(folder: Path) -> None:
    kept, rx = str(folder / "own_kept.parquet"), r"\b(" + "|".join(COMMON) + r")\b"
    rows = duckdb.execute(f"""WITH p AS (SELECT author, arg_max(subreddit, n) AS sub FROM (SELECT author, subreddit, count(*) AS n FROM read_parquet($k) GROUP BY ALL) GROUP BY 1),
        l AS (SELECT author, sum(len(regexp_extract_all(lower(left(body, 400)), '{rx}'))) AS e, sum(len(regexp_extract_all(lower(left(body, 400)), '\\pL+'))) AS w FROM read_parquet($k) GROUP BY 1)
        SELECT s."group" = 'random', s.label = 'BOT', h."model score", h."median length", h."comments a day", coalesce(h."model bot", 0) = 1, p.sub,
               CASE WHEN w < 60 THEN '' WHEN e / w >= 0.2 THEN 'en' WHEN e / w < 0.1 THEN 'other' ELSE '' END
        FROM read_parquet($s) s LEFT JOIN read_parquet($h) h ON h.author = s.author JOIN p ON p.author = s.author JOIN l ON l.author = s.author
        WHERE s.author NOT IN (SELECT author FROM read_parquet($u)) AND (s."group" = 'BotBouncer list, banned' OR s."group" = 'random' AND hash(s.author || 'y') % 5 = 0)""",
        {"k": kept, "s": str(folder / "signals.parquet"), "h": str(folder / "habits.parquet"), "u": str(OUT)}).fetchall()
    rnd, bot, score, length, day, model, sub, lang = (np.array(c) for c in zip(*[(a, b, *(np.nan if v is None else v for v in (c, d, e)), f, g, x) for a, b, c, d, e, f, g, x in rows]))
    busy, short, has = np.nan_to_num(day) >= 12, length < 40, ~np.isnan(score)
    lim = json.loads(T.MODEL.read_text())["limits"]["0.03"]
    raw = score + np.where(short, lim["short"], lim["others"]) + busy * lim["busy"]
    inside = T.honest(CHOSEN, 3.0)
    print("Place as support (banned / random, more accounts called BOT)")
    print(f"  now: {bot[~rnd].mean():.2%} of {(~rnd).sum()} / {bot[rnd].mean():.2%} of {rnd.sum()}")
    for q in (0.05, 0.10):
        lo, hi = (np.quantile(inside[A & RND & p], 1 - q) for p in (SHORT, ~SHORT))
        extra = max(0.0, np.quantile((inside - np.where(SHORT, lo, hi))[A & RND & BUSY], 1 - q))
        near = has & (np.nan_to_num(raw, nan=-99) > np.where(short, lo, hi) + busy * extra)
        for times, least in ((5, 5), (10, 5)):
            x = bot | near & np.isin(sub, list(places(A, times, least)))
            print(f"  {times:2d}x, {least}+, model over the {q:.0%} limit: {x[~rnd].mean():.2%} / {x[rnd].mean():.2%}   more: {(x & ~bot & ~rnd).sum()} / {(x & ~bot & rnd).sum()}")
        x = bot | near
        print(f"  no place, model over the {q:.0%} limit: {x[~rnd].mean():.2%} / {x[rnd].mean():.2%}   more: {(x & ~bot & ~rnd).sum()} / {(x & ~bot & rnd).sum()}")
    print("\nRandom accounts called BOT, by language")
    for l, name in (("en", "mostly English"), ("other", "other language"), ("", "mixed, or under 60 words")):
        u = rnd & (lang == l)
        print(f"  {name:26s} {u.sum():5d}   BOT {(bot & u).sum():3d} ({bot[u].mean():.1%})   by the model {(model & bot & u).sum():3d}   only by the rules {(~model & bot & u).sum():3d}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
