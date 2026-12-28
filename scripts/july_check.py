"""
The July exam once more, all detectors on exactly the same accounts, and three doubts about the posts. Nothing is learned here. Results: docs/22, section 28.

Usage: python scripts/july_check.py FOLDER NAME ARGUS_FILE MONTH
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P
from src.features.account_number import created

if len(sys.argv) != 5:
    sys.exit(__doc__)
folder, name, file, month = Path(sys.argv[1]), *sys.argv[2:]
d, data = joblib.load(folder / file), ROOT / "data" / "external" / f"stream_{month}"
who, y, s, g, h, names, _ = P.asked(folder, name, month)
new = np.array([a not in d["taught"] for a in who])
who, y, s, g, h = (v[new] for v in (who, y, s, g, h))
x = np.column_stack([s, g, *[h[:, names.index(k)] if k in names else np.full(len(h), np.nan) for k in d["names"]]])
judge = lambda x: np.mean([q.decision_function(x) for q in d["models"]], axis=0)
crowd = P.crowds(h, names)
con = duckdb.connect()
label = dict(con.execute("SELECT author, label FROM read_parquet(?)", [str(data / "signals.parquet")]).fetchall())
now = np.array([label.get(a) == "BOT" for a in who])
deck, argus = P.fair_share(s, y, g, crowd), P.fair_share(judge(x), y, g, crowd)
born = {a: (t - b) / 86400 for a, f, t in con.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) GROUP BY 1", [str(data / "own_kept.parquet")]).fetchall() if (b := created(f))}
age = np.array([born.get(a, np.nan) for a in who], float)
known = [i for i, k in enumerate(d["names"]) if k.startswith("title of a known")]
z = x.copy()
z[:, [i + 2 for i in known]] = np.nan
title = P.fair_share(judge(z), y, g, crowd)
print(f"{month}, {y.sum()} banned, {(~y).sum()} random that taught nobody. Found / flagged: present detector (own limit), {name}, {file}, the same without titles of known accounts")
for text, u in (("all", y == y), ("with a post", h[:, 0] > 0), ("without a post", h[:, 0] == 0), ("20 or more posts", crowd == 1), ("mostly over 18", crowd == 2), ("under 1 month", age < 30),
                ("1 month to 2 years", (age >= 30) & (age < 730)), ("over 2 years", age >= 730)):
    print(f"  {text:20s}{(u & y).sum():5d} /{(u & ~y).sum():5d} | " + " | ".join(f"{v[u & y].mean():.1%} / {v[u & ~y].mean():.1%}" for v in (now, deck, argus, title)))
