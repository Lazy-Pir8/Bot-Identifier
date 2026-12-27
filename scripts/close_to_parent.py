"""
Closeness to the comment that is answered, for real accounts. The bot lab found that rephrasing bots repeat
the words of what they answer (lab_context.py). Do really banned accounts do so? Results: docs/15.

Share of a reply's content words that also stand in the parent comment, minus the same share for the parent of
another reply of the same account. Only replies to comments that were kept, at least 8 per account.

Usage: python scripts/close_to_parent.py FOLDER     a stream_month.py folder
"""
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_context import words
from lab_results import LAB
from src.features.text_forensics import even_length, is_erased
from word_analysis import auc, half

LIMITS = (0.12, 0.15, 0.2, 0.25, 0.3)


def main(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    files = lambda p: [str(f) for f in sorted(folder.glob(f"{p}_*.parquet"))][:-1]
    pairs = defaultdict(list)
    for a, k, body, parent in con.execute("""
        SELECT s.author, s.kind, o.body, p.body FROM read_parquet(?) s
        JOIN (SELECT DISTINCT ON (id) * FROM read_parquet(?)) o USING (author)
        JOIN (SELECT DISTINCT ON (id) id, body, author FROM read_parquet(?)) p ON o.parent_id = 't1_' || p.id
        WHERE p.author <> o.author ORDER BY o.created_utc DESC""", [str(LAB / "style.parquet"), files("own"), files("parents")]).fetchall():
        if len(h := pairs[a, k]) < 100 and not is_erased(body) and not is_erased(parent):
            h.append((words(body), words(parent), body))
    got = defaultdict(list)
    for (a, k), h in pairs.items():
        v = []
        for i, (w, p, _) in enumerate(h):
            other = h[(i + len(h) // 2) % len(h)][1]
            if len(w) >= 3 and len(p) >= 3:
                v.append((len(w & p) - len(w & other)) / len(w))
        if len(v) >= 8:
            got[k, half(a)].append((st.mean(v), even_length([t for *_, t in h])))
    for h in (0, 1):
        b, r = (np.array(got[k, h]) for k in ("banned", "random"))
        print(f"half {'AB'[h]}: banned {len(b)}, median {np.median(b[:, 0]):.3f}; random {len(r)}, median {np.median(r[:, 0]):.3f}; AUC {auc(b[:, 0], r[:, 0]):.2f}")
        for x in LIMITS:
            print(f"   {x:.2f} or more: banned {(b[:, 0] >= x).sum()} ({(b[:, 0] >= x).mean():.1%}), random {(r[:, 0] >= x).sum()} ({(r[:, 0] >= x).mean():.1%});  not found by even length: {((b[:, 0] >= x) & (b[:, 1] == 0)).sum()}, {((r[:, 0] >= x) & (r[:, 1] == 0)).sum()}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
