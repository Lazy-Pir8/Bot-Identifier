"""
A ready-made detector by others on my accounts: mbert-ai-bot-detector (Trokhymovych et al. 2026, Apache 2.0). Results: docs/23, section 10.
It judges single texts. As its authors recommend, an account gets the mean of its comments (here the newest 30). Half B only, equally many of both groups.

Usage: python scripts/ready_detector.py MODEL_FOLDER OUT.npz [ACCOUNTS] [MONTH]      needs PyTorch and transformers
       python scripts/ready_detector.py show OUT.npz
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
NEWEST = 30


def accounts(month: str, most: int) -> list[tuple]:
    import hashlib

    import duckdb
    d = ROOT / "data" / "external" / f"stream_{month}"
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
    return con.execute(f"""WITH w AS (SELECT author, "group" <> 'random' AS banned FROM read_parquet(?) WHERE half(author) = 1 AND ("group" = 'random' AND hash(author || 'y') % 5 = 0 OR "group" = 'BotBouncer list, banned')
            QUALIFY row_number() OVER (PARTITION BY "group" ORDER BY hash(author || 'c')) <= {most})
        SELECT any_value(banned)::INT, author, list(body ORDER BY created_utc DESC)[:{NEWEST}] FROM read_parquet(?) JOIN w USING (author) GROUP BY 2""",
                       [str(d / "signals.parquet"), str(d / "own_kept.parquet")]).fetchall()


def ask(folder: str, texts: list[str]) -> np.ndarray:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    where = "cuda" if torch.cuda.is_available() else "cpu"
    words = AutoTokenizer.from_pretrained(folder)
    net = AutoModelForSequenceClassification.from_pretrained(folder, use_kernels=False, dtype=torch.float16 if where == "cuda" else torch.float32).to(where).eval()
    order, out = np.argsort([len(t) for t in texts]), np.empty(len(texts), np.float32)
    with torch.no_grad():
        for j in range(0, len(order), 64):
            i = order[j:j + 64]
            x = words([texts[k] for k in i], truncation=True, max_length=192, padding=True, return_tensors="pt").to(where)
            out[i] = net(**x).logits.float().softmax(-1)[:, 1].cpu().numpy()
    return out


def main(folder: str, out: str, most: int = 600, month: str = "2025-12") -> None:
    from book_on_lab import lab
    from outside_bots import cmv
    rows = [("banned" if b else "random", "", c) for b, _, c in accounts(month, most)]
    for no in (3, 4):
        rows += [(w if not w.startswith("real") else "", f"round {no}", [x["body"] for x in c][:NEWEST]) for k, w, c in lab(no) if not k.startswith("bought")]
    rows += [("CMV experiment", "", c[:NEWEST]) for c in cmv(Path(folder).parent) if len(c) >= 10]
    rows = [r for r in rows if r[0]]
    s = ask(folder, [t[:1500] for *_, c in rows for t in c])
    ends = np.cumsum([len(c) for *_, c in rows])
    np.savez(out, group=np.array([f"{g} {n}".strip() for g, n, _ in rows]), score=[p.mean() for p in np.split(s, ends[:-1])], length=[np.median([len(t) for t in c]) for *_, c in rows])


def show(out: str) -> None:
    from word_analysis import auc
    d = np.load(out)
    g, s, n = d["group"], d["score"], d["length"]
    r = g == "random"
    print(f"AUC {auc(s[g == 'banned'], s[r]):.3f}; its own limit of 0.4 and my limit of 3% of the random accounts ({np.quantile(s[r], .97):.2f})")
    for name in ("random", "banned", *sorted(set(g) - {"random", "banned"})):
        u = g == name
        print(f"  {name:38s} {u.sum():5d}   mean score {s[u].mean():.2f}   over 0.4: {(s[u] >= .4).mean():4.0%}   over my limit: {(s[u] > np.quantile(s[r], .97)).mean():4.0%}")
    for a, b in ((0, 40), (40, 150), (150, 1e9)):
        u = (n >= a) & (n < b)
        print(f"  median length {a} to {b:.0f}: AUC {auc(s[u & (g == 'banned')], s[u & r]):.3f} ({(u & (g == 'banned')).sum()} banned, {(u & r).sum()} random)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["show"] and len(sys.argv) == 3:
        show(sys.argv[2])
    elif len(sys.argv) in (3, 4, 5):
        main(sys.argv[1], sys.argv[2], *(f(x) for f, x in zip((int, str), sys.argv[3:])))
        show(sys.argv[2])
    else:
        sys.exit(__doc__)
