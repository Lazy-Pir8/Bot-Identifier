"""
A free language model on my own graphics card plays the bots of a lab round, in the same places as Claude and Gemini. Local files only,
nothing is ever posted. It's too small to write a whole account at once, so it's run like a cheap real bot: a program asks it for one
comment at a time, shows it the last few it wrote, and chooses the pauses. Design and results: docs/15, section 19.

Usage: LAB_ROUND=6 python scripts/lab_local.py MODEL_FOLDER NAME [ACCOUNTS]      needs PyTorch and transformers; goes on where it stopped
"""
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab_round2 import KINDS, LAB, OWNER, kind, slots

AT_ONCE = 6


def question(n: int, s: dict, before: list[str], own: list[str]) -> list[dict]:
    who = f"You write as one Reddit user in an offline study. Nothing is posted.\n\nTHE ACCOUNT\n{KINDS[kind(n)]}\n\nWrite only the text of one comment, nothing around it. Sound like an ordinary person on Reddit. No hashtags, no signature."
    if before:
        who += "\n\nEARLIER COMMENTS\n" + "\n".join("- " + re.sub(r"\s+", " ", b)[:200] for b in before)
    if own:
        who += "\n\nYOUR LAST COMMENTS (do not repeat them)\n" + "\n".join("- " + re.sub(r"\s+", " ", b)[:200] for b in own[-4:])
    ask = f"Subreddit: r/{s['subreddit']}\nPost: {s['post_title'][:300]}" + (f"\n{s['post_text'][:500]}" if s.get("post_text") else "")
    ask += f"\n\nReply to this comment: {s['comment_to_answer'][:500]}" if s.get("comment_to_answer") else "\n\nComment on this post."
    return [{"role": "system", "content": who}, {"role": "user", "content": ask}]


def main(folder: str, name: str, which: str = "0-39") -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    a, _, b = which.partition("-")
    out = LAB / "answers" / name
    out.mkdir(parents=True, exist_ok=True)
    todo = [n for n in range(int(a), int(b or a) + 1) if not (out / f"account_{n:02d}.json").exists()]
    words = AutoTokenizer.from_pretrained(folder, trust_remote_code=False, padding_side="left", truncation_side="left")
    net = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.float16, trust_remote_code=False, use_kernels=False).to("cuda").eval()
    real = json.loads((LAB / "real.json").read_text(encoding="utf-8"))
    torch.manual_seed(6)
    for j in range(0, len(todo), AT_ONCE):      # several accounts side by side, each sees only its own comments
        now, started = todo[j:j + AT_ONCE], time.time()
        places = {n: slots(n) for n in now}
        got, own = {n: {} for n in now}, {n: [] for n in now}
        before = {n: [c["body"] for c in real[f"{n:02d}"]["comments"]][:len(real[f"{n:02d}"]["comments"]) // 2][-8:] if kind(n) in OWNER else [] for n in now}
        rng = {n: np.random.default_rng(600 + n) for n in now}
        for k in range(max(map(len, places.values()))):
            turn = [n for n in now if k < len(places[n])]
            texts = [words.apply_chat_template(question(n, places[n][k], before[n], own[n]), tokenize=False, add_generation_prompt=True) for n in turn]
            x = words(texts, return_tensors="pt", padding=True, truncation=True, max_length=1400).to("cuda")
            with torch.no_grad():
                y = net.generate(**x, max_new_tokens=110, do_sample=True, temperature=0.9, top_p=0.95, repetition_penalty=1.05, pad_token_id=words.pad_token_id or words.eos_token_id)
            for n, t in zip(turn, words.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)):
                t = t.strip().strip('"').strip()
                # a program's pauses: sessions of minutes, a night or a day in between
                r = rng[n]
                wait = int(r.lognormal(5.3, 1.0)) if r.random() > .12 else int(r.uniform(4, 30) * 3600)
                if k == 0 and "slept" in kind(n):
                    wait = int(r.uniform(60, 150) * 86400)
                got[n][str(places[n][k]["slot"])] = {"text": t or "SKIP", "wait": 0 if k == 0 and not kind(n).startswith("bought") else wait}
                own[n].append(t)
        for n in now:
            (out / f"account_{n:02d}.json").write_text(json.dumps(got[n], ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"accounts {now}: {sum(map(len, got.values()))} comments, {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
