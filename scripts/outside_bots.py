"""
AI accounts made by others, which I had nothing to do with. Does my model know them? Results: docs/23.
- CMV: 33 accounts of the University of Zurich that wrote on the real r/changemyview from November 2024 to March 2025, without telling anybody
- people who debate: real people in the same kind of place, to see that it is not the place or the long arguments
- Moltbook: AI agents on their own social network, January and February 2026
Neither has the times and places my model needs, so everything about time, place and age counts as unknown, for the real people in
the comparison too. Limits: 3% of the random accounts of half B (short and long writers apart).

Usage: python scripts/outside_bots.py FOLDER OTHER_SETS       FOLDER: from scripts/text_net.py prepare; OTHER_SETS: folder with cmv_experiment and moltbook
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
UNKNOWN = ("in its own thread", "edited", "length follows the last", "hours used", "busiest 8 hours", "days used", "busiest day", "usual gap in a session", "gaps under 20 s",
           "gaps under 60 s", "gaps of 1 to 5 min", "variety of gaps", "comments per session", "comments a day", "account age", "subreddits per comment", "share in the main subreddit",
           "posts per comment", "answers posts")
DEBATE = ["changemyview", "AskHistorians", "PoliticalDiscussion", "unpopularopinion", "TrueUnpopularOpinion", "askphilosophy", "philosophy", "DebateReligion", "DebateAChristian",
          "DebateAnAtheist", "Abortiondebate", "AskALiberal", "AskConservatives", "CapitalismVSocialism", "PurplePillDebate"]
csv.field_size_limit(10 ** 7)


def cmv(other: Path) -> list[list[dict]]:
    by = defaultdict(list)
    with open(other / "cmv_experiment" / "parsed.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            by[r["author"]].append(r["body"])
    return list(by.values())


def moltbook(other: Path, n: int = 1000) -> list[list[str]]:
    import duckdb
    f = str(other / "moltbook" / "comments.parquet")
    rows = duckdb.execute("""WITH who AS (SELECT author_id FROM read_parquet(?) WHERE length(body) > 0 GROUP BY 1 HAVING count(*) BETWEEN 20 AND 1000 ORDER BY hash(author_id) LIMIT ?)
        SELECT author_id, body FROM read_parquet(?) SEMI JOIN who USING (author_id) WHERE length(body) > 0 QUALIFY row_number() OVER (PARTITION BY author_id ORDER BY created_at DESC) <= 150
        ORDER BY author_id, created_at DESC""", [f, n, f]).fetchall()
    by = defaultdict(list)
    for a, b in rows:
        by[a].append(b)
    return list(by.values())


def debaters() -> list[list[str]]:
    """Real people in the same kind of place as the CMV accounts, only their comments there: random accounts of half B, and the people of BotSim-24 and BotBouncer 2026"""
    import hashlib

    import duckdb
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
    by = defaultdict(list)
    for m in ("2025-12", "2025-11", "2025-10"):
        d = ROOT / "data" / "external" / f"stream_{m}"
        for a, b in con.execute("""SELECT author, body FROM read_parquet(?) WHERE subreddit IN (SELECT unnest(?)) AND author IN (SELECT author FROM read_parquet(?)
                WHERE ("group" = 'random' AND half(author) = 1) OR "group" IN ('BotSim-24, HUMAN', 'BotBouncer 2026, HUMAN')) ORDER BY created_utc DESC""",
                                [str(d / "own_kept.parquet"), DEBATE, str(d / "signals.parquet")]).fetchall():
            by[a].append(b)
    return [c[:150] for c in by.values() if len(c) >= 10]


def main(folder: Path, other: Path) -> None:
    import train_months as T
    from book_on_lab import lab, numbers
    from lab_results import histories
    from phrase_book import main as book
    from sklearn.ensemble import HistGradientBoostingClassifier
    from src.features.habits import habits
    from stack_book import NEVER_TRAIN
    from text_net import MONTHS, load
    if sorted(set(T.MONTH[:T.N])) != sorted(MONTHS):
        sys.exit("other months are in the training data now")
    sets = {"CMV experiment": cmv(other), "people who debate": debaters()}
    if (other / "moltbook" / "comments.parquet").exists():
        sets["Moltbook"] = moltbook(other)
    who = [(name, h, [{"body": b, "created_utc": 1.7e9 - 3600 * i} for i, b in enumerate(c)]) for name, accounts in sets.items() for c in accounts
           if (h := habits([{"body": b, "created_utc": 1.7e9 - 3600 * i, "subreddit": "x", "parent_id": "t1_x", "submission_id": "x"} for i, b in enumerate(c)]))]
    for name, accounts in sets.items():
        print(f"{name}: {len(accounts)} accounts, {sum(n == name for n, *_ in who)} with enough comments")
    known = [i for i, c in enumerate(T.NAMES) if c not in UNKNOWN]
    use = T.A & (T.BAN | T.RND) | T.LAB
    trees = HistGradientBoostingClassifier(random_state=1, **T.SETTINGS).fit(T.TRAIN[use][:, known], ~T.RND[use], sample_weight=T.WEIGHT[use])
    x = np.array([[float(h.get(c, np.nan)) for c in T.NAMES] for _, h, _ in who])[:, known]
    first = [numbers(c) for (w, _), c in histories().items() if w.startswith(("claude", "gemini"))]
    first += [numbers(c) for no in (2, 3) for k, w, c in lab(no) if not w.startswith("real") and k not in NEVER_TRAIN]
    page = book(folder, others=np.stack(first + [numbers(c) for *_, c in who]), bots=len(first))[len(first):]
    _, _, author, random, month, a = load(folder)
    book_all = np.load(folder / "scores_book_words_lab.npy")
    place = {f"{n} {m}": i for i, (n, m) in enumerate(zip(T.AUTHOR[:T.N], T.MONTH[:T.N]))}
    at = np.array([place.get(f"{n} {m}", -1) for n, m in zip(author, month)])
    b = (at >= 0) & ~a
    real_trees = trees.decision_function(T.M[at[b]][:, known])
    med, rnd, page_real = T.M[at[b], T.NAMES.index("median length")], random[b], book_all[b]
    long_ = np.array([h["median length"] for _, h, _ in who])
    bands = ((0, 40), (40, 150), (150, 400), (400, 1e9))
    print("\nover the limit of 3% of random accounts whose comments are about as long: trees without time and place / phrase book")
    for name in ("random, half B", "banned, half B", *sets):
        cells = []
        for lo, hi in bands:
            r = rnd & (med >= lo) & (med < hi)
            la, lb = np.quantile(real_trees[r], .97), np.quantile(page_real[r], .97)
            if name in sets:
                i = np.array([n == name for n, *_ in who]) & (long_ >= lo) & (long_ < hi)
                s, p = trees.decision_function(x[i]) if i.any() else np.array([]), page[i]
            else:
                i = (rnd if name.startswith("random") else ~rnd) & (med >= lo) & (med < hi)
                s, p = real_trees[i], page_real[i]
            cells.append(f"{len(s):5d}: {(s > la).mean():4.0%} / {(p > lb).mean():4.0%}" if len(s) else "    0            ")
        print(f"  {name:18s} " + "   ".join(cells))
    print("  median length      " + "   ".join(f"{lo} to {hi:.0f}" for lo, hi in bands))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
