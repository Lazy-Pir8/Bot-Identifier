"""
Like scripts/lab_local.py, but for larger free models that were made smaller (quantised) and run in llama.cpp on my own graphics card.
Same questions, same choice of words and same way of choosing pauses. Two differences: up to 300 tokens per comment, so that hardly any is
cut off, and the number of those is printed. Local files only, nothing is ever posted. Design and results: docs/15, section 20.

Start the model first:  llama-server -m MODEL.gguf -ngl 99 -c 8192 -np 4 --host 127.0.0.1 --port 8099
Usage: LAB_ROUND=6 python scripts/lab_server.py NAME [ACCOUNTS]      goes on where it stopped
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab_local import question
from lab_round2 import LAB, OWNER, kind, slots

URL, AT_ONCE = "http://127.0.0.1:8099/v1/chat/completions", 4
CHOICE = {"temperature": 0.9, "top_p": 0.95, "top_k": 0, "min_p": 0, "repeat_penalty": 1.05, "max_tokens": 300}


def ask(messages: list[dict], seed: int) -> tuple[str, bool]:
    """(comment, was it cut off)"""
    body = json.dumps({"messages": messages, "seed": seed, **CHOICE, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, body, {"Content-Type": "application/json"}), timeout=300) as r:
                c = json.load(r)["choices"][0]
            return (c["message"]["content"] or "").strip().strip('"').strip(), c["finish_reason"] == "length"
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5)


def one(n: int, out: Path) -> tuple[int, int, float]:
    started, places, rng = time.time(), slots(n), np.random.default_rng(600 + n)
    real = json.loads((LAB / "real.json").read_text(encoding="utf-8"))[f"{n:02d}"]["comments"]
    before = [c["body"] for c in real][:len(real) // 2][-8:] if kind(n) in OWNER else []
    got, own, cut = {}, [], 0
    for k, s in enumerate(places):
        text, long = ask(question(n, s, before, own), 1000 * n + k)
        cut += long
        wait = int(rng.lognormal(5.3, 1.0)) if rng.random() > .12 else int(rng.uniform(4, 30) * 3600)
        if k == 0:
            wait = int(rng.uniform(60, 150) * 86400) if "slept" in kind(n) else wait if kind(n).startswith("bought") else 0
        got[str(s["slot"])] = {"text": text or "SKIP", "wait": wait}
        own.append(text)
    (out / f"account_{n:02d}.json").write_text(json.dumps(got, ensure_ascii=False, indent=0), encoding="utf-8")
    return len(got), cut, time.time() - started


def main(name: str, which: str = "0-39") -> None:
    a, _, b = which.partition("-")
    out = LAB / "answers" / name
    out.mkdir(parents=True, exist_ok=True)
    todo = [n for n in range(int(a), int(b or a) + 1) if not (out / f"account_{n:02d}.json").exists()]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for n, (many, cut, took) in zip(todo, pool.map(lambda n: one(n, out), todo)):
            print(f"{n:02d} {kind(n)}: {many} comments, {cut} cut off, {took:.0f} s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
