"""
Can accounts be picked that are surely human? Results: docs/12, section 9.

1. What the label HUMAN of the detector is worth: how many banned accounts also get it.
2. All signals together, fitted on half A. On half B: when only the accounts are kept that look
   most human, how many random accounts are left, and how many banned accounts slip in.
3. The same with each group of signals alone. Humans chosen with one group could be used to test another.

Usage: python scripts/sure_humans.py FILE     made by month_signals.py (signals.parquet or look.parquet)
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from word_analysis import auc, half

BANNED, RANDOM, PEOPLE = "BotBouncer list, banned", "random", ("BotBouncer 2026, HUMAN", "BotBouncer list, organic")


def fit(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    w = np.zeros(x.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        w += np.linalg.solve((x.T * (p * (1 - p))) @ x + np.eye(len(w)), x.T @ (y - p) - w)
    return w


def main(path: str) -> None:
    t = duckdb.execute("SELECT * FROM read_parquet(?) WHERE label <> 'UNKNOWN'", [path]).fetchnumpy()
    group, label = t["group"], t["label"]
    halves = np.array([half(a) for a in t["author"]])
    bot, rnd, people = group == BANNED, group == RANDOM, np.isin(group, PEOPLE)
    many = np.ma.filled(t["talk: comments"].astype(float), 0)
    print("1. Share that the detector calls HUMAN")
    for name, m in (("banned", bot), ("random", rnd), ("checked people", people)):
        print(f"   {name:15s} {(label[m] == 'HUMAN').mean():.1%} of {m.sum()};  with 30+ comments: {(label[m & (many >= 30)] == 'HUMAN').mean():.1%} of {(m & (many >= 30)).sum()}")
    names = [c for c in t if c not in {"author", "label", "group", "score"}]
    print("\n2 and 3. Share of each group kept among the accounts that look most human (half B)")
    for title, columns, least in (("all signals", names, 0), ("all signals, 30+ comments", names, 30),
                                  ("text only", [c for c in names if c.startswith("text")], 0),
                                  ("times only", [c for c in names if c.startswith("time")], 0),
                                  ("conversations only", [c for c in names if c.startswith("talk")], 0)):
        out = []
        for c in columns:
            v = np.ma.filled(t[c].astype(float), np.nan)
            known = ~np.isnan(v)
            base = np.sort(v[known & (halves == 0) & (bot | rnd)])
            r = np.where(known, (np.searchsorted(base, v, "left") + np.searchsorted(base, v, "right")) / 2 / max(len(base), 1) - 0.5, 0)
            out += [r, r * r, (~known).astype(float)]
        x = np.column_stack([np.ones(len(bot)), *out])
        use = many >= least
        train = (halves == 0) & (bot | rnd)
        s = x @ fit(x[train], bot[train].astype(float))
        b, r, p = (s[m & use & (halves == 1)] for m in (bot, rnd, people))
        print(f"   {title}: {len(b)} banned, {len(r)} random, {len(p)} checked people, AUC {auc(b, r):.2f}")
        for keep in (0.1, 0.25, 0.5):
            limit = np.quantile(r, keep)
            print(f"      keep {keep:.0%} of random: {(b <= limit).mean():6.1%} of banned slip in, {(p <= limit).mean():6.1%} of checked people kept")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
