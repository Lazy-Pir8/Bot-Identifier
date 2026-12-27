"""
Real people cut exactly like my lab bots, so that the trees cannot learn what a lab history looks like. Results: docs/22, section 13.
A twin: a random account with 90 to 600 comments in 6 days, its first 60 to 100 comments, habits from only those. The lab bots were made the same way
(scripts/bot_lab.py). Twins of half A teach as people, twins of half B test, and none of them was a place of the lab.

Usage: python scripts/lab_twins.py make                      writes data/external/bot_lab/twins.json (not public)
       python scripts/lab_twins.py judge                     what the detector as it is now says about the twins of half B
       python scripts/lab_twins.py test [RUNS] [round5]      weights of the lab bots with and without twins in the training
"""
import hashlib
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
FILE = ROOT / "data" / "external" / "bot_lab" / "twins.json"
DAYS, NEW = 6, "2025-09"
half = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2


def cut(job):
    from src.features.habits import habits
    from src.models.learned import learned_score
    a, m, k, c = job
    c = [dict(zip(("id", "body", "subreddit", "created_utc", "parent_id", "submission_id"), x)) for x in c]
    l = learned_score(c[::-1])
    return a, m, k, habits(c[::-1]), float(l.score), bool(l.leaning), str(getattr(l, "label", "")), (float(c[-1]["created_utc"]) - float(c[0]["created_utc"])) / 86400, len(c)


def make(judge: bool = False) -> None:
    """judge: ask the learned model of the detector as it is now about the twins of half B, and write nothing"""
    import duckdb
    from text_net import MONTHS
    used = {c["id"] for f in FILE.parent.parent.glob("bot_lab*/real.json") for v in json.loads(f.read_text(encoding="utf-8")).values() for c in v["comments"]}
    jobs = []
    for m in MONTHS:
        d = ROOT / "data" / "external" / f"stream_{m}"
        con = duckdb.connect()
        con.execute("SET threads = 3; SET memory_limit = '2GB'")
        rows = con.execute("""WITH o AS (SELECT * FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?) WHERE "group" = 'random')),
                w AS (SELECT *, (created_utc - (SELECT min(created_utc) FROM o)) // ? AS part FROM o),
                g AS (SELECT author, part FROM w GROUP BY 1, 2 HAVING count(*) BETWEEN 90 AND 600)
            SELECT author, part, list([id, body, subreddit, created_utc::VARCHAR, parent_id, link_id] ORDER BY created_utc, id)[:100] FROM w SEMI JOIN g USING (author, part) GROUP BY 1, 2 ORDER BY 1, 2""",
                           [str(d / "own_kept.parquet"), str(d / "signals.parquet"), DAYS * 86400]).fetchall()
        rng = np.random.default_rng(5)
        for a, k, c in rows:
            c = c[:int(rng.integers(60, 101))]
            if not any(x[0] in used for x in c):
                jobs.append((a, m, int(k), [[*x[:3], float(x[3]), *x[4:]] for x in c]))
    with ProcessPoolExecutor(3) as pool:
        got = [x for x in pool.map(cut, jobs, chunksize=20) if x[3]]
    if judge:
        b = [x for x in got if half(x[0]) == 1]
        s, days, n = (np.array([x[i] for x in b], float) for i in (4, 7, 8))
        people = {}
        for x in b:
            people.setdefault(x[0], []).append(x[4] > 0)
        print(f"the learned model of the detector on {len(b)} twins of half B: {np.mean(s > 0):.1%} over its BOT limit; each of the {len(people)} people counted once: {np.mean([np.mean(v) for v in people.values()]):.1%}")
        a_day = n / np.maximum(days, 0.05)
        for low, high in ((0, 12), (12, 25), (25, 50), (50, 1e9)):
            u = (a_day >= low) & (a_day < high)
            print(f"  {low} to {high:.0f} comments a day: {np.mean(s[u] > 0) if u.any() else 0:.1%} of {u.sum()}")
        return
    # the texts as well, for the phrase book and the writing style (scripts/next_detector.py)
    by = {(a, m, k): [c[1] for c in x][::-1] for a, m, k, x in ((j[0], j[1], j[2], j[3]) for j in jobs)}
    FILE.with_name("twins_text.json").write_text(json.dumps([by[x[0], x[1], x[2]] for x in got]), encoding="utf-8")
    got = [x[:4] for x in got]
    FILE.write_text(json.dumps(got), encoding="utf-8")
    print(len(got), "twins of", len({a for a, *_ in got}), "random accounts;", len({a for a, *_ in got if half(a) == 0}), "of them in half A")


def fit(job):
    import train_months as T
    from sklearn.ensemble import HistGradientBoostingClassifier
    file, weight, twins, seed = job
    d = np.load(file)
    w = np.where(d["lab"], weight, d["w"])
    # all twins together weigh as much as all lab bots together, over the usual share of banned to random
    w = np.where(d["twin"], weight * d["lab"].sum() / d["twin"].sum() / T.BANNED_PER_RANDOM * twins, w)
    u = w > 0
    return HistGradientBoostingClassifier(random_state=seed, **T.SETTINGS).fit(d["learn"][u], d["y"][u], sample_weight=w[u]).decision_function(d["ask"]).astype(np.float32)


