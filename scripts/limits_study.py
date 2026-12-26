"""
How loose may the learned model be? One limit for BOT and one for SUSPECT (question 31). Results: docs/17.

The rule, fixed before looking: a looser step is worth it for BOT when it finds at least 5 more banned accounts
in 100 for each further random account in 100, and for SUSPECT at least 2. Chosen on half A, with scores of
trees that did not see the account. Checked on half B, on labelled people, by language, and on the bot lab.

Two ways to set a limit: the same share of random accounts among short writers and others ("shares"), or one
score for all ("one score"). Accounts with 12 or more comments a day are stricter in both.

Usage: python scripts/limits_study.py FOLDER     a finished month
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_trees as T
from train_trees import A, B, BAN, BUSY, CHOSEN, GROUP, OLD, RND, SHORT

STEPS = (0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.15, 0.20)


def main(folder: Path) -> None:
    real = A & (BAN | RND)
    inside, score = T.honest(CHOSEN, 3.0), T.fit(real, CHOSEN, 3.0).decision_function(T.M)

    def limit(q: float, way: str, use=None) -> np.ndarray:
        r = (A & RND) if use is None else use
        base = np.where(SHORT, *(np.quantile(inside[r & p], 1 - q) for p in (SHORT, ~SHORT))) if way == "shares" else np.full(len(score), np.quantile(inside[r], 1 - q))
        return base + BUSY * max(0.0, np.quantile((inside - base)[r & BUSY], 1 - q))

    for way in ("shares", "one score"):
        print(f"\nLimits by {way}: model or text rules. Gain = more banned / more random, from the row above")
        print("  limit    half A: banned  random  gain    half B: banned  random  gain   B short: banned random   B others: banned random")
        last = None
        for q in STEPS:
            fa, fb = (inside > limit(q, way)) | OLD, (score > limit(q, way)) | OLD
            row = [fa[BAN & A].mean(), fa[RND & A].mean(), fb[BAN & B].mean(), fb[RND & B].mean()]
            gain = ["", ""] if last is None else [f"{(row[k] - last[k]) / max(row[k + 1] - last[k + 1], 1e-9):.1f}" for k in (0, 2)]
            print(f"  {q:5.1%}           {row[0]:6.1%}  {row[1]:6.2%} {gain[0]:>5s}            {row[2]:6.1%}  {row[3]:6.2%} {gain[1]:>5s}           "
                  + "          ".join(f"{fb[BAN & B & p].mean():6.1%} {fb[RND & B & p].mean():6.2%}" for p in (SHORT, ~SHORT)))
            last = row

    print("\nHow much the choice moves by chance: 200 new draws of half A for the limits, tested on half B (shares)")
    rng, ia, = np.random.default_rng(1), np.flatnonzero(A & RND)
    for q in (0.01, 0.02, 0.03, 0.05):
        got = []
        for _ in range(200):
            d = rng.choice(ia, len(ia))
            base = np.where(SHORT, *(np.quantile(inside[d[p[d]]], 1 - q) for p in (SHORT, ~SHORT)))
            busy = d[BUSY[d]]
            f = (score > base + BUSY * max(0.0, np.quantile((inside - base)[busy], 1 - q))) | OLD
            got.append((f[BAN & B].mean(), f[RND & B].mean()))
        lo, hi = np.quantile(got, (0.025, 0.975), axis=0)
        print(f"  {q:.0%}: banned {lo[0]:.1%} to {hi[0]:.1%}, random {lo[1]:.2%} to {hi[1]:.2%}")

    print("\nWho is over the limit (model alone, half B for banned and random): shares / one score")
    sig = dict(duckdb.execute("SELECT author, label FROM read_parquet(?)", [str(folder / "signals.parquet")]).fetchall())
    label = np.array([sig.get(a, "") for a in T.AUTHOR])
    kept = str(folder / "own_kept.parquet")
    from habits_language import english
    lang = english(folder.name)
    fair = {a for a, in duckdb.execute("SELECT DISTINCT author FROM read_parquet(?) WHERE hash(author || 'y') % 5 = 0", [kept]).fetchall()}
    fair = np.array([a in fair for a in T.AUTHOR]) & RND & B
    lang = np.array([lang.get(a, "") for a in T.AUTHOR])
    who = {"banned": BAN & B, "random": RND & B, "random, 12+ comments a day": RND & B & BUSY, "random, mostly English": fair & (lang == "en"), "random, other language": fair & (lang == "other"),
           "random the detector calls HUMAN": RND & B & (label == "HUMAN"), **{g: GROUP == g for g in sorted(set(GROUP)) if "HUMAN" in g or "BOT" in g}, "lab claude (in training)": GROUP == "lab claude"}
    show = (0.01, 0.02, 0.03, 0.05, 0.10)
    print(" " * 34 + "      n   " + "".join(f"{q:>15.0%}" for q in show))
    for name, u in who.items():
        print(f"  {name:32s} {u.sum():6d}   " + "".join(f"{(score > limit(q, 'shares'))[u].mean():7.1%}/{(score > limit(q, 'one score'))[u].mean():6.1%} " for q in show))

    whole = label != ""
    print(f"\nThe whole detector, half B ({(BAN & B & whole).sum()} banned, {(RND & B & whole).sum()} random): BOT if it says so now, or the model is over the limit")
    for way in ("shares", "one score"):
        for q in show:
            f = (label == "BOT") | (score > limit(q, way))
            print(f"  {way:10s} {q:4.0%}: banned {f[BAN & B & whole].mean():.1%}, random {f[RND & B & whole].mean():.2%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
