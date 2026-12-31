"""
The fresh exam of the better Markov judge (more text + lost brackets) against the one of section 7. Rule and results: docs/27, section 8.

Usage: python scripts/markov_fresh.py MODEL FOLDER [ACCOUNTS PER GROUP] [second]      second: the second exam, with nobody and nothing from the first one; after scripts/markov_judge.py and scripts/markov_more.py all
"""
import hashlib
import random
import sys
from collections import defaultdict
from pathlib import Path

import duckdb
import joblib
import numpy as np

import memory_jumps as J
import memory_test as M
from markov_more import signs

DATA = Path(__file__).resolve().parents[1] / "data" / "external"
CLEAN = "trim(body) NOT IN ('', '[deleted]', '[removed]')"


def people(month: str, names: list[str], n: int) -> dict:
    out = defaultdict(list)
    for a, b in duckdb.execute(f"SELECT author, body FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) AND {CLEAN} ORDER BY created_utc DESC, id", [str(DATA / f"stream_{month}" / "own_kept.parquet"), names]).fetchall():
        out[a].append(b)
    return {a: out[a] for a in [a for a in names if len(out[a]) >= 20][:n]}


def fresh(folder: Path, second: bool = False) -> dict:
    late = [a for a, in duckdb.execute("""SELECT author FROM read_parquet(?) WHERE "group" = 'random' ORDER BY hash(author || 'surprise') LIMIT ? OFFSET 6000""", [str(DATA / "stream_2022-07" / "signals.parquet"), 20000 if second else 3500]).fetchall()]
    e = np.load(folder / "exam_next_1_2025-11.npz")
    seen = {k.split("|", 1)[1] for k in np.load(folder / "memory_jumps.npz")["key"]}
    if second:
        seen |= {k.split("|", 1)[1] for k in np.load(folder / "markov_fresh.npz")["key"]}
    now = [str(a) for a in e["who"][np.random.default_rng(2).permutation(np.flatnonzero(e["y"] == 0))] if str(a) not in seen]
    sets = {"new people, July 2022": people("2022-07", [a for a in late if a not in seen], 1500 if second else 700), "new people, November 2025": people("2025-11", now, 500)}
    by = defaultdict(list)
    for s, b in duckdb.execute(f"""SELECT subreddit, body FROM read_parquet(?) WHERE hash(author) % 100 = 0 AND author <> 'AutoModerator' AND length(body) BETWEEN 8 AND 600 AND {CLEAN}
            AND body NOT LIKE '%http%' AND body NOT LIKE '%u/%' ORDER BY created_utc, id""", [str(DATA / "stream_2025-11" / "own_kept.parquet")]).fetchall():
        by[s].append(b)
    from lab_old_times import pool
    old = set(pool()[0])
    subs = sorted(s for s, v in by.items() if len(v) >= 300 and s not in old)
    if second:
        used = {s for order in (1, 2, 3) for k in range(40) for s in random.Random(f"fresh {order} {k}").sample(subs, 4)}
        subs = [s for s in subs if s not in used]
    print(f"{len(subs)} subreddits of November 2025 that taught nothing", flush=True)
    for order in (1, 2, 3):
        for k in range(100 if second else 40):
            r, comments = random.Random(f"{'second' if second else 'fresh'} {order} {k}"), []
            for s in r.sample(subs, 4):
                follow = defaultdict(list)
                for t in by[s][:3000]:
                    w = [""] * order + t.split() + [""]
                    for j in range(len(w) - order):
                        follow[tuple(w[j:j + order])].append(w[j + order])
                comments += [J.chain(follow, order, r) for _ in range(12)]
            r.shuffle(comments)
            sets.setdefault(f"new chain {order}", {})[f"fresh{order}{k:02d}"] = comments
    return sets


