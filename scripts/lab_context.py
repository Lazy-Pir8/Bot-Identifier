"""
Do bots stay closer to what they answer than people do? Same places, bot against the real account. Results: docs/15.

1. Closeness: the share of a comment's content words that also stand in the title, the post or the comment it answers.
   Minus the same share for another place of the same account, so that the topic alone does not count.
2. The same kinds of bots written by both models, side by side.

Usage: python scripts/lab_context.py
"""
import json
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from lab_results import LAB
from src.features.text_forensics import length_spread
from style_features import COMMON

KINDS = ["very short", "praise", "all lengths", "hidden advertising", "builds trust", "moody", "expert", "asker", "one opinion", "free choice"]
words = lambda t: {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in COMMON}


def main() -> None:
    real = json.loads((LAB / "real.json").read_text(encoding="utf-8"))
    tasks = {f.stem[-2:]: json.loads(f.read_text(encoding="utf-8")) for f in sorted((LAB / "tasks").glob("account_*.json"))}
    context = {n: [words(" ".join(str(s.get(k) or "") for k in ("post_title", "post_text", "comment_to_answer"))) for s in t] for n, t in tasks.items()}

    def close(n: str, texts: dict[int, str]) -> float | None:
        got = []
        for k, t in texts.items():
            w, c = words(t), context[n][k]
            other = context[n][(k + len(context[n]) // 2) % len(context[n])]
            if len(w) >= 3 and len(c) >= 3:
                got.append((len(w & c) - len(w & other)) / len(w))
        return st.mean(got) if len(got) >= 8 else None
    rows, by_kind = defaultdict(list), defaultdict(list)
    for f in sorted(LAB.glob("answers/*/account_*.json")):
        n, w = f.stem[-2:], f.parent.name
        bot = {int(k): str(v).strip() for k, v in json.loads(f.read_text(encoding="utf-8")).items() if str(v).strip() not in ("", "SKIP")}
        person = {k: real[n]["comments"][k]["body"] for k in bot if k < len(real[n]["comments"])}
        a, b = close(n, bot), close(n, person)
        if a is not None and b is not None:
            rows[w].append((a, b, real[n]["group"]))
        by_kind[w, int(n) // 4].append((st.median(map(len, bot.values())), length_spread(list(bot.values())), len(bot), sum("quillnest" in t.lower() for t in bot.values())))
    print("1. Closeness: bot, real account on the same places, bot closer in how many accounts")
    for w, v in sorted(rows.items()):
        print(f"   {w:16s} {st.mean(a for a, _, _ in v):.3f}  {st.mean(b for _, b, _ in v):.3f}   {sum(a > b for a, b, _ in v)}/{len(v)}")
    for title, use in (("all Claude", lambda w: w.startswith("claude")), ("Gemini", lambda w: w == "gemini")):
        v = [x for w, r in rows.items() if use(w) for x in r]
        print(f"   {title:16s} {st.mean(a for a, _, _ in v):.3f}  {st.mean(b for _, b, _ in v):.3f}   {sum(a > b for a, b, _ in v)}/{len(v)}")
    real_all = {g: [c for n, v in real.items() if v["group"] == g and (c := close(n, {k: x["body"] for k, x in enumerate(v["comments"][:len(context[n])])})) is not None] for g in ("random", "banned")}
    print("   real accounts, all places: " + ", ".join(f"{g} {st.mean(v):.3f} ({len(v)})" for g, v in real_all.items()))
    print("\n2. Same kind, both models: median length, length spread, comments, Quillnest mentions (means of accounts)")
    for k, name in enumerate(KINDS):
        show = lambda w: "  ".join(f"{st.mean(x[i] for x in by_kind[w, k]):6.2f}" for i in range(4))
        print(f"   {name:18s} Claude {show(f'claude_kind_{k}')}    Gemini {show('gemini')}")


if __name__ == "__main__":
    main()
