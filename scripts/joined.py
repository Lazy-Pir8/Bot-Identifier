"""
All comments of an account as one long text, against the same comments read alone. Plan and results: docs/27, section 17.

Usage: python scripts/joined.py tool MODEL FOLDER                 a) does it see AI bots at all? BotSim-24 and my own bots
       python scripts/joined.py gate MODEL FOLDER                 b) does it know anything Argus doesn't? 2,000 accounts of October 2025
       python scripts/joined.py months MODEL FOLDER MONTH [...]   c) all accounts of half B; then scripts/new_clue.py joined FOLDER
Needs PyTorch, transformers and the graphics card. Goes on where it stopped.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from surprise import LINK
from word_analysis import auc

NAMES = ("likely", "unsure", "likelier than its own choice", "first choice", "top 10")
COLUMNS = [f"{n}, {w}" for w in ("joined", "alone") for n in NAMES] + ["gain: likely", "gain: unsure", "tokens"]
COMMENTS, LETTERS, TOKENS, LEAST, SAVE = 48, 300, 1024, 100, 400


def reader(model: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    words = AutoTokenizer.from_pretrained(model, trust_remote_code=False)
    net = AutoModelForCausalLM.from_pretrained(model, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()
    start = words.convert_tokens_to_ids("<|endoftext|>") if "<|endoftext|>" in words.get_vocab() else words.eos_token_id
    between = words("\n\n", add_special_tokens=False)["input_ids"]

    @torch.no_grad()
    def sums(rows: list[list[int]], counts: list[np.ndarray]) -> np.ndarray:
        """per row: words, log p, entropy, variance, first, top 10, only over the tokens that count"""
        out, order, j = np.zeros((len(rows), 6)), np.argsort([-len(r) for r in rows], kind="stable"), 0
        while j < len(order):
            longest = len(rows[order[j]])
            now = order[j:j + max(1, min(64, 3072 // longest))]
            j += len(now)
            x, use = torch.full((len(now), longest), start, device="cuda"), torch.zeros((len(now), longest), device="cuda")
            for i, k in enumerate(now):
                x[i, :len(rows[k])] = torch.tensor(rows[k], device="cuda")
                use[i, :len(rows[k])] = torch.tensor(counts[k], dtype=torch.float32, device="cuda")
            h = net.base_model(input_ids=x, use_cache=False).last_hidden_state      # padding stands at the end, so nobody before it sees it
            at = use[:, 1:].nonzero()
            got = torch.zeros((len(now), 6), dtype=torch.float64, device="cuda")
            for c in at.split(64):
                p = net.lm_head(h[c[:, 0], c[:, 1]]).float().log_softmax(-1)
                mine, e = p.gather(-1, x[c[:, 0], c[:, 1] + 1][:, None]), p.exp()
                rank, mean = (p > mine).sum(-1), (e * p).sum(-1)
                got.index_add_(0, c[:, 0], torch.stack([torch.ones_like(mean), mine[:, 0], -mean, ((e * p * p).sum(-1) - mean ** 2).clamp(min=0), (rank < 1).float(), (rank < 10).float()], 1).double())
            out[now] = got.cpu().numpy()
        return out

    def ask(accounts: list[list[str]]) -> np.ndarray:
        """comments of each account, oldest first -> COLUMNS"""
        joined, jc, alone, ac, owner = [], [], [], [], []
        for i, comments in enumerate(accounts):
            ids, count = [start], [0]
            for t in words(comments, add_special_tokens=False)["input_ids"] if comments else []:
                t = t[:max(0, TOKENS - len(ids))]
                if not t:
                    break
                ids, count = ids + t + between, count + [1] * len(t) + [0] * len(between)
                alone.append([start] + t), ac.append([0] + [1] * len(t)), owner.append(i)
            joined.append(ids[:TOKENS]), jc.append(count[:TOKENS])
        j, a, owner = sums(joined, jc), sums(alone, ac), np.array(owner, int)
        a = np.array([a[owner == i].sum(0) for i in range(len(accounts))]).reshape(-1, 6)
        assert np.allclose(j[:, 0], a[:, 0]), "both must see the same words"
        return numbers(j, a)
    return ask


def numbers(j, a) -> np.ndarray:
    with np.errstate(all="ignore"):
        side = [np.column_stack([s[:, 1] / s[:, 0], s[:, 2] / s[:, 0], (s[:, 1] + s[:, 2]) / np.sqrt(s[:, 3]), s[:, 4] / s[:, 0], s[:, 5] / s[:, 0]]) for s in (j, a)]
    out = np.column_stack([*side, side[0][:, 0] - side[1][:, 0], side[0][:, 1] - side[1][:, 1], j[:, 0]])
    out[j[:, 0] < LEAST, :-1] = np.nan
    return out


def clean(comments: list[str]) -> list[str]:
    return [t for c in comments if (t := LINK.sub("", c or "")[:LETTERS].strip())]


def texts(month: str, who: list) -> dict:
    con = duckdb.connect()
    con.execute("SET threads = 2; SET memory_limit = '1500MB'")
    return {a: clean(c[::-1]) for a, c in con.execute(f"""SELECT author, list(left(body, 600) ORDER BY created_utc DESC)[:{COMMENTS}] FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
        AND trim(body) NOT IN ('', '[removed]', '[deleted]', '[ Removed by Reddit ]') GROUP BY 1""", [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), [str(a) for a in who]]).fetchall()}


def measured(ask, t: dict, file: Path) -> dict:
    """account -> COLUMNS; saved every few hundred accounts"""
    got = dict(zip((z := np.load(file))["who"], z["v"])) if file.exists() else {}
    left, begun = [a for a in sorted(t) if a not in got], time.time()
    for i in range(0, len(left), SAVE):
        some = left[i:i + SAVE]
        got |= dict(zip(some, ask([t[a] for a in some])))
        np.savez(part := file.with_suffix(".part.npz"), who=np.array(list(got)), v=np.array(list(got.values())))
        part.replace(file)
        print(f"{file.stem}: {len(got)} of {len(t)}, {time.time() - begun:.0f} s", file=sys.stderr, flush=True)
    return got


def hash2(a) -> int:
    return int(hashlib.sha256(str(a).encode()).hexdigest(), 16)


def line(v, y, show=COLUMNS) -> str:
    return " | ".join(f"{n} {auc(v[y & (k := np.isfinite(v[:, i])), i], v[~y & k, i]):.3f}" for i, n in enumerate(show))


def tool(ask, folder: Path) -> None:
    from labelled_sets import load
    sim = {f"{k}|{a}": clean([c["body"] for c in sorted(v, key=lambda c: c["created_utc"])[-COMMENTS:]]) for k, g in load()["BotSim-24"].items() for a, v in sorted(g.items())[:600] if len(v) >= 20 and hash2(a) % 2 == 0}
    d = np.load(folder / "team_2025-10.npz")
    random = [a for a in d["tested who"][~d["tested y"].astype(bool)]][:300]
    twins = json.loads((ROOT / "data" / "external" / "bot_lab" / "twins_text.json").read_text(encoding="utf-8"))
    from next_detector import lab_accounts
    lab = {f"{w} | {k} | {no} | {i}": clean([x["body"] for x in c][:COMMENTS][::-1]) for i, (no, k, w, c) in enumerate(lab_accounts()) if not w.startswith("real") and i % 3 == 0}
    sets = {"BotSim-24": sim, "random": texts("2025-10", random), "twins": {str(i): clean(t[:COMMENTS][::-1]) for i, t in enumerate(twins) if i % 5 == 0 and len(t) >= 20}, "lab": lab}
    v = {k: measured(ask, t, folder / f"joined_tool_{k.split()[0]}.npz") for k, t in sets.items()}
    y = np.array([a.startswith("BOT") for a in v["BotSim-24"]])
    print(f"BotSim-24: {y.sum()} bots, {(~y).sum()} people, AUC (over 0.5 = higher for bots)\n  {line(np.array(list(v['BotSim-24'].values())), y)}")
    writer = np.array([a.split(" | ")[0].split("_")[0] for a in v["lab"]])
    bots = np.array(list(v["lab"].values()))
    for people, text in (("twins", "real people cut like my bots"), ("random", "random accounts of October 2025")):
        for w in ("all", *sorted(set(writer))):
            b = bots[(writer == w) | (w == "all")]
            both = np.array([*b, *v[people].values()])
            print(f"my own AI bots, {w}: {len(b)}, against {len(v[people])} {text}\n  {line(both, np.arange(len(both)) < len(b))}")


def gate(ask, folder: Path) -> None:
    d, rng = np.load(folder / "team_2025-10.npz"), np.random.default_rng(1)
    who, y, s = d["tested who"], d["tested y"].astype(bool), d["tested v"]
    i = np.sort(np.concatenate([rng.choice(np.flatnonzero(u), min(1000, u.sum()), replace=False) for u in (y, ~y)]))
    got = measured(ask, texts("2025-10", who[i]), folder / "joined_2025-10.npz")
    i = np.array([k for k in i if who[k] in got and np.isfinite(got[who[k]][0])])
    v, y, s = np.array([got[a] for a in who[i]]), y[i], s[i]
    print(f"October 2025: {y.sum()} banned, {(~y).sum()} random with {LEAST} or more words\nalone, without Argus:\n  {line(v, y)}")
    group = np.searchsorted(np.quantile(s, [.2, .4, .6, .8]), s)

    def inside(x, y):
        return np.mean([auc(x[u & y], x[u & ~y]) for g in range(5) if (u := group == g)[y].sum() >= 20 and u[~y].sum() >= 20])
    print("inside five groups with about the same score of Argus: " + " | ".join(f"{n} {inside(v[:, k], y):.3f}" for k, n in enumerate(COLUMNS)))
    fake = [max(abs(inside(v[p, k], y) - .5) for k in range(len(COLUMNS))) for _ in range(200) for p in [np.concatenate([u[rng.permutation(len(u))] for g in range(5) for u in [np.flatnonzero(group == g)]])[np.argsort(np.concatenate([np.flatnonzero(group == g) for g in range(5)]))]]]
    best = max(range(len(COLUMNS)), key=lambda k: abs(inside(v[:, k], y) - .5))
    a = inside(v[:, best], y)
    print(f"best: {COLUMNS[best]} {a:.3f}; the best of {len(COLUMNS)} shuffled numbers is at most {.5 + np.quantile(fake, .95):.3f} in 95 of 100 tries\n{'GATE OPEN' if abs(a - .5) >= .05 else 'GATE CLOSED'}")


if __name__ == "__main__":
    s = np.array([[200, -400, 500, 400, 50, 100.], [10, -20, 30, 4, 1, 2]])
    r = numbers(s, s * [[1, 2, 1, 1, 1, 1]])
    assert np.isclose(r[0, 0], -2) and np.isclose(r[0, 2], 5) and np.isclose(r[0, 10], 2) and np.isnan(r[1, 0]) and r[1, -1] == 10
    a = sys.argv
    if len(a) < 4 or a[1] not in ("tool", "gate", "months"):
        sys.exit(__doc__)
    f, made = Path(a[3]), []
    ask = lambda x: (made or made.append(reader(a[2])) or made)[0](x)
    if a[1] == "months":
        for m in a[4:]:
            measured(ask, texts(m, np.load(f / f"team_{m}.npz")["tested who"]), f / f"joined_{m}.npz")
    else:
        {"tool": tool, "gate": gate}[a[1]](ask, f)
