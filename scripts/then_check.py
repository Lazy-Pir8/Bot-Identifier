"""
Would then_and_now.py notice another writer? Share of pairs of different accounts under the same limit, also only accounts from the same subreddit or of like length. Results: docs/22, section 38.

Usage: python scripts/then_check.py FOLDER NAME OLD_MONTH
"""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from then_and_now import NEW, compare

folder, name, month = Path(sys.argv[1]), *sys.argv[2:4]
load = lambda m: (lambda e: dict(zip(e["key"], e["four"][:, :512].astype(float))))(np.load(folder / f"styleall_{m}.npz"))
old, new, kind, home = load(month), {}, {}, {}
for m in NEW:
    d = ROOT / "data" / "external" / f"stream_{m}"
    for a, v in load(m).items():
        if a in old:
            new.setdefault(a, []).append(v)
    kind |= dict(duckdb.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(d / "signals.parquet")]).fetchall())
    home |= dict(duckdb.execute("SELECT author, mode(subreddit) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1", [str(d / "own_kept.parquet"), list(new)]).fetchall())
new = {a: np.mean(v, axis=0) for a, v in new.items() if a in kind}
who = sorted(new)
y, like = np.array([kind[a] for a in who]), compare(old, new, who)
line, rng = np.quantile(like[~y], .03), np.random.default_rng(1)
first = dict(duckdb.execute("SELECT author, mode(subreddit) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1", [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), who]).fetchall())
pair = lambda ps: compare({k: old[a] for k, (a, _) in enumerate(ps)}, {k: new[b] for k, (_, b) in enumerate(ps)}, list(range(len(ps))))
mixed = [(a, b) for a, b in zip(who, rng.permutation(who)) if a != b]
print(f"limit {line:.3f}. Another writer is noticed: any two accounts {(pair(mixed) < line).mean():.1%} of {len(mixed)}")
by = {}
for b in who:
    by.setdefault(home[b], []).append(b)
near = [(a, rng.choice(by[first[a]])) for a in who if len(by.get(first[a], [])) > 1]
near = [(a, b) for a, b in near if a != b]
print(f"two accounts with the same main subreddit {(pair(near) < line).mean():.1%} of {len(near)}")
bot = [b for b, z in zip(who, y) if z]
e = {m: np.load(folder / f"exam_{name}_{m}.npz") for m in NEW}
lim, found = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03]), set()
for q in e.values():
    found |= set(q["who"][(q["scores"][-1] > lim[2 * q["other"] + q["short"]]) & q["y"]])
hot = [b for b in bot if b in found]
swap = [(a, rng.choice(hot)) for a, z in zip(who, y) if not z]
print(f"a real person of 2022, then a banned account that Deckard finds: {(pair(swap) < line).mean():.1%} of {len(swap)}")
o = np.load(folder / f"exam_{name}_{month}.npz")
f = dict(zip(o["who"], o["scores"][-1] > lim[2 * o["other"] + o["short"]]))
u = [a for a in bot if a in f]
print(f"banned in 2025, half B, in both years ({len(u)}): Deckard flags {np.mean([f[a] for a in u]):.1%} of them in {month} and {np.mean([a in found for a in u]):.1%} in 2025")
