"""
Which banned accounts does Basanos miss on a month, by account age? Looked at after the proof, decides nothing. Results: docs/27, section 4.

Usage: BOUNCER_LIST=... python scripts/proof_by_age.py FOLDER NAME MONTH
"""
import sys
from pathlib import Path

import numpy as np

from team import apply

folder, name, month = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
d, h = apply(folder / "best_team.joblib", folder, name, month), np.load(folder / f"hand_rules_{month}.npz")
at = dict(zip(h["who"], h["x"][:, 0] == 2))
k = np.array([a in at for a in d["who"]])
y, argus, age = (d[q][k] for q in ("y", "argus", "age"))
now = np.array([at[a] for a in d["who"][k]])
sure, both = argus & now, argus | now
print(f"{month}, unknown age: {np.isnan(age[y]).sum()} banned, {np.isnan(age[~y]).sum()} random\naccount age | share of banned, of random | banned found: almost surely, with maybe | random flagged: almost surely, with maybe")
for t, u in (("under 90 days", age < 90), ("90 days to 1 year", (age >= 90) & (age < 365)), ("1 to 2 years", (age >= 365) & (age < 730)), ("over 2 years", age >= 730)):
    print(f"{t:18s} | {u[y].mean():5.1%} {u[~y].mean():5.1%} | {sure[y & u].mean():5.1%} {both[y & u].mean():5.1%} | {sure[~y & u].mean():5.1%} {both[~y & u].mean():5.1%}")
