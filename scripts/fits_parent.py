"""
Old accounts that write normally: does GPT-2 find an answer more likely after the comment it really answers than after another one? Plan and results: docs/27, sections 10 and 13.

Usage: python scripts/fits_parent.py MODEL FOLDER [ACCOUNTS PER GROUP]
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

from surprise import LINK
from team import fair_limits, limit_of

DATA = Path(__file__).resolve().parents[1] / "data" / "external"
MONTHS, ANSWERS, LEAST, SIZE = ("2025-09", "2025-11"), 20, 8, 32
NAMES = ("real parent helps", "helps how often", "spread", "likely with the parent")


def accounts(folder: Path, m: str, most: int) -> dict:
    """the tested half: old, normal comments, not in the protected crowds"""
    d, h = np.load(folder / f"team_{m}.npz"), np.load(folder / f"hand_rules_{m}.npz")
    at = dict(zip(h["who"], h["x"][:, 0] == 2))
    who, v, y, cell, age = (d[f"tested {q}"] for q in ("who", "v", "y", "cell", "age"))
    line = fair_limits(*[d[f"learned {q}"] for q in ("v", "y", "cell", "age")])
    size = dict(duckdb.execute("SELECT author, median(length(body)) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1 HAVING count(*) >= 10", [str(DATA / f"stream_{m}" / "own_kept.parquet"), [str(a) for a in who]]).fetchall())
    u = np.array([size.get(str(a), 0) >= 40 and a in at for a in who]) & (age >= 730) & (cell <= 3)
    k = np.concatenate([np.random.default_rng(1).permutation(np.flatnonzero(u & (y == b)))[:most] for b in (1, 0)])
    return {"who": who[k].astype(str), "v": v[k], "y": y[k].astype(bool), "now": (v > limit_of(cell, age, line))[k], "rules": np.array([at[a] for a in who[k]])}


def pairs(m: str, who: list[str]) -> dict:
    """{account: [(answer, real parent, another parent of the same subreddit)]}"""
    s = DATA / f"stream_{m}"
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '3GB'")
    rows = con.execute("""SELECT o.author, o.subreddit, o.id, left(o.body, 200), p.id, p.body FROM read_parquet(?) o JOIN read_parquet(?) p ON p.id = substr(o.parent_id, 4)
        WHERE o.author IN (SELECT unnest(?)) AND o.parent_id LIKE 't1_%' AND length(o.body) >= 20 AND length(p.body) >= 20 AND p.author <> o.author AND p.body NOT IN ('[deleted]', '[removed]') AND o.body NOT IN ('[deleted]', '[removed]')
        QUALIFY row_number() OVER (PARTITION BY o.author ORDER BY hash(o.id)) <= 60 ORDER BY o.author, hash(o.id)""", [str(s / "own_kept.parquet"), str(s / "parents_kept.parquet"), who]).fetchall()
    pool, out = {}, {}
    for _, sub, _, _, pid, text in rows:
        pool.setdefault(sub, {})[pid] = text
    for a, sub, i, text, pid, parent in rows:
        others = [t for q, t in pool[sub].items() if q != pid and t != parent]
        if others and len(out.setdefault(a, [])) < ANSWERS:
            out[a].append((text, parent, others[int(np.random.default_rng(int(i, 36)).integers(len(others)))]))
    return out


def reader(model: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    words = AutoTokenizer.from_pretrained(model, trust_remote_code=False)
    net = AutoModelForCausalLM.from_pretrained(model, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()

    @torch.no_grad()
    def likely(jobs: list[tuple[str, str]]) -> np.ndarray:
        """mean log-probability per token of each answer after its context"""
        out = np.zeros(len(jobs))
        ids = [(words(LINK.sub("", c).strip() + "\n\n")["input_ids"][-60:], words(LINK.sub("", t).strip())["input_ids"][:60]) for c, t in jobs]
        order = sorted(range(len(jobs)), key=lambda i: len(ids[i][0]) + len(ids[i][1]))
        for j in range(0, len(order), SIZE):
            some = order[j:j + SIZE]
            full = [ids[i][0] + ids[i][1] for i in some]
            long = max(map(len, full))
            x = torch.tensor([f + [0] * (long - len(f)) for f in full], device="cuda")
            p = net(x).logits[:, :-1].float().log_softmax(-1).gather(-1, x[:, 1:, None])[..., 0].cpu().numpy()
            for r, i in enumerate(some):
                c, n = len(ids[i][0]), len(ids[i][1])
                out[i] = p[r, c - 1:c + n - 1].mean() if n else np.nan
        return out
    return likely


def numbers(real: np.ndarray, other: np.ndarray) -> np.ndarray:
    d = real - other
    d, real = d[~np.isnan(d)], real[~np.isnan(d)]
    return np.array([d.mean(), (d > 0).mean(), d.std(), real.mean()]) if len(d) >= LEAST else np.full(4, np.nan)


def judge(x, y, teach):
    from sklearn.ensemble import HistGradientBoostingClassifier
    w = np.where(y[teach], (~y[teach]).sum() / y[teach].sum(), 1)
    return HistGradientBoostingClassifier(random_state=1, max_depth=2, learning_rate=.05, max_iter=80, min_samples_leaf=20).fit(x[teach], y[teach], sample_weight=w).decision_function(x)


def compare(a: dict, x: np.ndarray, use: np.ndarray) -> dict:
    """gain in points over Argus's own frozen limits, together with the detector before: {way: (banned, random)}, mean of 20 cuts"""
    v, y, now, rules, x = a["v"][use], a["y"][use], a["now"][use], a["rules"][use], x[use]
    out = {}
    for turn in range(20):
        rng = np.random.default_rng(turn)
        fold, mixed = rng.random(len(y)) < .5, x[rng.permutation(len(y))]
        for way, z in (("Argus's score alone", v[:, None]), ("with the numbers", np.column_stack([v, x])), ("shuffled numbers", np.column_stack([v, mixed]))):
            new = np.zeros(len(y), bool)
            for f in (fold, ~fold):
                s = judge(z, y, f)
                new[~f] = (s > np.quantile(s[~f & ~y], 1 - now[~y].mean()))[~f]      # equally strict in the tested half
            out.setdefault(way, []).append([((new | rules)[k].mean() - (now | rules)[k].mean()) * 100 for k in (y, ~y)])
    return {k: np.mean(q, axis=0) for k, q in out.items()}


