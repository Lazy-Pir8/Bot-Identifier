"""
The detector on a month it has never seen. Results: docs/17.

Accounts that are in the learned model's data (either half) are left out. Shown: banned and random accounts,
with the limits before and after question 31, by length of comments, activity and language, and accounts of
other lists. Then the place as support (question 30), with the list of bot places made on October, half A.
Chance: 1,000 new draws of the accounts. The detector is not changed by this script.

Usage: python scripts/later_month_test.py FOLDER     a finished month
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_trees as T
from habits_language import COMMON
from place_support import places
from train_trees import A, OUT


def main(folder: Path) -> None:
    con = duckdb.connect()
    kept = str(folder / "own_kept.parquet")
    rx = r"\b(" + "|".join(COMMON) + r")\b"
    con.execute("CREATE TEMP TABLE used AS SELECT DISTINCT author FROM read_parquet(?)", [str(OUT)])
    con.execute("""CREATE TEMP TABLE place AS SELECT author, arg_max(subreddit, n) AS sub FROM
                   (SELECT author, subreddit, count(*) AS n FROM read_parquet(?) GROUP BY ALL) GROUP BY 1""", [kept])
    con.execute(f"""CREATE TEMP TABLE lang AS SELECT author, CASE WHEN w < 60 THEN '' WHEN e / w >= 0.2 THEN 'en' WHEN e / w < 0.1 THEN 'other' ELSE '' END AS lang FROM
                    (SELECT author, sum(len(regexp_extract_all(lower(left(body, 400)), '{rx}'))) AS e, sum(len(regexp_extract_all(lower(left(body, 400)), '\\pL+'))) AS w
                     FROM read_parquet(?) GROUP BY 1)""", [kept])
    t = con.execute("""SELECT s.author, s."group", s.label, coalesce(h."label before", s.label) AS before, h."model score" AS score, h."model bot" AS bot, h."model suspect" AS suspect,
                       h."median length" AS length, h."comments a day" AS day, h."only emoji or marks" AS emoji, coalesce(p.sub, '') AS sub, coalesce(l.lang, '') AS lang,
                       hash(s.author || 'y') % 5 = 0 AS fair, u.author IS NOT NULL AS used
                       FROM read_parquet(?) s LEFT JOIN read_parquet(?) h ON h.author = s.author LEFT JOIN place p ON p.author = s.author
                       LEFT JOIN lang l ON l.author = s.author LEFT JOIN used u ON u.author = s.author""",
                    [str(folder / "signals.parquet"), str(folder / "habits.parquet")]).fetchnumpy()
    s = lambda c: np.ma.filled(t[c], "").astype(str)
    f = lambda c: np.ma.filled(t[c].astype(float), np.nan)
    group, label, before, sub, lang = map(s, ("group", "label", "before", "sub", "lang"))
    score, length, day, emoji = map(f, ("score", "length", "day", "emoji"))
    fair, used = f("fair") == 1, f("used") == 1
    ban, rnd, new = group == "BotBouncer list, banned", group == "random", ~used
    bot, sus = label == "BOT", np.isin(label, ("BOT", "SUSPECT"))
    old = before == "BOT"
    model, sus_model = f("bot") == 1, f("suspect") == 1
    rng = np.random.default_rng(1)

    def pct(x, u) -> str:
        v = x[u]
        if not len(v):
            return "-"
        d = rng.binomial(len(v), v.mean(), 1000) / len(v)
        return f"{v.mean():6.2%} ({np.quantile(d, .025):.1%} to {np.quantile(d, .975):.1%}) of {len(v)}"

    print(f"{folder.name}: {len(group)} accounts, {used.sum()} of them in the model's data and left out below")
    for name, x in (("BOT, limits before question 31", old), ("BOT, limits now", bot), ("BOT or SUSPECT, now", sus), ("HUMAN", label == "HUMAN"), ("the learned model alone", model)):
        print(f"  {name:32s} banned {pct(x, ban & new)}   random {pct(x, rnd & new)}")
    has = ~np.isnan(score)
    from word_analysis import auc
    print(f"  distance from the account's own limit, AUC: {auc(score[ban & new & has], score[rnd & new & has]):.3f}, on the {has[(ban | rnd) & new].mean():.0%} with a score")
    print("\nCalled BOT now, by kind of account")
    for name, u in (("comments under 40 characters", length < 40), ("40 and over", length >= 40), ("no score (too few comments for the model)", ~has), ("12+ comments a day", day >= 12),
                    ("only emoji or marks, half or more", emoji >= .5)):
        print(f"  {name:42s} banned {pct(bot, ban & new & u)}   random {pct(bot, rnd & new & u)}")
    for name, u in (("mostly English", lang == "en"), ("other language", lang == "other")):
        print(f"  {name:42s} banned {pct(bot, ban & new & u)}   random (fair fifth) {pct(bot, rnd & new & u & fair)}")
    print("\nOther lists, called BOT / SUSPECT / HUMAN (not in the model's data)")
    for g in sorted(set(group)):
        u = (group == g) & new
        if u.sum() >= 5:
            print(f"  {g:28s} {u.sum():6d}   {bot[u].mean():6.1%} / {(label == 'SUSPECT')[u].mean():6.1%} / {(label == 'HUMAN')[u].mean():6.1%}")

    print("\nPlace as support, places from October half A. Random: the fair fifth only, places of the others are not kept")
    near = sus_model | (label == "SUSPECT")
    b, r = ban & new, rnd & new & fair
    print(f"  {'now':48s} banned {pct(bot, b)}   random {pct(bot, r)}")
    for times, least in ((5, 5), (10, 5), (20, 10)):
        hot = np.isin(sub, list(places(A, times, least)))
        for name, x in ((f"{times}x, {least}+: place alone (never used)", hot), (f"{times}x, {least}+: now, or place and over a SUSPECT limit", bot | hot & near)):
            print(f"  {name:48s} banned {pct(x, b)}   random {pct(x, r)}   more: {(x & ~bot & b).sum()} / {(x & ~bot & r).sum()}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
