"""
Types of accounts that write very short comments, and how many of each the detector's text and learned
rules find. Half B only, which the learned model never saw. Results: docs/17.

Usage: python scripts/short_types.py
"""
import re
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from points_model import COLUMNS, OUT
from src.models.learned import _model, _sum

NAMING = re.compile(r"bossfights|namethis|namemy|petname|animalname|captionthis|albumcovers|orangebrain", re.I)
ANIMALS = re.compile(r"cat|dog|animal|cute|awww?$|pup|kitt", re.I)
ADULT = re.compile(r"nsfw|gonewild|gw\b|sex|nude|porn|slut|boob|tits|ass\b|cock|dick|horny|onlyfans|milf|goon|hookup|kink|fetish|xxx|naked|hot|babe|fans|hoes|thick|bbw|r4r|dirty|cum", re.I)


def main() -> None:
    t = duckdb.execute("SELECT * FROM read_parquet(?) WHERE h = 1 AND \"set\" IN ('banned', 'random')", [str(OUT)]).fetchnumpy()
    names, model = [c for c in t if c not in COLUMNS], _model()
    m = np.column_stack([np.ma.filled(t[c].astype(float), np.nan) for c in model["habits"]])
    v = lambda c: m[:, model["habits"].index(c)]
    short, ban = v("median length") < 40, np.asarray(t["set"]).astype(str) == "banned"
    limit = np.where(short, model["limits"]["0.01"]["short"], model["limits"]["0.01"]["others"])
    limit = limit + model["limits"]["0.01"]["busy"] * (np.nan_to_num(v("comments a day")) >= 12)
    new = np.array([_sum(list(r)) for r in m]) > limit
    old = np.asarray(t["old_rules"]) == 1
    sub = [str(s) for s in t["sub"]]
    place = np.array(["names" if NAMING.search(s) else "adult" if ADULT.search(s) else "animals" if ANIMALS.search(s) else "" for s in sub])
    contact = np.nan_to_num(v("asks for contact")) >= 0.2
    kinds = [("invents names for pictures", place == "names"), ("asks for contact", contact), ("adult subreddits", place == "adult"),
             ("animal pictures", place == "animals"), ("only emoji or marks, 30%+", np.nan_to_num(v("only emoji or marks")) >= 0.3), ("other", np.ones(len(m), bool))]
    left = short.copy()
    print(f"{'type, first match counts':30s} banned  share | random  share | found: rules, learned, either | random flagged")
    for name, g in kinds + [("ALL SHORT", None), ("ALL OTHERS", None)]:
        u = short if name == "ALL SHORT" else ~short if name == "ALL OTHERS" else left & g
        b, r = u & ban, u & ~ban
        tot = lambda k: (short & k).sum() if name != "ALL OTHERS" else (~short & k).sum()
        print(f"{name:30s} {b.sum():6d}  {b.sum() / tot(ban):5.1%} | {r.sum():6d}  {r.sum() / tot(~ban):5.1%} | {old[b].mean():5.1%}  {new[b].mean():5.1%}  {(old | new)[b].mean():5.1%} | {(old | new)[r].mean():5.1%}")
        if name not in ("ALL SHORT", "ALL OTHERS"):
            left &= ~g
    j = model["habits"]
    use = {}
    for tree in model["trees"]:
        for n in tree:
            if n[0] >= 0:
                use[j[n[0]]] = use.get(j[n[0]], 0) + 1
    print("\nused most in the trees:", ", ".join(f"{k} {n}" for k, n in sorted(use.items(), key=lambda x: -x[1])[:14]))


if __name__ == "__main__":
    main()
