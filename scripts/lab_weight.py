"""
How much should my own lab bots count in the training, against the real banned accounts? Results: docs/22, section 12.
Trees learn from half A of October to December and rounds 1 to 3 of the lab. Round 4 chooses the weight, round 5 confirms it (neither is learned from).

Usage: python scripts/lab_weight.py [RUNS] [WEIGHT ...] [round5]
"""
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
NEW = "2025-09"


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    file, weight, seed = job
    d = np.load(file)
    w = np.where(d["lab"], weight, d["w"])
    return HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(d["learn"], d["y"], sample_weight=w).decision_function(d["ask"]).astype(np.float32)


def main(runs: int = 3, *weights: float) -> None:
    import train_months as T
    from book_on_lab import lab
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS
    from unseen_month import month_accounts
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    weights = weights or (1, 3, 6, 12, 25)
    rounds = [2, 3, 4] + [5] * ("round5" in sys.argv)      # round 5 is only looked at once the weight is chosen
    late = [(no, k, w, h) for no in rounds for k, w, c in lab(no) if (h := habits(c))]
    row = lambda h: [float(h.get(c, np.nan)) for c in T.NAMES]
    late_m, seen = np.array([row(h) for *_, h in late]), month_accounts(NEW)
    age = T.NAMES.index("account age")
    late_learn = late_m.copy()
    late_learn[:, T.OFTEN_MISSING] = T.TRAIN[np.random.default_rng(2).choice(np.flatnonzero(T.A & T.RND), len(late))][:, T.OFTEN_MISSING]
    old = np.flatnonzero(T.A & (T.BAN | T.RND) | T.LAB)
    new = [i for i, (no, k, w, _) in enumerate(late) if no < 4 and w.startswith(("claude", "gemini")) and k not in NEVER_TRAIN]
    b = np.flatnonzero(T.B & (T.BAN | T.RND))
    learn, ask = np.vstack([T.TRAIN[old], late_learn[new]]), np.vstack([T.M[b], late_m, [row(h) for _, _, h, _ in seen]])
    learn[:, age] = ask[:, age] = np.nan
    n, k = len(b), len(late)
    y = np.concatenate([~T.RND[b], np.ones(k, bool), [bool(r[0]) for r in seen]])
    known, sept = np.arange(len(y)) < n, np.arange(len(y)) >= n + k
    short = ask[:, T.NAMES.index("median length")] < SHORT
    limit = known & ~y
    of = lambda test: np.concatenate([np.zeros(n, bool), [test(*r[:3]) for r in late], np.zeros(len(seen), bool)])
    bot = lambda w: w.startswith(("claude", "gemini"))
    groups = {f"round {no} {name}": of(lambda r, kind, w, no=no, t=t: r == no and t(kind, w)) for no in rounds if no > 3 for name, t in (
        ("Claude", lambda kind, w: w.startswith("claude")), ("Gemini", lambda kind, w: w.startswith("gemini")), ("bought", lambda kind, w: bot(w) and kind.startswith("bought")),
        ("real random", lambda kind, w: w == "real random"))}
    lab_bots = np.append(T.LAB[old], np.ones(len(new), bool))
    print(f"{lab_bots.sum()} lab bots to learn from, {(T.BAN[old]).sum()} banned accounts, {T.RND[old].sum()} random. Limits: 3% of the random accounts of half B, October to December, short writers apart; mean of {runs} runs (lowest to highest)")
    with tempfile.TemporaryDirectory() as d:
        file = d + "/data.npz"
        np.savez(file, learn=learn, y=np.append(~T.RND[old], np.ones(len(new), bool)), w=np.append(T.WEIGHT[old], np.ones(len(new))), lab=lab_bots, ask=ask)
        jobs = [(file, w, s) for w in weights for s in range(1, runs + 1)]
        with ProcessPoolExecutor(2) as pool:
            for j, s in enumerate(pool.map(fit, jobs)):
                if j % runs == 0:
                    f = []
                f.append(s > np.where(short, np.quantile(s[limit & short], .97), np.quantile(s[limit & ~short], .97)))
                if j % runs == runs - 1:
                    say = lambda u: f"{np.mean([v[u].mean() for v in f]):.1%} ({min(v[u].mean() for v in f):.1%} to {max(v[u].mean() for v in f):.1%})"
                    print(f"weight {jobs[j][1]:<4g} known months {say(known & y)}; {NEW} banned {say(sept & y)}, random {say(sept & ~y)}\n            "
                          + ", ".join(f"{g} {np.mean([v[u].sum() for v in f]):.1f} of {u.sum()}" for g, u in groups.items() if u.any()), flush=True)


if __name__ == "__main__":
    main(*(int(sys.argv[1]) if len(sys.argv) > 1 else 3,), *(float(x) for x in sys.argv[2:] if x != "round5"))
