"""
The chameleon test: does an account change its tone with the place, as people do? Styles by LUAR. Plan and results: docs/23, section 18.

Usage: python scripts/chameleon.py FOLDER NAME [MONTH ...]      needs PyTorch and transformers; keeps the styles of a finished month
       MIXED=1 before the command: the counter-test, the new numbers are shuffled between the accounts and can only be nonsense
"""
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from one_person import DATA, MONTHS, MOST, auc, beside_deckard, summary, unit

HERE, CROWD, MORE = 4, 5, 5000      # comments in a place, random accounts of a place, random accounts beside the exam
NAMES = ("fits in", "moves along", "changes", "places")


def read(month: str, who: list[str]) -> list[tuple[str, str, list[str]]]:
    """(account, place, texts), only from its newest 48 comments"""
    return duckdb.execute(f"""WITH c AS (SELECT author, subreddit, left(body, 300) AS body, created_utc, id FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
        AND trim(body) NOT IN ('', '[deleted]', '[removed]') QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC, id) <= {MOST})
        SELECT author, subreddit, list(body ORDER BY created_utc DESC, id) FROM c GROUP BY 1, 2 HAVING count(*) >= {HERE} ORDER BY 1, 2""", [str(DATA / f"stream_{month}" / "own_kept.parquet"), who]).fetchall()


def measure(who: np.ndarray, place: np.ndarray, style: np.ndarray, crowd: np.ndarray) -> dict[str, list[float]]:
    """who, place, style of every row; crowd: may this row speak for its place?"""
    mean, mine = style[crowd].mean(0), defaultdict(list)
    total, n = defaultdict(lambda: np.zeros(style.shape[1])), defaultdict(int)
    for j in np.flatnonzero(crowd):
        total[place[j]] += style[j]
        n[place[j]] += 1
    for j in range(len(who)):
        others = n[place[j]] - crowd[j]
        if others >= CROWD:
            mine[who[j]].append((style[j] - mean, (total[place[j]] - crowd[j] * style[j]) / others - mean))
    out = {}
    for a, r in mine.items():
        own, there = (np.array(x) for x in zip(*r))
        moves = changes = np.nan
        if len(r) > 1:
            i, k = np.triu_indices(len(r), 1)
            moves, changes = float((unit(own[i] - own[k]) * unit(there[i] - there[k])).sum(1).mean()), float(np.linalg.norm(own[i] - own[k], axis=1).mean())
        out[a] = [float((unit(own) * unit(there)).sum(1).mean()), moves, changes, len(r)]
    return out


def main(folder: str, name: str, months: list[str]) -> None:
    ask, gains = None, []
    print("AUC alone: over 0.5 means higher for banned accounts")
    for m in months:
        started, e = time.time(), np.load(Path(folder) / f"exam_{name}_{m}.npz")
        rnd = [a for a, in duckdb.execute(f"""SELECT author FROM read_parquet(?) WHERE "group" = 'random' ORDER BY hash(author || 'place') LIMIT {MORE}""", [str(DATA / f"stream_{m}" / "signals.parquet")]).fetchall()]
        speaks = set(rnd) | {str(a) for a, y in zip(e["who"], e["y"]) if not y}
        rows, out = read(m, sorted(speaks | {str(a) for a in e["who"]})), Path(folder) / f"chameleon_{m}.npz"
        if not out.exists():
            if ask is None:
                from writing_style import styles
                ask = styles(str(DATA / "deckard" / "luar_mud"))
            s = np.vstack([ask([t for *_, t in rows[j:j + 2000]])[:, :512].astype(np.float16) for j in range(0, len(rows), 2000)])
            np.savez(out, who=np.array([r[0] for r in rows]), place=np.array([r[1] for r in rows]), style=s)
        z = np.load(out)
        assert list(z["who"]) == [r[0] for r in rows], "the saved styles belong to other accounts"
        got = measure(z["who"], z["place"], z["style"].astype(float), np.array([a in speaks for a in z["who"]]))
        texts = defaultdict(list)
        for a, _, t in rows:
            texts[a] += [len(x) for x in t]
        y = e["y"].astype(bool)
        new = np.array([got.get(str(a), [np.nan, np.nan, np.nan, 0]) for a in e["who"]])
        if os.environ.get("MIXED"):
            new = new[np.random.default_rng(int(os.environ["MIXED"])).permutation(len(new))]
        old = np.array([[s, len(texts[str(a)]), np.median(texts[str(a)]) if texts[str(a)] else np.nan] for a, s in zip(e["who"], e["scores"][-1])])
        b0, b1 = beside_deckard(e["who"], y, old, new)
        gains.append((b1.astype(float) - b0)[y])
        have = ~np.isnan(new)
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random | " + ", ".join(f"{t} {auc(new[have[:, k], k], y[have[:, k]]):.3f} (of {have[:, k].mean():.0%})" for k, t in enumerate(NAMES))
              + f" | found {b0[y].mean():.1%} -> {b1[y].mean():.1%} ({gains[-1].mean() * 100:+.1f}) | {time.time() - started:.0f} s", flush=True)
    print(summary(gains))


if __name__ == "__main__":
    # a chameleon and a stone: two places, five people who set the tone of each
    x = np.eye(4)
    w = np.array([f"p{i}" for i in range(12)] + ["cham", "cham", "stone", "stone"])
    p = np.array(["a", "b"] * 6 + ["a", "b"] * 2)
    s = np.vstack([x[0] if q == "a" else x[1] for q in p[:12]] + [x[0], x[1], x[2] + .1 * x[3], x[2] - .1 * x[3]])
    r = measure(w, p, s, np.array([True] * 12 + [False] * 4))
    assert r["cham"][1] > .99 and abs(r["stone"][1]) < .01 and r["cham"][0] > .99 > r["stone"][0] and r["cham"][2] > r["stone"][2]
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or MONTHS)
