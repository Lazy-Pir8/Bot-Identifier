"""
Trains the learned model on every finished month (table.parquet, build_months.py) and the bot lab. Results: docs/18.
Half A learns, half B tests. The limits come from half A, each account scored by trees that did not see it.

Usage: python scripts/train_months.py test       which data, which limits, which text rules are still needed, fair to whom?
       python scripts/train_months.py final      writes data/learned_model.json
"""
import hashlib
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from word_analysis import auc, half

MODEL = ROOT / "data" / "learned_model.json"
LAB_FILE = ROOT / "data" / "external" / "bot_lab" / "lab_table.parquet"
# Named one by one, so that an untouched month can never slip into the training by itself. More months: STUDY_MONTHS=2025-08,2025-09,...
MONTHS = tuple(sorted(os.environ.get("STUDY_MONTHS", "2025-10,2025-11,2025-12").split(",")))
FILES = [str(ROOT / "data" / "external" / f"stream_{m}" / "table.parquet") for m in MONTHS]
SETTINGS = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=60, l2_regularization=10.0, early_stopping=False, max_features=0.5)
BANNED_PER_RANDOM, LAB_WEIGHT = 2.7, 3.0      # weight of banned to random accounts, the same in every month
OLD_NAMES = {"hours at night, busiest 8 hours": "busiest 8 hours"}
EXTRA = ROOT / "data" / "external" / "account_extra.parquet"      # scripts/account_extra.py
CAP = float(os.environ.get("CAP", 2))      # how many times as often as everybody a group may be flagged by mistake
SCORES = ROOT / "data" / "external" / "train_scores.npz"
LIMITS = (0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.08, 0.10)


def lab_table() -> None:
    from lab_results import histories
    from src.features.habits import habits
    rows = [{"author": f"{w}_{n}", **habits(c)} for (w, n), c in histories().items() if w.startswith(("claude", "gemini"))]
    names = list(dict.fromkeys(k for r in rows for k in r))
    con = duckdb.connect()
    con.execute("CREATE TABLE f AS SELECT " + ", ".join(f'unnest(?::{"VARCHAR" if c == "author" else "DOUBLE"}[]) AS "{c}"' for c in names), [[r.get(c) for r in rows] for c in names])
    con.execute(f"COPY f TO '{LAB_FILE}' (FORMAT parquet)")


def load():
    t = duckdb.execute("SELECT * FROM read_parquet(?, union_by_name = true, filename = true)", [FILES]).fetchnumpy()
    lab = duckdb.execute("SELECT * FROM read_parquet(?)", [str(LAB_FILE)]).fetchnumpy()
    names = [c for c in lab if c not in ("author", "young accounts in its places", "short writers in its places")]      # the crowd added nothing (docs/18, section 12)
    f = lambda v: np.ma.filled(v.astype(float), np.nan)
    # A habit that was new when October was read is called "new: ..." there and not in later months. Both are the same column (docs/18, section 19)
    key = {}
    for c in [c for c in t if not c.startswith(("word:", "talk:", "rule:")) and c not in ("author", "sub", "label", "filename")]:
        name = OLD_NAMES.get(c.removeprefix("new: "), c.removeprefix("new: "))
        if name in key:
            t[key[name]] = np.where(np.isnan(f(t[key[name]])), f(t[c]), f(t[key[name]]))
        else:
            key[name] = c
    extra = {f"{a} {m}": v for a, m, *v in duckdb.execute("SELECT * FROM read_parquet(?)", [str(EXTRA)]).fetchall()}
    for j, c in enumerate(("account age", "young accounts in its places", "short writers in its places")):
        key[c] = c
        t[c] = np.array([np.nan if (v := extra.get(f"{a} {x.split('stream_')[1][:7]}", (None,) * 3)[j]) is None else v for a, x in zip(t["author"], t["filename"])], float)
    m = np.vstack([np.column_stack([f(t[key[c]]) for c in names]), np.column_stack([f(lab[c]) for c in names])])
    return t, names, m, len(lab["author"]), np.concatenate([np.asarray(t["author"]).astype(str), np.asarray(lab["author"]).astype(str)])


if not LAB_FILE.exists():
    lab_table()
t, NAMES, M, LABS, AUTHOR = load()
N = len(M) - LABS
pad = lambda v, x=False: np.concatenate([v, np.full(LABS, x)])
col = lambda c: np.ma.filled(t[c].astype(float), np.nan)
LAB = pad(np.zeros(N, bool), True)
BAN, RND = pad(col("banned") == 1), pad(col("banned") == 0)
A = pad(col("h") == 0)
B = ~A & ~LAB
MONTH = pad(np.array([f.split("stream_")[1][:7] for f in t["filename"]]), "lab")
SHORT = M[:, NAMES.index("median length")] < 40
BUSY = np.nan_to_num(M[:, NAMES.index("comments a day")]) >= 12
SUB = pad(np.ma.filled(t["sub"], "").astype(str), "")
ENGLISH = M[:, NAMES.index("English words")]
OTHER = ENGLISH < 0.15                      # nan (under 60 words) is not "other"
FEW = np.isnan(ENGLISH)
YOUNG = M[:, NAMES.index("account age")] < 180      # before lab bots get borrowed ages; unknown is not young
FOLD = np.array([int(hashlib.sha1(a.encode()).hexdigest(), 16) % 5 for a in AUTHOR])


