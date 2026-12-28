"""
Is the Deckard in src the one that took the exam? The same accounts through src/models/deckard.py, against the scores of the exam. Results: docs/22, section 32.

Usage: DECKARD_FOLDER=... DECKARD_PACKAGES=... python scripts/deckard_same.py FOLDER NAME MONTH [ACCOUNTS]
"""
import sys
import time
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.models import deckard

if len(sys.argv) not in (4, 5):
    sys.exit(__doc__)
folder, name, month, n = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int((sys.argv[4:] or [300])[0])
e = np.load(folder / f"exam_{name}_{month}.npz")
i = np.random.default_rng(3).choice(len(e["who"]), n, replace=False)
hist: dict = {}
for a, *c in duckdb.execute("""SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id, coalesce(score, 0), coalesce(edited, false), is_submitter FROM read_parquet(?)
        WHERE author IN (SELECT unnest(?)) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""",
                            [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), list(e["who"][i])]).fetchall():
    hist.setdefault(a, []).append(dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id", "score", "edited", "is_submitter"), c)))
loaded = deckard._load() or sys.exit("Deckard is not here")
now = time.time()
got = deckard.raw_scores([(a, hist[a]) for a in e["who"][i]], loaded)
print(f"{n} accounts in {time.time() - now:.0f} s")
g = np.array([r[3] for r in got])
book, line = np.array([r[1] for r in got]), np.array(loaded[0]["limits"]["book"][.03])[g]
exam = e["scores"][-1][i]
print(f"groups equal: {(g == 2 * e['other'][i] + e['short'][i]).all()}, largest difference of the score {np.abs(book - exam).max():.4f}, median {np.median(np.abs(book - exam)):.5f}, BOT verdicts that differ: {((book > line) != (exam > line)).sum()} of {n}")
one = time.time()
print("one account alone:", deckard.deckard_score(e["who"][i][0], hist[e["who"][i][0]], []) is not None, f"{time.time() - one:.2f} s")
