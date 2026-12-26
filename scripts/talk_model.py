"""
Does the learned model get better when it also sees how an account behaves in conversations? Results: docs/17.

Only accounts with both the 46 habits (points_model.py) and the signals of the whole month (month_signals.py).
Trained on half A. The limits are set inside half A, from trees that did not see the account. Tested on half B.
Lab bots are left out: they have no real conversations, so "nothing measured" would come to mean "bot".
The detector is not changed by this script.

Usage: python scripts/talk_model.py FOLDER     a finished month
"""
import hashlib
import sys
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from points_model import COLUMNS, OUT
from word_analysis import auc

SETTINGS = dict(max_iter=300, max_leaf_nodes=16, learning_rate=0.05, min_samples_leaf=60, l2_regularization=10.0,
                early_stopping=False, random_state=1, max_features=0.5)
RECEIVED = ("replies received", "answers those who reply", "replies that", "answers when asked")     # depends on other people


def main(folder: Path) -> None:
    con = duckdb.connect()
    h = con.execute("SELECT h.* FROM read_parquet(?) h JOIN read_parquet(?) s USING (author) ORDER BY h.author, h.\"set\"", [str(OUT), str(folder / "signals.parquet")]).fetchnumpy()
    s = con.execute("SELECT s.* FROM read_parquet(?) s JOIN read_parquet(?) h USING (author) ORDER BY h.author, h.\"set\"", [str(folder / "signals.parquet"), str(OUT)]).fetchnumpy()
    assert (h["author"] == s["author"]).all()       # an account in two labelled sets has two rows
    values = lambda t, names: np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in names])
    habit = [c for c in h if c not in COLUMNS]
    talk = [c for c in s if c.startswith("talk: ") and c != "talk: comments"]       # how much an account wrote is not a habit
    own = [c for c in talk if not any(r in c for r in RECEIVED)]
    rest = [c for c in s if c.startswith(("text: ", "time: ")) and c != "time: sample_size"]
    H, group = np.asarray(h["h"]), np.asarray(h["set"]).astype(str)
    both = set(h["author"][group == "banned"]) & set(h["author"][group == "random"])
    assert not both
    ban, rnd, a, b = group == "banned", group == "random", H == 0, H == 1
    short = values(h, ["median length"])[:, 0] < 40
    fold = np.array([int(hashlib.sha1(x.encode()).hexdigest(), 16) % 5 for x in h["author"]])
    label = np.asarray(s["label"]).astype(str)
    print(f"half A: {(ban & a).sum()} banned, {(rnd & a).sum()} random. Half B: {(ban & b).sum()} banned, {(rnd & b).sum()} random")
    measured = ~np.isnan(values(s, ["talk: answers that continue a conversation"])[:, 0])
    print(f"conversations measured: banned {measured[ban].mean():.1%}, random {measured[rnd].mean():.1%}")
    print(f"detector in force, half B: banned {(label == 'BOT')[ban & b].mean():.1%}, random {(label == 'BOT')[rnd & b].mean():.1%}\n")

    tables = {"habits": values(h, habit), "conversations": values(s, talk), "habits + conversations": np.hstack([values(h, habit), values(s, talk)]),
              "habits + own side of conversations": np.hstack([values(h, habit), values(s, own)]),
              "everything": np.hstack([values(h, habit), values(s, talk), values(s, rest)])}
    people = [g for g in sorted(set(group)) if g.endswith("HUMAN")]
    flags, real = {}, ban | rnd
    for name, x in tables.items():
        fit = lambda use: HistGradientBoostingClassifier(**SETTINGS).fit(x[use], ban[use])
        inside = np.full(len(x), np.nan)
        for k in range(5):
            out = real & a & (fold == k)
            inside[out] = fit(real & a & (fold != k)).decision_function(x[out])
        score = fit(real & a).decision_function(x)
        print(f"{name:36s} AUC on half B {auc(score[ban & b], score[rnd & b]):.3f}")
        for q in (0.01, 0.02):
            limit = np.where(short, *(np.quantile(inside[rnd & a & p], 1 - q) for p in (short, ~short)))
            f = flags[name, q] = score > limit
            print(f"   limit {q:.0%} of A: banned {f[ban & b].mean():.1%} (short {f[ban & b & short].mean():.1%}, others {f[ban & b & ~short].mean():.1%}), "
                  f"random {f[rnd & b].mean():.1%};  with the detector: {(f | (label == 'BOT'))[ban & b].mean():.1%}, {(f | (label == 'BOT'))[rnd & b].mean():.1%};  "
                  + ", ".join(f"{g} {f[group == g].sum()}/{(group == g).sum()}" for g in people), flush=True)
    rng, i, j = np.random.default_rng(1), np.flatnonzero(ban & b), np.flatnonzero(rnd & b)
    for q in (0.01, 0.02):
        d = flags["habits + conversations", q].astype(float) - flags["habits", q]
        for who, use in (("banned", i), ("random", j)):
            low, high = np.quantile([d[rng.choice(use, len(use))].mean() for _ in range(2000)], (0.025, 0.975))
            print(f"gain from conversations, limit {q:.0%}, {who}: {100 * d[use].mean():+.1f} points (95% interval {100 * low:+.1f} to {100 * high:+.1f})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
