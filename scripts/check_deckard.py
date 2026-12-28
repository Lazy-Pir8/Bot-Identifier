"""
Does Deckard in src say the same as in its exam? 200 banned and 200 random accounts of a month. Results: docs/22, section 32.

Usage: python scripts/check_deckard.py FOLDER MONTH      needs DECKARD_FOLDER and DECKARD_PACKAGES
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.models import deckard as D

if len(sys.argv) != 3 or not (loaded := D._load()):
    sys.exit(__doc__)
e = np.load(Path(sys.argv[1]) / f"exam_next_1_{sys.argv[2]}.npz")
rng = np.random.default_rng(3)
i = np.concatenate([rng.choice(np.flatnonzero(e["y"] == k), 200, replace=False) for k in (True, False)])
hist: dict = {}
for a, *c in duckdb.execute("""SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id, coalesce(score, 0), coalesce(edited, false), is_submitter FROM read_parquet(?)
        WHERE author IN (SELECT unnest(?)) QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""",
                            [str(ROOT / "data" / "external" / f"stream_{sys.argv[2]}" / "own_kept.parquet"), [str(a) for a in e["who"][i]]]).fetchall():
    hist.setdefault(a, []).append(dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id", "score", "edited", "is_submitter"), c)))
got = D.raw_scores([(str(e["who"][k]), hist[e["who"][k]]) for k in i], loaded)
new, old, line = np.array([g[1] for g in got]), e["scores"][-1][i], np.array(loaded[0]["limits"]["book"][.03])[[g[3] for g in got]]
print(f"{len(i)} accounts: largest difference of the score {np.abs(new - old).max():.4f}, median {np.median(np.abs(new - old)):.5f}, same verdict for {((new > line) == (old > line)).sum()}, same group for {(np.array([g[3] for g in got]) == (2 * e['other'] + e['short'])[i]).sum()}")
