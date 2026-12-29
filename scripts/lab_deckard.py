"""
Frozen Deckard and the detector now on the bots of one lab round, per writer and per kind. Results: docs/15.

Usage: LAB_ROUND=6 python scripts/lab_deckard.py FOLDER NAME [WRITERS BEGINNING WITH]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lab_round2 import KINDS, kind
from lab_round2_results import _detect, histories
from src.features.habits import habits


def main(folder: str, name: str, begin: str = "") -> None:
    from deckard_on import deckard_on
    data = {k: c for k, c in histories().items() if k[0].startswith(begin) and not k[0].startswith("real") and habits(c)}
    with ProcessPoolExecutor(3) as pool:
        label = {k: r["label"] for k, r, _ in pool.map(_detect, data.items(), chunksize=4)}
    s = deckard_on(folder, name, {f"{w} {n}": c for (w, n), c in data.items()})
    ks = list(data)
    now, bot, blind = np.array([label[k] == "BOT" for k in ks]), s["with times"] > s["limit"], s["no times"] > s["limit"]
    bought, what = np.array([kind(int(n)).startswith("bought") for _, n in ks]), np.array([kind(int(n)) for _, n in ks])
    print(f"{'BOT':32s} accounts | detector now | Deckard | without times and places | one of the two")
    row = lambda t, i: print(f"{t:32s} {i.sum():8d} | {now[i].sum():12d} | {bot[i].sum():7d} | {blind[i].sum():24d} | {(bot | now)[i].sum():14d}")
    for w in sorted({k[0] for k in ks}):
        i = np.array([k[0] == w for k in ks])
        row(w, i)
        row("   bought", i & bought)
        row("   not bought", i & ~bought)
    for k in KINDS:
        row(k, what == k)


if __name__ == "__main__":
    main(*sys.argv[1:]) if len(sys.argv) in (3, 4) else sys.exit(__doc__)