def candidate(folder: Path) -> dict:
    """The better judge: taught and limited by the old data only, frozen at the first call"""
    file = folder / "markov_judge_2.joblib"
    if not file.exists():
        from sklearn.ensemble import HistGradientBoostingClassifier
        z, sets = np.load(folder / "markov_more.npz"), J.groups(folder)
        s, who = np.array([k.split("|")[0] for k in z["key"]]), [k.split("|", 1) for k in z["key"]]
        x = np.column_stack([z["x"], [signs([c["body"] for c in sets[g][a][:48]])[1] for g, a in who]])
        teach = np.char.endswith(s, "taught")
        y = teach & (s != "random, taught")
        weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
        judges = [HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach], y[teach], sample_weight=weight) for q in range(3)]
        v = np.mean([j.decision_function(x) for j in judges], axis=0)
        limit = float(np.quantile(v[s == "random, exam"], .99))
        joblib.dump({"judges": judges, "limit": limit, "real": float((v > limit)[s == "Markov, exam"].mean())}, file, compress=3)
    print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")
    return joblib.load(file)


def main(model: str, folder: Path, most: int = 10 ** 6, second: bool = False) -> None:
    sets = fresh(folder, second)
    keys = [(s, a) for s, v in sets.items() for a in list(v)[:most]]
    s = np.array([k[0] for k in keys])
    file = folder / f"markov_{'second' if second else 'fresh'}{'' if most == 10 ** 6 else f'_{most}'}.npz"
    if not file.exists():
        M.numbers, M.NAMES = J.numbers, J.NAMES
        ask, x = M.reader(model), {}
        for name, n, words in (("before", M.COMMENTS, M.WORDS), ("more", 48, 1600)):
            M.WORDS, rng = words, np.random.default_rng(1)
            x[name] = np.array([ask([t[:300] for t in sets[g][a][:n]], rng) for g, a in keys])
        np.savez(file, key=np.array(["|".join(k) for k in keys]), **x)
    z = np.load(file)
    assert list(z["key"]) == ["|".join(k) for k in keys]
    old, new = joblib.load(folder / "markov_judge.joblib"), candidate(folder)
    x = {"before": z["before"], "more": np.column_stack([z["more"], [signs(sets[g][a][:48])[1] for g, a in keys]])}
    hit = {k: np.mean([j.decision_function(x[k]) for j in d["judges"]], axis=0) > d["limit"] for k, d in (("before", old), ("more", new))}
    f = {k: {g: h[s == g].mean() for g in sets} for k, h in hit.items()}
    rng = np.random.default_rng(1)
    for g in sets:
        u = np.flatnonzero(s == g)
        q = [np.quantile([h[rng.choice(u, len(u))].mean() for _ in range(2000)], [.025, .975]) for h in hit.values()]
        print(f"{g:26s} {len(u):4d} | " + " | ".join(f"{t} {f[t][g]:.1%} ({a:.1%} to {b:.1%})" for t, (a, b) in zip(hit, q)))
    print(f"28 real Markov bots with the new judge: {new['real']:.1%}")
    goals = {"three words at least 10 points better": f["more"]["new chain 3"] - f["before"]["new chain 3"] >= .1 - 1e-9, "two words at most 3 points worse": f["more"]["new chain 2"] - f["before"]["new chain 2"] >= -.03 - 1e-9,
             "real Markov bots not worse": new["real"] >= 1, "at most 1.5% of new people of July 2022": f["more"]["new people, July 2022"] <= .015}
    if second:       # docs/24, point 25, step 3b: against the old judge and not against a fixed number
        people = np.char.startswith(s, "new people")
        more = hit["more"][people].mean() - hit["before"][people].mean()
        print(f"{people.sum()} new people together: {hit['before'][people].mean():.2%} -> {hit['more'][people].mean():.2%}")
        goals = {"three words at least 10 points better": goals["three words at least 10 points better"], "one and two words not worse": all(f["more"][g] >= f["before"][g] for g in ("new chain 1", "new chain 2")),
                 "real Markov bots not worse": new["real"] >= 1, "at most 0.3 points more people than the old judge": more <= .003}
    print("\n".join(f"{'passed' if v else 'FAILED'}: {k}" for k, v in goals.items()))
    print("The new judge goes in" if all(goals.values()) else "The old judge stays")


if __name__ == "__main__":
    more = [a for a in sys.argv[3:] if a != "second"]
    if len(sys.argv) < 3 or len(more) > 1:
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]), *map(int, more), second="second" in sys.argv)
