"""
The reader: a ready language network learns on to tell banned from random accounts by reading their comments. Plan and results: docs/27, section 14.

Usage: python scripts/reader.py learn MODEL_FOLDER FOLDER [N]    from half A of June to August 2025 (N accounts per group and month for a trial); saves every 500 steps and goes on from there
       python scripts/reader.py ask MODEL_FOLDER FOLDER [N]      half B of September to December, the accounts of the team's exam
"""
import os
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import torch
from safetensors.torch import load_file
from transformers import AutoTokenizer, RobertaConfig, RobertaModel

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from post_habits import half

TEACH, ASK = ("2025-06", "2025-07", "2025-08"), ("2025-09", "2025-10", "2025-11", "2025-12")
MOST, TOKENS, ROUNDS, BATCH, RATE = 5000, 512, 3, 8, 3e-5


class Reader(torch.nn.Module):
    def __init__(self, folder: str):
        super().__init__()
        self.net = RobertaModel(RobertaConfig(vocab_size=50265, hidden_size=768, num_hidden_layers=6, num_attention_heads=12, intermediate_size=3072, max_position_embeddings=514, type_vocab_size=1,
                                              layer_norm_eps=1e-5, pad_token_id=1, bos_token_id=0, eos_token_id=2), add_pooling_layer=False)
        kept = load_file(folder + "/model.safetensors")
        missing, _ = self.net.load_state_dict({k.removeprefix("transformer."): v for k, v in kept.items() if k.startswith("transformer.")}, strict=False)
        assert not [k for k in missing if "position_ids" not in k and "token_type_ids" not in k], missing
        self.out = torch.nn.Sequential(torch.nn.Dropout(.1), torch.nn.Linear(768, 1))

    def forward(self, ids, mask):
        h, m = self.net(input_ids=ids, attention_mask=mask).last_hidden_state, mask[..., None]
        return self.out((h * m).sum(1) / m.sum(1))[:, 0]


def texts(month: str, who: list) -> dict:
    """account -> its comments, newest first, without erased ones"""
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    return dict(con.execute("""SELECT author, list(left(body, 800) ORDER BY created_utc DESC)[:60] FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) AND trim(body) NOT IN ('', '[removed]', '[deleted]', '[ Removed by Reddit ]')
        GROUP BY 1""", [str(ROOT / "data" / "external" / f"stream_{month}" / "own_kept.parquet"), who]).fetchall())


def pieces(words, comments: list, start: int, n: int) -> list:
    """up to n pieces of TOKENS tokens, beginning with comment number 'start'"""
    x = [t for c in words(comments[start:], truncation=True, max_length=200, add_special_tokens=False)["input_ids"] for t in (*c, 2)]
    size = TOKENS - 1
    return [[0, *x[i:i + size]] for i in range(0, min(len(x), n * size), size) if i == 0 or len(x) - i >= 64]


def pad(p: list):
    ids = torch.ones(len(p), max(map(len, p)), dtype=torch.long)
    for i, x in enumerate(p):
        ids[i, :len(x)] = torch.tensor(x)
    return ids.cuda(), (ids != 1).long().cuda()


