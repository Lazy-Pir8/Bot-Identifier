"""
The candidate for the next detector, building block by building block, on all accounts. Results: docs/22, section 14.
  now             the trees as in the frozen detector (lab bots of rounds 1 to 3 with weight 3)
  + twins         real people cut like my lab bots teach as people, lab bots count 12 times (docs/22, section 13)
  + same hand     closeness of the writing style to known banned and random accounts (docs/23, section 12)
  + phrase book   the score of the phrase book as a habit (docs/22, section 8)
  two judges      "+ twins" or "+ phrase book", with stricter limits for both (docs/22, section 11)
Learns from half A of October to December. Tested on half B, on half B of September (unseen), twins of half B, and round 4 of the lab (with "round5" also round 5, with "round6" also 5 and 6).

UNSEEN=2025-08 before the command takes that month as the unseen one instead of September.

Usage: python scripts/next_detector.py style MODEL_FOLDER FOLDER      the writing style of lab bots and twins; needs PyTorch and transformers
       python scripts/next_detector.py test FOLDER [RUNS] [round5|round6]    after scripts/writing_style.py all and scripts/lab_twins.py make
"""
import hashlib
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
TWINS, NEW = ROOT / "data" / "external" / "bot_lab" / "twins.json", os.environ.get("UNSEEN", "2025-09")
half = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2


def lab_accounts() -> list[tuple]:
    """(round, kind, writer, comments newest first), rounds 1 to 6 as far as they exist"""
    from book_on_lab import lab
    from lab_results import histories
    rounds = [n for n in (2, 3, 4, 5, 6) if (ROOT / "data" / "external" / f"bot_lab_{n}" / "answers").exists()]
    return [(1, n, w, c) for (w, n), c in histories().items() if w.startswith(("claude", "gemini"))] + [(no, k, w, c) for no in rounds for k, w, c in lab(no)]


def style(model: str, folder: Path) -> None:
    from writing_style import MOST, styles
    ask = styles(model)
    lab = lab_accounts()
    got = ask([[x["body"] for x in c][:MOST] for *_, c in lab])
    name = lambda no, k, w, c: hashlib.sha1(json.dumps([no, k, w, [x["body"] for x in c]]).encode()).hexdigest()
    np.savez(folder / "style_labs.npz", key=np.array([name(*r) for r in lab]), four=got)
    texts = json.loads(TWINS.with_name("twins_text.json").read_text(encoding="utf-8"))
    np.savez(folder / "style_twins.npz", four=np.vstack([ask([c[:MOST] for c in texts[j:j + 300]]) for j in range(0, len(texts), 300)]))
    print(len(lab), "lab accounts,", len(texts), "twins")


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    file, cols, weight, twins, seed = job
    d = np.load(file, mmap_mode="r")
    use, w = d["use"], np.array(d["w"])
    w[d["lab"]] = weight
    w[d["twin"]] = weight * (d["lab"] & use).sum() / (d["twin"] & use).sum() / T.BANNED_PER_RANDOM * twins
    u = use & (w > 0)
    learn, ask = np.load(file.replace(".npz", "_learn.npy"), mmap_mode="r"), np.load(file.replace(".npz", "_ask.npy"), mmap_mode="r")
    m = HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(np.array(learn[:, cols][u]), d["y"][u], sample_weight=w[u])
    return m.decision_function(np.array(ask[:, cols])).astype(np.float32)