# Not every source has these fields, and lab bots never do. "Missing" must not mean "bot": lab bots get the values of
# random accounts, and in training the fields are hidden for 3 in 10 accounts of every kind (docs/18, "A mistake")
OFTEN_MISSING = [NAMES.index(c) for c in ("in its own thread", "edited", "account age")]
_rng = np.random.default_rng(1)
M[np.ix_(LAB, OFTEN_MISSING)] = M[np.ix_(_rng.choice(np.flatnonzero(A & RND), LABS), OFTEN_MISSING)]
TRAIN = M.copy()
# The number is known when the account was also seen in a month read with numbers, which is rarer for banned accounts.
# So it is hidden for some accounts of the other group, until "missing" is equally common in both
_age = NAMES.index("account age")
_known = ~np.isnan(M[:, _age])
for _m in sorted(set(MONTH[:N])):       # in every month, or "missing" tells the month
    _least = min(_known[A & g & (MONTH == _m)].mean() for g in (BAN, RND))
    for _g in (BAN, RND):
        TRAIN[_g & (MONTH == _m) & (_rng.random(len(M)) > _least / _known[A & _g & (MONTH == _m)].mean()), _age] = np.nan
# Months differ in how many random accounts were kept. With equal weights for all of them, whatever tells the month would tell bot or not
WEIGHT = np.where(LAB, LAB_WEIGHT, 1.0)
for _m in sorted(set(MONTH[:N])):
    WEIGHT[RND & (MONTH == _m)] = (BAN & A & (MONTH == _m)).sum() / (RND & A & (MONTH == _m)).sum() / BANNED_PER_RANDOM
for _j in OFTEN_MISSING:
    TRAIN[_rng.random(len(M)) < 0.3, _j] = np.nan


def fit(use, cols=None, seed: int = 1):
    use = use | LAB
    x = TRAIN if cols is None else TRAIN[:, cols]
    return HistGradientBoostingClassifier(random_state=seed, **SETTINGS).fit(x[use], ~RND[use], sample_weight=WEIGHT[use])


def _fold(k: int):
    use = A & (BAN | RND)
    return k, fit(use & (FOLD != k)).decision_function(M[use & (FOLD == k)]) if k < 5 else fit(use).decision_function(M)


def scores():
    """(half A by trees that did not see the account, everybody by the final trees). Kept in a file, so that limits can be studied without training again"""
    mark = hashlib.sha1(np.nan_to_num(TRAIN, nan=-9e9).tobytes() + WEIGHT.tobytes() + repr(sorted(SETTINGS.items())).encode()).hexdigest()
    if SCORES.exists() and str((kept := np.load(SCORES))["mark"]) == mark:
        return kept["inside"], kept["final"]
    inside, use = np.full(len(M), np.nan), A & (BAN | RND)
    with ProcessPoolExecutor(6) as pool:
        for k, s in pool.map(_fold, range(6)):
            if k < 5:
                inside[use & (FOLD == k)] = s
            else:
                final = s
    np.savez(SCORES, inside=inside, final=final, mark=mark)
    return inside, final


def _limit(x, w, q: float) -> float:
    """a share q of the weight is over it"""
    o = np.argsort(-x)
    return float(x[o][min(np.searchsorted(np.cumsum(w[o]), q * w.sum()), len(o) - 1)])


def limits(inside, q: float) -> dict[str, float]:
    """One limit, over which a share q of the random accounts of half A are, every month with the same weight. Groups that would be flagged
    more than CAP times as often as that get a stricter one (question 32, docs/18, section 20)"""
    r = A & RND
    w = np.zeros(len(M))
    for m in sorted(set(MONTH[:N])):
        w[r & (MONTH == m)] = 1 / (r & (MONTH == m)).sum()
    extra = {"short": (SHORT, 0.0), "busy": (BUSY, 0.0), "young": (YOUNG, 0.0), "other language": (OTHER, 0.0), "few words": (FEW, 0.0)}
    for _ in range(40):         # an account can be in several groups, so the limits are fitted in turns
        base = _limit((inside - sum(v * g for g, v in extra.values()))[r], w[r], q)
        for name, (g, v) in extra.items():
            rest = base + sum(x * h for k, (h, x) in extra.items() if k != name)
            u = r & g
            extra[name] = (g, max(0.0, _limit((inside - rest)[u], w[u], CAP * q)) if u.sum() >= 50 else 0.0)
    return {"others": base, **{k: v for k, (_, v) in extra.items()}, "short": base + extra["short"][1]}


