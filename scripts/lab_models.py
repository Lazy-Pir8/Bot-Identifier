"""
What could all writing habits reach together? A logistic regression on ranks, as a measuring tool.
It is not the detector. Results: docs/15.

A. Trained on really banned against random accounts (half A), tested on half B and on the lab bots.
B. Trained on the Claude bots against random accounts (half A), one kind left out each time, tested
   on the kind left out, on Gemini, on the real accounts whose places were taken, and on half B.
The limit is always set so that 1% (or 2%, 5%) of the random accounts of half A are flagged.

Usage: python scripts/lab_models.py
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_results import LAB, histories
from style_features import clean, features
from sure_humans import fit
from word_analysis import auc, half

LEVELS = (0.01, 0.02, 0.05)


def main() -> None:
    t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(LAB / "style.parquet")]).fetchnumpy()
    names = [c for c in t if c not in ("author", "kind")]
    real = np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in names])
    banned, h = t["kind"] == "banned", np.array([half(a) for a in t["author"]])
    lab = [(k, f) for k, c in histories().items() if (f := features(clean(c)))]
    writer = np.array([k[0] for k, _ in lab])
    bots = np.array([[f[c] for c in names] for _, f in lab])
    base = [np.sort(v[~np.isnan(v)]) for v in real[(h == 0) & ~banned].T]

    def design(m):
        out = [np.ones(len(m))]
        for j, b in enumerate(base):
            v = m[:, j]
            r = np.where(np.isnan(v), 0, (np.searchsorted(b, v, "left") + np.searchsorted(b, v, "right")) / 2 / len(b) - 0.5)
            out += [r, r * r]
        return np.column_stack(out)

    X, L = design(real), design(bots)
    rnd_a, rnd_b, ban_a, ban_b = (~banned & (h == 0)), (~banned & (h == 1)), (banned & (h == 0)), (banned & (h == 1))
    show = lambda s, cut: " / ".join(f"{(s > c).mean():4.0%}" for c in cut)

    w = fit(np.vstack([X[ban_a], X[rnd_a]]), np.r_[np.ones(ban_a.sum()), np.zeros(rnd_a.sum())])
    cut = [np.quantile(X[rnd_a] @ w, 1 - q) for q in LEVELS]
    print("A. Trained on banned accounts. Flagged at the 1% / 2% / 5% limit")
    print(f"   random, half B {show(X[rnd_b] @ w, cut)}   banned, half B {show(X[ban_b] @ w, cut)}   AUC {auc(X[ban_b] @ w, X[rnd_b] @ w):.2f}")
    for k in sorted(set(writer)):
        print(f"   {k:20s} {show(L[writer == k] @ w, cut)}   ({(writer == k).sum()})")

    claude = np.char.startswith(writer.astype(str), "claude")
    weight = 5   # each lab account counts five times, since there are few
    def train(use):
        x = np.vstack([np.repeat(L[use], weight, 0), X[rnd_a]])
        w = fit(x, np.r_[np.ones(use.sum() * weight), np.zeros(rnd_a.sum())])
        return w, [np.quantile(X[rnd_a] @ w, 1 - q) for q in LEVELS]
    print("\nB. Trained on the Claude bots. The kind named was left out of the training")
    found, total = np.zeros(3), 0
    for k in sorted(set(writer[claude])):
        w, cut = train(claude & (writer != k))
        s = L[writer == k] @ w
        found += [(s > c).sum() for c in cut]
        total += len(s)
        print(f"   {k:20s} {show(s, cut)}   ({len(s)})")
    print(f"   all kinds left out once: {' / '.join(f'{f / total:.0%}' for f in found)} of {total}")
    w, cut = train(claude)
    print("   trained on all Claude kinds:")
    for name, s in [("random, half B", X[rnd_b] @ w), ("banned, half B", X[ban_b] @ w)] + [(k, L[writer == k] @ w) for k in sorted(set(writer[~claude]))]:
        print(f"   {name:20s} {show(s, cut)}   ({len(s)})")
    order = np.argsort(-np.abs(w[1::2]))[:16]
    print("   strongest signs, + means more in bots:", ", ".join(f"{'+' if w[1 + 2 * j] > 0 else '-'} {names[j]}" for j in order))


if __name__ == "__main__":
    main()
