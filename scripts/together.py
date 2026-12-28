"""
Deckard beside the detector as it is now (hand rules, learned model, batches): who is found if one of them says BOT? Results: docs/23, section 14.
The verdict of the present detector is the label that scripts/month_signals.py saved. Half B only.

Usage: python scripts/together.py FOLDER NAME MONTH ...      after scripts/build_next.py exam
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
if len(sys.argv) < 4:
    sys.exit(__doc__)
line = np.array(joblib.load(Path(sys.argv[1]) / f"{sys.argv[2]}.joblib")["limits"]["book"][.03])
for month in sys.argv[3:]:
    e = np.load(Path(sys.argv[1]) / f"exam_{sys.argv[2]}_{month}.npz")
    y, g = e["y"], 2 * e["other"] + e["short"]
    f = str(ROOT / "data" / "external" / f"stream_{month}" / "signals.parquet")
    cols = [r[0] for r in duckdb.execute("DESCRIBE SELECT * FROM read_parquet(?)", [f]).fetchall()]
    label = dict(duckdb.execute("SELECT author, label FROM read_parquet(?)", [f]).fetchall())
    now, deck = np.array([label.get(a) == "BOT" for a in e["who"]]), e["scores"][-1] > line[g]
    say = lambda u: f"{u[y].mean():.1%} / {u[~y].mean():.1%}"
    print(f"{month}, banned found / random flagged: present detector {say(now)}, Deckard {say(deck)}, one of them {say(now | deck)}, both {say(now & deck)}")
    if month == sys.argv[3]:
        print("  columns with rules:", [c for c in cols if "rule" in c.lower() or "reason" in c.lower() or "score" in c.lower() or "learn" in c.lower()][:12])
