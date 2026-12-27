"""
Do the differences seen in my own bots (own_bots.py) also separate really banned accounts from
random ones? Results: docs/12, section 9.

Usage: python scripts/own_bots_check.py FOLDER      stream_month.py folder with look.parquet or signals.parquet
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.platform_messages import written_by_the_account
from src.features.text_forensics import _kept, length_spread
from word_analysis import auc, half

LEAST = 15
FEATURES = {
    "length spread": length_spread,
    "comments under 40 characters": lambda t: st.mean(len(x) < 40 for x in t),
    "longest / median length": lambda t: max(map(len, t)) / max(st.median(map(len, t)), 1),
    "median / shortest length": lambda t: st.median(map(len, t)) / max(min(map(len, t)), 1),
    "comments with paragraphs": lambda t: st.mean("\n" in x.strip() for x in t),
    "says I, my, me": lambda t: st.mean(bool(re.search(r"\b(i|my|me|i'm|i've)\b", x, re.I)) for x in t),
    "question mark": lambda t: st.mean("?" in x for x in t),
    "link or quote": lambda t: st.mean(bool(re.search(r"https?://|^(>|&gt;)", x, re.M)) for x in t),
    "median length": lambda t: st.median(map(len, t)),
}


def main(folder: Path) -> None:
    file = next(f for f in (folder / "signals.parquet", folder / "look.parquet") if f.exists())
    group = dict(duckdb.execute("SELECT author, \"group\" FROM read_parquet(?) WHERE \"group\" IN ('random', 'BotBouncer list, banned', 'BotBouncer 2026, HUMAN')", [str(file)]).fetchall())
    own = [str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]
    texts: dict[str, list] = {}
    for a, body, sub in duckdb.execute("SELECT author, body, subreddit FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?) WHERE author IN (SELECT unnest(?))) ORDER BY created_utc DESC",
                                       [own, list(group)]).fetchall():
        texts.setdefault(a, []).append({"body": body, "subreddit": sub})
    rows = {}
    for a, c in texts.items():
        kept = _kept([x["body"] for x in written_by_the_account(c[:300])])[:50]
        if len(kept) >= LEAST:
            rows[a] = {n: f(kept) for n, f in FEATURES.items()}
    pick = lambda g, h=None: [a for a in rows if group[a] == g and (h is None or half(a) == h)]
    bots, rnd, people = "BotBouncer list, banned", "random", "BotBouncer 2026, HUMAN"
    print(f"{LEAST}+ comments: {len(pick(bots))} banned, {len(pick(rnd))} random, {len(pick(people))} verified people")
    homemade = {}
    folder_own = ROOT / "data" / "external" / "own_bots"
    for f in sorted(folder_own.glob("bots_*.json")):
        homemade[f.stem] = [{n: g(list(t.values())) for n, g in FEATURES.items()} for t in json.loads(f.read_text(encoding="utf-8")).values()]
    print(f"\n{'medians':30s} {'AUC A':>6s} {'AUC B':>6s} {'banned':>8s} {'random':>8s}" + "".join(f"{k[5:]:>12s}" for k in homemade))
    for n in FEATURES:
        v = lambda g, h=None: [rows[a][n] for a in pick(g, h)]
        print(f"{n:30s} {auc(v(bots, 0), v(rnd, 0)):6.2f} {auc(v(bots, 1), v(rnd, 1)):6.2f} {st.median(v(bots)):8.2f} {st.median(v(rnd)):8.2f}"
              + "".join(f"{st.median(r[n] for r in o):12.2f}" for o in homemade.values()))
    print("\nShare of accounts under a limit of length spread, median length 60+")
    for limit in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
        ok = lambda r, extra=True: r["length spread"] <= limit and r["median length"] >= 60 and extra
        s = lambda rs, test: sum(test(r) for r in rs) / max(len(rs), 1)
        sure = lambda r: ok(r, r["comments under 40 characters"] == 0)
        print(f"  {limit:.2f}  " + "  ".join(f"{name} {s(rs, ok):6.1%} / {s(rs, sure):6.1%}" for name, rs in
              ((("banned", [rows[a] for a in pick(bots)]), ("random", [rows[a] for a in pick(rnd)]), ("people", [rows[a] for a in pick(people)])) + tuple((k[5:], o) for k, o in homemade.items()))))
    print("  (second number: also no comment under 40 characters)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
