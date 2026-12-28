"""
A better way to combine habits and phrase book than a sum: the book's score becomes one more habit of the trees. Results: docs/22, section 8.
Every account of half A gets its book score from a book that did not learn from it (5 folds), or the trees would trust it too much.
Outside of English the book says nothing (missing).

Usage: python scripts/stack_book.py FOLDER [learn] [claude|gemini]          FOLDER: from scripts/text_net.py prepare
learn: the bots of rounds 2 and 3 are in the training too, except the kinds that never train. Then only round 4 is a test
claude or gemini: no bot written by this family is in the training, not even from round 1
"""
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

ROUNDS = (2, 3, 4)       # rounds of the bot lab to ask about. It learns from round 1, and with "learn" from 2 and 3
NEVER_TRAIN = ("entertainer", "knows its enemy", "careful, one hobby", "knows the judge", "avoids the words", "messy person", "copies a person", "told what gave it away",
               "bought, slowly somebody else", "grumpy expert")


def words(text):
    from phrase_book import pieces
    return HashingVectorizer(analyzer=lambda t: pieces(t, "words"), n_features=2 ** 21, alternate_sign=False, norm=None).transform(text)


def one_book(job):
    """scores of everybody by a book that learned from `use`"""
    x, y, w, use = job
    x = x[:, np.flatnonzero(np.asarray((x[use] > 0).sum(axis=0)).ravel() >= 5)]
    x = TfidfTransformer(sublinear_tf=True).fit(x[use]).transform(x)
    return LogisticRegression(alpha=0.5, max_iter=200).fit(x[use], y[use], sample_weight=w[use]).decision_function(x)


