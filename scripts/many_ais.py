"""
Do thousands of AI agents from Moltbook (docs/23) help the trees against an AI they have never met? Results: docs/23, section 6.
One family (Claude or Gemini) is left out of the training completely. Its bots of rounds 2 and 3 choose the weight, round 4 confirms it.
Moltbook has no usable times and places, so its agents borrow everything about time, place and age from random accounts of half A.
The CMV accounts are never used here, neither for training nor for choosing.

Usage: python scripts/many_ais.py OTHER_SETS       OTHER_SETS: folder with moltbook
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
AGENTS, WEIGHTS = 3000, (0, 0.3, 1, 3)


def agents(other: Path, n: int = AGENTS) -> list[list[str]]:
    """agents with 20 to 1,000 comments, at least half of them different from each other"""
    import duckdb
    f = str(other / "moltbook" / "comments.parquet")
    rows = duckdb.execute("""WITH who AS (SELECT author_id FROM read_parquet(?) WHERE length(body) > 0 GROUP BY 1
            HAVING count(*) BETWEEN 20 AND 1000 AND count(DISTINCT body) >= 0.5 * count(*) ORDER BY hash(author_id) LIMIT ?)
        SELECT author_id, body FROM read_parquet(?) SEMI JOIN who USING (author_id) WHERE length(body) > 0
        QUALIFY row_number() OVER (PARTITION BY author_id ORDER BY created_at DESC, id) <= 150 ORDER BY author_id, created_at DESC, id""", [f, n, f]).fetchall()
    by = {}
    for a, b in rows:
        by.setdefault(a, []).append(b)
    return list(by.values())


def count(comments: list[str]):
    from src.features.habits import habits
    return habits([{"body": b, "created_utc": 1.7e9 - 3600 * i, "subreddit": "x", "parent_id": "t1_x", "submission_id": "x"} for i, b in enumerate(comments)])


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    learn, y, w, ask = job
    return HistGradientBoostingClassifier(random_state=1, **T.SETTINGS).fit(learn, y, sample_weight=w).decision_function(ask)


def main(other: Path) -> None:
    import train_months as T
    from book_on_lab import lab
    from outside_bots import UNKNOWN
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("other months are in the training data now")
    row = lambda h: [float(h.get(c, np.nan)) for c in T.NAMES]
    with ProcessPoolExecutor(3) as pool:
        molt = np.array([row(h) for h in pool.map(count, agents(other), chunksize=50) if h])
    late = [(no, k, w, h) for no in (2, 3, 4) for k, w, c in lab(no) if (h := habits(c))]
    late_m = np.array([row(h) for *_, h in late])
    rng, people = np.random.default_rng(2), np.flatnonzero(T.A & T.RND)
    unknown = [T.NAMES.index(c) for c in UNKNOWN if c in T.NAMES]
    molt_learn, late_learn = molt.copy(), late_m.copy()
    molt_learn[:, unknown] = T.TRAIN[rng.choice(people, len(molt))][:, unknown]
    often = list(T.OFTEN_MISSING)
    late_learn[:, often] = T.TRAIN[rng.choice(people, len(late))][:, often]
    base = T.A & (T.BAN | T.RND) | T.LAB
    b = np.flatnonzero(T.B & (T.BAN | T.RND))
    ask = np.vstack([T.M[b], late_m])
    y, short = ~T.RND[b], np.append(T.SHORT[b], late_m[:, T.NAMES.index("median length")] < SHORT)
    jobs, names = [], []
    for without in ("", "claude", "gemini"):
        old = np.flatnonzero(base & ~(T.LAB & np.array([bool(without) and str(a).startswith(without) for a in T.AUTHOR])))
        new = [i for i, (no, k, w, _) in enumerate(late) if no < 4 and not w.startswith("real") and k not in NEVER_TRAIN and not (without and w.startswith(without))]
        for v in WEIGHTS:
            m = len(molt) if v else 0
            jobs.append((np.vstack([T.TRAIN[old], late_learn[new], molt_learn[:m]]), np.concatenate([~T.RND[old], np.ones(len(new) + m, bool)]),
                         np.concatenate([T.WEIGHT[old], np.full(len(new), T.LAB_WEIGHT), np.full(m, float(v))]), ask))
            names.append((without, v))
    print(f"{len(molt)} agents from Moltbook; half B: {y.sum()} banned, {(~y).sum()} random")
    print("over the limit of 3% of random accounts (short writers apart). 'never met' = not one bot of this family in the training\n")
    print(f"{'left out':9s} weight   banned: " + " / ".join(MONTHS) + " / short / longer   | Claude r2, r3, r4 | Gemini r2, r3, r4 | random lab accounts")
    with ProcessPoolExecutor(2) as pool:
        for (without, v), s in zip(names, pool.map(fit, jobs)):
            real, mon = s[:len(b)], T.MONTH[b]
            lim = [np.quantile(real[~y & (short[:len(b)] == g)], .97) for g in (False, True)]
            over = s > np.where(short, lim[1], lim[0])
            o, l = over[:len(b)], over[len(b):]
            real_part = " / ".join(f"{o[y & u].mean():.1%}" for u in (*[mon == m for m in MONTHS], short[:len(b)], ~short[:len(b)]))
            got = lambda start, no: f"{sum(l[i] for i, (n, _, w, _) in enumerate(late) if n == no and w.startswith(start))}/{sum(n == no and w.startswith(start) for n, _, w, _ in late)}"
            print(f"{without or 'nobody':9s} {v:<6}   {real_part}   | " + "   | ".join(", ".join(got(g, no) for no in (2, 3, 4)) for g in ("claude", "gemini", "real random")), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
