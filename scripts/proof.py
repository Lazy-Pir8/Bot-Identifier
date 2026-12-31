"""
The big proof of Basanos on a month it has never seen: five goals and the full statistics. Rules: docs/27, section 4.

Usage: BOUNCER_LIST=... python scripts/proof.py FOLDER NAME MONTH      after the exam of NAME, scripts/read_posts.py and scripts/ask_hand_rules.py
"""
import hashlib
import sys
from pathlib import Path

import duckdb
import numpy as np

import bouncer_list
from team import apply

FROZEN = "00045a45ce1c545d85340f5bc17916674b7f6bb3316762517ea0496737bc92ce"


def between(x, rng, draws: int = 2000) -> tuple[float, float]:
    """95% interval of a mean"""
    b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(draws)]
    return float(np.quantile(b, .025)), float(np.quantile(b, .975))


def main(folder: Path, name: str, month: str) -> None:
    file = folder / "best_team.joblib"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == FROZEN, "this is not the frozen file"
    d, h, rng = apply(file, folder, name, month), np.load(folder / f"hand_rules_{month}.npz"), np.random.default_rng(1)
    at = dict(zip(h["who"], h["x"][:, 0] == 2))
    k = np.array([a in at for a in d["who"]])
    who, y, argus, c, age = (d[q][k] for q in ("who", "y", "argus", "cell", "age"))
    now, r = np.array([at[a] for a in who]), ~y
    sure, any_ = argus & now, argus | now
    print(f"Basanos on {month}: {y.sum()} banned and {r.sum()} random accounts, {(~k).sum()} not asked, because the detector before has no verdict for them")
    say = lambda f, u: (lambda x, i: f"{x.mean():6.1%} ({i[0]:.1%} to {i[1]:.1%})")(x := f[u].astype(float), between(x, rng)) if u.sum() >= 30 else f"too few ({u.sum()})"
    print(f"{'':26s} | banned found (95% interval)  | random flagged (95% interval)")
    for t, f in (("almost surely", sure), ("maybe", any_ & ~sure), ("almost surely or maybe", any_), ("Argus alone", argus), ("detector before", now)):
        print(f"{t:26s} | {say(f, y)} | {say(f, r)}")
    crowds = {"20 or more posts": c == 4, "mostly over 18": c == 5, "under 30 days": age < 30, "under 90 days": age < 90, "over two years": age >= 730}
    print("\nrandom accounts flagged by crowd: almost surely | Argus | detector before")
    for t, u in crowds.items():
        print(f"  {t:18s} {(r & u).sum():5d} | {say(sure, r & u)} | {say(argus, r & u)} | {say(now, r & u)}")
    first = dict(duckdb.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))), strftime(to_timestamp(min(created_utc::BIGINT)) AT TIME ZONE 'UTC', '%Y-%m') FROM read_parquet(?, union_by_name = true) GROUP BY 1""",
                                [str(bouncer_list.FOLDER / "*.parquet")]).fetchall())
    when = np.array([first.get(a.lower(), "") for a in who])
    met = {str(a) for f in folder.glob(f"exam_{name}_20??-??.npz") if month not in f.name for a in np.load(f)["who"]}
    new = np.array([str(a) not in met for a in who])
    print("\nbanned accounts found: almost surely | almost surely or maybe | detector before")
    for t, u in (("reported before that month", (when != "") & (when < month)), ("reported in that month", when == month), ("reported later", when > month), ("in none of my older months", new), ("met in an older month", ~new)):
        print(f"  {t:27s} {(y & u).sum():5d} | {say(sure, y & u)} | {say(any_, y & u)} | {say(now, y & u)}")
    print(f"  random, in none of my older months {(r & new).sum()}: almost surely {say(sure, r & new)}, Argus {say(argus, r & new)}")
    high, gain = between(sure[r].astype(float), rng)[1], any_[y].astype(float) - now[y]
    low, ratio = between(gain, rng)[0], sure[y].mean() / max(sure[r].mean(), 1e-9)
    worst = max(((argus[r & crowds[t]].mean(), t) for t in ("20 or more posts", "mostly over 18", "under 90 days") if (r & crowds[t]).sum() >= 30), default=(np.nan, "no crowd is large enough"))
    goals = (("1. almost surely hits at most 1.5% of people", high <= .015, f"upper end {high:.2%}"), ("2. at least 20 times as often banned", ratio >= 20, f"{ratio:.1f} times"),
             ("3. Argus flags 2 to 4% of people", .02 <= argus[r].mean() <= .04, f"{argus[r].mean():.2%}"), ("4. at most 7% of each protected crowd", worst[0] <= .07, f"worst: {worst[1]}, {worst[0]:.1%}"),
             ("5. finds more than the detector before", low > 0, f"{gain.mean():+.1%}, lower end {low:+.1%}"))
    print("\nThe five goals:")
    for t, ok, v in goals:
        print(f"  {'PASSED' if ok else 'FAILED'}  {t}: {v}")
    print("BASANOS PASSED" if all(ok for _, ok, _ in goals) else "BASANOS DID NOT PASS")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