def main(folder: Path, more: bool = False, without: str = "") -> None:
    import train_months as T
    from book_on_lab import lab, numbers
    from lab_results import histories
    from src.features.habits import habits
    from src.models.learned import SHORT
    from text_net import MONTHS, load
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("other months are in the training data now")
    text, _, author, _, month, _ = load(folder)
    place = {f"{a} {m}": i for i, (a, m) in enumerate(zip(author, month))}
    row = np.array([place.get(f"{a} {m}", -1) for a, m in zip(T.AUTHOR[:T.N], T.MONTH[:T.N])])
    real = np.flatnonzero((row >= 0) & (T.BAN | T.RND)[:T.N])
    first = {f"{w}_{n}": numbers(c) for (w, n), c in histories().items()}
    late = [(n, k, w, c, h) for n in ROUNDS for k, w, c in lab(n) if (h := habits(c))]
    old = np.arange(T.N, len(T.M))
    x = words(np.concatenate([text[row[real]], np.stack([first[a] for a in T.AUTHOR[old]]), np.stack([numbers(c) for *_, c, _ in late])]))
    at = np.concatenate([real, old])                                    # rows of the training table
    n, extra = len(at), len(late)
    y = np.append(~T.RND[at], np.ones(extra, bool))
    w = np.append(T.WEIGHT[at], np.ones(extra))
    a = np.append((T.A | T.LAB)[at], np.zeros(extra, bool))
    fold = np.append(T.FOLD[at], np.full(extra, -1))
    taught = np.append(np.zeros(n, bool), [more and no < 4 and not writer.startswith("real") and kind not in NEVER_TRAIN for no, kind, writer, *_ in late])
    if without:
        taught[n:] &= [not writer.startswith(without) for _, _, writer, *_ in late]
        a[:n] &= ~np.array([lab and name.startswith(without) for lab, name in zip(T.LAB[at], T.AUTHOR[at])])
        print("nothing by", without, "in the training;", (a[:n] & T.LAB[at]).sum(), "bots of round 1 left")
    a, w = a | taught, np.where(taught, T.LAB_WEIGHT, w)
    fold[taught] = np.arange(taught.sum()) % 5
    print(taught.sum(), "bots of rounds 2 and 3 in the training")
    with ProcessPoolExecutor(3) as pool:
        books = list(pool.map(one_book, [(x, y, w, a & (fold != k)) for k in range(5)] + [(x, y, w, a)]))
    book = books[5].copy()
    for k in range(5):
        book[a & (fold == k)] = books[k][a & (fold == k)]
    late_m = np.array([[float(h.get(c, np.nan)) for c in T.NAMES] for *_, h in late])
    learn, ask = np.vstack([T.TRAIN[at], late_m]), np.vstack([T.M[at], late_m])
    # as in train_months.py: what lab bots never have must not mean "bot", so they borrow it from random accounts
    rng, i = np.random.default_rng(2), np.flatnonzero(taught)
    lend = T.TRAIN[rng.choice(np.flatnonzero(T.A & T.RND), len(i))]
    for c in T.OFTEN_MISSING:
        learn[i, c] = lend[:, c]
    english = ask[:, T.NAMES.index("English words")]
    said = np.where(english < 0.15, np.nan, book)
    with ProcessPoolExecutor(3) as pool:
        # the sum needs tree scores of accounts the trees did not see
        plain = list(pool.map(fit_and_ask, [(learn, ask, y, w, a & (fold != k)) for k in range(5)] + [(learn, ask, y, w, a)]
                              + [(np.column_stack([learn, said]), np.column_stack([ask, said]), y, w, a)]
                              + [(np.column_stack([learn, said]), np.column_stack([ask, said]), y, w, a & (fold != k)) for k in range(5)]))
    tree = plain[5].copy()
    for k in range(5):
        tree[a & (fold == k)] = plain[k][a & (fold == k)]
    add = LogisticRegression().fit(np.column_stack([tree, book])[a], y[a], sample_weight=w[a])
    total = add.decision_function(np.column_stack([tree, book]))
    ways = {"trees": tree, "sum": np.where(english < 0.15, np.nan, total), "inside": plain[6]}
    # outside of English the sum is the trees alone, on the scale of the sum
    line = np.polyfit(tree[a], total[a], 1)
    ways["sum"] = np.where(np.isnan(ways["sum"]), np.polyval(line, tree), ways["sum"])
    # Outside of English the plain trees decide. Their scores are moved, so that the limit for 3% of the random accounts is the same number.
    # Everything for this comes from half A, each account scored by trees that did not see it
    inside = plain[6].copy()
    for k in range(5):
        inside[a & (fold == k)] = plain[7 + k][a & (fold == k)]
    other, r = english < 0.15, a & ~y
    ways["mixed"] = np.where(other, tree - np.quantile(tree[r & other], .97) + np.quantile(inside[r & ~other], .97), inside)
    np.savez(folder / f"stack{'_learn' * more}{'_without_' * bool(without)}{without}.npz", at=at, book=book, late=extra, **{k.replace(" ", "_"): v for k, v in ways.items()})
    print(f"sum: trees x {add.coef_[0][0]:.2f}, book x {add.coef_[0][1]:.2f}")

    short, mon = ask[:, T.NAMES.index("median length")] < SHORT, np.append(T.MONTH[at], np.full(extra, "late"))
    b = np.append(T.B[at], np.zeros(extra, bool))
    names = np.append(T.AUTHOR[at], np.full(extra, ""))
    found = lambda s, i, r, q=.03: float((s[i] > np.quantile(s[r], 1 - q)).mean())
    sets = {**{m: mon == m for m in MONTHS}, "short": short, "longer": ~short, "other language": english < .15}
    sets = {k: (np.flatnonzero(b & u & y), np.flatnonzero(b & u & ~y)) for k, u in sets.items()}
    print("\nhalf B, banned found at 3% of the random accounts of the group: " + " / ".join(sets) + " / mean of the months")
    for name, s in ways.items():
        f = [found(s, *v) for v in sets.values()]
        print(f"  {name:8s} " + " / ".join(f"{v:.1%}" for v in f) + f" / {np.mean(f[:3]):.1%}")
    rng, (_, who) = np.random.default_rng(1), np.unique(names, return_inverse=True)
    draws = defaultdict(list)
    for _ in range(500):
        times = rng.multinomial(who.max() + 1, np.full(who.max() + 1, 1 / (who.max() + 1)))[who]
        drawn = [(np.repeat(i, times[i]), np.repeat(r, times[r])) for i, r in list(sets.values())[:3]]
        mean = {k: np.mean([found(s, *v) for v in drawn]) for k, s in ways.items()}
        draws["inside minus trees"].append(mean["inside"] - mean["trees"])
        draws["mixed minus trees"].append(mean["mixed"] - mean["trees"])
        draws["mixed minus sum"].append(mean["mixed"] - mean["sum"])
    for k, d in draws.items():
        print(f"  {k}: 95% interval {np.quantile(d, .025):+.1%} to {np.quantile(d, .975):+.1%}")

    print("\nlab bots over the 3% limit (one for short writers, one for the others): " + " / ".join(ways))
    r = b & ~y
    over = {k: s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97)) for k, s in ways.items()}
    groups = defaultdict(list)
    for i, (no, kind, writer, *_) in enumerate(late, n):
        groups[f"round {no}, {writer}"].append(i)
        if not writer.startswith("real"):
            groups[f"round {no}, all bots"].append(i)
            groups[f"round {no}: {'bought, all kinds' if kind.startswith('bought') else kind}"].append(i)
    for g in sorted(groups):
        print(f"  {g:44s} {len(groups[g]):4d}   " + " / ".join(f"{o[groups[g]].sum():3d}" for o in over.values()))


def fit_and_ask(job):
    learn, ask, y, w, use = job
    import train_months as T
    return HistGradientBoostingClassifier(random_state=1, **T.SETTINGS).fit(learn[use], y[use], sample_weight=w[use]).decision_function(ask)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3, 4):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), "learn" in sys.argv[2:], next((x for x in sys.argv[2:] if x in ("claude", "gemini")), ""))
