"""
Builds the next detector and freezes it, then examines the frozen file on a month it has never seen. Plan: docs/22, section 17. Results: section 18.
  now      the trees as in the frozen detector: October to December, lab bots of rounds 1 to 3 with weight 3 (only to compare)
  habits   the same 64 habits (without account age), all study months, twins, lab bots of rounds 1 to 5 with weight 12. May only say SUSPECT
  book     habits + the same hand + the phrase book. Says BOT
The partner rule comes beside it (scripts/style_partner.py). The exam learns nothing: it only loads the file, and prints its fingerprint.

Usage: STUDY_MONTHS=2025-08,2025-09,2025-10,2025-11,2025-12 python scripts/build_next.py build FOLDER NAME     writes FOLDER/NAME.joblib
       python scripts/build_next.py exam FOLDER NAME MONTH                    after scripts/writing_style.py all, with that month in STUDY_MONTHS
       python scripts/build_next.py lab FOLDER NAME ROUND                    a round of the bot lab it did not learn from
The file holds writing styles of real accounts: never published.
"""
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "4")

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from next_detector import TWINS, half, lab_accounts
from src.models.learned import SHORT
from stack_book import NEVER_TRAIN, words

SEEDS, LAB_WEIGHT, OLD = (1, 2, 3), 12, ("2025-10", "2025-11", "2025-12")


def known_styles(style, y, may, who, most=5000) -> list:
    """[(styles, names) of known banned accounts, the same for random ones], chosen as in same_hand.near"""
    rng = np.random.default_rng(4)
    n = min(most, int((may & y).sum()), int((may & ~y).sum()))
    return [(style[i].astype(np.float32), who[i]) for i in (np.sort(rng.choice(np.flatnonzero(u), n, replace=False)) for u in (may & y, may & ~y))]


def closeness(style, who, known) -> np.ndarray:
    """six habits: nearest and mean of the 10 nearest banned ones, the same for random ones, the differences. Nobody is compared with himself"""
    out = []
    for v, names in known:
        part = []
        for j in range(0, len(style), 2000):
            s = style[j:j + 2000].astype(np.float32) @ v.T
            s[who[j:j + 2000, None] == names[None]] = -1
            top = -np.partition(-s, 9, axis=1)[:, :10]
            part.append(np.column_stack([top.max(1), top.mean(1)]))
        out.append(np.vstack(part))
    return np.hstack([*out, out[0] - out[1]])


def learn_book(x, y, w, use) -> tuple:
    cols = np.flatnonzero(np.asarray((x[use] > 0).sum(axis=0)).ravel() >= 5)
    part = x[use][:, cols]
    count = TfidfTransformer(sublinear_tf=True).fit(part)
    return cols, count, LogisticRegression(alpha=0.5, max_iter=200).fit(count.transform(part), y[use], sample_weight=w[use])


def ask_book(book, x) -> np.ndarray:
    cols, count, model = book
    return model.decision_function(count.transform(x[:, cols]))


def groups(m, names):
    return 2 * (m[:, names.index("English words")] < 0.15) + (m[:, names.index("median length")] < SHORT)


def trees(x, y, w) -> list:
    import train_months as T
    return [HistGradientBoostingClassifier(random_state=s, **T.SETTINGS).fit(x, y, sample_weight=w) for s in SEEDS]


