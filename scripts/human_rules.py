"""
Simple rules that could say "surely human", in words a reader understands.
How many banned accounts, random accounts and checked people does each one keep?
Results: docs/12, section 9.

The search tries combinations of limits on half A and shows the result on half B.

Usage: python scripts/human_rules.py FOLDER     needs look.parquet or signals.parquet of month_signals.py
"""
import itertools
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from src.features.platform_messages import message_key
from word_analysis import half

BANNED, RANDOM, PEOPLE = "BotBouncer list, banned", "random", ("BotBouncer 2026, HUMAN", "BotBouncer list, organic")


def main(folder: Path) -> None:
    file = next(f for f in (folder / "signals.parquet", folder / "look.parquet") if f.exists())
    t = duckdb.execute("""SELECT * FROM read_parquet(?) WHERE label <> 'UNKNOWN' AND "group" IN (SELECT unnest(?))""",
                          [str(file), [BANNED, RANDOM, *PEOPLE]]).fetchnumpy()
    own = [str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]
    if (folder / "own_kept.parquet").exists():
        # A finished month: of the random accounts, all with a verdict but only one in five of the others still
        # have their comments. The one in five is a fair sample of all of them, so only that is used.
        own = [str(folder / "own_kept.parquet")]
        fair = {a for a, in duckdb.execute("SELECT DISTINCT author FROM read_parquet(?) WHERE hash(author || 'y') % 5 = 0", [own]).fetchall()}
        stay = np.array([g != RANDOM or a in fair for a, g in zip(t["author"], t["group"])])
        t = {c: v[stay] for c, v in t.items()}
    authors = list(t["author"])
    different, seen = {}, {}
    for a, body in duckdb.execute("SELECT author, left(body, 400) FROM (SELECT DISTINCT ON (id) * FROM read_parquet(?) WHERE author IN (SELECT unnest(?)))",
                                  [own, authors]).fetchall():
        different.setdefault(a, set()).add(message_key(body))
        seen[a] = seen.get(a, 0) + 1
    get = lambda c: np.ma.filled(t[c].astype(float), np.nan)
    n = get("talk: comments")
    subs = np.round(get("talk: subreddits, per comment") * n)
    varied = np.array([len(different.get(a, ())) / max(seen.get(a, 1), 1) for a in authors])
    words, alike, answers, goes_on, spread = (get(c) for c in ("text: human_words", "text: resemblance", "talk: answers those who reply to it",
                                                               "talk: answers that continue a conversation", "text: length_spread"))
    group, halves = t["group"], np.array([half(a) for a in authors])
    bot, rnd, people = group == BANNED, group == RANDOM, np.isin(group, PEOPLE)

    def show(name, m, side=None):
        s = np.ones(len(n), bool) if side is None else halves == side
        print(f"  {name:74s} banned {m[bot & s].mean():6.1%}  random {m[rnd & s].mean():6.1%}  checked people {m[people & s].mean():6.1%}")

    print(f"{bot.sum()} banned, {rnd.sum()} random, {people.sum()} checked people")
    print("Medians, banned / random / people:")
    for name, v in (("subreddits", subs), ("different messages, share", varied), ("comments", n)):
        print(f"  {name:28s}", " / ".join(f"{np.nanmedian(v[m]):.2f}" for m in (bot, rnd, people)))
    print("\nVariety alone")
    for k in (3, 5, 10):
        show(f"{k}+ subreddits and 95%+ different messages", (subs >= k) & (varied >= 0.95))
    print("\nVariety and one more sign")
    base = (subs >= 3) & (varied >= 0.95)
    for name, m in (("human words 0.8+", words >= 0.8), ("comments unlike each other, resemblance under 0.33", alike < 0.33),
                    ("answers 40%+ of those who reply", answers >= 0.4), ("40%+ of its answers continue a conversation", goes_on >= 0.4),
                    ("length spread 0.8+", spread >= 0.8)):
        show("variety + " + name, base & m)
        show("       only " + name, m)

    print("\nBest combinations, chosen on half A, shown on half B")
    options = [[np.ones(len(n), bool)] + [v >= x for x in xs] for v, xs in
               ((subs, (2, 3, 5)), (words, (0.6, 0.7, 0.8, 0.9)), (-alike, (-0.40, -0.36, -0.33)), (goes_on, (0.2, 0.3, 0.4, 0.5)), (spread, (0.7, 0.8, 0.9)), (answers, (0.2, 0.4)))]
    texts = [["-", "2+", "3+", "5+"], ["-", ".6", ".7", ".8", ".9"], ["-", "<.40", "<.36", "<.33"], ["-", ".2", ".3", ".4", ".5"], ["-", ".7", ".8", ".9"], ["-", ".2", ".4"]]
    a_bot, a_rnd, best = bot & (halves == 0), rnd & (halves == 0), {}
    for pick in itertools.product(*(range(len(o)) for o in options)):
        m = (varied >= 0.95) & np.logical_and.reduce([o[i] for o, i in zip(options, pick)])
        b, r = m[a_bot].mean(), m[a_rnd].mean()
        for most in (0.01, 0.02, 0.04, 0.08):
            if b <= most and r > best.get(most, (0,))[0]:
                best[most] = (r, pick, m)
    print("  subreddits, human words, resemblance, continues a conversation, length spread, answers")
    for most, (_, pick, m) in sorted(best.items()):
        show(f"at most {most:.0%} of banned: " + ", ".join(x[i] for x, i in zip(texts, pick)), m, 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