def learn(model: str, folder: Path, most: int) -> None:
    con, X, Y = duckdb.connect(), [], []
    for m in TEACH:
        kind = con.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) s JOIN read_parquet(?) t USING (author) WHERE "group" IN ('random', 'BotBouncer list, banned') AND "new: comments" >= 10 ORDER BY hash(author || 'reader')""",
                           [str(ROOT / "data" / "external" / f"stream_{m}" / f"{f}.parquet") for f in ("signals", "table")]).fetchall()
        kind = {a: int(b) for g in (0, 1) for a, b in [(a, b) for a, b in kind if b == g and half(a) == 0][:most]}
        t = texts(m, list(kind))
        X += [t[a] for a in sorted(t)]
        Y += [kind[a] for a in sorted(t)]
        print(m, len(t), "teachers,", sum(kind[a] for a in t), "banned", flush=True)
    Y, words = np.array(Y), AutoTokenizer.from_pretrained(model, trust_remote_code=False)
    torch.manual_seed(1)
    net, file = Reader(model).cuda(), folder / ("reader.pt" if most == MOST else "reader_trial.pt")
    steps, w = ROUNDS * (len(X) // BATCH), torch.tensor([(1 - Y.mean()) / Y.mean()]).float().cuda()
    best = torch.optim.AdamW(net.parameters(), lr=RATE, weight_decay=.01)
    plan = torch.optim.lr_scheduler.LambdaLR(best, lambda s: min(s / (.1 * steps), (steps - s) / (.9 * steps)))
    scale, begun, first, skip = torch.amp.GradScaler("cuda"), time.time(), 0, 0

    def save(r: int, s: int) -> None:
        part = file.with_suffix(".part")
        with open(part, "wb") as f:
            torch.save({"net": net.state_dict(), "best": best.state_dict(), "plan": plan.state_dict(), "scale": scale.state_dict(), "round": r, "step": s}, f)
            f.flush()
            os.fsync(f.fileno())
        part.replace(file)

    if file.exists():
        k = torch.load(file, weights_only=True)
        net.load_state_dict(k["net"]), best.load_state_dict(k["best"]), plan.load_state_dict(k["plan"]), scale.load_state_dict(k["scale"])
        first, skip = k["round"], k.get("step", 0)
        print(f"goes on after round {first}, step {skip}", flush=True)
    for r in range(first, ROUNDS):
        rng, net, loss_sum = np.random.default_rng(r + 1), net.train(), []
        order = rng.permutation(len(X))
        for s in range(len(X) // BATCH):
            i = order[s * BATCH:(s + 1) * BATCH]
            starts = [int(rng.integers(0, max(1, len(X[k]) - 9))) for k in i]
            if r == first and s < skip:         # already learned before the break, only the dice are thrown again
                continue
            ids, mask = pad([pieces(words, X[k], b, 1)[0] for k, b in zip(i, starts)])
            with torch.autocast("cuda", torch.float16):
                loss = torch.nn.functional.binary_cross_entropy_with_logits(net(ids, mask).float(), torch.tensor(Y[i]).float().cuda(), pos_weight=w)
            scale.scale(loss).backward()
            scale.unscale_(best)
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.)
            scale.step(best), scale.update(), plan.step(), best.zero_grad(set_to_none=True)
            loss_sum.append(loss.item())
            if (s + 1) % 200 == 0:
                print(f"round {r + 1}, step {s + 1} of {len(X) // BATCH}, loss {np.mean(loss_sum[-200:]):.3f}, {time.time() - begun:.0f} s", flush=True)
            if (s + 1) % 500 == 0:
                save(r, s + 1)
        save(r + 1, 0)
        print(f"round {r + 1} done, loss {np.mean(loss_sum):.3f}", flush=True)


def ask(model: str, folder: Path, most: int) -> None:
    from word_analysis import auc
    words, trial = AutoTokenizer.from_pretrained(model, trust_remote_code=False), most != MOST
    net = Reader(model).cuda()
    net.load_state_dict(torch.load(folder / ("reader_trial.pt" if trial else "reader.pt"), weights_only=True)["net"])
    net.eval()
    for m in ASK:
        out = folder / f"reader_{'trial_' if trial else ''}{m}.npz"
        if out.exists():
            continue
        d = np.load(folder / f"team_{m}.npz")
        who, y = d["tested who"], d["tested y"].astype(bool)
        assert all(half(a) == 1 for a in who[:200])
        if trial:
            i = np.random.default_rng(1).permutation(len(who))[:most * 4]
            who, y = who[i], y[i]
        t, begun = texts(m, [str(a) for a in who]), time.time()
        p = [(k, q) for k, a in enumerate(who) if a in t for q in pieces(words, t[a], 0, 2)]
        p.sort(key=lambda z: len(z[1]))
        v, n = np.zeros(len(who)), np.zeros(len(who))
        with torch.no_grad(), torch.autocast("cuda", torch.float16):
            for j in range(0, len(p), 32):
                for (k, _), s in zip(p[j:j + 32], net(*pad([q for _, q in p[j:j + 32]])).float().cpu().numpy()):
                    v[k] += s
                    n[k] += 1
        v = np.where(n > 0, v / np.maximum(n, 1), np.nan)
        np.savez(out, who=who, v=v)
        u = np.isfinite(v)
        print(f"{m}: {len(who)} accounts, {(~u).sum()} without text, alone: AUC {auc(v[u & y], v[u & ~y]):.3f}, finds {(v[u & y] > np.quantile(v[u & ~y], .97)).mean():.1%} at 3% of the random ones, {time.time() - begun:.0f} s", flush=True)


if __name__ == "__main__":
    a = sys.argv
    if len(a) not in (4, 5) or a[1] not in ("learn", "ask"):
        sys.exit(__doc__)
    {"learn": learn, "ask": ask}[a[1]](a[2], Path(a[3]), int(a[4]) if len(a) == 5 else MOST)
