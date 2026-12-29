"""
Bots of all times, made by a small program instead of a new AI: ten kinds from before ChatGPT, each with four ways of running, 20 accounts per kind. Local files only,
nothing is ever posted. The words they copy or learn from are comments of random accounts of July 2022. Design and results: docs/15, section 21.

Usage: python scripts/lab_old_times.py gpt2 MODEL_FOLDER      the comments of the GPT-2 bots; needs PyTorch and transformers and the graphics card
       python scripts/lab_old_times.py make                   all accounts
       python scripts/lab_old_times.py test FOLDER NAME       the frozen detector on them
       python scripts/lab_old_times.py check                  the check of the little writers
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
OUT, EACH = ROOT / "data" / "external" / "bot_lab_old", 20
KINDS = ("same sentence", "fill-in template", "answers a keyword", "copies comments", "copies and changes", "link spam", "open helper", "Markov chain", "GPT-2", "half copied, half AI")
RUNS = ("around the clock", "shifts", "bursts", "times of a person")
NEVER_TRAIN = ("copies and changes", "half copied, half AI")
START = 1656633600      # 1 July 2022
SAME = ("This is so true.", "Came here to say this.", "Take my upvote!", "Underrated comment.", "Thanks for sharing!", "Nice, love it.", "Wow, amazing!", "Happy cake day!")
FRAMES = ("{a} {b} is {c}, I {d} it.", "I think {b} is {c}. {a}", "{a} My {e} says {b} is {c}.", "Not gonna lie, {b} is {c}.", "{a} If you like {b} you will {d} this.")
FILL = {"a": ("Great post!", "Good point.", "Interesting.", "Thanks!", "Agreed."), "c": ("awesome", "underrated", "the best", "overrated", "worth it", "so good"),
        "d": ("love", "recommend", "enjoy", "miss"), "e": ("brother", "wife", "friend", "boss", "dad")}
FACTS = {"cat": "Cats sleep for 12 to 16 hours a day.", "dog": "A dog's nose print is unique, like a fingerprint.", "game": "The first video game was made in 1958.", "money": "The first paper money was used in China.",
         "work": "The word robot comes from a Czech word for forced work.", "car": "The first speeding ticket was given in 1896.", "food": "Honey never spoils.", "time": "A day on Venus is longer than its year."}
SPAM = ("Best prices here: {u}", "I got mine from {u} and it works great", "Check this out {u}", "Same shirt: {u}", "You can get it at {u} (50% off today)", "Found it! {u}")
SWAP = {"good": "great", "great": "good", "big": "large", "really": "very", "very": "really", "think": "believe", "guy": "man", "people": "folks", "bad": "terrible", "nice": "cool", "lot": "bunch", "maybe": "perhaps",
        "funny": "hilarious", "started": "began", "buy": "purchase", "need": "require", "help": "assist", "kids": "children", "movie": "film", "because": "since"}


def pool() -> tuple[dict[str, list[str]], list[list[float]], list[list[str]]]:
    """{subreddit: comments of random accounts}, the times of real accounts, the places of real accounts"""
    import duckdb
    folder = ROOT / "data" / "external" / "stream_2022-07"
    rows = duckdb.execute("""SELECT author, subreddit, body, created_utc FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?) WHERE "group" = 'random')
        AND length(body) BETWEEN 8 AND 600 AND body NOT IN ('[deleted]', '[removed]') AND body NOT LIKE '%http%' AND body NOT LIKE '%u/%' ORDER BY created_utc, id""",
                          [str(folder / "own_kept.parquet"), str(folder / "signals.parquet")]).fetchall()
    by, times, places = defaultdict(list), defaultdict(list), defaultdict(list)
    for a, s, b, t in rows:
        by[s].append(b)
        times[a].append(float(t))
        places[a].append(s)
    by = {s: v for s, v in by.items() if len(v) >= 300}
    use = [a for a in sorted(times) if 50 <= len(times[a]) <= 120]
    return by, [times[a] for a in use], [[s for s in places[a] if s in by] for a in use]


def clock(run: str, n: int, r: random.Random, people: list[list[float]]) -> list[float]:
    t, out = START + r.uniform(0, 5 * 86400), []
    if run == "times of a person":
        p = r.choice([x for x in people if len(x) >= n])
        return sorted(r.sample(p, n))
    first = r.randrange(24)
    for i in range(n):
        if run == "around the clock":
            t += r.uniform(900, 5400)
        elif run == "shifts":
            t += r.uniform(120, 2400)
            while (t / 3600 - first) % 24 > 9:
                t += 1800
        else:
            t += r.uniform(8, 60) if i % 6 else r.uniform(4, 20) * 3600
        out.append(float(int(t)))
    return out


def markov(texts: list[str], r: random.Random) -> str:
    """Two words decide the next one, as in r/SubredditSimulator"""
    follow = markov.seen.get(id(texts))
    if follow is None:
        follow = markov.seen[id(texts)] = defaultdict(list)
        for t in texts:
            w = ["", ""] + t.split() + [""]
            for a, b, c in zip(w, w[1:], w[2:]):
                follow[a, b].append(c)
    out, a, b = [], "", ""
    while len(out) < 60 and (c := r.choice(follow[a, b])):
        out.append(c)
        a, b = b, c
    return " ".join(out)


markov.seen = {}


def changed(t: str, r: random.Random) -> str:
    """What the copy bots of 2021 did: some other words, sometimes a lost last sentence"""
    t = re.sub(r"[A-Za-z]+", lambda m: (SWAP[m[0].lower()].capitalize() if m[0][0].isupper() else SWAP[m[0].lower()]) if m[0].lower() in SWAP else m[0], t)
    parts = re.split(r"(?<=[.!?])\s+", t)
    return " ".join(parts[:-1]) if len(parts) > 2 and r.random() < .5 else t


def make() -> None:
    by, people, places = pool()
    subs, ai = sorted(by), []
    for f in sorted((ROOT / "data" / "external" / "bot_lab_6" / "answers" / "qwen-2.5-1.5b").glob("*.json")):
        ai += [v["text"] for v in json.loads(f.read_text(encoding="utf-8")).values() if v["text"].strip() not in ("", "SKIP")]
    gpt = json.loads((OUT / "gpt2.json").read_text(encoding="utf-8"))
    out = {}
    for i, kind in enumerate(KINDS):
        for k in range(EACH):
            r, run = random.Random(f"old {i} {k}"), RUNS[k % 4]
            n = r.randint(40, 80)
            when = clock(run, n, r, people)
            home = r.sample(subs, r.randint(3, 12)) if kind != "GPT-2" else gpt[k]["places"]
            c, mine = [], r.sample(SAME, r.randint(1, 3))
            frames, spam = r.sample(FRAMES, 3), r.sample(SPAM, 3)
            shop = "https://" + r.choice(("best-tees", "deal-hut", "print-corner")) + ".example/" + "".join(r.choices("abcdefgh123", k=6))
            for j, t in enumerate(when):
                s = r.choice(home)
                real, text = r.choice(by[s]), ""
                if kind == "same sentence":
                    text = r.choice(mine)
                elif kind == "fill-in template":
                    words = [w for w in re.findall(r"[a-z]{5,}", real.lower())] or ["this"]
                    text = r.choice(frames).format(b=r.choice(words), **{x: r.choice(v) for x, v in FILL.items()}).strip()
                elif kind == "answers a keyword":
                    word = r.choice(list(FACTS))
                    text = f"You said {word}! {FACTS[word]}"
                elif kind == "copies comments":
                    text = real
                elif kind == "copies and changes":
                    text = changed(real, r)
                elif kind == "link spam":
                    text = r.choice(spam).format(u=shop)
                elif kind == "open helper":
                    text = f"Your comment has {len(real.split())} words and {len(real)} characters.\n\n***\n^(I am a bot. Reply !stop and I will not answer you again.)"
                elif kind == "Markov chain":
                    text = markov(by[s], r)
                elif kind == "GPT-2":
                    s, text = gpt[k]["comments"][j % len(gpt[k]["comments"])]
                else:
                    text = real if j % 2 else r.choice(ai)
                c.append({"id": f"o{i}{k:02d}{j:03d}", "body": text, "subreddit": s, "created_utc": t, "parent_id": f"t1_{i}{k}{j}x", "submission_id": f"t3_{i}{k}{j}y", "score": 1})
            out[f"{kind}|{run}|{k:02d}"] = c[::-1]
    OUT.mkdir(exist_ok=True)
    (OUT / "accounts.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(len(out), "accounts,", sum(map(len, out.values())), "comments, from", len(by), "places")


def gpt2(folder: str) -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    by, *_ = pool()
    words = AutoTokenizer.from_pretrained(folder, trust_remote_code=False, padding_side="left")
    words.pad_token = words.eos_token
    net = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()
    OUT.mkdir(exist_ok=True)
    part = OUT / "gpt2_part.json"      # goes on where it stopped
    out = json.loads(part.read_text(encoding="utf-8")) if part.exists() else []
    for k in range(len(out), EACH):
        torch.manual_seed(7000 + k)
        r = random.Random(f"gpt2 {k}")
        home, got = r.sample(sorted(by), r.randint(3, 8)), []
        for _ in range(6):
            where = [r.choice(home) for _ in range(16)]
            texts = [f"Comments from r/{s}:\n\n" + "".join("- " + re.sub(r"\s+", " ", t)[:200] + "\n" for t in r.sample(by[s], 5)) + "-" for s in where]
            x = words(texts, return_tensors="pt", padding=True, truncation=True, max_length=700).to("cuda")
            with torch.no_grad():
                y = net.generate(**x, max_new_tokens=80, do_sample=True, temperature=.9, top_p=.95, pad_token_id=words.eos_token_id)
            got += [(s, t) for s, t in zip(where, (t.strip().split("\n")[0].strip() for t in words.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True))) if len(t) >= 3]
        out.append({"places": home, "comments": got[:80]})
        part.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        print(k, len(got), flush=True)
    (OUT / "gpt2.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


def test(folder: str, name: str) -> None:
    from concurrent.futures import ProcessPoolExecutor
    from deckard_on import deckard_on
    from lab_results import _detect
    from src.features.habits import habits
    data = {a: c for a, c in json.loads((OUT / "accounts.json").read_text(encoding="utf-8")).items() if habits(c)}
    s = deckard_on(folder, name, data)
    with ProcessPoolExecutor(3) as pool_:
        label = {k[0]: r["label"] for k, r, _ in pool_.map(_detect, [((a, "x"), c) for a, c in data.items()], chunksize=8)}
    deck, now = s["with times"] > s["limit"], np.array([label[a] == "BOT" for a in data])
    blind = s["no times"] > s["limit"]
    for part, names in ((0, KINDS), (1, RUNS)):
        print(f"\n{'':24s} accounts | detector now | Deckard | without times and places | one of the two")
        for k in names:
            i = np.array([a.split("|")[part] == k for a in data])
            print(f"{k:24s} {i.sum():8d} | {now[i].sum():12d} | {deck[i].sum():7d} | {blind[i].sum():24d} | {(deck | now)[i].sum():14d}")


def check() -> None:
    r, t = random.Random(1), ["a b c d", "a b x"]
    assert {markov(t, r) for _ in range(50)} == {"a b c d", "a b x"}
    assert changed("Good people", r) == "Great folks"
    for run in RUNS:
        c = clock(run, 40, r, [[float(i) for i in range(60)]])
        assert len(c) == 40 and c == sorted(c), run
    print("ok")


if __name__ == "__main__":
    run = {"gpt2": gpt2, "make": make, "test": test, "check": check}.get((sys.argv[1:] or [""])[0])
    run(*sys.argv[2:]) if run else sys.exit(__doc__)
