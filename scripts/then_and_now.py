"""
The same account in July 2022 and in 2025: does the same person write there? The plan was fixed before (docs/22, section 27).
Styles by LUAR (scripts/writing_style.py all). A stranger to himself: less alike than 97% of the random accounts are to themselves.

Usage: python scripts/then_and_now.py FOLDER NAME OLD_MONTH
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NEW = [f"2025-{k:02d}" for k in range(7, 13)]


def compare(old: dict, new: dict, who: list) -> np.ndarray:
    a, b = (np.array([d[w] for w in who], float) for d in (old, new))
    return (a / np.linalg.norm(a, axis=1, keepdims=True) * b / np.linalg.norm(b, axis=1, keepdims=True)).sum(1)


def main(folder: Path, name: str, month: str) -> None:
    load = lambda m: (lambda e: dict(zip(e["key"], e["four"][:, :512])))(np.load(folder / f"styleall_{m}.npz"))
    old, new, kind = load(month), {}, {}
    for m in NEW:
        for a, v in load(m).items():
            if a in old:
                new.setdefault(a, []).append(v.astype(float))
        kind |= dict(duckdb.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(ROOT / "data" / "external" / f"stream_{m}" / "signals.parquet")]).fetchall())
    new = {a: np.mean(v, axis=0) for a, v in new.items() if a in kind}
    who = sorted(new)
    y, like = np.array([kind[a] for a in who]), compare(old, new, who)
    print(f"10 or more comments in {month} and in a month of 2025: {y.sum()} banned, {(~y).sum()} random accounts")
    if y.sum() < 50:
        print("under 50 banned accounts: no conclusion, as fixed before")
    mixed = np.random.default_rng(1).permutation(len(who))
    strangers = np.array([float(np.dot(p := np.asarray(old[who[i]], float), q := new[who[j]]) / np.linalg.norm(p) / np.linalg.norm(q)) for i, j in enumerate(mixed) if i != j])
    print(f"likeness, median: random with themselves {np.median(like[~y]):.3f}, banned with themselves {np.median(like[y]):.3f}, two different accounts {np.median(strangers):.3f}")
    line, limits, say = np.quantile(like[~y], .03), np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03]), {}
    for m in NEW:
        e = np.load(folder / f"exam_{name}_{m}.npz")
        for a, f in zip(e["who"], e["scores"][-1] > limits[2 * e["other"] + e["short"]]):
            say[a] = say.get(a, False) or bool(f)
    asked, found = np.array([a in say for a in who]), np.array([say.get(a, False) for a in who])
    rng = np.random.default_rng(2)
    for text, u in (("all banned", y), ("banned, half B, found by Deckard", y & asked & found), ("banned, half B, missed by Deckard", y & asked & ~found), ("random (3% by definition)", ~y)):
        if u.any():
            i, r = np.flatnonzero(u), np.flatnonzero(~y)
            draws = [(like[rng.choice(i, len(i))] < np.quantile(like[rng.choice(r, len(r))], .03)).mean() for _ in range(500)]
            print(f"  {text:36s}{u.sum():5d}: strangers to themselves {(like[u] < line).mean():.1%} (95% interval {np.quantile(draws, .025):.1%} to {np.quantile(draws, .975):.1%})")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    v = np.eye(3)
    assert np.allclose(compare({"a": v[0], "b": v[1]}, {"a": v[0] * 2, "b": v[2]}, ["a", "b"]), [1, 0])
    main(Path(sys.argv[1]), *sys.argv[2:])
