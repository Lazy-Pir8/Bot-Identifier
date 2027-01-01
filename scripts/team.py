"""
The team for modern accounts: Argus who reads and the detector of now, with fair limits for heavy posters, over 18 posters and newcomers. Plan and results: docs/27.

Usage: python scripts/team.py scores FOLDER NAME MONTH [MONTH ...]    Argus learns from the other months of July to December; writes FOLDER/team_MONTH.npz
       python scripts/team.py june FOLDER NAME MONTH [MONTH ...]      the same, but June teaches too; writes FOLDER/team7_MONTH.npz
       python scripts/team.py freeze FOLDER NAME FILE                 once: Argus from June to December, all limits, and the judge for old text bots
       python scripts/team.py test FOLDER [team7]                     limits from the learned months, tested on the month itself
"""
import hashlib
import sys
import time
from pathlib import Path

import duckdb
import joblib
import numpy as np

from argus_reads import MONTHS, P, ROOT, judged, learn_books, part, read, table
from src.features.account_number import created

NEW, ALL, FAIR = 90, .03, .05          # days, share of all random accounts, most of a protected crowd


def ages(month: str) -> dict:
    con, file = duckdb.connect(), str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet")
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    if "author_fullname" not in {r[0] for r in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [file]).fetchall()}:
        return {}
    return {a: (t - b) / 86400 for a, n, t in con.execute("SELECT author, any_value(author_fullname), max(created_utc) FROM read_parquet(?) GROUP BY 1", [file]).fetchall() if (b := created(n))}


def scores(folder: Path, name: str, months: list[str], teachers=MONTHS, to: str = "team") -> None:
    R = {m: read(folder, name, m, m in teachers) for m in sorted({*teachers, *months})}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    age = {m: ages(m) for m in R}
    for m in months:
        begun, rest = time.time(), [k for k in teachers if k != m]
        x = {k: table(R[k][1], learn_books([R[q][0] for q in rest if q != k]), names) for k in [*rest, m]}
        X, Y, W = np.concatenate([x[k] for k in rest]), np.concatenate([R[k][1]["y"] for k in rest]), np.concatenate([part(R[k][1]["who"]) for k in rest])
        judges = [[P.trees(r).fit(X[u], Y[u]) for r in range(3) if (u := (W != k) & (np.random.default_rng(r).random(len(X)) < .8)).any()] for k in range(5)]
        out = {}
        for t, ks in (("learned", rest), ("tested", [m])):
            b = [R[k][1] for k in ks]
            who = np.concatenate([q["who"] for q in b])
            out |= {f"{t} who": who, f"{t} month": np.concatenate([[k] * len(R[k][1]["y"]) for k in ks]), f"{t} y": np.concatenate([q["y"] for q in b]).astype(bool), f"{t} cell": np.concatenate([q["cell"] for q in b]),
                    f"{t} age": np.concatenate([[age[k].get(a, np.nan) for a in R[k][1]["who"]] for k in ks]).astype(float),
                    f"{t} v": judged(judges, np.concatenate([x[k] for k in ks]), part(who))}      # accounts of the learned months are judged by trees that do not know them
        np.savez(folder / f"{to}_{m}.npz", **out)
        print(f"{m}: {time.time() - begun:.0f} s", flush=True)


def fair_limits(v, y, cell, age, share=ALL, fair=FAIR, new=NEW) -> dict:
    """a limit for each group; the protected crowds are flagged at most at 'fair', and everybody else so that 'share' of all people is flagged"""
    r, young = ~y, age < new
    line = {c: np.quantile(v[r & (cell == c)], 1 - fair) for c in (4, 5)}
    line["new"] = np.quantile(v[r & young], 1 - fair) if new and (r & young).any() else -np.inf      # some months have no ages
    safe = (cell > 3) | young if new else cell > 3
    left = max(.002, (share * r.sum() - (r & safe & (v > limit_of(cell, age, line, new))).sum()) / (r & ~safe).sum())
    for c in range(4):
        line[c] = np.quantile(v[r & (cell == c) & ~safe], 1 - left)
    return line


def limit_of(cell, age, line, new=NEW):
    """the strictest limit of all groups an account belongs to"""
    own = np.array([line.get(c, -np.inf) for c in cell])
    return np.where(age < new, np.maximum(own, line["new"]), own) if new else own


