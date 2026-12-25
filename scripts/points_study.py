"""
Questions about the points model. Results: docs/17.

  data    does more data help? Trained on a part of half A, tested on half B
  lab     do our own bots help? Lab bots added to the training, one kind of bot left out each time
  groups  whom does it flag wrongly? Random accounts of half B by place and language
  trees   is a more complex model better? Needs scikit-learn

Usage: python scripts/points_study.py data|lab|groups|trees
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from points_model import COLUMNS, OUT, fit, ranges, table
from word_analysis import auc

t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(OUT)]).fetchnumpy()
NAMES = [c for c in t if c not in COLUMNS]
M = np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in NAMES])
GROUP, H, OLD = np.asarray(t["set"]).astype(str), np.asarray(t["h"]), np.asarray(t["old_rules"]) == 1
AUTHOR, SUB = np.asarray(t["author"]).astype(str), np.asarray(t["sub"]).astype(str)
SHORT = M[:, NAMES.index("median length")] < 40
BAN, RND = GROUP == "banned", GROUP == "random"
A, B = H == 0, H == 1


def train(bots, people, times=None):
    """Points for every account, minus the limit that flags 1% of the training people"""
    s = np.zeros(len(M))
    for part in (SHORT, ~SHORT):
        use = np.flatnonzero(part & (bots | people))
        if times is not None:
            use = np.repeat(use, times[use])
        e = [ranges(M[use, j]) for j in range(M.shape[1])]
        w = fit(table(M[use], e), bots[use].astype(float))
        s[part] = w[0] + table(M[part], e) @ w[1:]
        s[part] -= np.quantile(s[part & people], 0.99)
    return s


def line(s) -> str:
    return (f"banned B: short {(s[BAN & B & SHORT] > 0).mean():.1%}, others {(s[BAN & B & ~SHORT] > 0).mean():.1%}, all {(s[BAN & B] > 0).mean():.1%}; "
            f"random B {(s[RND & B] > 0).mean():.1%}; AUC {auc(s[BAN & B & SHORT], s[RND & B & SHORT]):.3f} / {auc(s[BAN & B & ~SHORT], s[RND & B & ~SHORT]):.3f}")


def data() -> None:
    for part in (0.03, 0.1, 0.3, 1.0):
        got = []
        for seed in range(1 if part == 1 else 4):
            pick = np.random.default_rng(seed).random(len(M)) < part
            s = train(BAN & A & pick, RND & A & pick)
            cut = {p: np.quantile(s[RND & B & q], 0.98) for p, q in ((0, SHORT), (1, ~SHORT))}
            got.append((np.where(SHORT, s > cut[0], s > cut[1])[BAN & B].mean(), auc(s[BAN & B & SHORT], s[RND & B & SHORT]), auc(s[BAN & B & ~SHORT], s[RND & B & ~SHORT])))
        x = np.mean(got, 0)
        print(f"  {part:4.0%} of half A, {int((BAN & A).sum() * part):5d} banned accounts: banned B found when exactly 2% of random B are flagged {x[0]:.1%}, AUC short {x[1]:.3f}, others {x[2]:.3f}", flush=True)


def lab() -> None:
    claude, gemini = GROUP == "lab claude", GROUP == "lab gemini"
    kind = np.array([a.rsplit("_", 1)[0] if c else "" for a, c in zip(AUTHOR, claude)])
    print("  without lab bots:", line(s := train(BAN & A, RND & A)), f"; Claude {(s[claude] > 0).sum()}/64, Gemini {(s[gemini] > 0).sum()}/40")
    for times in (5, 20):
        n = np.where(claude | gemini, times, 1)
        s = train(BAN & A | claude | gemini, RND & A, n)
        out = 0
        for k in sorted(set(kind[claude])):
            out += (train(BAN & A | (claude & (kind != k)), RND & A, n)[kind == k] > 0).sum()
        g = train(BAN & A | claude, RND & A, n)
        print(f"  each lab bot {times} times:", line(s), f"; Claude kinds never seen {out}/64, Gemini when only Claude was added {(g[gemini] > 0).sum()}/40", flush=True)


def groups() -> None:
    from habits_language import english
    s = train(BAN & A, RND & A)
    e = english()
    lang = np.array([e.get(a, "") for a in AUTHOR])
    adult = np.array([bool(ADULT.search(x)) for x in SUB])
    for name, g in (("adult main subreddit", adult), ("other main subreddit", ~adult), ("mostly English", lang == "en"), ("mostly another language", lang == "other")):
        u = g & B
        print(f"  {name:26s} random {(RND & u).sum():6d}: points {(s[RND & u] > 0).mean():.1%}, rules in force {OLD[RND & u].mean():.1%};   banned {(BAN & u).sum():5d}: {(s[BAN & u] > 0).mean():.1%}, {OLD[BAN & u].mean():.1%}")


def trees() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier as G
    s = np.zeros(len(M))
    use = A & (BAN | RND)
    for seed in range(3):
        s += G(max_iter=300, learning_rate=0.05, min_samples_leaf=40, l2_regularization=5, random_state=seed).fit(M[use], BAN[use]).predict_proba(M)[:, 1]
    p = train(BAN & A, RND & A)
    for name, x in (("trees", s), ("points", p)):
        for part, q in (("short", SHORT), ("others", ~SHORT)):
            cut = [np.quantile(x[RND & B & q], 1 - y) for y in (.01, .02, .05)]
            print(f"  {name:7s} {part:7s} AUC {auc(x[BAN & B & q], x[RND & B & q]):.3f}, banned B at exactly 1/2/5% of random B: " + " / ".join(f"{(x[BAN & B & q] > c).mean():.1%}" for c in cut), flush=True)


if __name__ == "__main__":
    import re
    ADULT = re.compile(r"nsfw|gonewild|gw\b|sex|nude|porn|slut|boob|tits|ass\b|cock|dick|horny|onlyfans|milf|goon|hookup|kink|fetish|xxx|naked|hot|babe|fans|hoes|thick|bbw|r4r|dirty|cum", re.I)
    if sys.argv[1:] and sys.argv[1] in ("data", "lab", "groups", "trees"):
        globals()[sys.argv[1]]()
    else:
        sys.exit(__doc__)
