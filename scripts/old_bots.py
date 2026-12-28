"""
The frozen new detector on accounts from before ChatGPT and on sets labelled by other people. Nobody here taught it. Results: docs/23, section 14.
June 2014 and Palmer 2020: mostly declared bots. BotSim-24: simulated. BotBouncer 2026: real banned accounts. Random people of June 2014: how often is it wrong?

Usage: STYLE_ON=cpu python scripts/old_bots.py style MODEL_FOLDER OUT      writing styles; needs PyTorch and transformers
       python scripts/old_bots.py test FOLDER NAME OUT
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
DATA = ROOT / "data" / "external"


def random_2014(n: int = 1500) -> dict[str, list[dict]]:
    """accounts with 20 or more comments from 1 to 11 June 2014, chosen by a hash of the name"""
    import duckdb
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    f = str(DATA / "june_11days" / "*.parquet")
    who = [a for a, in con.execute("""SELECT author FROM read_parquet(?) WHERE author NOT IN ('[deleted]', '') AND body NOT IN ('[deleted]', '[removed]', '')
        GROUP BY 1 HAVING count(*) >= 20 ORDER BY hash(author || 'old') LIMIT ?""", [f, n]).fetchall()]
    have = [r[0] for r in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [f]).fetchall()]
    keep = [c for c in ("author", "id", "body", "subreddit", "created_utc", "parent_id", "score") if c in have]
    out: dict = {}
    for r in con.execute(f"SELECT {', '.join(keep)} FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) ORDER BY created_utc DESC", [f, who]).fetchall():
        c = dict(zip(keep, r))
        out.setdefault(c.pop("author"), []).append(c | {"created_utc": float(c["created_utc"])})
    return out


def groups() -> dict[str, dict[str, list[dict]]]:
    import labelled_sets
    out = {f"{title}, {label}": {a: [x for x in c if x["body"].strip() not in labelled_sets.ERASED][:1000] for a, c in labelled_sets.enough(users).items()}
           for title, two in labelled_sets.load(str(DATA / "june_2014")).items() for label, users in two.items()}
    return out | {"Random accounts, June 2014": random_2014()}


def style(model: str, out: Path) -> None:
    import torch
    from writing_style import MOST, styles
    torch.set_num_threads(4)
    ask, keys, got = styles(model), [], []
    for g, users in groups().items():
        names = list(users)
        for j in range(0, len(names), 100):
            got.append(ask([[x["body"] for x in users[a]][:MOST] for a in names[j:j + 100]]))
        keys += [f"{g}|{a}" for a in names]
        print(g, len(names), flush=True)
    np.savez(out, key=np.array(keys), four=np.vstack(got))


def test(folder: Path, name: str, out: Path) -> None:
    import duckdb
    import joblib
    from book_on_lab import numbers
    from build_next import ask_book, closeness
    from build_next import groups as kinds
    from next_detector import half
    from src.benchmark import wilson_interval
    from src.features.habits import habits
    from stack_book import words
    d, e = joblib.load(folder / f"{name}.joblib"), np.load(out)
    hand = dict(zip(e["key"], e["four"][:, :512]))
    taught = {a for m in d["months"] for a, in duckdb.execute("SELECT author FROM read_parquet(?)", [str(DATA / f"stream_{m}" / "signals.parquet")]).fetchall() if half(a) == 0}
    print(f"{name}, frozen limits\n{'':28s} accounts | trees now BOT |     BOT (95% interval)     | also SUSPECT | left out, because they may have taught it")
    verdict = {}
    for g, users in groups().items():
        rows = [(a, c, h) for a, c in users.items() if a not in taught and f"{g}|{a}" in hand and (h := habits(c))]
        gone = sum(a in taught for a in users)
        m = np.array([[np.nan if (v := h.get(k)) is None else float(v) for k in d["names"]] for _, _, h in rows])
        m[:, d["names"].index("account age")] = np.nan
        who, k = np.array([a for a, *_ in rows]), kinds(m, d["names"])
        said = ask_book(d["book"], words(np.stack([numbers(c) for _, c, _ in rows])))
        said[k >= 2] = np.nan
        full = np.column_stack([m, closeness(np.array([hand[f"{g}|{a}"] for a in who]), who, d["known"]), said])
        s = {w: np.mean([q.decision_function(full if w == "book" else m) for q in ms], axis=0) for w, ms in d["models"].items()}
        f = {w: v > np.array(d["limits"][w][.03])[k] for w, v in s.items()}
        bot = f["book"]
        verdict[g] = {a: bool(b) for a, b in zip(who, bot)}
        more = ~bot & (f["habits"] | (s["book"] > np.array(d["limits"]["book"][.05])[k]))
        low, high = wilson_interval(int(bot.sum()), len(bot))
        print(f"{g:28s} {len(rows):8d} | {f['now'].sum():5d} {f['now'].mean():6.1%} | {bot.sum():5d} {bot.mean():6.1%} ({low:.1%} to {high:.1%}) | {more.sum():5d} {more.mean():6.1%} | {gone}", flush=True)

    out.with_name(f"old_bots_{name}.json").write_text(json.dumps(verdict), encoding="utf-8")

if __name__ == "__main__":
    if sys.argv[1:2] == ["style"] and len(sys.argv) == 4:
        style(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["test"] and len(sys.argv) == 5:
        test(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        sys.exit(__doc__)
