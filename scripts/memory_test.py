"""
A Markov chain only remembers its last two words. How much does it help GPT-2 to know the whole comment and not only the last four tokens? Plan and results: docs/27, sections 1 and 2.

Usage: python scripts/memory_test.py MODEL FOLDER [ACCOUNTS PER GROUP]
"""
import sys
import time
from pathlib import Path

import numpy as np

from surprise import LINK, TOKENS, auc, old_sets

SHORT, BEFORE, COMMENTS, WORDS = 4, 8, 24, 400
NAMES = ("long memory helps", "helps how often", "helps late in the comment", "likely, short memory")


def reader(model: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    words = AutoTokenizer.from_pretrained(model, trust_remote_code=False)
    net = AutoModelForCausalLM.from_pretrained(model, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()

    @torch.no_grad()
    def ask(texts: list[str], rng) -> np.ndarray:
        ids = [words(LINK.sub("", t).strip())["input_ids"][:TOKENS] for t in texts]
        ids = [x for x in ids if len(x) > BEFORE]
        spots = [(i, j) for i, x in enumerate(ids) for j in range(BEFORE, len(x))]
        if len(spots) < 50:
            return np.full(len(NAMES), np.nan)
        spots = np.array(spots)[np.sort(rng.permutation(len(spots))[:WORDS])]
        full, longest = np.zeros((len(ids), TOKENS)), max(map(len, ids))
        x = torch.tensor([v + [0] * (longest - len(v)) for v in ids], device="cuda")
        p = net(x).logits[:, :-1].float().log_softmax(-1).gather(-1, x[:, 1:, None])[..., 0]      # GPT-2 only looks back, so the filling at the end changes nothing
        full[:, 1:longest] = p.cpu().numpy()
        near = torch.tensor([ids[i][j - SHORT:j] for i, j in spots], device="cuda")
        real = torch.tensor([ids[i][j] for i, j in spots], device="cuda")
        short = net(near, logits_to_keep=1).logits[:, -1].float().log_softmax(-1).gather(-1, real[:, None])[:, 0].cpu().numpy()
        return numbers(full[spots[:, 0], spots[:, 1]], short, spots[:, 1])
    return ask


def numbers(full, short, place) -> np.ndarray:
    d = full - short
    return np.array([d.mean(), (d > 0).mean(), d[place >= 20].mean() if (place >= 20).sum() >= 20 else np.nan, short.mean()])


def main(model: str, folder: str, most: int = 1000) -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from next_detector import half
    begun, sets = time.time(), old_sets()
    markov = sets.pop("Markov, exam")
    for a, c in markov.items():
        sets.setdefault("Markov, taught" if half(a) == 0 else "Markov, exam", {})[a] = c
    keys = [(s, a) for s, v in sets.items() for a in list(v)[:most]]
    file = Path(folder) / f"memory_old{'' if most == 1000 else f'_{most}'}.npz"
    if not file.exists():
        ask, rng = reader(model), np.random.default_rng(1)
        x = np.array([ask([c["body"][:300] for c in sets[s][a][:COMMENTS]], rng) for s, a in keys])
        np.savez(file, key=np.array(["|".join(k) for k in keys]), x=x)
    z = np.load(file)
    x, s = z["x"], np.array([k.split("|")[0] for k in z["key"]])
    print(f"{len(s)} accounts, {time.time() - begun:.0f} s\nmedians: " + ", ".join(NAMES))
    for g in sorted(set(s)):
        print(f"  {g:28s} {(s == g).sum():5d} | " + " ".join(f"{v:7.2f}" for v in np.nanmedian(x[s == g], axis=0)))
    r = s == "random, exam"
    for g in ("Markov, exam", "Markov, taught", "GPT-2, exam", "lab: Markov chain"):
        cells = []
        for k in range(len(NAMES)):
            a, b = x[s == g, k], x[r, k]
            a, b = a[~np.isnan(a)], b[~np.isnan(b)]
            cells.append(f"{auc(np.r_[a, b], np.r_[np.ones(len(a)), np.zeros(len(b))]):.3f}")
        print(f"AUC against random, {g}: " + " ".join(cells))
    z2 = np.load(Path(folder) / "surprise_old.npz")
    other = {k.split("|", 1)[1]: v for k, v in zip(z2["key"], z2["x"])}
    e = np.array([other.get(k.split("|", 1)[1], np.full(8, np.nan)) for k in z["key"]])
    teach = np.char.endswith(s, "taught")
    y = teach & (s != "random, taught")
    found = {}
    for w, v in (("memory only", x), ("surprise only", e), ("both", np.column_stack([x, e]))):
        weight = np.where(y[teach], (teach & ~y).sum() / y.sum(), 1)
        score = np.mean([HistGradientBoostingClassifier(random_state=q, max_depth=3, learning_rate=.05, max_iter=150, min_samples_leaf=10).fit(v[teach], y[teach], sample_weight=weight).decision_function(v) for q in range(3)], axis=0)
        found[w] = score > np.quantile(score[r], .99)
    print(f"taught by {y.sum()} real old bots and {(teach & ~y).sum()} random accounts, limit 1%\n{'':30s} accounts | " + " | ".join(found))
    for g in sorted(set(s[~teach])):
        print(f"  {g:28s} {(s == g).sum():8d} | " + " | ".join(f"{v[s == g].mean():6.1%}" for v in found.values()))


if __name__ == "__main__":
    n = numbers(np.array([-1., -2.] * 30), np.array([-3., -1.] * 30), np.arange(60))
    assert np.isclose(n[0], .5) and np.isclose(n[1], .5) and np.isclose(n[3], -2)
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:]))
