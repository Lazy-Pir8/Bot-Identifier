"""
The learned model of the detector: many small decision trees over src/features/habits.py. Results: docs/17.
Needs scikit-learn, only for training. The detector itself reads the finished trees from data/learned_model.json.

Settings are compared inside half A only (five parts, each scored by trees that did not see it).
The limits come from the same scores. Half B and the labelled sets are only for the final test.

Usage: python scripts/train_trees.py compare      settings, on half A
       python scripts/train_trees.py final        train on half A, test on half B, write data/learned_model.json
       python scripts/train_trees.py study        more data? own bots? unfair to anyone? Tested on half B
"""
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from points_model import COLUMNS, OUT
from word_analysis import auc

MODEL = ROOT / "data" / "learned_model.json"
t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(OUT)]).fetchnumpy()
NAMES = [c for c in t if c not in COLUMNS]
M = np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in NAMES])
GROUP, H, OLD = np.asarray(t["set"]).astype(str), np.asarray(t["h"]), np.asarray(t["old_rules"]) == 1
AUTHOR = np.asarray(t["author"]).astype(str)
SHORT = M[:, NAMES.index("median length")] < 40
BUSY = np.nan_to_num(M[:, NAMES.index("comments a day")]) >= 12     # flagged wrongly too often with the common limit
BAN, RND = GROUP == "banned", GROUP == "random"
A, B = H == 0, H == 1
LAB = np.char.startswith(GROUP, "lab c") | np.char.startswith(GROUP, "lab g")
FOLD = np.array([int(hashlib.sha1(a.encode()).hexdigest(), 16) % 5 for a in AUTHOR])
CHOSEN = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=60, l2_regularization=10.0)


def fit(use, settings: dict, lab_weight: float = 0.0, columns=None):
    use = use | (LAB if lab_weight else False)
    weight = np.where(LAB, lab_weight, 1.0)
    model = HistGradientBoostingClassifier(early_stopping=False, random_state=1, max_features=0.5, **settings)
    x = M if columns is None else M[:, columns]
    return model.fit(x[use], (BAN | LAB)[use], sample_weight=weight[use])


def honest(settings: dict, lab_weight: float = 0.0, columns=None) -> np.ndarray:
    """Scores for half A, each account scored by trees that did not see it"""
    s, own = np.full(len(M), np.nan), A & (BAN | RND)
    x = M if columns is None else M[:, columns]
    for k in range(5):
        s[own & (FOLD == k)] = fit(own & (FOLD != k), settings, lab_weight, columns).decision_function(x[own & (FOLD == k)])
    return s


def _compare(item) -> str:
    name, settings, lab, drop = item
    cols = [j for j, c in enumerate(NAMES) if not any(d in c for d in drop)] if drop else None
    s = honest({**CHOSEN, **settings}, lab, cols)
    out = []
    for q, part in (("short", SHORT), ("others", ~SHORT)):
        b, r = s[A & BAN & part], s[A & RND & part]
        out.append(f"{q}: AUC {auc(b, r):.3f}, " + " / ".join(f"{(b > np.quantile(r, 1 - y)).mean():.1%}" for y in (.005, .01, .02)))
    return f"{name:34s} " + "   ".join(out)


def compare() -> None:
    tests = [("chosen", {}, 0, ()), ("4 leaves", dict(max_leaf_nodes=4), 0, ()), ("8 leaves", dict(max_leaf_nodes=8), 0, ()), ("31 leaves", dict(max_leaf_nodes=31), 0, ()),
             ("150 trees", dict(max_iter=150), 0, ()), ("600 trees", dict(max_iter=600), 0, ()), ("lab bots, weight 3", {}, 3, ()), ("lab bots, weight 10", {}, 10, ()),
             ("without speed", {}, 0, ("gap", "session", "a day")), ("without place", {}, 0, ("subreddit", "posts")), ("without length", {}, 0, ("length", "characters", "longest"))]
    print("Inside half A: banned found at exactly 0.5% / 1% / 2% of random accounts")
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(_compare, tests):
            print("  " + r, flush=True)


def final() -> None:
    lab_weight = 3.0
    inside = honest(CHOSEN, lab_weight)
    model = fit(A & (BAN | RND), CHOSEN, lab_weight)
    s = model.decision_function(M)
    limits = {str(q): [float(np.quantile(inside[A & RND & p], 1 - q)) for p in (SHORT, ~SHORT)] for q in (0.0025, 0.005, 0.01, 0.02, 0.03, 0.05)}
    for q, v in limits.items():
        u = A & RND & BUSY
        v.append(max(0.0, float(np.quantile((inside - np.where(SHORT, v[0], v[1]))[u], 1 - float(q)))))
    for q, (lo, hi, busy) in limits.items():
        flag = s > np.where(SHORT, lo, hi) + busy * BUSY
        print(f"\nlimit {float(q):.2%} of half A: trees / rules in force / either")
        for g in ["banned", "random", *sorted(set(GROUP) - {"banned", "random"})]:
            u = (GROUP == g) & (B if g in ("banned", "random") else True)
            print(f"  {g:24s} {u.sum():6d}   {flag[u].mean():6.1%}   {OLD[u].mean():6.1%}   {(flag | OLD)[u].mean():6.1%}")
        if q == "0.03":
            for name, p in (("short", SHORT), ("others", ~SHORT)):
                print(f"  half B, {name}: banned {flag[BAN & B & p].mean():.1%}, random {flag[RND & B & p].mean():.1%}, AUC {auc(s[BAN & B & p], s[RND & B & p]):.3f}")
    trees = []
    for (p,) in model._predictors:
        trees.append([[int(n["feature_idx"]), round(float(n["num_threshold"]), 6), int(n["missing_go_to_left"]), int(n["left"]), int(n["right"])]
                      if not n["is_leaf"] else [-1, round(float(n["value"]), 5)] for n in p.nodes])
    MODEL.write_text(json.dumps({"trained_on": "October 2025, half A: accounts banned by BotBouncer against random accounts, and the bot lab (docs/17)",
                                 "habits": NAMES, "start": float(model._baseline_prediction.ravel()[0]),
                                 "typical": [float(np.nanmedian(M[RND & A, j])) for j in range(len(NAMES))],
                                 "limits": {q: {"short": round(v[0], 4), "others": round(v[1], 4), "busy": round(v[2], 4)} for q, v in limits.items()}, "trees": trees}, separators=(",", ":")))
    print(f"\n{len(trees)} trees, {MODEL.stat().st_size / 1e3:.0f} kB")


