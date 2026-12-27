"""
Do bots stay too much the same, or change too suddenly? The idea and the way of measuring are from Behavior Change as a Signal for Identifying
Social Media Manipulation (2026, arXiv 2603.03128), which used it on Twitter. Here for Reddit. Results: docs/23, section 8.

Every comment becomes a few signs: what is done (answers a post or a comment, how long the pause before it was) and how it looks (length, link, emoji,
question, small start, ...). The history is cut into sets of 4 comments. How different is each set from the one before (cosine), and from everything
before it (compression)? The shares of the distances in 10 steps are 40 new habits.

Usage: python scripts/steady_or_sudden.py count FOLDER          FOLDER: from scripts/text_net.py prepare; the numbers are kept there
       python scripts/steady_or_sudden.py test FOLDER [RUNS]    trees with and without the new habits, RUNS times with other random numbers
"""
import math
import re
import sys
import zlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
LAST, SET, MOST = 150, 4, 10


def signs(comments: list[tuple]) -> tuple[list[str], list[str]]:
    """(time, answers a post, text), oldest first -> what is done and how it looks, one short word per comment"""
    done, looks, before = [], [], None
    for t, post, b in comments:
        gap = "" if before is None else "abcdef"[sum(t - before >= s for s in (60, 600, 3600, 6 * 3600, 24 * 3600))]
        before = t
        done.append(gap + ("P" if post else "r"))
        b = b.strip()
        n = len(b)
        looks.append("ABCDEFG"[sum(n >= s for s in (15, 40, 80, 150, 300, 600))] + "s" * b[:1].islower() + "." * b.endswith((".", "!", "?")) + "?" * ("?" in b) + "!" * ("!" in b)
                     + "," * ("," in b) + "U" * ("http" in b) + "e" * bool(EMOJI.search(b)) + "n" * ("\n" in b) + "-" * ("\u2014" in b) + "i" * bool(re.search(r"\bI\b", b)))
    return done, looks


def distances(words: list[str]) -> list[float]:
    """20 shares: 10 steps of cosine distance to the set before, 10 of compression distance to everything before"""
    sets = [words[i:i + SET] for i in range(0, len(words) - SET + 1, SET)]
    if len(sets) < 3:
        return [np.nan] * 20
    size = lambda s: len(zlib.compress(s.encode()))
    near, far = [], []
    count = [Counter("".join(s)) for s in sets]
    for i in range(1, len(sets)):
        a, b = count[i - 1], count[i]
        near.append(1 - sum(v * b[k] for k, v in a.items()) / math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values())))
        old, new = " ".join(w for s in sets[max(0, i - MOST):i] for w in s), " ".join(sets[i])
        x, y = size(old), size(new)
        far.append((size(old + " " + new) - min(x, y)) / max(x, y))
    return [float(v) for d in (near, far) for v in np.histogram(np.clip(d, 0, 1), 10, (0, 1))[0] / len(d)]


def change(comments: list[tuple]) -> list[float]:
    done, looks = signs(sorted(comments)[-LAST:])
    return distances(done) + distances(looks)


def lab_rows() -> list[tuple]:
    """(round, kind, writer, number, comments), round 1 included"""
    from book_on_lab import lab
    from lab_results import histories
    return [(1, "", w, n, c) for (w, n), c in histories().items()] + [(no, k, w, "", c) for no in (2, 3, 4) for k, w, c in lab(no)]


def count(folder: Path) -> None:
    import duckdb
    from text_net import MONTHS
    for m in MONTHS:
        d, out = ROOT / "data" / "external" / f"stream_{m}", folder / f"change_{m}.npz"
        if out.exists():
            continue
        con = duckdb.connect()
        con.execute("SET threads = 2; SET memory_limit = '2GB'")
        q = con.execute("""SELECT author, list({'t': created_utc::BIGINT, 'p': starts_with(parent_id, 't3_'), 'b': left(body, 700)} ORDER BY created_utc DESC)[:150]
            FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?)) GROUP BY 1""", [str(d / "own_kept.parquet"), str(d / "table.parquet")])
        who, rows = [], []
        with ProcessPoolExecutor(3) as pool:
            while part := q.fetchmany(3000):
                who += [a for a, _ in part]
                rows += pool.map(change, [[(c["t"], c["p"], c["b"]) for c in l] for _, l in part], chunksize=100)
        np.savez(out, author=np.array(who), change=np.array(rows, np.float32))
        print(m, len(who), "accounts", flush=True)


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    file, seed, cols = job
    d = np.load(file)
    s = HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(d["learn"][:, cols], d["y"], sample_weight=d["w"]).decision_function(d["ask"][:, cols])
    return s.astype(np.float32)


