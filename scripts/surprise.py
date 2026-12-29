"""
How surprised is GPT-2 by an account? Every word gets the model's own opinion: how likely, how high on its list. Plan and results: docs/23, section 19.

Usage: python scripts/surprise.py months MODEL FOLDER NAME [MONTH ...]     beside Deckard on August to December 2025
       python scripts/surprise.py old MODEL FOLDER                         real GPT-2 and Markov bots, and the lab's own, against random accounts of July 2022
Needs PyTorch and transformers and the graphics card. Finished months are kept in FOLDER.
"""
import json
import re
import sys
import time
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from one_person import DATA, MONTHS, auc, beside_deckard, read, summary

NAMES = ("likely", "differs between comments", "first choice", "in the top 10", "in the top 100", "outside the top 1000", "model unsure", "likelier than its own choice")
LINK, TOKENS = re.compile(r"https?://\S+"), 80


def reader(model: str):
    """a function: accounts (lists of texts) -> the eight numbers of each"""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    words = AutoTokenizer.from_pretrained(model, trust_remote_code=False)
    net = AutoModelForCausalLM.from_pretrained(model, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()
    start = words.eos_token_id

    def ask(accounts: list[list[str]]) -> np.ndarray:
        texts = [(i, LINK.sub("", t).strip()) for i, c in enumerate(accounts) for t in c]
        ids = [[start] + words(t)["input_ids"][:TOKENS] for _, t in texts]
        owner, sums = np.array([i for i, _ in texts]), np.zeros((len(texts), 8))      # words, log p, first, top 10, top 100, over 1000, entropy, variance
        order, j = np.argsort([len(x) for x in ids], kind="stable"), 0
        with torch.no_grad():
            while j < len(order):
                size = min(200, max(1, 1000 // len(ids[order[min(j + 200, len(order) - 1)]])))      # about 1,000 words at once fit on 4 GB
                now = order[j:j + size]
                j += size
                longest = max(len(ids[k]) for k in now)
                x = torch.tensor([ids[k] + [start] * (longest - len(ids[k])) for k in now], device="cuda")
                real = torch.tensor([[1] * len(ids[k]) + [0] * (longest - len(ids[k])) for k in now], device="cuda")
                if longest < 2:
                    continue
                p = net(x, attention_mask=real).logits[:, :-1].float().log_softmax(-1)
                mine, m = p.gather(-1, x[:, 1:, None]), real[:, 1:].double()
                rank, e = (p > mine).sum(-1), p.exp()
                mean = (e * p).sum(-1)
                var = ((e * p * p).sum(-1) - mean ** 2).clamp(min=0)
                each = [torch.ones_like(m), mine[..., 0], rank < 1, rank < 10, rank < 100, rank >= 1000, -mean, var]
                sums[now] = torch.stack([(q.double() * m).sum(1) for q in each], 1).cpu().numpy()
        return collect(sums, owner, len(accounts))
    return ask


def collect(sums: np.ndarray, owner: np.ndarray, n: int) -> np.ndarray:
    out = np.full((n, 8), np.nan)
    for i in range(n):
        s = sums[(owner == i) & (sums[:, 0] > 0)]
        if s[:, 0].sum() >= 50:
            t, long = s.sum(0), s[s[:, 0] >= 5]
            out[i] = [t[1] / t[0], np.std(long[:, 1] / long[:, 0]) if len(long) > 2 else np.nan, *(t[2:7] / t[0]), (t[1] + t[6]) / np.sqrt(max(t[7], 1e-9)) / np.sqrt(t[0])]
    return out


def months(model: str, folder: str, name: str, which: list[str]) -> None:
    ask, gains = None, []
    print("AUC alone: over 0.5 means higher for banned accounts")
    for m in which:
        started, e = time.time(), np.load(Path(folder) / f"exam_{name}_{m}.npz")
        texts, out = read(m, [str(a) for a in e["who"]]), Path(folder) / f"surprise_{m}.npz"
        if not out.exists():
            ask, keys = ask or reader(model), sorted(texts)
            np.savez(out, key=np.array(keys), x=np.vstack([ask([texts[k] for k in keys[j:j + 200]]) for j in range(0, len(keys), 200)]))
        z = np.load(out)
        got = dict(zip(z["key"], z["x"]))
        i = np.array([j for j, a in enumerate(e["who"]) if str(a) in got])
        who, y, new = e["who"][i], e["y"][i].astype(bool), np.array([got[str(a)] for a in e["who"][i]])
        old = np.column_stack([e["scores"][-1][i], [len(texts[str(w)]) for w in who], [np.median([len(t) for t in texts[str(w)]]) for w in who]])
        b0, b1 = beside_deckard(who, y, old, new)
        gains.append((b1.astype(float) - b0)[y])
        have = ~np.isnan(new)
        print(f"{m}: {y.sum()} banned, {(~y).sum()} random | " + ", ".join(f"{t} {auc(new[have[:, k], k], y[have[:, k]]):.3f}" for k, t in enumerate(NAMES))
              + f" | found {b0[y].mean():.1%} -> {b1[y].mean():.1%} ({gains[-1].mean() * 100:+.1f}) | {time.time() - started:.0f} s", flush=True)
    print(summary(gains))


def old_sets() -> dict:
    """{group: {account: comments}}: real and own old bots, random accounts of July 2022, half of the real ones and of the random ones may teach"""
    from next_detector import half
    from simulator_bots import load
    sets = {}
    for a, c in load().items():
        kind = a.split("_")[0]
        sets.setdefault(f"{kind}, taught" if kind == "GPT-2" and half(a) == 0 else f"{kind}, exam", {})[a] = c
    for a, c in json.loads((DATA / "bot_lab_old" / "accounts.json").read_text(encoding="utf-8")).items():
        sets.setdefault("lab: " + a.split("|")[0], {})[a] = c
    who = [a for a, in duckdb.execute("""SELECT author FROM read_parquet(?) WHERE "group" = 'random' ORDER BY hash(author || 'surprise') LIMIT 6000""", [str(DATA / "stream_2022-07" / "signals.parquet")]).fetchall()]
    rnd: dict = {}
    for a, *c in duckdb.execute("SELECT author, id, body, subreddit, created_utc::DOUBLE FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) AND trim(body) NOT IN ('', '[deleted]', '[removed]') ORDER BY created_utc DESC",
                                [str(DATA / "stream_2022-07" / "own_kept.parquet"), who]).fetchall():
        rnd.setdefault(a, []).append(dict(zip(("id", "body", "subreddit", "created_utc"), c)))
    for a, c in rnd.items():
        if len(c) >= 20:
            sets.setdefault("random, taught" if half(a) == 0 else "random, exam", {})[a] = c
    return sets


def old(model: str, folder: str) -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from outside_bots import UNKNOWN
    from src.features.habits import habits
    sets = old_sets()
    keys = [(s, a) for s, v in sets.items() for a in v]
    file = Path(folder) / "surprise_old.npz"
    if not file.exists():
        ask = reader(model)
        np.savez(file, key=np.array(["|".join(k) for k in keys]), x=np.vstack([ask([[x["body"][:300] for x in sets[s][a][:48]] for s, a in keys[j:j + 200]]) for j in range(0, len(keys), 200)]))
    z = np.load(file)
    got = dict(zip(z["key"], z["x"]))
    new = np.array([got["|".join(k)] for k in keys])
    h = [habits(sets[s][a][:48]) or {} for s, a in keys]
    names = sorted({k for x in h for k in x} - set(UNKNOWN))
    plain = np.array([[np.nan if (v := x.get(k)) is None else float(v) for k in names] for x in h])
    s = np.array([k[0] for k in keys])
    teach, y = np.isin(s, ("GPT-2, taught", "random, taught")), np.char.startswith(s, "GPT-2")
    print(f"taught by {(teach & y).sum()} GPT-2 bots and {(teach & ~y).sum()} random accounts\n{'':28s} accounts | habits only | surprise only | both")
    found = {}
    for w, x in (("habits only", plain), ("surprise only", new), ("both", np.column_stack([plain, new]))):
        weight = np.where(y[teach], (teach & ~y).sum() / (teach & y).sum(), 1)
        score = np.mean([HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(x[teach], y[teach], sample_weight=weight).decision_function(x) for q in range(3)], axis=0)
        found[w] = score > np.quantile(score[s == "random, exam"], .99)
    for g in sorted(set(s) - {"GPT-2, taught", "random, taught"}):
        print(f"{g:28s} {(s == g).sum():8d} | " + " | ".join(f"{v[s == g].mean():11.1%}" for v in found.values()))
    r, b = s == "random, exam", s == "GPT-2, exam"
    print("each number alone, AUC of the GPT-2 bots of the exam against random: " + ", ".join(f"{t} {auc(np.r_[new[b, k], new[r, k]], np.r_[np.ones(b.sum()), np.zeros(r.sum())]):.3f}" for k, t in enumerate(NAMES)))


if __name__ == "__main__":
    s = np.array([[30, -60, 9, 18, 24, 1, 90, 60], [30, -90, 3, 9, 18, 6, 90, 60], [0, 0, 0, 0, 0, 0, 0, 0], [9, -9, 1, 1, 1, 1, 9, 9.]])
    r = collect(s, np.array([0, 0, 0, 1]), 2)
    assert np.isclose(r[0, 0], -2.5) and np.isclose(r[0, 2], .2) and np.isclose(r[0, 6], 3) and np.isnan(r[1]).all()
    if sys.argv[1:2] == ["months"] and len(sys.argv) >= 5:
        months(*sys.argv[2:5], sys.argv[5:] or MONTHS)
    elif sys.argv[1:2] == ["old"] and len(sys.argv) == 4:
        old(*sys.argv[2:])
    else:
        sys.exit(__doc__)