def build(folder: Path, name: str) -> None:
    import train_months as T
    from book_on_lab import numbers
    from src.features.habits import habits
    from text_net import MONTHS, load
    if tuple(MONTHS) != tuple(T.MONTHS) or not set(OLD) <= set(MONTHS):
        sys.exit("the study months do not fit")
    file = folder / f"{name}.joblib"
    if file.exists():
        sys.exit(f"{file.name} is frozen already")
    text, _, author, _, month, _ = load(folder)
    place = {(a, m): i for i, (a, m) in enumerate(zip(author, month))}
    hand = {}
    for m in MONTHS:
        d = np.load(folder / f"styleall_{m}.npz")
        hand |= {(a, m): v for a, v in zip(d["key"], d["four"][:, :512])}
    real = np.array([i for i in np.flatnonzero((T.BAN | T.RND)[:T.N]) if (k := (T.AUTHOR[i], T.MONTH[i])) in place and k in hand])
    keys = list(zip(T.AUTHOR[real], T.MONTH[real]))
    d = np.load(folder / "style_labs.npz")
    of_lab = dict(zip(d["key"], d["four"][:, :512]))
    code = lambda no, k, w, c: hashlib.sha1(json.dumps([no, k, w, [x["body"] for x in c]]).encode()).hexdigest()
    row = lambda h: [np.nan if (v := h.get(c)) is None else float(v) for c in T.NAMES]
    lab = [(*r, h) for r in lab_accounts() if r[0] <= 5 and r[2].startswith(("claude", "gemini")) and r[1] not in NEVER_TRAIN and code(*r) in of_lab and (h := habits(r[3]))]
    twins, twin_text = json.loads(TWINS.read_text(encoding="utf-8")), json.loads(TWINS.with_name("twins_text.json").read_text(encoding="utf-8"))
    n, L, W = len(real), len(lab), len(twins)
    at = np.arange(n + L + W)
    is_real, is_lab, is_twin = at < n, (at >= n) & (at < n + L), at >= n + L
    who = np.concatenate([T.AUTHOR[real], [f"lab account {i}" for i in range(L)], [t[0] for t in twins]])
    y = np.concatenate([~T.RND[real], np.ones(L, bool), np.zeros(W, bool)])
    a = np.array([half(x) == 0 for x in who])
    use = is_lab | (a & (is_real | is_twin))
    ask = np.vstack([T.M[real], [row(r[4]) for r in lab], [row(t[3]) for t in twins]]).astype(np.float64)
    learn, rng, u = ask.copy(), np.random.default_rng(2), np.flatnonzero(~is_real)
    learn[is_real] = T.TRAIN[real]
    learn[np.ix_(u, T.OFTEN_MISSING)] = T.TRAIN[rng.choice(real[(T.A & T.RND)[real]], len(u))][:, T.OFTEN_MISSING]
    age = T.NAMES.index("account age")
    ask[:, age] = learn[:, age] = np.nan
    w = np.concatenate([T.WEIGHT[real], np.full(L, float(LAB_WEIGHT)), np.zeros(W)])
    w[is_twin] = LAB_WEIGHT * L / (a & is_twin).sum() / T.BANNED_PER_RANDOM
    style = np.vstack([[hand[k] for k in keys], [of_lab[code(*r[:4])] for r in lab], np.load(folder / "style_twins.npz")["four"][:, :512]])
    known = known_styles(style, y, use & ~is_twin, who)
    x = words(np.concatenate([text[[place[k] for k in keys]], np.stack([numbers(r[3]) for r in lab]), np.stack([numbers([{"body": b} for b in c]) for c in twin_text])]))
    fold = np.array([int(hashlib.sha1(q.encode()).hexdigest(), 16) % 5 for q in who])
    print(f"{', '.join(MONTHS)}: half A {(use & is_real & y).sum()} banned, {(use & is_real & ~y).sum()} random; {L} lab bots, {(a & is_twin).sum()} twins", flush=True)
    with ThreadPoolExecutor(2) as pool:
        books = list(pool.map(lambda k: learn_book(x, y, w, use & (fold != k)), range(6)))       # no account has fold 5: the last book learned from all
    said = ask_book(books[5], x)
    for k in range(5):
        i = np.flatnonzero(use & (fold == k))
        said[i] = ask_book(books[k], x[i])
    group = groups(ask, T.NAMES)
    said[group >= 2] = np.nan
    more = np.column_stack([closeness(style, who, known), said])
    print("books and styles done", flush=True)
    old = use & ((is_real & np.isin(np.concatenate([T.MONTH[real], np.full(L + W, "")]), OLD)) | is_lab & np.concatenate([np.zeros(n, bool), [r[0] < 4 for r in lab], np.zeros(W, bool)]))
    w_old = np.where(is_lab, 3.0, w)
    models = {"now": trees(learn[old], y[old], w_old[old]), "habits": trees(learn[use], y[use], w[use]), "book": trees(np.column_stack([learn, more])[use], y[use], w[use])}
    b, limits = is_real & ~a, {}
    for k, ms in models.items():
        data = np.column_stack([ask, more]) if k == "book" else ask
        s = np.mean([m.decision_function(data) for m in ms], axis=0)
        limits[k] = {q: [float(np.quantile(s[b & ~y & (group == g)], 1 - q)) for g in range(4)] for q in (.03, .05)}
        print(f"  {k:7s} half B of the study months, 3% of the random accounts flagged: banned found {(s > np.array(limits[k][.03])[group])[b & y].mean():.1%}", flush=True)
    joblib.dump({"names": T.NAMES, "months": MONTHS, "models": models, "limits": limits, "known": known, "book": books[5]}, file, compress=3)
    print(f"frozen: {name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")