def test(folder: Path, runs: int, last: int) -> None:
    import train_months as T
    from book_on_lab import numbers
    from same_hand import near
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN, one_book, words
    from text_net import MONTHS, load
    from unseen_month import month_accounts
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    row = lambda h: [np.nan if (v := h.get(c)) is None else float(v) for c in T.NAMES]
    # accounts: real ones of the known months, lab, twins, the unseen month
    text, _, author, _, month, _ = load(folder)
    place = {(a, m): i for i, (a, m) in enumerate(zip(author, month))}
    hand = {}
    for m in (*MONTHS, NEW):
        d = np.load(folder / f"styleall_{m}.npz")
        hand |= {(a, m): v for a, v in zip(d["key"], d["four"][:, :512])}
    real = np.array([i for i in np.flatnonzero((T.BAN | T.RND)[:T.N]) if (k := (T.AUTHOR[i], T.MONTH[i])) in place and k in hand])
    d = np.load(folder / "style_labs.npz")
    of_lab = dict(zip(d["key"], d["four"][:, :512]))
    name = lambda no, k, w, c: hashlib.sha1(json.dumps([no, k, w, [x["body"] for x in c]]).encode()).hexdigest()
    lab = [(*r, h) for r in lab_accounts() if r[0] <= last and name(*r) in of_lab and (h := habits(r[3]))]
    twins, twin_text = json.loads(TWINS.read_text(encoding="utf-8")), json.loads(TWINS.with_name("twins_text.json").read_text(encoding="utf-8"))
    seen = [r for r in month_accounts(NEW) if (r[1], NEW) in hand]
    sizes = [len(real), len(lab), len(twins), len(seen)]
    ends = np.cumsum([0, *sizes])
    at = np.arange(ends[-1])
    is_real, is_lab, is_twin, is_new = ((at >= ends[i]) & (at < ends[i + 1]) for i in range(4))
    who = np.concatenate([T.AUTHOR[real], [f"lab account {i}" for i in range(len(lab))], [t[0] for t in twins], [r[1] for r in seen]])
    mon = np.concatenate([T.MONTH[real], np.full(len(lab), "lab"), np.full(len(twins), "twin"), np.full(len(seen), NEW)])
    y = np.concatenate([~T.RND[real], np.ones(len(lab), bool), np.zeros(len(twins), bool), [bool(r[0]) for r in seen]])
    a = np.array([half(x) == 0 for x in who]) & (is_real | is_twin)
    taught = np.zeros(len(at), bool)
    taught[is_lab] = [no < 4 and w.startswith(("claude", "gemini")) and k not in NEVER_TRAIN for no, k, w, *_ in lab]
    use = a | taught
    ask = np.vstack([T.M[real], [row(h) for *_, h in lab], [row(t[3]) for t in twins], [row(r[2]) for r in seen]]).astype(np.float64)
    learn, rng = ask.copy(), np.random.default_rng(2)
    learn[is_real] = T.TRAIN[real]
    u = np.flatnonzero(is_lab | is_twin)
    learn[np.ix_(u, T.OFTEN_MISSING)] = T.TRAIN[rng.choice(real[(T.A & T.RND)[real]], len(u))][:, T.OFTEN_MISSING]
    age = T.NAMES.index("account age")
    ask[:, age] = learn[:, age] = np.nan
    weight = np.concatenate([T.WEIGHT[real], np.ones(sum(sizes[1:]))])
    # the same hand: twins are no known accounts, because their person is one already
    styles = np.vstack([[hand[k] for k in zip(T.AUTHOR[real], T.MONTH[real])], [of_lab[name(*r[:4])] for r in lab], np.load(folder / "style_twins.npz")["four"][:, :512], [hand[r[1], NEW] for r in seen]])
    close = near(styles, y, use & ~is_twin, who)
    # the phrase book: nobody of the training is judged by a book that learned from him
    bodies = lambda c: numbers([{"body": b} for b in c])
    x = words(np.concatenate([text[[place[k] for k in zip(T.AUTHOR[real], T.MONTH[real])]], np.stack([numbers(r[3]) for r in lab]), np.stack([bodies(c) for c in twin_text]), np.stack([r[3] for r in seen])]))
    fold = np.array([int(hashlib.sha1(n.encode()).hexdigest(), 16) % 5 for n in who])
    w = np.where(is_lab, 12, weight)
    w[is_twin] = 12 * taught.sum() / (a & is_twin).sum() / T.BANNED_PER_RANDOM
    with ProcessPoolExecutor(2) as pool:
        books = list(pool.map(one_book, [(x, y, w, use & (fold != k)) for k in range(5)] + [(x, y, w, use)]))
    book = books[5].copy()
    for k in range(5):
        book[use & (fold == k)] = books[k][use & (fold == k)]
    other = ask[:, T.NAMES.index("English words")] < 0.15
    book[other] = np.nan
    n = len(T.NAMES)
    learn, ask = (np.column_stack([q, close, book]) for q in (learn, ask))
    short = ask[:, T.NAMES.index("median length")] < SHORT
    group = 2 * other + short
    ways = {"now": (list(range(n)), 3, 0), "+ twins": (list(range(n)), 12, 1), "+ same hand": (list(range(n + close.shape[1])), 12, 1), "+ phrase book": (list(range(n + close.shape[1] + 1)), 12, 1)}
    with tempfile.TemporaryDirectory() as t:
        file = t + "/data.npz"
        np.save(t + "/data_learn.npy", learn)
        np.save(t + "/data_ask.npy", ask)
        np.savez(file, y=y, w=weight, lab=is_lab, twin=is_twin, use=use)
        jobs = [(file, *way, s) for way in ways.values() for s in range(1, runs + 1)]
        with ProcessPoolExecutor(2) as pool:
            scores = list(pool.map(fit, jobs))
    np.savez(folder / (f"next_detector_{NEW}.npz" if NEW != "2025-09" else "next_detector_round6.npz" if last == 6 else "next_detector.npz"), who=who, month=mon, y=y, scores=np.array(scores), ways=np.array(list(ways)), short=short, other=other)

    def over(s, share, r):
        return s > np.array([np.quantile(s[r & (group == g)], 1 - share) for g in range(4)])[group]

    def either(one, two, r):
        low, high = 0.0, 0.03
        for _ in range(20):
            q = (low + high) / 2
            f = over(one, q, r) | over(two, q, r)
            low, high = (q, high) if f[r].mean() < 0.03 else (low, q)
        return f
    b = is_real & np.array([half(q) == 1 for q in who])
    known, new = b & ~y, is_new & ~y
    pick = {}
    for no in range(4, last + 1):
        for g, t in {"bought": lambda k, w: k.startswith("bought") and not w.startswith(("real", "qwen")), "Claude": lambda k, w: w.startswith("claude"), "Gemini": lambda k, w: w.startswith("gemini"), "Qwen bought": lambda k, w: w.startswith("qwen") and k.startswith("bought"), "Qwen other": lambda k, w: w.startswith("qwen") and not k.startswith("bought"), "real random": lambda k, w: w == "real random"}.items():
            pick[f"{g} {no}"] = np.zeros(len(at), bool)
            pick[f"{g} {no}"][is_lab] = [r[0] == no and t(r[1], r[2]) for r in lab]
    print(f"half A: {(a & is_real & y).sum()} banned, {(a & is_real & ~y).sum()} random, {taught.sum()} lab bots, {(a & is_twin).sum()} twins; half B: {(b & y).sum()} and {(b & ~y).sum()}; {NEW}: {(is_new & y).sum()} and {new.sum()}")
    print(f"3% of the random accounts flagged, short writers and other languages apart. Mean of {runs} runs (lowest to highest)")
    s = {way: scores[i * runs:(i + 1) * runs] for i, way in enumerate(ways)}
    for way in (*ways, "two judges"):
        f, own = ([over(v, .03, r) for v in s[way]] if way in s else [either(p, q, r) for p, q in zip(s["+ twins"], s["+ phrase book"])] for r in (known, new))
        say = lambda u, f=f: f"{np.mean([v[u].mean() for v in f]):.1%} ({min(v[u].mean() for v in f):.1%} to {max(v[u].mean() for v in f):.1%})"
        print(f"{way:14s} known months {say(b & y)}; {NEW} banned {say(is_new & y)}, random {say(new)}; {NEW} with its own limits {say(is_new & y, own)}; twins of half B flagged {say(is_twin & ~a)}\n               "
              + ", ".join(f"{g} {np.mean([v[u].sum() for v in f]):.1f} of {u.sum()}" for g, u in pick.items() if u.any()), flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["style"] and len(sys.argv) == 4:
        style(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["test"] and len(sys.argv) >= 3:
        test(Path(sys.argv[2]), int(next((q for q in sys.argv[3:] if q.isdigit()), 3)), 6 if "round6" in sys.argv else 5 if "round5" in sys.argv else 4)
    else:
        sys.exit(__doc__)