def over(s, v: dict[str, float]) -> np.ndarray:
    return s > np.where(SHORT, v["short"], v["others"]) + v["busy"] * BUSY + v["other language"] * OTHER + v["young"] * YOUNG + v["few words"] * FEW


def places(use, times: float, least: int) -> set[str]:
    """Subreddits where many more banned than random accounts write most. No profile pages: those are names of people"""
    b, r = Counter(SUB[BAN & use]), Counter(SUB[RND & use])
    base = (RND & use).sum() / (BAN & use).sum()
    return {s for s, n in b.items() if s and not s.lower().startswith("u_") and n >= least and n * base / (r[s] + 1) >= times}


def rules() -> dict[str, np.ndarray]:
    r = lambda c: pad(np.nan_to_num(col(c)))
    second = (r("rule: links") >= .8) | (r("rule: spread") <= .45) | (r("time: circadian_score") >= .25)
    return {"resemblance and a second sign": (r("rule: resemblance") >= .65) & second, "even length": r("rule: even length") > 0, "agreeable and even": r("rule: agreeable") > 0,
            "plain and even": r("rule: plain") > 0, "never answers": r("rule: never answers") > 0}


def test() -> None:
    print({m: (int((BAN & (MONTH == m)).sum()), int((RND & (MONTH == m)).sum())) for m in sorted(set(MONTH[:N]))}, "(banned, random);", LABS, "lab bots;", len(NAMES), "habits")
    inside, s = scores()
    before = pad(np.asarray(t["label"]).astype(str) == "BOT")
    rate = lambda f, u: f"{f[u].mean():6.1%}"
    print(f"AUC, half B: {auc(s[BAN & B], s[RND & B]):.3f}")
    print("\nThe model alone, half B: banned / random, both months, then each month")
    for q in LIMITS:
        f = over(s, limits(inside, q))
        print(f"  {q:5.1%}: {rate(f, BAN & B)} / {f[RND & B].mean():5.2%}   " + "   ".join(f"{m} {rate(f, BAN & B & (MONTH == m))} / {f[RND & B & (MONTH == m)].mean():5.2%}" for m in sorted(set(MONTH[:N]))))
    print("\nText rules on top of the model at 3%, all accounts of half B not flagged by it: more banned / more random, by language (English, other, under 60 words)")
    model = over(s, limits(inside, 0.03))
    groups = {"all": B, "English": B & ~OTHER & ~FEW, "other": B & OTHER, "few words": B & FEW}
    for name, f in rules().items():
        x = f & ~model
        print(f"  {name:32s} " + "   ".join(f"{g}: {(x & BAN & u).sum():4d} ({x[BAN & u].mean():.1%}) / {(x & RND & u).sum():2d} ({x[RND & u].mean():.2%})" for g, u in groups.items()))
    print("\nWho is flagged, half B: detector as it was (its data included October half A) / new model alone / model or text rules. Random, then banned")
    either = model | np.any(list(rules().values()), axis=0)
    for g, u in {**groups, "short comments": B & SHORT, "12+ comments a day": B & BUSY, "account under 180 days": B & YOUNG, "10 to 14 comments": B & (np.concatenate([col("rule: usable"), np.full(LABS, 99)]) < 15),
                 "only emoji, half or more": B & (M[:, NAMES.index("only emoji or marks")] >= .5)}.items():
        print(f"  {g:26s} random {(u & RND).sum():5d}: " + " / ".join(rate(f, u & RND) for f in (before, model, either)) + f"    banned {(u & BAN).sum():6d}: " + " / ".join(rate(f, u & BAN) for f in (before, model, either)))


def final() -> None:
    inside, s = scores()
    model = fit(A & (BAN | RND))
    lims = {str(q): limits(inside, q) for q in LIMITS}
    trees = [[[int(n["feature_idx"]), float(n["num_threshold"]), int(n["missing_go_to_left"]), int(n["left"]), int(n["right"])]
              if not n["is_leaf"] else [-1, float(n["value"])] for n in p.nodes] for (p,) in model._predictors]
    months = ", ".join(sorted(set(MONTH[:N])))
    MODEL.write_text(json.dumps({"trained_on": f"{months}, half A: accounts banned by BotBouncer against random accounts, and the bot lab (docs/18)", "habits": NAMES,
                                 "start": float(model._baseline_prediction.ravel()[0]), "places": sorted(places(A, 5, 5)), "typical": [float(np.nanmedian(M[RND & A, j])) for j in range(len(NAMES))],
                                 "limits": {q: {k: round(x, 4) for k, x in v.items()} for q, v in lims.items()}, "trees": trees}, separators=(",", ":")))
    print(len(places(A, 5, 5)), "bot places;", len(trees), "trees,", MODEL.stat().st_size // 1000, "kB;", {q: lims[q] for q in ("0.03", "0.05")})


if __name__ == "__main__":
    if sys.argv[1:] not in (["test"], ["final"]):
        sys.exit(__doc__)
    globals()[sys.argv[1]]()
