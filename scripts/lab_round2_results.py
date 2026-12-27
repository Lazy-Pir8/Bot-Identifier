"""
What the detector says about the bots of rounds 2 and 3 (LAB_ROUND=3), per kind and per model. Times are rebuilt from the pauses the
bots chose. A bought account is the real first half and then the bot. Results: docs/15.

Usage: python scripts/lab_round2_results.py [bots|habits]
"""
import json
import statistics as st
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab_results import _detect
from lab_round2 import KINDS, LAB, kind


def histories() -> dict[tuple[str, str], list[dict]]:
    """{(writer, account number): comments, newest first}"""
    real = json.loads((LAB / "real.json").read_text(encoding="utf-8"))
    out = {(f"real {v['group']}", n): v["comments"][::-1] for n, v in real.items()}
    for f in sorted(LAB.glob("answers/*/account_*.json")):
        n, given = f.stem[-2:], json.loads(f.read_text(encoding="utf-8"))
        places = real[n]["comments"]
        bought = kind(int(n)).startswith("bought")
        first = places[:len(places) // 2] if bought else []
        now, c = (first[-1] if first else places[0])["created_utc"], list(first)
        for k in sorted(given, key=int):
            now += given[k]["wait"]
            if (text := given[k]["text"].strip()) not in ("", "SKIP"):
                c.append({**places[int(k)], "body": text, "created_utc": float(now)})
        out[f.parent.name, n] = c[::-1]
    return out


def main(what: str) -> None:
    data = histories()
    with ProcessPoolExecutor(4) as pool:
        rows = {k: (r, f) for k, r, f in pool.map(_detect, data.items())}
    writers = sorted({w for w, _ in data}, key=lambda w: (not w.startswith("real"), w))
    if what == "habits":
        from src.features.habits import habits
        h = {k: habits(c) for k, c in data.items()}
        names = list(h[next(iter(h))])
        print(f"{'median of the accounts':40s}" + "".join(f"{w[:20]:>22s}" for w in writers))
        for c in names:
            v = [[x[c] for (w, _), x in h.items() if w == ww and x.get(c) is not None and x[c] == x[c]] for ww in writers]
            print(f"{c:40s}" + "".join(f"{np.median(x) if x else float('nan'):22.3f}" for x in v))
        return
    print(f"{'writer':26s} accounts  BOT SUSPECT UNSURE HUMAN UNKNOWN")
    for w in writers:
        n = Counter(r["label"] for (ww, _), (r, _) in rows.items() if ww == w)
        print(f"{w:26s} {sum(n.values()):8d} " + " ".join(f"{n[x]:6d}" for x in ("BOT", "SUSPECT", "UNSURE", "HUMAN", "UNKNOWN")))
    bots = [w for w in writers if not w.startswith("real")]
    print("\nBOT / BOT or SUSPECT, of 4 accounts each\n" + f"{'':26s}" + "".join(f"{w[:24]:>26s}" for w in bots))
    for i, k in enumerate(KINDS):
        cells = []
        for w in bots:
            got = [rows[w, f"{n:02d}"][0]["label"] for n in range(4 * i, 4 * i + 4) if (w, f"{n:02d}") in rows]
            cells.append(f"{got.count('BOT')} / {got.count('BOT') + got.count('SUSPECT')} of {len(got)}")
        print(f"{k:26s}" + "".join(f"{c:>26s}" for c in cells))
    print("\nmedian pause in seconds, share of pauses under a minute, median length")
    for w in writers:
        gaps, length = [], []
        for (ww, _), c in data.items():
            if ww == w:
                t = [x["created_utc"] for x in c][::-1]
                gaps.append([b - a for a, b in zip(t, t[1:])])
                length.append(st.median(len(x["body"]) for x in c))
        print(f"  {w:26s} {st.median(st.median(g) for g in gaps):7.0f} {st.median(sum(x < 60 for x in g) / len(g) for g in gaps):6.0%} {st.median(length):6.0f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bots")