def test(folder: Path, runs: int) -> None:
    import tempfile

    import train_months as T
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("other months are in the training data now")
    place = {}
    for m in MONTHS:
        d = np.load(folder / f"change_{m}.npz")
        place |= {f"{a} {m}": r for a, r in zip(d["author"], d["change"])}
    all_lab = lab_rows()
    of = lambda comments: change([(int(c["created_utc"]), str(c["parent_id"]).startswith("t3_"), c["body"]) for c in comments])
    first = {f"{w}_{n}": of(c) for no, _, w, n, c in all_lab if no == 1}
    none = [np.nan] * 40
    extra = np.array([first.get(a, none) if i >= T.N else place.get(f"{a} {m}", none) for i, (a, m) in enumerate(zip(T.AUTHOR, T.MONTH))])
    late = [(no, k, w, h, of(c)) for no, k, w, _, c in all_lab if no > 1 and (h := habits(c))]
    late_m = np.array([[float(h.get(c, np.nan)) for c in T.NAMES] for *_, h, _ in late])
    late_x = np.array([x for *_, x in late])
    rng, late_learn, often = np.random.default_rng(2), late_m.copy(), list(T.OFTEN_MISSING)
    late_learn[:, often] = T.TRAIN[rng.choice(np.flatnonzero(T.A & T.RND), len(late))][:, often]
    old = np.flatnonzero(T.A & (T.BAN | T.RND) | T.LAB)
    new = [i for i, (no, k, w, *_) in enumerate(late) if no < 4 and not w.startswith("real") and k not in NEVER_TRAIN]
    b = np.flatnonzero(T.B & (T.BAN | T.RND))
    y, mon, n = ~T.RND[b], T.MONTH[b], len(b)
    print(f"new habits known for {np.isfinite(extra[old, 0]).mean():.1%} of the training accounts and {np.isfinite(extra[b, 0]).mean():.1%} of half B, banned {np.isfinite(extra[b, 0])[y].mean():.1%}, random {np.isfinite(extra[b, 0])[~y].mean():.1%}")
    short = np.append(T.SHORT[b], late_m[:, T.NAMES.index("median length")] < SHORT)
    print("\nshare of the distances in 10 steps from 'the same' to 'all different', mean in half B")
    for j, name in enumerate(("done, set before", "done, all before", "looks, set before", "looks, all before")):
        for g, u in (("banned", y), ("random", ~y)):
            print(f"  {name:18s} {g} " + " ".join(f"{v:4.0%}" for v in np.nanmean(extra[b][u][:, 10 * j:10 * j + 10], axis=0)))
    bots = {"round 4 bots": [no == 4 and not w.startswith("real") for no, _, w, *_ in late], "round 4 bought": [no == 4 and k.startswith("bought") and not w.startswith("real") for no, k, w, *_ in late],
            "real random": [w.startswith("real random") for _, _, w, *_ in late]}

    def result(s):
        out = np.zeros(len(s), bool)
        for g in (False, True):
            out |= (short == g) & (s > np.quantile(s[:n][~y & (short[:n] == g)], .97))
        o = out[:n]
        return [o[y & (mon == m)].mean() for m in MONTHS] + [o[y & short[:n]].mean(), o[y & ~short[:n]].mean()], [out[n:][np.array(v)].sum() for v in bots.values()]

    k = len(T.NAMES)
    ways = {"65 habits": list(range(k)), "and 40 new": list(range(k + 40)), "only the 40 new": list(range(k, k + 40))}
    with tempfile.TemporaryDirectory() as d:
        file = d + "/data.npz"
        np.savez(file, learn=np.vstack([np.hstack([T.TRAIN[old], extra[old]]), np.hstack([late_learn[new], late_x[new]])]), y=np.append(~T.RND[old], np.ones(len(new), bool)),
                 w=np.append(T.WEIGHT[old], np.full(len(new), T.LAB_WEIGHT)), ask=np.vstack([np.hstack([T.M[b], extra[b]]), np.hstack([late_m, late_x])]))
        jobs = [(w, s) for w in ways for s in range(1, (runs if w != "only the 40 new" else 1) + 1)]
        with ProcessPoolExecutor(2) as pool:
            got = dict(zip(jobs, map(result, pool.map(fit, [(file, s, ways[w]) for w, s in jobs]))))
    print(f"\nbanned found in half B at 3% of random accounts (short writers apart), mean of the runs: " + " / ".join(MONTHS) + " / short / longer / mean of the months | " + ", ".join(f"{a} of {sum(v)}" for a, v in bots.items()))
    mean = {}
    for w in ways:
        r = [got[j] for j in jobs if j[0] == w]
        mean[w] = [np.mean(x[0][:3]) for x in r]
        print(f"  {w:16s} " + " / ".join(f"{v:.1%}" for v in np.mean([x[0] for x in r], axis=0)) + f" / {np.mean(mean[w]):.1%} | " + ", ".join(f"{v:.1f}" for v in np.mean([x[1] for x in r], axis=0)))
    print("  each run: " + "; ".join(f"{a:.1%} -> {c:.1%}" for a, c in zip(mean["65 habits"], mean["and 40 new"])))


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("count", "test"):
        sys.exit(__doc__)
    count(Path(sys.argv[2])) if sys.argv[1] == "count" else test(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 6)
