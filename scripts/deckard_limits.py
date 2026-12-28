"""
Own limits for heavy posters and over 18 posters for Deckard alone: from half B of August to December, checked on July. Results: docs/22, section 32.

Usage: python scripts/deckard_limits.py FOLDER NAME      writes FOLDER/deckard_fair.json
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 3:
    sys.exit(__doc__)
folder, name = Path(sys.argv[1]), sys.argv[2]
line = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])


def month(m):
    _, y, s, g, h, n, _ = P.asked(folder, name, m)
    return y, s, g, P.crowds(h, n)


y, s, g, c = (np.concatenate(v) for v in zip(*[month(f"2025-{k:02d}") for k in range(8, 13)]))
fair = {k: float(np.quantile(s[~y & (c == i)], .94)) for i, k in ((1, "20 or more posts"), (2, "mostly over 18"))}
(folder / "deckard_fair.json").write_text(json.dumps(fair))
print("limits:", fair)
for text, (y, s, g, c) in (("August to December", (y, s, g, c)), ("July", month("2025-07"))):
    own = np.where(c == 0, line[g], np.maximum(line[g], np.array([0, *fair.values()])[c]))      # never looser than before
    for t, u in (("all", c >= 0), ("20 or more posts", c == 1), ("mostly over 18", c == 2)):
        print(f"{text}, {t}: {(u & y).sum()} / {(u & ~y).sum()} | before {(s > line[g])[u & y].mean():.1%} / {(s > line[g])[u & ~y].mean():.1%} | fair {(s > own)[u & y].mean():.1%} / {(s > own)[u & ~y].mean():.1%}")
