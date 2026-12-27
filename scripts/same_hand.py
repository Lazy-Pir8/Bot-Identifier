"""
Written by the same hand? How close is the style of an account (LUAR, scripts/writing_style.py) to known banned accounts, and how close to random ones?
Results: docs/23, section 12. Known are only accounts of half A, as many random as banned ones, and never the account itself, not in another month either.

Usage: python scripts/same_hand.py FOLDER [RUNS]        after scripts/writing_style.py score
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def near(style: np.ndarray, y: np.ndarray, may: np.ndarray, who: np.ndarray, most: int = 5000) -> np.ndarray:
    """for every account: closeness to the nearest banned one, to the 10 nearest, the same for random ones, and the differences"""
    rng = np.random.default_rng(4)
    n = min(most, int((may & y).sum()), int((may & ~y).sum()))
    _, person = np.unique(who, return_inverse=True)
    v, out = style.astype(np.float32), []
    for u in (may & y, may & ~y):
        i = np.sort(rng.choice(np.flatnonzero(u), n, replace=False))
        part = []
        for j in range(0, len(v), 2000):
            s = v[j:j + 2000] @ v[i].T
            s[person[j:j + 2000, None] == person[i][None]] = -1
            top = -np.partition(-s, 9, axis=1)[:, :10]
            part.append(np.column_stack([top.max(1), top.mean(1)]))
        out.append(np.vstack(part))
    return np.hstack([*out, out[0] - out[1]])


def shape(x, y, may, who, w):
    return np.hstack([near(x[:, :512], y, may, who), x[:, 512:]])


def shape_both(x, y, may, who, w):
    from writing_style import shape as style
    return np.hstack([near(x[:, :512], y, may, who), style(x, y, may, who, w)])


def alone(folder: Path) -> None:
    import hashlib

    import duckdb
    from ready_habit import NEW
    from text_net import MONTHS
    from word_analysis import auc
    who, mon, x, y = [], [], [], []
    for m in (*MONTHS, NEW):
        d = np.load(folder / f"style_{m}.npz")
        ban = dict(duckdb.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(ROOT / "data" / "external" / f"stream_{m}" / "signals.parquet")]).fetchall())
        who += list(d["key"])
        mon += [m] * len(d["key"])
        x.append(d["four"][:, :512])
        y += [ban[k] for k in d["key"]]
    who, mon, y, x = np.array(who), np.array(mon), np.array(y), np.vstack(x)
    a = np.array([int(hashlib.md5(k.encode()).hexdigest(), 16) % 2 == 0 for k in who]) & (mon != NEW)
    f = near(x, y, a, who)
    b = np.array([int(hashlib.md5(k.encode()).hexdigest(), 16) % 2 == 1 for k in who])
    print("closeness alone, half B, AUC: nearest banned one / 10 nearest / nearest random one / 10 nearest / difference of the nearest / of the 10 nearest")
    for m in (*MONTHS, NEW):
        u = b & (mon == m)
        print(f"  {m} " + " / ".join(f"{auc(v[u & y], v[u & ~y]):.3f}" for v in f.T))
    r = b & ~y & (mon != NEW)
    for q in (.99, .995):
        t = np.quantile(f[r, 0], q)
        print(f"  closer than {t:.3f} to a known banned account ({1 - q:.1%} of random ones): " + ", ".join(f"{m} {(f[b & y & (mon == m), 0] > t).mean():.1%} of banned, {(f[b & ~y & (mon == m), 0] > t).mean():.1%} of random" for m in (*MONTHS, NEW)))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    from ready_habit import test
    folder, runs = Path(sys.argv[1]), int((sys.argv + [3])[2])
    alone(folder)
    test(folder, runs, "style", "and closeness to known", shape, 6)
    test(folder, runs, "style", "closeness and style", shape_both, 6)
