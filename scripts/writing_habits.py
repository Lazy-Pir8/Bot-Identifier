"""
Do modern bots write differently from people? Measures writing habits on the sets labelled by
other people: agreeing, disagreeing, tone, typing habits. Results: docs/12, section 9.

For each habit: AUC (0.5 = useless, above 0.5 = bots do it more, below = people do it more).

Usage: python scripts/writing_habits.py [--june FOLDER]   (first: labelled_sets.py download)
"""
import re
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from labelled_sets import ERASED, enough, load
from src.features.text_forensics import AGREE, DISAGREE, SELF

I = re.I
HABITS = {
    "agrees at the start": AGREE,
    "disagrees": DISAGREE,
    "asks a question": re.compile(r"\?"),
    "says I, me or my": SELF,
    "swears": re.compile(r"\b(fuck\w*|shit\w*|damn|ass(hole)?s?|hell|crap|bitch\w*)\b", I),
    "starts with a small letter": re.compile(r"^[a-z]"),
    "ends without a full stop": re.compile(r"[^.!?\")\]*…]$"),
    "long dash": re.compile("[—–]"),
    "curly quotes": re.compile("[’“”]"),
    "emoji": re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]"),
    "but, however, although": re.compile(r"\b(but|however|although|though)\b", I),
    "exclamation mark": re.compile(r"!"),
    "quotes someone": re.compile(r"^(>|&gt;)", re.M),
    "has a link": re.compile(r"https?://|\]\("),
    "has a number": re.compile(r"\d"),
    "more than one paragraph": re.compile(r"\n\s*\n"),
    "brackets": re.compile(r"\("),
    "it seems, wild, crazy, honestly": re.compile(r"\b(it.?s (wild|crazy|insane|sad|funny) (how|that)|honestly|feels like|sounds like|looks like|at this point)\b", I),
}


def habits(comments: list[dict]) -> dict[str, float]:
    texts = [c["body"].strip() for c in comments if c["body"].strip() not in ERASED][:100]
    out = {name: sum(bool(rx.search(t)) for t in texts) / len(texts) for name, rx in HABITS.items()}
    yes, no = out["agrees at the start"] * len(texts), out["disagrees"] * len(texts)
    out["agrees minus disagrees"] = (yes - no) / len(texts)
    out["share of agreeing among both"] = (yes + 1) / (yes + no + 2)
    out["number of comments"] = len(texts)
    out["one-line comments (1 to 2 sentences)"] = sum(1 <= len(re.findall(r"[.!?]+(\s|$)", t)) <= 2 for t in texts) / len(texts)
    out["median length"] = statistics.median(map(len, texts))
    return out


def auc(bots, people) -> float:
    b, p = np.array(bots), np.array(people)
    return float(np.mean([(p < v).mean() + (p == v).mean() / 2 for v in b]))


if __name__ == "__main__":
    june = sys.argv[sys.argv.index("--june") + 1] if "--june" in sys.argv else None
    sets = load(june)
    rows = {t: {k: [habits(c) for c in enough(u, 10).values()] for k, u in g.items()} for t, g in sets.items()}
    print("accounts with 10+ comments:", {t: (len(r["BOT"]), len(r["HUMAN"])) for t, r in rows.items()})
    print(f"{'':38}" + "".join(f"{t:>28}" for t in rows))
    for name in next(iter(rows.values()))["BOT"][0]:
        line = ""
        for r in rows.values():
            b, p = [x[name] for x in r["BOT"]], [x[name] for x in r["HUMAN"]]
            line += f"   {auc(b, p):.2f} ({np.mean(b):6.2f} vs {np.mean(p):6.2f})"
        print(f"{name:38}{line}")
