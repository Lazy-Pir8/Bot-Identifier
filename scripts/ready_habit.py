"""
The score of a ready-made detector by others (scripts/ready_detector.py) as new habits of my trees. Results: docs/23, section 10.
Every account gets four numbers from its newest 12 comments: mean, highest, spread, and the share over 0.4. It learned from none of my data.
Both ways, with and without, learn from the same accounts of half A and are tested on the same of half B, and on half B of September, which is unseen.

Usage: python scripts/ready_habit.py score MODEL_FOLDER FOLDER     needs PyTorch and transformers; goes on where it stopped. FOLDER keeps the numbers
       python scripts/ready_habit.py test FOLDER [RUNS]
"""
import os
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
NEWEST, BANNED, RANDOM, NEW = 12, 3000, 2500, os.environ.get("UNSEEN", "2025-09")      # the unseen month


def asked(folder: str):
    """a function: texts -> chance of a bot. Batches by the number of letters, so that short comments go quickly"""
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    words = AutoTokenizer.from_pretrained(folder)
    net = AutoModelForSequenceClassification.from_pretrained(folder, use_kernels=False, dtype=torch.float16).to("cuda").eval()

    def ask(texts):
        x = words(texts, truncation=True, max_length=128)["input_ids"]
        order, out, j = np.argsort([len(t) for t in x]), np.empty(len(texts), np.float32), 0
        with torch.no_grad():
            while j < len(order):
                size = max(16, min(512, 12000 // len(x[order[min(j + 63, len(order) - 1)]])))
                i = order[j:j + size]
                p = words.pad({"input_ids": [x[k] for k in i]}, return_tensors="pt").to("cuda")
                out[i] = net(**p).logits.float().softmax(-1)[:, 1].cpu().numpy()
                j += size
        return out
    return ask


def four(p: np.ndarray) -> list[float]:
    return [p.mean(), p.max(), p.std(), (p >= 0.4).mean()]


def chosen(m: str, newest: int) -> list[tuple[str, list[str]]]:
    """(author, texts, newest first): the same accounts for every study that uses this"""
    import duckdb
    d = ROOT / "data" / "external" / f"stream_{m}"
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '2GB'")
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
    who = f"""SELECT author FROM read_parquet(?) SEMI JOIN (SELECT author FROM read_parquet(?) GROUP BY 1 HAVING count(*) >= 10) USING (author)
        WHERE {'half(author) = 1 AND' if m == NEW else ''} ("group" = 'random' AND (hash(author || 'y') % 5 = 0 OR ?) OR "group" = 'BotBouncer list, banned')
        QUALIFY row_number() OVER (PARTITION BY "group", half(author) ORDER BY hash(author || 'c')) <= CASE WHEN "group" = 'random' THEN {RANDOM} ELSE {4000 if m == NEW else BANNED} END"""
    return con.execute(f"SELECT author, list(left(body, 700) ORDER BY created_utc DESC)[:{newest}] FROM read_parquet(?) WHERE author IN ({who}) GROUP BY 1",
                       [str(d / "own_kept.parquet"), str(d / "signals.parquet"), str(d / "own_kept.parquet"), m != NEW]).fetchall()


def score(model: str, folder: Path) -> None:
    import time

    from steady_or_sudden import lab_rows
    from text_net import MONTHS
    ask = asked(model)
    for m in ("lab", NEW, *MONTHS):
        out = folder / f"ready_{m}.npz"
        if out.exists():
            continue
        started = time.time()
        if m == "lab":
            rows = [(f"{no} {w} {n or i}", [x["body"] for x in c][:NEWEST]) for i, (no, _, w, n, c) in enumerate(lab_rows())]
        else:
            rows = chosen(m, NEWEST)
        s = ask([t for _, c in rows for t in c])
        parts = np.split(s, np.cumsum([len(c) for _, c in rows])[:-1])
        np.savez(out, key=np.array([k for k, _ in rows]), four=np.array([four(p) for p in parts], np.float32))
        print(m, len(rows), "accounts,", len(s), f"comments, {time.time() - started:.0f} s", flush=True)


def test(folder: Path, runs: int, name: str = "ready", say_new: str = "and the ready detector", shape=None, weight: float = 0) -> None:
    """shape: makes the new habits out of the numbers of an account, from (numbers, y, may be learned from, author)"""
    import train_months as T
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from steady_or_sudden import lab_rows
    from text_net import MONTHS
    from unseen_month import fit, month_accounts
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    got = {}
    for m in (*MONTHS, NEW, "lab"):
        d = np.load(folder / f"{name}_{m}.npz")
        got |= {f"{k} {m}": v for k, v in zip(d["key"], d["four"])}
    lab = [(no, k, w, got[f"{no} {w} {n or i} lab"], habits(c)) for i, (no, k, w, n, c) in enumerate(lab_rows())]
    lab = [r for r in lab if r[4] and (r[0] > 1 or r[2].startswith(("claude", "gemini")))]
    real = np.array([i for i in np.flatnonzero(T.BAN | T.RND) if f"{T.AUTHOR[i]} {T.MONTH[i]}" in got])
    seen = [r for r in month_accounts(NEW) if f"{r[1]} {NEW}" in got]
    row = lambda h: [float(h.get(c, np.nan)) for c in T.NAMES]
    lab_m, seen_m = np.array([row(h) for *_, h in lab]), np.array([row(h) for _, _, h, _ in seen])
    ask = np.vstack([T.M[real], lab_m, seen_m])
    n, k = len(real), len(lab)
    learn, people = ask.copy(), real[(T.A & T.RND)[real]]
    learn[:n] = T.TRAIN[real]
    learn[np.ix_(range(n, n + k), T.OFTEN_MISSING)] = T.TRAIN[np.random.default_rng(2).choice(people, k)][:, T.OFTEN_MISSING]
    learn[:, T.NAMES.index("account age")] = ask[:, T.NAMES.index("account age")] = np.nan
    new = np.vstack([[got[f"{T.AUTHOR[i]} {T.MONTH[i]}"] for i in real], [r[3] for r in lab], [got[f"{r[1]} {NEW}"] for r in seen]])
    y = np.concatenate([~T.RND[real], np.ones(k, bool), [bool(r[0]) for r in seen]])
    mon = np.concatenate([T.MONTH[real], np.full(k, "lab"), np.full(len(seen), NEW)])
    a, b = np.append(T.A[real], np.zeros(k + len(seen), bool)), np.append(T.B[real], np.zeros(k + len(seen), bool))
    w = np.ones(len(y))
    for m in MONTHS:       # in every month the random accounts weigh together as much against the banned ones as in the detector
        u = a & (mon == m)
        w[u & ~y] = (u & y).sum() / T.BANNED_PER_RANDOM / (u & ~y).sum()
    short = ask[:, T.NAMES.index("median length")] < SHORT
    pad = lambda v: np.concatenate([np.zeros(n, bool), v, np.zeros(len(seen), bool)])
    print(f"half A {(a & y).sum()} banned, {(a & ~y).sum()} random; half B {(b & y).sum()} and {(b & ~y).sum()}; {NEW} {sum(bool(r[0]) for r in seen)} and {sum(not r[0] for r in seen)}")
    both = np.hstack([learn, new]), np.hstack([ask, new])
    ways, families = {"habits": (learn, ask), say_new: both}, ("", "claude", "gemini")
    who = np.concatenate([T.AUTHOR[real], [f"lab {i}" for i in range(k)], [r[1] for r in seen]])
    jobs, names = [], []
    for without in families:
        taught = pad(np.array([no < 4 and w_.startswith(("claude", "gemini")) and kind not in NEVER_TRAIN and not (without and w_.startswith(without)) for no, kind, w_, *_ in lab]))
        u, heavy = a | taught, np.where(taught, weight or T.LAB_WEIGHT, w)
        if shape:
            made = shape(new, y, u, who, heavy)
            ways[say_new] = np.hstack([learn, made]), np.hstack([ask, made])
        for way, (x, q) in ways.items():
            for s in range(1, runs + 1):
                jobs.append((x[u], y[u], heavy[u], q, s))
                names.append((without, way))
    with ProcessPoolExecutor(2) as pool:
        scores = list(pool.map(fit, jobs))
    print(f"limits: 3% of the random accounts of half B, October to December, short writers apart. Mean of {runs} runs (lowest to highest)")
    late = {f: pad(np.array([no == 4 and w_.startswith(f) for no, _, w_, *_ in lab])) for f in ("claude", "gemini")}
    # real accounts from the places of the lab, rounds 2 and up: are they flagged as well?
    late["real random accounts of the lab"] = pad(np.array([no > 1 and w_ == "real random" for no, _, w_, *_ in lab]))
    late["bought"] = pad(np.array([no == 4 and kind.startswith("bought") and not w_.startswith("real") for no, kind, w_, *_ in lab]))
    for without in families:
        print(f"\n{'nothing left out' if not without else without + ' never met'}")
        for way in ways:
            f = []
            for s in (v for v, q in zip(scores, names) if q == (without, way)):
                lim = lambda r: s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97))
                f.append((lim(b & ~y), lim((mon == NEW) & ~y)))
            say = lambda u, j=0: f"{np.mean([v[j][u].mean() for v in f]):.1%} ({min(v[j][u].mean() for v in f):.1%} to {max(v[j][u].mean() for v in f):.1%})"
            print(f"  {way:24s} known months {say(b & y)}; {NEW} banned {say((mon == NEW) & y)}, random {say((mon == NEW) & ~y)}; {NEW} equally strict {say((mon == NEW) & y, 1)}; "
                  + "round 4: " + ", ".join(f"{g} {np.mean([v[0][u].sum() for v in f]):.1f} of {u.sum()}" for g, u in late.items()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["score"] and len(sys.argv) == 4:
        score(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["test"] and len(sys.argv) in (3, 4):
        test(Path(sys.argv[2]), int((sys.argv + [3])[3]))
    else:
        sys.exit(__doc__)
