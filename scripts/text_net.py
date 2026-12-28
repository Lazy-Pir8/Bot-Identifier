"""
A small neural network that reads the comments themselves. A study beside the frozen detector. Results: docs/22.

Each comment is read letter by letter (convolutions over its first 128 bytes), then an attention layer looks at the newest 48 comments of
the account together, with the pause before each and whether it answers a post. Trained from nothing: no ready language model inside.
It learns from half A and is asked about half B, like the trees. Names and links are masked, subreddits are not shown.

Usage: python scripts/text_net.py prepare FOLDER             the comments as numbers (needs about 700 MB in FOLDER)
       python scripts/text_net.py trees FOLDER               keeps the scores of the learned model for the same months
       python scripts/text_net.py train FOLDER [ROUNDS] [SEED]     needs PyTorch, and a graphics card to be quick
       python scripts/text_net.py show FOLDER [SEED]         alone and beside the learned model, on half B
FOLDER holds text of real people and a network trained on it: never published.
"""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
DATA = ROOT / "data" / "external"
MONTHS = tuple(sorted(os.environ.get("STUDY_MONTHS", "2025-10,2025-11,2025-12").split(",")))
SEEN, BYTES = 48, 128
LINK, USER = re.compile(r"https?://\S+"), re.compile(r"(?<!\w)/?u/[\w-]+", re.I)


def prepare(folder: Path) -> None:
    import duckdb
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    for m in MONTHS:
        d = DATA / f"stream_{m}"
        who = con.execute("""SELECT author, "group" = 'random' FROM read_parquet(?) WHERE "group" IN ('random', 'BotBouncer list, banned')
            AND author IN (SELECT author FROM read_parquet(?) GROUP BY 1 HAVING count(*) >= 10) ORDER BY author""", [str(d / "signals.parquet"), str(d / "own_kept.parquet")]).fetchall()
        place = {a: i for i, (a, _) in enumerate(who)}
        text = np.zeros((len(who), SEEN, BYTES), np.uint8)
        more = np.zeros((len(who), SEEN, 3), np.float32)        # is there, pause before it, answers a post
        con.execute("CREATE OR REPLACE TEMP TABLE w AS SELECT unnest(?) AS author", [list(place)])
        got = con.execute("""SELECT author, left(body, 600), parent_id LIKE 't3_%', created_utc - lead(created_utc) OVER (PARTITION BY author ORDER BY created_utc DESC),
            row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) AS n FROM read_parquet(?) SEMI JOIN w USING (author) QUALIFY n <= ?""", [str(d / "own_kept.parquet"), SEEN])
        while rows := got.fetchmany(50000):
            for a, b, post, gap, n in rows:
                b = USER.sub("\x02", LINK.sub("\x01", b)).encode()[:BYTES]
                text[place[a], n - 1, :len(b)] = np.frombuffer(b, np.uint8)
                more[place[a], n - 1] = 1, np.log1p(max(gap or 0, 0)) / 10, post
        np.save(folder / f"text_{m}.npy", text)
        np.save(folder / f"more_{m}.npy", more)
        (folder / f"who_{m}.json").write_text(json.dumps(who), encoding="utf-8")
        print(m, len(who), "accounts,", sum(r for _, r in who), "random", flush=True)


def load(folder: Path):
    """(text, more, author, random, month, in half A)"""
    who = [(a, r, m) for m in MONTHS for a, r in json.loads((folder / f"who_{m}.json").read_text(encoding="utf-8"))]
    a, r, m = map(np.array, zip(*who))
    half_a = np.array([int(hashlib.md5(x.encode()).hexdigest(), 16) % 2 == 0 for x in a])
    return (np.concatenate([np.load(folder / f"text_{k}.npy", mmap_mode="r") for k in MONTHS]), np.concatenate([np.load(folder / f"more_{k}.npy") for k in MONTHS]), a, r, m, half_a)


