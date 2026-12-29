"""
Is it one person at all? The comments of an account, split like a zipper into two halves, seen by the writing style model (LUAR). Results: docs/23, section 17.

Usage: python scripts/one_person.py lab                       the bots of all times against random accounts of July 2022
       python scripts/one_person.py months FOLDER NAME        does it help Deckard on August to December 2025?     needs PyTorch and transformers
"""
import json
import sys
import time
import zlib
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
DATA, MOST, LEAST = ROOT / "data" / "external", 48, 20
MONTHS = [f"2025-{k:02d}" for k in range(8, 13)]
unit = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)


def two(a: np.ndarray, b: np.ndarray, crowd: np.ndarray) -> np.ndarray:
    """same person, special"""
    return np.column_stack([(unit(a - crowd) * unit(b - crowd)).sum(1), np.linalg.norm((a + b) / 2 - crowd, axis=1)])


def halves(ask, texts: list[list[str]]) -> tuple[np.ndarray, np.ndarray]:
    both = [ask([t[k::2] for t in texts])[:, :512].astype(float) for k in (0, 1)]
    return both[0], both[1]


def read(month: str, who: list[str]) -> dict[str, list[str]]:
    rows = duckdb.execute(f"""SELECT author, list(left(body, 300) ORDER BY created_utc DESC)[:{MOST}] FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
        AND trim(body) NOT IN ('', '[deleted]', '[removed]') GROUP BY 1 HAVING count(*) >= {LEAST}""", [str(DATA / f"stream_{month}" / "own_kept.parquet"), who]).fetchall()
    return dict(rows)


def auc(x, y) -> float:
    from scipy.stats import rankdata
    r, y = rankdata(x), np.asarray(y, bool)
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())


def lab(ask) -> None:
    who = [a for a, in duckdb.execute("""SELECT author FROM read_parquet(?) WHERE "group" = 'random' ORDER BY hash(author || 'zipper') LIMIT 3000""", [str(DATA / "stream_2022-07" / "signals.parquet")]).fetchall()]
    people = list(read("2022-07", who).values())
    a, b = halves(ask, people)
    crowd = (a + b).mean(0) / 2
    r = two(a, b, crowd)
    print(f"{len(r)} random accounts of July 2022, median same person {np.median(r[:, 0]):.2f}, special {np.median(r[:, 1]):.2f}\n{'':24s} accounts | median same person, special | AUC (1 = always less one person than random) same person, special")
    bots = json.loads((DATA / "bot_lab_old" / "accounts.json").read_text(encoding="utf-8"))
    for k in dict.fromkeys(x.split("|")[0] for x in bots):
        t = [[c["body"][:300] for c in v][:MOST] for x, v in bots.items() if x.startswith(k + "|")]
        s = two(*halves(ask, t), crowd)
        y = np.r_[np.ones(len(s)), np.zeros(len(r))]
        print(f"{k:24s} {len(s):8d} | {np.median(s[:, 0]):.2f} {np.median(s[:, 1]):.2f} | {auc(-np.r_[s[:, 0], r[:, 0]], y):.3f} {auc(-np.r_[s[:, 1], r[:, 1]], y):.3f}")


def beside_deckard(who, y, old, new) -> tuple[np.ndarray, np.ndarray]:
    """BOT with the old numbers and with the new ones too, at 3% of the random accounts. Five parts by name: nobody is judged by trees that learned from him"""
    from sklearn.ensemble import HistGradientBoostingClassifier
    part = np.array([zlib.crc32(str(w).encode()) % 5 for w in who])

    def judged(x):
        s = np.zeros(len(y))
        for seed in range(3):
            for k in range(5):
                t = part != k
                q = HistGradientBoostingClassifier(random_state=seed, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=80).fit(x[t], y[t], sample_weight=np.where(y[t], (~y[t]).sum() / y[t].sum(), 1))
                s[~t] += q.decision_function(x[~t])
        return s > np.quantile(s[~y], .97)
    return judged(old), judged(np.column_stack([old, new]))


def summary(gains: list[np.ndarray]) -> str:
    rng = np.random.default_rng(1)
    draws = [np.mean([g[rng.integers(0, len(g), len(g))].mean() for g in gains]) for _ in range(2000)]
    return f"mean gain {np.mean([g.mean() for g in gains]) * 100:+.2f} points (95% interval {np.quantile(draws, .025) * 100:+.2f} to {np.quantile(draws, .975) * 100:+.2f}), at 3% of the random accounts"


def months(ask, folder: str, name: str) -> None:
    gains = []
    for m in MONTHS:
        started, e = time.time(), np.load(Path(folder) / f"exam_{name}_{m}.npz")
        out = Path(folder) / f"zipper_{m}.npz"
        texts = read(m, [str(a) for a in e["who"]])
        if not out.exists():
            keys = list(texts)
            a, b = (np.vstack(x) for x in zip(*(halves(ask, [texts[k] for k in keys[j:j + 1000]]) for j in range(0, len(keys), 1000))))
            np.savez(out, key=np.array(keys), a=a.astype(np.float16), b=b.astype(np.float16))
        z = np.load(out)
        pos = {k: i for i, k in enumerate(z["key"])}
        i = np.array([j for j, a in enumerate(e["who"]) if a in pos])
        at = np.array([pos[a] for a in e["who"][i]])
        y, a, b = e["y"][i].astype(bool), z["a"][at].astype(float), z["b"][at].astype(float)
        new = two(a, b, (a[~y] + b[~y]).mean(0) / 2)
        old = np.column_stack([e["scores"][-1][i], [len(texts[w]) for w in e["who"][i]], [np.median([len(t) for t in texts[w]]) for w in e["who"][i]]])
        b0, b1 = beside_deckard(e["who"][i], y, old, new)
        d = (b1.astype(float) - b0)[y]
        gains.append(d)
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random | AUC alone {auc(-new[:, 0], y):.3f} {auc(-new[:, 1], y):.3f} | found {b0[y].mean():.1%} -> {b1[y].mean():.1%} ({d.mean() * 100:+.1f}) | {time.time() - started:.0f} s", flush=True)
    print(summary(gains))


if __name__ == "__main__":
    v = np.eye(3)
    assert np.allclose(two(v[:1] * 2, v[:1] * 3, np.zeros(3))[0, 0], 1) and np.allclose(two(v[:1], v[1:2], np.zeros(3))[0, 0], 0)
    if sys.argv[1:] != ["lab"] and not (sys.argv[1:2] == ["months"] and len(sys.argv) == 4):
        sys.exit(__doc__)
    from writing_style import styles
    ask = styles(str(DATA / "deckard" / "luar_mud"))
    lab(ask) if sys.argv[1] == "lab" else months(ask, *sys.argv[2:])