def test(runs: int, last: bool) -> None:
    import train_months as T
    from book_on_lab import lab
    from src.features.habits import habits
    from src.models.learned import SHORT
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS
    from unseen_month import month_accounts
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("the training months are not the expected ones")
    row = lambda h: [np.nan if (v := h.get(c)) is None else float(v) for c in T.NAMES]
    rounds = [2, 3, 4] + [5] * last
    late = [(no, k, w, h) for no in rounds for k, w, c in lab(no) if (h := habits(c))]
    twins, seen = json.loads(FILE.read_text(encoding="utf-8")), month_accounts(NEW)
    late_m, twin_m = np.array([row(h) for *_, h in late]), np.array([row(h) for *_, h in twins])
    twin_a = np.array([half(a) == 0 for a, *_ in twins])
    old = np.flatnonzero(T.A & (T.BAN | T.RND) | T.LAB)
    new = [i for i, (no, k, w, _) in enumerate(late) if no < 4 and w.startswith(("claude", "gemini")) and k not in NEVER_TRAIN]
    b = np.flatnonzero(T.B & (T.BAN | T.RND))
    rng, people = np.random.default_rng(2), np.flatnonzero(T.A & T.RND)
    lend = lambda x: (x.__setitem__((slice(None), T.OFTEN_MISSING), T.TRAIN[rng.choice(people, len(x))][:, T.OFTEN_MISSING]), x)[1]
    learn = np.vstack([T.TRAIN[old], lend(late_m[new].copy()), lend(twin_m[twin_a].copy())])
    ask = np.vstack([T.M[b], late_m, twin_m[~twin_a], [row(h) for _, _, h, _ in seen]])
    age = T.NAMES.index("account age")
    learn[:, age] = ask[:, age] = np.nan
    parts = np.cumsum([0, len(b), len(late), (~twin_a).sum(), len(seen)])
    part = lambda i: (np.arange(parts[-1]) >= parts[i]) & (np.arange(parts[-1]) < parts[i + 1])
    known, sept, others = part(0), part(3), part(2)
    y = np.concatenate([~T.RND[b], np.ones(len(late), bool), np.zeros((~twin_a).sum(), bool), [bool(r[0]) for r in seen]])
    short = ask[:, T.NAMES.index("median length")] < SHORT
    r = known & ~y

    def of(t):
        u = np.zeros(parts[-1], bool)
        u[parts[1]:parts[2]] = [t(*x[:3]) for x in late]
        return u
    bot = lambda w: w.startswith(("claude", "gemini"))
    groups = {}
    for no in rounds[2:]:
        groups |= {f"round {no} bought": of(lambda n, k, w, no=no: n == no and bot(w) and k.startswith("bought")), f"Claude {no}": of(lambda n, k, w, no=no: n == no and w.startswith("claude")),
                   f"Gemini {no}": of(lambda n, k, w, no=no: n == no and w.startswith("gemini")), f"real random {no}": of(lambda n, k, w, no=no: n == no and w == "real random")}
    groups["real random, all rounds"] = of(lambda n, k, w: w == "real random")
    print(f"{twin_a.sum()} twins of half A to learn from, {(~twin_a).sum()} of half B to test. Limits: 3% of the random accounts of half B, short writers apart; mean of {runs} runs")
    with tempfile.TemporaryDirectory() as d:
        file = d + "/data.npz"
        n_old, n_new, n_twin = len(old), len(new), int(twin_a.sum())
        np.savez(file, learn=learn, ask=ask, y=np.concatenate([~T.RND[old], np.ones(n_new, bool), np.zeros(n_twin, bool)]), w=np.concatenate([T.WEIGHT[old], np.ones(n_new + n_twin)]),
                 lab=np.concatenate([T.LAB[old], np.ones(n_new, bool), np.zeros(n_twin, bool)]), twin=np.append(np.zeros(n_old + n_new, bool), np.ones(n_twin, bool)))
        ways = [(3, 0), (3, 1), (6, 0), (6, 1), (12, 1), (25, 1)]
        jobs = [(file, w, t, s) for w, t in ways for s in range(1, runs + 1)]
        with ProcessPoolExecutor(2) as pool:
            f = []
            for j, s in enumerate(pool.map(fit, jobs)):
                f.append(s > np.where(short, np.quantile(s[r & short], .97), np.quantile(s[r & ~short], .97)))
                if len(f) == runs:
                    say = lambda u: f"{np.mean([v[u].mean() for v in f]):.1%} ({min(v[u].mean() for v in f):.1%} to {max(v[u].mean() for v in f):.1%})"
                    print(f"weight {jobs[j][1]:<3g} {'with twins' if jobs[j][2] else 'no twins  '}  known {say(known & y)}; {NEW} banned {say(sept & y)}, random {say(sept & ~y)}; twins of half B flagged {say(others)}\n      "
                          + ", ".join(f"{g} {np.mean([v[u].sum() for v in f]):.1f} of {u.sum()}" for g, u in groups.items()), flush=True)
                    f = []


if __name__ == "__main__":
    if sys.argv[1:] in (["make"], ["judge"]):
        make(sys.argv[1] == "judge")
    elif sys.argv[1:2] == ["test"]:
        test(int(next((x for x in sys.argv[2:] if x.isdigit()), 3)), "round5" in sys.argv)
    else:
        sys.exit(__doc__)