def network():
    import torch
    from torch import nn

    class Net(nn.Module):
        def __init__(self, w=96):
            super().__init__()
            self.letters = nn.Embedding(256, 48, padding_idx=0)
            self.read = nn.ModuleList([nn.Conv1d(48, w, k, padding=k // 2) for k in (3, 5, 9)])
            self.again = nn.Sequential(nn.GELU(), nn.Conv1d(3 * w, 2 * w, 3, padding=1), nn.GELU())
            self.more = nn.Linear(3, 2 * w)
            self.join = nn.Linear(4 * w, 2 * w)
            layer = nn.TransformerEncoderLayer(2 * w, 4, 4 * w, 0.2, batch_first=True, norm_first=True)
            self.account = nn.TransformerEncoder(layer, 2, enable_nested_tensor=False)
            self.out = nn.Sequential(nn.LayerNorm(4 * w), nn.Dropout(0.3), nn.Linear(4 * w, 1))

        def forward(self, text, more):
            n, s, b = text.shape
            t = text.view(n * s, b).long()
            x = self.letters(t).transpose(1, 2)
            x = self.again(torch.cat([c(x) for c in self.read], 1)).masked_fill((t == 0)[:, None], 0)
            x = torch.cat([x.amax(2), x.sum(2) / (t > 0).sum(1, keepdim=True).clamp(min=1)], 1)
            x = self.join(x).view(n, s, -1) + self.more(more)
            gone = more[..., 0] == 0
            x = self.account(x, src_key_padding_mask=gone).masked_fill(gone[..., None], 0)
            return self.out(torch.cat([x.sum(1) / (~gone).sum(1, keepdim=True).clamp(min=1), x.amax(1)], 1)).squeeze(1)
    return Net()


def train(folder: Path, rounds: int = 5, seed: int = 1) -> None:
    import torch
    torch.manual_seed(seed)
    torch.backends.cudnn.benchmark = True
    rng, where = np.random.default_rng(seed), "cuda" if torch.cuda.is_available() else "cpu"
    text, more, author, random, month, a = load(folder)
    # As for the trees: random accounts of every month weigh as much as its banned ones, or the month tells the answer
    weight = np.ones(len(a), np.float32)
    for m in MONTHS:
        u = month == m
        weight[u & random] = (u & a & ~random).sum() / (u & a & random).sum()
    keep = np.array([int(hashlib.sha1(x.encode()).hexdigest(), 16) % 10 == 0 for x in author])      # a tenth of half A, to watch the training
    use, watch = np.flatnonzero(a & ~keep), np.flatnonzero(a & keep)
    net = network().to(where)
    print(len(use), "to learn from,", len(watch), "to watch,", sum(p.numel() for p in net.parameters()), "weights,", where, flush=True)
    size, steps = 64, rounds * (len(use) // 64)
    opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=0.05)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, 1.5e-3, total_steps=steps, pct_start=0.1)
    scale = torch.amp.GradScaler(where, enabled=where == "cuda")

    text, more = torch.from_numpy(text).to(where), torch.from_numpy(more).to(where)     # 0.6 GB: the card never waits for the disk

    def batch(i, learn=False):
        i = torch.from_numpy(i).to(where)
        t, k = text[i], more[i]
        if learn:       # hide some comments, so that it does not hang on a single one
            k = k * (torch.rand(k.shape[:2], device=where) > 0.2)[..., None]
            k[:, 0, 0] = 1
        return t, k

    def ask(index):
        net.eval()
        out = []
        with torch.no_grad(), torch.autocast(where, enabled=where == "cuda"):
            for j in range(0, len(index), 128):
                out.append(net(*batch(index[j:j + 128])).float().cpu().numpy())
        net.train()
        return np.concatenate(out)

    from word_analysis import auc
    best, started = 0, time.time()
    for r in range(rounds):
        order, total = rng.permutation(use), 0.0
        for j in range(len(use) // size):
            i = np.sort(order[j * size:(j + 1) * size])
            y, w = torch.from_numpy((~random[i]).astype(np.float32)).to(where), torch.from_numpy(weight[i]).to(where)
            with torch.autocast(where, enabled=where == "cuda"):
                loss = (torch.nn.functional.binary_cross_entropy_with_logits(net(*batch(i, True)), y * 0.96 + 0.02, reduction="none") * w).mean()
            opt.zero_grad(set_to_none=True)
            scale.scale(loss).backward()
            scale.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            scale.step(opt)
            scale.update()
            plan.step()
            total += loss.item()
        s = ask(watch)
        good = np.mean([auc(s[(month[watch] == m) & ~random[watch]], s[(month[watch] == m) & random[watch]]) for m in MONTHS])
        print(f"round {r + 1}: loss {total / (len(use) // size):.3f}, AUC on the watched accounts {good:.4f}, {time.time() - started:.0f} s", flush=True)
        if good > best:
            best = good
            torch.save(net.state_dict(), folder / f"net_{seed}.pt")
    net.load_state_dict(torch.load(folder / f"net_{seed}.pt"))
    np.save(folder / f"scores_{seed}.npy", ask(np.arange(len(a))))


def trees(folder: Path) -> None:
    """The learned model's scores: half A by trees that did not see the account, half B by the final trees"""
    import train_months as t
    if sorted(set(t.MONTH[:t.N])) != sorted(MONTHS):
        sys.exit("the training script reads other months now: these scores would not be those of the frozen model")
    inside, final = t.scores()
    u = (t.A | t.B) & (t.BAN | t.RND)
    np.savez(folder / "trees.npz", key=np.char.add(np.char.add(t.AUTHOR[u], " "), t.MONTH[u].astype(str)), score=np.where(t.A, inside, final)[u], short=t.SHORT[u])
    print(u.sum(), "accounts kept")


def show(folder: Path, seed: str = "1") -> None:
    """Three columns: trees, reader (the network or the phrase book), both. How to add them up is learned from the watched tenth of half A, which neither was trained on"""
    from sklearn.linear_model import LogisticRegression
    from word_analysis import auc
    _, _, author, random, month, a = load(folder)
    net = np.load(folder / f"scores_{seed}.npy")
    kept = np.load(folder / "trees.npz")
    place = {k: i for i, k in enumerate(kept["key"])}
    at = np.array([place.get(f"{x} {m}", -1) for x, m in zip(author, month)])
    tree, short = kept["score"][at], kept["short"][at]
    ok = (at >= 0) & np.isfinite(tree)
    print(f"{ok.sum()} of {len(ok)} accounts are in both")
    watched = ok & a & np.array([int(hashlib.sha1(x.encode()).hexdigest(), 16) % 10 == 0 for x in author])
    x = np.column_stack([tree, net])
    weight = np.ones(len(a))
    for m in MONTHS:
        u = watched & (month == m)
        weight[u & random] = (u & ~random).sum() / (u & random).sum()
    add = LogisticRegression().fit(x[watched], ~random[watched], sample_weight=weight[watched])
    print(f"learned from {watched.sum()} watched accounts: trees x {add.coef_[0][0]:.2f}, reader x {add.coef_[0][1]:.2f}")
    ways = {"trees": tree, "reader": net, "both": add.decision_function(x)}
    found = lambda s, b, r, q: float((s[b] > np.quantile(s[r], 1 - q)).mean())
    test = ok & ~a
    print("\nhalf B: AUC, and banned found when 1% / 3% / 5% of the random accounts of the group are flagged")
    groups = {**{m: month == m for m in MONTHS}, "short comments": short, "longer comments": ~short}
    for g, u in groups.items():
        b, r = np.flatnonzero(test & u & ~random), np.flatnonzero(test & u & random)
        print(f"{g} ({len(b)} banned, {len(r)} random)")
        for n, s in ways.items():
            print(f"  {n:8s} {auc(s[b], s[r]):.4f}   " + " / ".join(f"{found(s, b, r, q):.1%}" for q in (.01, .03, .05)))
    rng = np.random.default_rng(1)
    print("\nboth minus trees at 3%, 95% interval (1,000 draws of accounts, each with all its months)")
    sets = [(np.flatnonzero(test & (month == m) & ~random), np.flatnonzero(test & (month == m) & random)) for m in MONTHS]
    gain = lambda b, r: found(ways["both"], b, r, .03) - found(tree, b, r, .03)
    _, who = np.unique(author, return_inverse=True)
    draws = []
    for _ in range(1000):
        times = rng.multinomial(who.max() + 1, np.full(who.max() + 1, 1 / (who.max() + 1)))[who]
        draws.append([gain(np.repeat(b, times[b]), np.repeat(r, times[r])) for b, r in sets])
    draws, seen = np.array(draws), [gain(b, r) for b, r in sets]
    for name, x, d in [*zip(MONTHS, seen, draws.T), ("mean of the months", np.mean(seen), draws.mean(axis=1))]:
        print(f"  {name}: {x:+.1%}   ({np.quantile(d, .025):+.1%} to {np.quantile(d, .975):+.1%})")


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"] and len(sys.argv) == 3:
        prepare(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["trees"] and len(sys.argv) == 3:
        trees(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["train"] and len(sys.argv) > 2:
        train(Path(sys.argv[2]), *map(int, sys.argv[3:]))
    elif sys.argv[1:2] == ["show"] and len(sys.argv) > 2:
        show(Path(sys.argv[2]), *sys.argv[3:])
    else:
        sys.exit(__doc__)
