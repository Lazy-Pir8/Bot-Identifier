"""
Can words published by others do what the phrase book does? Two sources (docs/13): lists of words AIs use too often (slop-score,
antislop), and Reddit texts written by six language models (AIGTBench). Each becomes one number per account, tested on banned against
random accounts of half B and on the bots of the lab. Results: docs/22, section 12.

Usage: python scripts/outside_words.py FOLDER OTHER_SETS       FOLDER: from scripts/text_net.py prepare; OTHER_SETS: folder with ai_word_lists and aigtbench
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from phrase_book import WORD, pieces


def text_pieces(t: str) -> list[str]:
    w = WORD.findall(t.lower())
    return list({*w, *(f"{a} {b}" for a, b in zip(["^", *w], [*w, "$"]))})


def main(folder: Path, other: Path) -> None:
    import duckdb

    import train_months as T
    from book_on_lab import lab, numbers
    from src.features.habits import habits
    from stack_book import ROUNDS
    from text_net import load
    from word_analysis import auc
    text, _, author, random, month, a = load(folder)
    late = [(no, w, c) for no in ROUNDS for _, w, c in lab(no) if habits(c)]
    rng = np.random.default_rng(1)
    use = np.concatenate([rng.permutation(np.flatnonzero(~a & (month == "2025-12") & g))[:1500] for g in (~random, random)])
    x = np.concatenate([text[use], np.stack([numbers(c) for *_, c in late])])
    banned, rnd = np.arange(len(x)) < (~random[use]).sum(), np.append(random[use], np.zeros(len(late), bool))
    group = np.append(np.full(len(use), ""), [f"round {no}, {w}" for no, w, _ in late])

    def show(name, s):
        line = np.quantile(s[rnd], .97)
        cells = " / ".join(f"{(s[group == g] > line).sum()} of {(group == g).sum()}" for g in sorted(set(group) - {""}))
        print(f"{name:44s} AUC {auc(s[banned], s[rnd]):.3f}, banned found at 3%: {(s[banned] > line).mean():5.1%}   | {cells}")
    print("lab: " + " / ".join(sorted(set(group) - {""})))

    lists = other / "ai_word_lists"
    words = {w[0] for w in json.loads((lists / "slop_list.json").read_text(encoding="utf-8"))}
    more = {w[0] for w in json.loads((lists / "slop_words_2025-04-07.json").read_text(encoding="utf-8"))}
    said = [WORD.findall(" ".join(r.tobytes().rstrip(b"\0").decode("utf-8", "ignore") for r in acc).lower()) for acc in x]
    for name, known in ((f"slop-score, {len(words)} words", words), (f"antislop, {len(more)} words", more)):
        show(name, np.array([sum(w in known for w in t) / max(len(t), 1) for t in said]))

    rows = duckdb.execute("SELECT text, label, model FROM read_parquet(?) WHERE NOT test AND length(text) > 20", [str(other / "aigtbench" / "reddit.parquet")]).fetchall()
    if len(rows) > 60000:
        rows = [rows[i] for i in rng.choice(len(rows), 60000, replace=False)]
    y = np.array([r[1] == 1 for r in rows])
    hv = lambda f: HashingVectorizer(analyzer=f, n_features=2 ** 21, alternate_sign=False, norm=None)
    # both cut to the same length, or the length would give the answer
    m = hv(text_pieces).transform([r[0][:300] for r in rows])
    col = np.flatnonzero(np.asarray((m > 0).sum(axis=0)).ravel() >= 5)
    tf = TfidfTransformer(sublinear_tf=True).fit(m[:, col])
    train = rng.random(len(rows)) < 0.9
    model = LogisticRegression(alpha=0.5, max_iter=200, class_weight="balanced").fit(tf.transform(m[train][:, col]), y[train])
    own = model.decision_function(tf.transform(m[~train][:, col]))
    print(f"AIGTBench, {train.sum()} Reddit texts to learn from: AUC on its own other texts {auc(own[y[~train]], own[~y[~train]]):.3f}")
    show("words of AIGTBench, all comments together", model.decision_function(tf.transform(hv(lambda t: pieces(t, "words")).transform(x)[:, col])))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