def _limit(inside: np.ndarray) -> np.ndarray:
    """The limit in force for each account: 1% of random accounts of half A, stricter for busy ones"""
    base = np.where(SHORT, *(np.quantile(inside[A & RND & p], 0.99) for p in (SHORT, ~SHORT)))
    return base + BUSY * max(0.0, np.quantile((inside - base)[A & RND & BUSY], 0.99))


def _study(item) -> str:
    what, value = item
    own = A & (BAN | RND)
    kinds = np.array([a.rsplit("_", 1)[0] for a in AUTHOR])
    claude, gemini = GROUP == "lab claude", GROUP == "lab gemini"
    at = lambda s: " / ".join(f"{(s[BAN & B & p] > np.quantile(s[RND & B & p], 0.98)).mean():.1%}" for p in (SHORT, ~SHORT))
    if what == "data":
        got = [fit(own & (np.random.default_rng(seed).random(len(M)) < value), CHOSEN).decision_function(M) for seed in range(1 if value == 1 else 3)]
        every = np.mean([np.where(SHORT, s > np.quantile(s[RND & B & SHORT], 0.98), s > np.quantile(s[RND & B & ~SHORT], 0.98))[BAN & B].mean() for s in got])
        return f"data: {value:4.0%} of half A ({int((BAN & A).sum() * value)} banned): {every:.1%} of banned B at 2% of random B"
    if what == "lab":
        inside = honest(CHOSEN, value)
        limit = _limit(inside)
        seen = 0
        weight = np.where(LAB, value, 1.0)
        def part(bots):
            use = own | bots
            return HistGradientBoostingClassifier(early_stopping=False, random_state=1, max_features=0.5, **CHOSEN).fit(M[use], (BAN | LAB)[use], sample_weight=weight[use]).decision_function(M)
        none = np.zeros(len(M), bool)
        if value:
            groups = sorted(set(kinds[claude]))
            for g in range(0, len(groups), 4):        # four kinds left out at a time
                out = np.isin(kinds, groups[g:g + 4]) & claude
                seen += (part((claude & ~out) | gemini) > limit)[out].sum()
            other = (part(claude) > limit)[gemini].sum()
        else:
            s = part(none)
            seen, other = (s > limit)[claude].sum(), (s > limit)[gemini].sum()
        s = part(LAB if value else none)
        return f"lab: weight {value}: Claude kinds never seen {seen}/64, Gemini never seen {other}/40; banned B {(s > limit)[BAN & B].mean():.1%}, random B {(s > limit)[RND & B].mean():.1%}"
    from habits_language import english
    import re
    e, main = english(), dict(duckdb.execute("SELECT author, sub FROM read_parquet(?)", [str(OUT)]).fetchall())
    adult = re.compile(r"nsfw|gonewild|gw\b|sex|nude|porn|slut|boob|tits|ass\b|cock|dick|horny|onlyfans|milf|goon|hookup|kink|fetish|xxx|naked|hot|babe|fans|hoes|thick|bbw|r4r|dirty|cum", re.I)
    lang, ad = np.array([e.get(a, "") for a in AUTHOR]), np.array([bool(adult.search(main.get(a) or "")) for a in AUTHOR])
    inside, s = honest(CHOSEN, 3.0), fit(own, CHOSEN, 3.0).decision_function(M)
    flag = s > _limit(inside)
    return "\n".join(f"groups: {n:24s} random {(RND & B & g).sum():6d}: trees {flag[RND & B & g].mean():.1%}, old rules {OLD[RND & B & g].mean():.1%}; banned {(BAN & B & g).sum():5d}: {flag[BAN & B & g].mean():.1%}, {OLD[BAN & B & g].mean():.1%}"
                     for n, g in (("adult main subreddit", ad), ("other main subreddit", ~ad), ("mostly English", lang == "en"), ("mostly another language", lang == "other")))


def study() -> None:
    with ProcessPoolExecutor(4) as pool:
        for r in pool.map(_study, [("lab", 0.0), ("lab", 3.0), ("lab", 10.0), ("groups", 0), ("data", 0.03), ("data", 0.1), ("data", 0.3), ("data", 1)]):
            print(r, flush=True)


if __name__ == "__main__":
    if sys.argv[1:] in (["compare"], ["final"], ["study"]):
        globals()[sys.argv[1]]()
    else:
        sys.exit(__doc__)
