"""
Which words and symbols do people use and modern bots not, and the other way round?
Every word, word pair and symbol, per 100 words, so that long comments get no advantage.
Results: docs/12, section 9.

A sign is chosen on half of the accounts (A), and must point the same way in both modern
sets: otherwise we would find the topics of a set, not habits. Half B then checks it.

Usage:
  python scripts/word_analysis.py          the signs, about 75 seconds
  python scripts/word_analysis.py score    human_words, the score made from them
"""
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from labelled_sets import enough, load
from src.features import text_forensics as tf

MODERN = ("BotSim-24", "BotBouncer 2026")
SETS = MODERN + ("Palmer 2020",)
LABELS = ("BOT", "HUMAN")


def signs(text: str) -> tuple[list[str], int]:
    text = tf._LINKS.sub(r"\1", text)
    words = tf._WORDS.findall(text.lower().replace("’", "'"))
    found = words + [f"{a} {b}" for a, b in zip(words, words[1:])]
    found += [f"[{c}]" for c in text if not c.isalnum() and not c.isspace()]
    found += ["[number]"] * len(re.findall(r"\d+", text)) + ["[CAPITALS]"] * len(re.findall(r"\b[A-Z]{2,}\b", text))
    return found, len(words)


def half(name: str) -> int:
    return int(hashlib.md5(name.encode()).hexdigest(), 16) % 2


def auc(bots: np.ndarray, people: np.ndarray) -> float:
    """Chance that a random bot has a higher value than a random person"""
    p = np.sort(people)
    return (np.searchsorted(p, bots, "left") + np.searchsorted(p, bots, "right")).mean() / 2 / len(p)


def accounts() -> dict[tuple, list[list[str]]]:
    data, out = load(), {}
    for k in SETS:
        for label in LABELS:
            for name, comments in enough(data[k][label], 10).items():
                texts = tf._kept([c["body"] for c in comments])[:100]
                if len(texts) >= 10:
                    out.setdefault((k, label, half(name)), []).append(texts)
    return out


def compare(groups: dict) -> None:
    rates, used_by = {}, Counter()
    for g, members in groups.items():
        if g[0] not in MODERN:
            continue
        rows = []
        for texts in members:
            counts, total = Counter(), 0
            for t in texts:
                found, n = signs(t)
                counts.update(found)
                total += n
            rows.append((counts, max(total, 1)))
        rates[g] = rows
        if g[2] == 0:
            users = Counter(s for counts, _ in rows for s in counts)
            used_by.update(s for s, n in users.items() if n >= 0.15 * len(rows))
    names = sorted(used_by)
    values = {g: np.array([[100 * c[s] / n for s in names] for c, n in rows], dtype=np.float32) for g, rows in rates.items()}
    a = {(k, h): [auc(values[k, "BOT", h][:, j], values[k, "HUMAN", h][:, j]) for j in range(len(names))]
         for k in MODERN for h in (0, 1)}
    print(len(names), "signs compared. Columns: AUC in BotSim A, B, BotBouncer A, B")
    for title, side in (("PEOPLE", lambda x: x), ("BOTS", lambda x: 1 - x)):
        worst = [max(side(a[k, 0][j]) for k in MODERN) for j in range(len(names))]
        check = [max(side(a[k, 1][j]) for k in MODERN) for j in range(len(names))]
        chosen = sorted((j for j in range(len(names)) if worst[j] < 0.44), key=lambda j: worst[j])
        print(f"\n{title} use it more: {len(chosen)} signs on half A, {sum(check[j] < 0.5 for j in chosen)} point the same way on half B")
        for j in chosen[:70]:
            print(f"  {names[j]:16s}", *(f"{a[k, h][j]:.2f}" for k in MODERN for h in (0, 1)))


def score(groups: dict) -> None:
    values = {g: np.array([tf.human_words(t) for t in members]) for g, members in groups.items()}
    print("Chance that a person has more human words than a bot, halves A and B")
    for k in SETS:
        print(f"  {k:16s}", *(f"{1 - auc(values[k, 'BOT', h], values[k, 'HUMAN', h]):.2f}" for h in (0, 1)))
        for label in LABELS:
            v = np.concatenate([values[k, label, h] for h in (0, 1)])
            print(f"     {label:6s} 5%, 50%, 95%:", *(f"{x:.2f}" for x in np.percentile(v, (5, 50, 95))))
    print("\nWhat is left when accounts with that many human words are protected, bots/people")
    looser = lambda t: (tf.length_spread(t) <= tf.AGREEABLE_SPREAD and tf.writing_habits(t)[0] >= tf.AGREEABLE_MIN_NET
                        and tf.writing_habits(t)[1] <= tf.AGREEABLE_MAX_SELF)
    rules = {"even length": tf.even_length,
             "resemblance": lambda t: tf.resemblance(t) >= 0.65,
             "agreeing": lambda t: len(t) >= tf.AGREEABLE_MIN_COMMENTS and sum(map(len, t)) / len(t) >= tf.EVEN_LENGTH_MIN_MEAN
             and not tf.even_length(t) and looser(t)}
    for name, rule in rules.items():
        hits = {g: values[g][[rule(t) for t in members]] for g, members in groups.items()}
        for limit in (2, 0.8, 0.6, 0.5, 0.4):
            print(f"  {name:12s}", "no protection " if limit == 2 else f"below {limit}     ", "  ".join(
                f"{k}: " + "/".join(str(sum(int((hits[k, label, h] < limit).sum()) for h in (0, 1))) for label in LABELS) for k in SETS))


if __name__ == "__main__":
    (score if "score" in sys.argv else compare)(accounts())
