"""
A phrase book: which words, word pairs and whole short comments do banned accounts share? A study beside the frozen detector. Results: docs/22.
Same accounts, same comments and same test as scripts/text_net.py, but a plain linear model (logistic regression) in place of the network.

Usage: python scripts/phrase_book.py FOLDER [words|whole|both] [past] [SIZE]      then: python scripts/text_net.py show FOLDER book_words
past: learns from October and November only, so December is a month it has never seen. SIZE: only the SIZE pieces that say most
"""
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from text_net import MONTHS, load

WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?|[^\w\s]")


def pieces(account: np.ndarray, kind: str) -> list[str]:
    """every piece once per account, so that nobody counts for repeating itself"""
    out = set()
    for row in account:
        c = row.tobytes().rstrip(b"\0").decode("utf-8", "ignore").lower().replace("\x01", " linkhere ").replace("\x02", " userhere ")
        w = WORD.findall(c)
        if kind != "whole":
            out.update(w)
            out.update(f"{a} {b}" for a, b in zip(["^", *w], [*w, "$"]))
        if kind != "words" and 0 < len(w) <= 12:
            out.add("= " + " ".join(w))
    return list(out)


def main(folder: Path, kind: str = "words", *more: str, others: np.ndarray | None = None, bots: int = 0) -> np.ndarray:
    """others: comments of accounts it does not learn from, in the same form (scripts/book_on_lab.py). Their scores are given back.
    bots: the first so many of them are lab bots it does learn from, with weight 3 like the trees"""
    text, _, author, random, month, a = load(folder)
    if others is not None:
        text = np.concatenate([text, others])
    x = HashingVectorizer(analyzer=lambda t: pieces(t, kind), n_features=2 ** 21, alternate_sign=False, norm=None).transform(text)
    n_real, extra = len(a), len(text) - len(a)
    keep = np.array([int(hashlib.sha1(n.encode()).hexdigest(), 16) % 10 == 0 for n in author])
    use = a & ~keep & ((month != MONTHS[-1]) | ("past" not in more))
    use, weight = np.append(use, np.zeros(extra, bool)), np.ones(len(text))
    author, random, month = np.append(author, np.full(extra, "")), np.append(random, np.zeros(extra, bool)), np.append(month, np.full(extra, ""))
    # only what at least 5 different accounts of the training half wrote
    first = np.zeros(len(text), bool)
    first[np.unique(author, return_index=True)[1]] = True
    x = x[:, np.flatnonzero(np.asarray((x[use & first] > 0).sum(axis=0)).ravel() >= 5)]
    x = TfidfTransformer(sublinear_tf=True).fit(x[use]).transform(x)
    for m in sorted(set(month[use])):
        u = use & (month == m)
        weight[u & random] = (u & ~random).sum() / (u & random).sum()
    use[n_real:n_real + bots], weight[n_real:n_real + bots] = True, 3.0
    model = LogisticRegression(alpha=0.5, max_iter=200).fit(x[use], ~random[use], sample_weight=weight[use])
    if size := next((int(z) for z in more if z.isdigit()), 0):
        best = np.argsort(-np.abs(model.coef_[0]) * np.sqrt(np.asarray(x[use].multiply(x[use]).mean(axis=0)).ravel()))[:size]
        x = x[:, best]
        model = LogisticRegression(alpha=0.5, max_iter=200).fit(x[use], ~random[use], sample_weight=weight[use])
    kind = "_".join([kind, *more])
    score = model.decision_function(x)
    print(kind, x.shape[1], "pieces")
    if others is None or bots:
        np.save(folder / f"scores_book_{kind}{'_lab' * bool(bots)}.npy", score[:n_real])
    return score[n_real:]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), *sys.argv[2:])
