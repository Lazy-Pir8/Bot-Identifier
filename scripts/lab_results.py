"""
Results of the bot lab: the detector's answers, and which writing habits betray the bots, next to
the same habits of really banned and random accounts. Needs style_features.py first. Results: docs/15.

Usage: python scripts/lab_results.py            everything in data/external/bot_lab/answers
       python scripts/lab_results.py labels     only the detector's answers
"""
import asyncio
import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from month_signals import _chunk
from style_features import clean, features
from word_analysis import auc, half

LAB = ROOT / "data" / "external" / "bot_lab"


def histories() -> dict[tuple[str, str], list[dict]]:
    """{(writer, account number): comments, newest first}. "real" is the account whose place the bots take."""
    real = json.loads((LAB / "real.json").read_text(encoding="utf-8"))
    out = {(f"real {v['group']}", n): v["comments"][::-1] for n, v in real.items()}
    for f in sorted(LAB.glob("answers/*/account_*.json")):
        n = f.stem[-2:]
        texts = json.loads(f.read_text(encoding="utf-8"))
        c = [{**p, "body": str(texts[str(k)])} for k, p in enumerate(real[n]["comments"]) if str(texts.get(str(k), "SKIP")).strip() not in ("", "SKIP")]
        if len(c) >= 15:
            out[f.parent.name, n] = c[::-1]
    return out


def _detect(item):
    key, comments = item
    name = "w" + re.sub(r"\W", "_", "_".join(key))[-18:]
    return key, asyncio.run(_chunk([(name, [{"score": 1, "permalink": "", **c} for c in comments], {})]))[0], features(clean(comments))


def main(only_labels: bool) -> None:
    data = histories()
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(_detect, data.items()))
    writers = sorted({k[0] for k in data}, key=lambda w: (not w.startswith("real"), w))
    print(f"{'writer':26s} accounts comments  BOT SUSPECT UNSURE UNKNOWN   median length, spread, human words, resemblance")
    for w in writers:
        mine = [(r, f) for k, r, f in rows if k[0] == w]
        n = Counter(r["label"] for r, _ in mine)
        m = lambda c: st.median(f[c] for _, f in mine if f)
        print(f"{w:26s} {len(mine):8d} {sum(len(v) for k, v in data.items() if k[0] == w):8d} {n['BOT']:4d} {n['SUSPECT']:7d} {n['UNSURE']:6d} {n['UNKNOWN']:7d}   "
              f"{m('length: median'):6.0f} {m('length: spread'):6.2f} {m('old: human words'):6.2f} {m('old: resemblance'):6.2f}")
    if only_labels:
        return
    t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(LAB / "style.parquet")]).fetchnumpy()
    kind, halves = t["kind"], np.array([half(a) for a in t["author"]])
    names = [c for c in t if c not in ("author", "kind")]
    by = {k: f for k, _, f in rows if f}
    models = defaultdict(list)
    for (w, n), f in by.items():
        if not w.startswith("real"):
            models[w.split("_")[0]].append(f)
    print(f"\nAUC against random accounts ({(kind == 'random').sum()}). Over 0.5: higher for bots. * = same direction, 0.05 or more, in both halves of the banned accounts")
    print(f"{'':52s} banned A, B " + "".join(f"{m + f' ({len(v)})':>14s}" for m, v in models.items()) + "    medians: random, banned, " + ", ".join(models))
    lines = []
    for c in names:
        v = np.ma.filled(t[c].astype(float), np.nan)
        ok = ~np.isnan(v)
        a = [auc(v[ok & (kind == "banned") & (halves == h)], v[ok & (kind == "random") & (halves == h)]) for h in (0, 1)]
        rnd = v[ok & (kind == "random")]
        lab = {m: np.array([x for f in fs if (x := f[c]) == x]) for m, fs in models.items()}
        b = [auc(x, rnd) if len(x) else 0.5 for x in lab.values()]
        star = "*" if min(abs(x - 0.5) for x in a) >= 0.05 and (a[0] > 0.5) == (a[1] > 0.5) else " "
        same = "same" if star == "*" and all((x > 0.5) == (a[0] > 0.5) and abs(x - 0.5) >= 0.1 for x in b) else ""
        lines.append((-max((abs(x - 0.5) for x in b), default=0), f"{c:50s} {star} {a[0]:.2f} {a[1]:.2f} " + "".join(f"{x:14.2f}" for x in b)
                      + f"    {np.median(rnd):8.2f} {np.nanmedian(v[kind == 'banned']):8.2f} " + " ".join(f"{np.median(x) if len(x) else 0:8.2f}" for x in lab.values()) + f"  {same}"))
    for _, line in sorted(lines):
        print(line)


if __name__ == "__main__":
    main("labels" in sys.argv)