def main(model: str, folder: Path, most: int = 400) -> None:
    from surprise import auc
    likely, good = reader(model), []
    old = {a for a, in duckdb.execute("SELECT DISTINCT author FROM read_parquet(?)", [str(DATA / "stream_2022-07" / "own_kept.parquet")]).fetchall()}
    for m in MONTHS:
        a = accounts(folder, m, most)
        p = pairs(m, list(a["who"]))
        file = folder / f"fits_{m}{'' if most == 400 else f'_{most}'}.npz"
        if not file.exists():
            jobs = [(c, t) for w in a["who"] for t, real, other in p.get(w, []) for c in (real, other)]
            s, x, i = likely(jobs), [], 0
            for w in a["who"]:
                n = len(p.get(w, []))
                x.append(numbers(s[i:i + 2 * n:2], s[i + 1:i + 2 * n:2]))
                i += 2 * n
            np.savez(file, who=a["who"], x=np.array(x))
        x = np.load(file)["x"]
        ok, y, doubt = ~np.isnan(x[:, 0]), a["y"], np.array([w in old for w in a["who"]])
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random; with {LEAST} or more answers {ok[y].mean():.0%} / {ok[~y].mean():.0%}; doubtful {(doubt & y).sum()}")
        for k, t in enumerate(NAMES):
            b, r = x[ok & y, k], x[ok & ~y, k]
            print(f"   {t}: median {np.median(b):.3f} / {np.median(r):.3f}, AUC {auc(np.r_[b, r], np.r_[np.ones(len(b)), np.zeros(len(r))]):.3f}")
        if most < 100:
            continue
        for t, use in (("all", np.ones(len(y), bool)), ("without the doubtful ones", ~(doubt & y))):
            f = compare(a, x, use)
            print(f"   {t}: " + " | ".join(f"{w} {b:+.2f} banned, {r:+.2f} random" for w, (b, r) in f.items()))
            n = f["with the numbers"]
            good.append(n[0] - f["Argus's score alone"][0] >= 2 and n[0] - f["shuffled numbers"][0] >= 1 and n[1] <= .3)
    if good:
        print("passed" if all(good) else "FAILED")


if __name__ == "__main__":
    q = numbers(np.arange(10.), np.arange(10.) - 1)
    assert np.allclose(q, [1, 1, 0, 4.5]) and np.isnan(numbers(np.ones(3), np.ones(3))).all()
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]), *map(int, sys.argv[3:]))