def exam(folder: Path, name: str, month: str, anyway: bool = False) -> None:
    from unseen_month import month_accounts
    file = folder / f"{name}.joblib"
    print(f"{name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}, exam: {month}")
    d = joblib.load(file)
    if month in d["months"] and not anyway:      # "anyway": only half B is asked, which taught nothing, but it is no exam
        sys.exit("it has learned from this month")
    e = np.load(folder / f"styleall_{month}.npz")
    hand = dict(zip(e["key"], e["four"][:, :512]))
    # a month that kept all random accounts gives up to 4,000 instead of one in five, for a steadier limit (decided before July)
    seen = [r for r in month_accounts(month, (ROOT / "data" / "external" / f"stream_{month}" / "everything").exists()) if r[1] in hand]
    names = d["names"]
    m = np.array([[np.nan if (v := h.get(c)) is None else float(v) for c in names] for _, _, h, _ in seen])
    m[:, names.index("account age")] = np.nan
    who, y, group = np.array([r[1] for r in seen]), np.array([bool(r[0]) for r in seen]), groups(m, names)
    said = ask_book(d["book"], words(np.stack([r[3] for r in seen])))
    said[group >= 2] = np.nan
    full = np.column_stack([m, closeness(np.array([hand[a] for a in who]), who, d["known"]), said])
    each = {k: [q.decision_function(full if k == "book" else m) for q in ms] for k, ms in d["models"].items()}
    each = {k: [*v, np.mean(v, axis=0)] for k, v in each.items()}               # the detector itself is the mean of the three
    own = lambda s, r: np.array([np.quantile(s[r & (group == g)], .97) if (r & (group == g)).any() else np.inf for g in range(4)])[group]
    print(f"{y.sum()} banned, {(~y).sum()} random accounts of half B")
    for k, v in each.items():
        f = [(s > own(s, ~y))[y].mean() for s in v]
        o = {q: v[-1] > np.array(d["limits"][k][q])[group] for q in (.03, .05)}
        print(f"  {k:7s} equally strict {f[-1]:.1%} (single runs {min(f[:-1]):.1%} to {max(f[:-1]):.1%}); with its frozen limits, 3%: {o[.03][y].mean():.1%} / {o[.03][~y].mean():.1%}, 5%: {o[.05][y].mean():.1%} / {o[.05][~y].mean():.1%}")
    rng, gain = np.random.default_rng(1), {"book minus now": [], "book minus habits": [], "habits minus now": []}
    ban, ran = np.flatnonzero(y), np.flatnonzero(~y)
    for _ in range(500):
        i, r = rng.choice(ban, len(ban)), rng.choice(ran, len(ran))
        f = {}
        for k, v in each.items():
            s = v[-1]
            line = np.array([np.quantile(s[r[group[r] == g]], .97) if (group[r] == g).any() else np.inf for g in range(4)])
            f[k] = (s[i] > line[group[i]]).mean()
        for k in gain:
            one, two = k.split(" minus ")
            gain[k].append(f[one] - f[two])
    for k, v in gain.items():
        print(f"  {k}: 95% interval {np.quantile(v, .025):+.1%} to {np.quantile(v, .975):+.1%}")
    # in the form that scripts/style_partner.py reads
    np.savez(folder / f"exam_{name}_{month}.npz", who=who, month=np.full(len(who), month), y=y, scores=np.array([v[-1] for v in each.values()]), ways=np.array(["now", "habits", "+ phrase book"]),
             short=group % 2 == 1, other=group >= 2)


def lab(folder: Path, name: str, no: int) -> None:
    """a round of the lab that it did not learn from, with its frozen limits"""
    from collections import defaultdict
    from book_on_lab import numbers
    from src.features.habits import habits
    file = folder / f"{name}.joblib"
    print(f"\n{name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}, lab round {no}")
    d, e = joblib.load(file), np.load(folder / "style_labs.npz")
    of_lab = dict(zip(e["key"], e["four"][:, :512]))
    code = lambda no, k, w, c: hashlib.sha1(json.dumps([no, k, w, [x["body"] for x in c]]).encode()).hexdigest()
    rows = [(*r, h) for r in lab_accounts() if r[0] == no and code(*r) in of_lab and (h := habits(r[3]))]
    m = np.array([[np.nan if (v := r[4].get(c)) is None else float(v) for c in d["names"]] for r in rows])
    m[:, d["names"].index("account age")] = np.nan
    group, said = groups(m, d["names"]), ask_book(d["book"], words(np.stack([numbers(r[3]) for r in rows])))
    said[group >= 2] = np.nan
    who = np.array([f"asked {i}" for i in range(len(rows))])
    full = np.column_stack([m, closeness(np.array([of_lab[code(*r[:4])] for r in rows]), who, d["known"]), said])
    s = {k: np.mean([q.decision_function(full if k == "book" else m) for q in ms], axis=0) for k, ms in d["models"].items()}
    f = {k: v > np.array(d["limits"][k][.03])[group] for k, v in s.items()}
    bot, suspect = f["book"], ~f["book"] & (f["habits"] | (s["book"] > np.array(d["limits"]["book"][.05])[group]))
    part = defaultdict(list)
    for i, (_, kind, w, *_) in enumerate(rows):
        part[w].append(i)
        if not w.startswith("real"):
            part["kind: " + kind].append(i)
    print(f"{'':42s} accounts  trees now  BOT  SUSPECT")
    for k in sorted(part):
        i = part[k]
        print(f"{k:42s} {len(i):8d} {f['now'][i].sum():10d} {bot[i].sum():4d} {suspect[i].sum():8d}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"] and len(sys.argv) == 4:
        build(Path(sys.argv[2]), sys.argv[3])
    elif sys.argv[1:2] == ["exam"] and len(sys.argv) in (5, 6):
        exam(Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:] == ["anyway"])
    elif sys.argv[1:2] == ["lab"] and len(sys.argv) == 5:
        lab(Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        sys.exit(__doc__)
