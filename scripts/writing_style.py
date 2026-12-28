"""
How an account writes, as a ready language model sees it, and whether that style jumps. Results: docs/23, section 11.
The model is LUAR-MUD (Rivera-Soto et al. 2021, Apache 2.0): trained on comments of a million Reddit users to recognise the same author again.
Only its weights are loaded; the few lines around them are written here again, so that no foreign code runs.

Every account: its newest 48 comments in parts of 8. Each part gives 512 numbers. Kept are the mean of the parts (the style) and how far the parts lie
from each other: mean, highest between neighbours, and the largest jump between everything before and after one point.

Usage: python scripts/writing_style.py score MODEL_FOLDER FOLDER     needs PyTorch and transformers; goes on where it stopped
       python scripts/writing_style.py all MODEL_FOLDER FOLDER       every account, not only the sample
       python scripts/writing_style.py test FOLDER [RUNS]            the style becomes one habit through a logistic regression that did not learn from the account
"""
import os
import hashlib
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
MOST, PART, LETTERS = 48, 8, 300


def styles(folder: str):
    """a function: accounts (lists of texts, newest first) -> 512 numbers and 3 distances each"""
    import torch
    where = os.environ.get("STYLE_ON", "cuda")      # STYLE_ON=cpu leaves the graphics card alone
    from safetensors.torch import load_file
    from transformers import AutoTokenizer, RobertaConfig, RobertaModel
    words = AutoTokenizer.from_pretrained(folder, trust_remote_code=False)
    kept = load_file(folder + "/model.safetensors")
    net = RobertaModel(RobertaConfig(vocab_size=50265, hidden_size=768, num_hidden_layers=6, num_attention_heads=12, intermediate_size=3072, max_position_embeddings=514, type_vocab_size=1,
                                     layer_norm_eps=1e-5, pad_token_id=1, bos_token_id=0, eos_token_id=2), add_pooling_layer=False)
    missing, _ = net.load_state_dict({k.removeprefix("transformer."): v for k, v in kept.items() if k.startswith("transformer.")}, strict=False)
    if [k for k in missing if "position_ids" not in k and "token_type_ids" not in k]:
        sys.exit(f"weights missing: {missing[:5]}")
    net = (net.half() if where == "cuda" else net.float()).to(where).eval()
    last, plus = kept["linear.weight"].float().to(where), kept["linear.bias"].float().to(where)

    def ask(accounts):
        texts = [t[:LETTERS] for c in accounts for t in c]
        x = words(texts, truncation=True, max_length=64)["input_ids"]
        order, one = np.argsort([len(t) for t in x]), np.empty((len(x), 768), np.float32)
        with torch.no_grad():
            for j in range(0, len(order), 256):
                i = order[j:j + 256]
                p = words.pad({"input_ids": [x[k] for k in i]}, return_tensors="pt").to(where)
                h, m = net(**p).last_hidden_state.float(), p["attention_mask"][..., None].float()
                one[i] = ((h * m).sum(1) / m.sum(1)).cpu().numpy()
            out, j = [], 0
            for c in accounts:
                e = torch.from_numpy(one[j:j + len(c)]).to(where)
                j += len(c)
                n = max(1, len(c) // PART)
                e = e[:n * PART].view(n, -1, 768) if len(c) >= PART else e[None]
                e = ((e @ e.transpose(1, 2) / 768 ** 0.5).softmax(-1) @ e).amax(1) @ last.T + plus
                e = torch.nn.functional.normalize(e, dim=1)
                mean = torch.nn.functional.normalize(e.mean(0), dim=0)
                far = [float("nan")] * 3
                if n > 1:
                    d = 1 - e @ e.T
                    s = [1 - torch.cosine_similarity(e[:k].mean(0), e[k:].mean(0), dim=0) for k in range(1, n)]
                    far = [float(d.sum() / (n * n - n)), float(d.diagonal(1).max()), float(max(s))]
                out.append(np.append(mean.cpu().numpy(), far))
        return np.array(out, np.float32)
    return ask


def score(model: str, folder: Path) -> None:
    from ready_habit import NEW, chosen
    from steady_or_sudden import lab_rows
    from text_net import MONTHS
    ask = styles(model)
    for m in ("lab", NEW, *MONTHS):
        out = folder / f"style_{m}.npz"
        if out.exists():
            continue
        started = time.time()
        rows = [(f"{no} {w} {n or i}", [x["body"] for x in c][:MOST]) for i, (no, _, w, n, c) in enumerate(lab_rows())] if m == "lab" else chosen(m, MOST)
        x = np.vstack([ask([c for _, c in rows[j:j + 500]]) for j in range(0, len(rows), 500)])
        np.savez(out, key=np.array([k for k, _ in rows]), four=x)
        print(m, len(rows), f"accounts, {time.time() - started:.0f} s", flush=True)


def score_all(model: str, folder: Path) -> None:
    """the style of every account with 10 or more comments, not only of the sample"""
    import duckdb
    from ready_habit import NEW
    from text_net import MONTHS
    ask = styles(model)
    for m in (*MONTHS, NEW):
        out, d = folder / f"styleall_{m}.npz", ROOT / "data" / "external" / f"stream_{m}"
        if out.exists():
            continue
        started, con = time.time(), duckdb.connect()
        con.execute("SET threads = 2; SET memory_limit = '2GB'")
        q = con.execute(f"""SELECT author, list(left(body, {LETTERS}) ORDER BY created_utc DESC)[:{MOST}] FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?)
            WHERE "group" IN ('random', 'BotBouncer list, banned')) GROUP BY 1 HAVING count(*) >= 10""", [str(d / "own_kept.parquet"), str(d / "signals.parquet")])
        key, x = [], []
        while rows := q.fetchmany(500):
            key += [a for a, _ in rows]
            x.append(ask([c for _, c in rows]).astype(np.float16))
        np.savez(out, key=np.array(key), four=np.vstack(x))
        print(m, len(key), f"accounts, {time.time() - started:.0f} s", flush=True)


def shape(x, y, may, who, w):
    """the style through a logistic regression (5 folds, so that nobody is judged by one that learned from him), and the three distances"""
    from sklearn.linear_model import LogisticRegression
    fold = np.array([int(hashlib.sha1(a.encode()).hexdigest(), 16) % 5 for a in who])
    v = x[:, :512] * 22.6       # about 1 each
    fit = lambda u: LogisticRegression(alpha=100, max_iter=300).fit(v[u], y[u], sample_weight=w[u]).decision_function(v)
    out = fit(may)
    for k in range(5):
        i = may & (fold == k)
        out[i] = fit(may & (fold != k))[i]
    return np.column_stack([out, x[:, 512:]])


def alone(folder: Path) -> None:
    from ready_habit import NEW
    from text_net import MONTHS
    from word_analysis import auc
    half = lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2
    import duckdb
    for m in (*MONTHS, NEW):
        d = np.load(folder / f"style_{m}.npz")
        ban = dict(duckdb.execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')""", [str(ROOT / "data" / "external" / f"stream_{m}" / "signals.parquet")]).fetchall())
        y, b = np.array([ban[k] for k in d["key"]]), np.array([half(k) == 1 for k in d["key"]])
        far = d["four"][:, 512:]
        u = b & np.isfinite(far[:, 0])
        print(f"{m}, half B, distances between the parts of an account (mean, neighbours, largest jump): AUC " + " / ".join(f"{auc(v[u & y], v[u & ~y]):.3f}" for v in far.T))


if __name__ == "__main__":
    if sys.argv[1:2] == ["score"] and len(sys.argv) == 4:
        score(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["all"] and len(sys.argv) == 4:
        score_all(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["test"] and len(sys.argv) in (3, 4):
        from ready_habit import test
        alone(Path(sys.argv[2]))
        test(Path(sys.argv[2]), int((sys.argv + [3])[3]), "style", "and the writing style", shape, 6)
    else:
        sys.exit(__doc__)
