"""
Which signals separate accounts banned by BotBouncer from random accounts, and what could
all signals reach together? Results: docs/12, section 9.

Together: a logistic regression on ranks, fitted on half of the accounts and tested on the
other half. It is a measuring tool, not the detector.

Usage: python scripts/banned_signals.py FOLDER/look.parquet   (or signals.parquet, made by month_signals.py)
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from word_analysis import auc, half

BANNED, RANDOM = "BotBouncer list, banned", "random"
LEAVE_OUT = {"author", "label", "group", "score"}


def main(path: str) -> None:
    table = duckdb.execute(f"SELECT * FROM read_parquet(?) WHERE \"group\" IN ('{BANNED}', '{RANDOM}') AND label <> 'UNKNOWN'", [path]).fetchnumpy()
    get = lambda c: np.ma.filled(table[c].astype(float), np.nan)
    bot, halves = table["group"] == BANNED, np.array([half(a) for a in table["author"]])
    print(f"{bot.sum()} banned, {(~bot).sum()} random")
    print(f"detector score: AUC {auc(get('score')[bot], get('score')[~bot]):.2f}\n")
    columns = [c for c in table if c not in LEAVE_OUT]
    rows = []
    for c in columns:
        v = get(c)
        known = ~np.isnan(v)
        a = [auc(v[bot & known & (halves == h)], v[~bot & known & (halves == h)]) for h in (0, 1)]
        rows.append((min(abs(x - 0.5) for x in a) if (a[0] - 0.5) * (a[1] - 0.5) > 0 else 0, c, a, np.nanmedian(v[bot]), np.nanmedian(v[~bot])))
    print("AUC on each half, median banned, median random")
    for _, c, a, b, p in sorted(rows, reverse=True)[:24]:
        print(f"  {c:48s} {a[0]:.2f} {a[1]:.2f}   {b:9.3f} {p:9.3f}")

    def ranks(cs):
        out = []
        for c in cs:
            v = get(c)
            known = ~np.isnan(v)
            base = np.sort(v[known & (halves == 0)])
            r = np.where(known, (np.searchsorted(base, v, "left") + np.searchsorted(base, v, "right")) / 2 / max(len(base), 1) - 0.5, 0)
            out += [r, r * r, (~known).astype(float)]
        return np.column_stack([np.ones(len(bot)), *out])

    print("\nAll together, fitted on half A, tested on half B")
    for name, cs in (("all signals", columns), ("text", [c for c in columns if c.startswith("text")]),
                     ("times", [c for c in columns if c.startswith("time")]), ("conversations", [c for c in columns if c.startswith("talk")])):
        x, w = ranks(cs), None
        train = halves == 0
        w = np.zeros(x.shape[1])
        for _ in range(30):      # Newton steps with a small penalty
            p = 1 / (1 + np.exp(-np.clip(x[train] @ w, -30, 30)))
            h = (x[train].T * (p * (1 - p))) @ x[train] + np.eye(len(w))
            w += np.linalg.solve(h, x[train].T @ (bot[train] - p) - w)
        s = x @ w
        b, r = s[bot & ~train], s[~bot & ~train]
        print(f"  {name:14s} AUC {auc(b, r):.2f};  banned accounts found when 1%, 2%, 5% of random ones are flagged:",
              ", ".join(f"{(b > np.quantile(r, 1 - f)).mean():.0%}" for f in (0.01, 0.02, 0.05)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