def freeze(folder: Path, name: str, file: Path) -> None:
    """learned from June to December 2025, never changed again. The judge for old text bots is in the same file"""
    from old_team import text_judge
    if file.exists():
        sys.exit("frozen already")
    months = ("2025-06",) + MONTHS
    R = {m: read(folder, name, m, True) for m in months}
    names = [n for n in R[MONTHS[0]][1]["names"] if all(n in r[1]["names"] for r in R.values())]
    X = np.concatenate([table(R[m][1], learn_books([R[k][0] for k in months if k != m]), names) for m in months])
    y, p, c = (np.concatenate(v) for v in zip(*[(b["y"].astype(bool), part(b["who"]), b["cell"]) for _, b in R.values()]))
    age = np.concatenate([[at.get(a, np.nan) for a in R[m][1]["who"]] for m in months for at in [ages(m)]]).astype(float)
    judges = [[P.trees(r).fit(X[u], y[u]) for r in range(3) if (u := (p != k) & (np.random.default_rng(r).random(len(X)) < .8)).any()] for k in range(5)]
    v = judged(judges, X, p)
    line = fair_limits(v, y, c, age)
    old, old_line, *_ = text_judge(folder)
    joblib.dump({"names": names, "months": months, "books": learn_books([r[0] for r in R.values()]), "judges": judges, "limits": line, "new": NEW, "old judges": old, "old limit": old_line}, file, compress=3)
    f = v > limit_of(c, age, line)
    print(f"learned from {y.sum()} banned and {(~y).sum()} random accounts, judged by trees that do not know them: {f[y].mean():.1%} / {f[~y].mean():.1%}\nlimits: " + ", ".join(f"{k} {q:.3f}" for k, q in line.items()) + f", old text bots {old_line:.3f}")


def apply(file: Path, folder: Path, name: str, month: str) -> dict:
    """the frozen Argus of the team on the accounts of the exam of a month: names, banned, BOT or not, crowd, age in days"""
    d = joblib.load(file)
    b, at = read(folder, name, month, False)[1], ages(month)
    age = np.array([at.get(a, np.nan) for a in b["who"]], float)
    v = judged(d["judges"], table(b, d["books"], d["names"]), part(b["who"]))
    return {"who": b["who"], "y": b["y"].astype(bool), "argus": v > limit_of(b["cell"], age, d["limits"], d["new"]), "cell": b["cell"], "age": age, "v": v}


def test(folder: Path, source: str = "team") -> None:
    gains = {}
    for m in (*MONTHS, "2025-06"):
        d, h = np.load(folder / f"{source}_{m}.npz"), np.load(folder / f"hand_rules_{m}.npz")
        at = dict(zip(h["who"], h["x"][:, 0] == 2))
        i = np.array([a in at for a in d["tested who"]])
        y, c, age, v = (d[f"tested {k}"][i] for k in ("y", "cell", "age", "v"))
        now = np.array([at[a] for a in d["tested who"][i]])
        L = [d[f"learned {k}"] for k in ("v", "y", "cell", "age")]
        flags = {"detector of now": now}
        for text, new, fair in (("Argus, no rule for newcomers", 0, .06), ("Argus, fair to newcomers too", NEW, FAIR)):
            flags[text] = v > limit_of(c, age, fair_limits(*L, new=new, fair=fair), new)
        a = flags["Argus, fair to newcomers too"]
        flags |= {"both say BOT": a & now, "at least one": a | now}
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random")
        for t, f in flags.items():
            rate = lambda u: f"{f[~y & u].mean():5.1%}" if (~y & u).sum() >= 30 else "    -"
            print(f"  {t:30s} banned {f[y].mean():5.1%}, random {f[~y].mean():4.1%} | random: heavy posters {rate(c == 4)}, over 18 {rate(c == 5)}, under 30 days {rate(age < 30)}, under 90 days {rate(age < 90)}")
            gains.setdefault(t, []).append((f[y], f[~y], m))
    print("mean of July to December:")
    for t, g in gains.items():
        g = [(b, r) for b, r, m in g if m in MONTHS]
        print(f"  {t:30s} banned {np.mean([b.mean() for b, _ in g]):5.1%}, random {np.mean([r.mean() for _, r in g]):4.1%}")


if __name__ == "__main__":
    q = np.random.default_rng(0)
    v, y, c, a = q.normal(size=9000), np.zeros(9000, bool), q.integers(0, 6, 9000), q.uniform(0, 900, 9000)
    f = v > limit_of(c, a, fair_limits(v, y, c, a))
    assert abs(f.mean() - .03) < .003 and f[a < 90].mean() <= .055 and f[c == 4].mean() <= .055
    if sys.argv[1:2] == ["scores"] and len(sys.argv) > 4:
        scores(Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
    elif sys.argv[1:2] == ["june"] and len(sys.argv) > 4:
        scores(Path(sys.argv[2]), sys.argv[3], sys.argv[4:], ("2025-06",) + MONTHS, "team7")
    elif sys.argv[1:2] == ["freeze"] and len(sys.argv) == 5:
        file = Path(sys.argv[2]) / sys.argv[4]
        freeze(Path(sys.argv[2]), sys.argv[3], file)
        print(f"{file.name}, sha256 {hashlib.sha256(file.read_bytes()).hexdigest()}")
    elif sys.argv[1:2] == ["test"] and len(sys.argv) in (3, 4):
        test(Path(sys.argv[2]), *sys.argv[3:])
    else:
        sys.exit(__doc__)
