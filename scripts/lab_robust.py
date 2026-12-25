"""
Is the good result of lab_models.py real, or an accident of how the files were made? Results: docs/15.

Real comments hold markup (&gt;, links, double spaces, line ends) that text typed into a local file never has.
So all texts, real and lab, are first cleaned in the same way: HTML characters decoded, links and quoted lines
removed, curly quotes made straight, spaces and line breaks joined. Then:

1. Groups of habits are left out one at a time, and used alone.
2. Trained on one model, tested on the other.
3. Accounts taken over halfway: how much does the writing change, compared with real random accounts?

The limit always flags 1% of the random accounts of half A. "Random B" are accounts not used for anything.

Usage: python scripts/lab_robust.py FOLDER [1|2|3]     a stream_month.py folder, and only that part
"""
import html
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_results import LAB, histories
from style_features import clean, features
from sure_humans import fit
from word_analysis import half

PEOPLE = 1500       # random accounts in each half
# Can only differ because of cleaning or file format
FORMAT = ("marks: link", "marks: quotes the other", "shape: two or more paragraphs", "new: two spaces or space before mark")
STRAIGHT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "\u00a0": " ", "\u200b": ""})


def same_form(text: str) -> str:
    text = html.unescape(html.unescape(text)).translate(STRAIGHT)
    text = re.sub(r"(?m)^\s*>.*$", " ", text)
    text = re.sub(r"\[([^\[\]]{0,300})\]\([^()\s]{0,500}\)", r"\1", text)
    text = re.sub(r"https?://\S+|[*_~^\\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _one(item):
    key, texts = item
    texts = [t for t in map(same_form, texts) if t]
    return key, features(texts), texts


def jump(texts: list[str]) -> float:
    """Largest difference in length between an earlier and a later part, in standard errors"""
    x = np.log([max(len(t), 1) for t in texts])
    best = 0.0
    for i in range(len(x) // 4, 3 * len(x) // 4 + 1):
        a, b = x[:i], x[i:]
        best = max(best, abs(a.mean() - b.mean()) / max(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)), 1e-9))
    return best


def main(folder: Path, parts: str) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    con.execute("CREATE TABLE k AS SELECT author FROM read_parquet(?) WHERE kind = 'random'", [str(LAB / "style.parquet")])
    names = sorted((a for a, in con.execute("SELECT author FROM k").fetchall()), key=hash_order)
    keep = [a for h in (0, 1) for a in [n for n in names if half(n) == h][:PEOPLE]]
    con.execute("CREATE TABLE few AS SELECT unnest(?) AS author", [keep])
    hist: dict = {}
    for a, b, s in con.execute("SELECT author, body, subreddit FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?)) JOIN few USING (author) ORDER BY created_utc DESC",
                               [[str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]]).fetchall():
        if len(h := hist.setdefault(a, [])) < 300:
            h.append({"body": b, "subreddit": s})
    items = [(("random", a), clean(c)) for a, c in hist.items()] + [(k, clean(c)) for k, c in histories().items()]
    with ProcessPoolExecutor(4) as pool:
        done = [d for d in pool.map(_one, items, chunksize=40) if d[1]]
    cols = list(done[0][1])
    m = np.array([[f[c] for c in cols] for _, f, _ in done])
    writer = np.array([k[0] for k, _, _ in done]).astype(str)
    place = np.array([k[1] for k, _, _ in done]).astype(str)
    people = writer == "random"
    h = np.array([half(p) if r else -1 for p, r in zip(place, people)])
    a, b = people & (h == 0), people & (h == 1)
    claude, gemini = np.char.startswith(writer, "claude"), writer == "gemini"
    groups = [np.isin(place, [f"{i:02d}" for i in range(g, g + 4)]) & ~people for g in range(0, 40, 4)]

    def scores(use):
        out = [np.ones(len(m))]
        for j in [j for j, c in enumerate(cols) if use(c)]:
            v, base = m[:, j], np.sort(m[a, j][~np.isnan(m[a, j])])
            r = np.where(np.isnan(v), 0, (np.searchsorted(base, v, "left") + np.searchsorted(base, v, "right")) / 2 / max(len(base), 1) - 0.5)
            out += [r, r * r]
        x = np.column_stack(out)

        def model(bots):
            w = fit(np.vstack([np.repeat(x[bots], 5, 0), x[a]]), np.r_[np.ones(bots.sum() * 5), np.zeros(a.sum())])
            return x @ w - np.quantile(x[a] @ w, 0.99) > 0
        return model

    def unseen(model, train, test):
        """Bots of `test`, each flagged by a model that saw no bot on the same four places"""
        return sum((model(train & ~g) & test & g).sum() for g in groups), test.sum()

    print(f"{claude.sum()} Claude accounts, {gemini.sum()} Gemini accounts, random {a.sum()} + {b.sum()}\n")
    if "1" in parts:
        print("1. Trained on Claude, tested on Claude bots of places never seen (random B flagged)")
        kinds = sorted({c.split(":")[0] for c in cols})
        tests = [("all habits", lambda c: True), ("without format habits", lambda c: c not in FORMAT)]
        tests += [(f"without '{k}'", lambda c, k=k: c not in FORMAT and not c.startswith(k + ":")) for k in kinds]
        tests += [(f"only '{k}'", lambda c, k=k: c not in FORMAT and c.startswith(k + ":")) for k in kinds]
        for name, use in tests:
            model = scores(use)
            n, of = unseen(model, claude, claude)
            print(f"   {name:26s} {n:3d}/{of}   random B {model(claude)[b].mean():.1%}", flush=True)

    if "2" in parts:
        model = scores(lambda c: c not in FORMAT)
        print("\n2. From one model to the other, places never seen, without format habits")
        for name, train, test in (("Claude to Gemini", claude, gemini), ("Gemini to Claude", gemini, claude), ("Gemini to Gemini", gemini, gemini),
                                  ("both to Claude", claude | gemini, claude), ("both to Gemini", claude | gemini, gemini)):
            n, of = unseen(model, train, test)
            print(f"   {name:18s} {n:3d}/{of}   random B {model(train)[b].mean():.1%}", flush=True)

    if "3" in parts:
        print("\n3. Taken over halfway: largest jump in length between earlier and later comments")
        real = np.array([jump(t) for (w, _), _, t in done if w == "random" and len(t) >= 60])
        print(f"   random accounts with 60+ comments: {len(real)}, median {np.median(real):.1f}, 95% under {np.quantile(real, .95):.1f}, 99% under {np.quantile(real, .99):.1f}")
        for (w, p), _, t in done:
            if w == "claude_wave2_5":
                print(f"   account {p}: {jump(t):.1f}, more than {(real < jump(t)).mean():.0%} of random accounts")
        other = [jump(t) for (w, _), _, t in done if w.startswith("claude") and w != "claude_wave2_5" and len(t) >= 60]
        print(f"   other Claude bots: median {np.median(other):.1f}, over the 99% line {sum(j > np.quantile(real, .99) for j in other)}/{len(other)}")


def hash_order(name: str) -> str:
    import hashlib
    return hashlib.sha1(name.encode()).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) == 3 else "123")
