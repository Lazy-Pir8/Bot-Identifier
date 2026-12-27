"""
Banned accounts that neither Gemini nor the learned model recognises (docs/21): how do they differ from those that are found?
Age, batches, posts it answers, when BotBouncer heard of them. Counts only, no names. Results: docs/21, section 7.

Usage: python scripts/who_is_missed.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from judge_accounts import BATCH, HOME
from src.models.learned import learned_score

E = ROOT / "data" / "external"


def main() -> None:
    a = json.loads((HOME / "accounts.json").read_text(encoding="utf-8"))
    v = np.zeros(len(a))
    for f in (HOME / "gemini-helium-high").glob("batch_*.json"):
        for i, x in json.loads(f.read_text(encoding="utf-8")).items():
            v[int(f.stem[-2:]) * BATCH + int(i) - 1] = x["bot"]
    model = [learned_score(x["comments"]) for x in a]
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    # The file for the judge has no names, so find them again by the newest comment
    con.execute("CREATE TABLE q (i INTEGER, t DOUBLE, s VARCHAR, l VARCHAR, b VARCHAR)")
    con.executemany("INSERT INTO q VALUES (?, ?, ?, ?, ?)", [(i, x["comments"][0]["created_utc"], x["comments"][0]["subreddit"], x["comments"][0]["submission_id"], x["comments"][0]["body"]) for i, x in enumerate(a)])
    name = dict(con.execute("SELECT i, any_value(author) FROM q JOIN read_parquet(?) o ON o.created_utc = q.t AND o.subreddit = q.s AND o.link_id = q.l AND o.body = q.b GROUP BY 1",
                            [str(E / "stream_2025-12" / "own_kept.parquet")]).fetchall())
    print(len(name), "of", len(a), "accounts found again")
    age = dict(con.execute("SELECT author, max(age) FROM read_parquet(?) WHERE age IS NOT NULL GROUP BY 1", [str(E / "account_extra.parquet")]).fetchall())
    # In which months an account wrote, and how much, tells an old account from a new one even without its number
    months = {}
    for m in ("10", "11", "12"):
        for n, c in con.execute("SELECT author, count(*) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1", [str(E / f"stream_2025-{m}" / "own_kept.parquet"), list(name.values())]).fetchall():
            months.setdefault(n, {})[m] = c
    ban = np.array([x["banned"] for x in a])
    hit = np.array([v[i] >= 50 or model[i].bot for i in range(len(a))])
    groups = {"missed": ban & ~hit, "found": ban & hit, "random": ~ban}
    print(f"{'':48s}" + "".join(f"{g:>12s}" for g in groups))

    def line(title, f, show="{:.0%}", mean=True):
        cells = []
        for u in groups.values():
            x = [f(i) for i in np.flatnonzero(u)]
            x = [y for y in x if y is not None]
            cells.append(f"{show.format(np.mean(x) if mean else np.median(x)) if x else '-':>12s}")
        print(f"{title:48s}" + "".join(cells))

    line("accounts", lambda i: 1, "{:.0f}")
    print(f"{'  how many':48s}" + "".join(f"{u.sum():12d}" for u in groups.values()))
    known = lambda i: age.get(name.get(i))
    line("age known", lambda i: known(i) is not None)
    line("  median age in days", known, "{:.0f}", False)
    line("  under 180 days, of those known", lambda i: None if known(i) is None else known(i) < 180)
    line("wrote in October too", lambda i: "10" in months.get(name.get(i), {}))
    line("wrote in November too", lambda i: "11" in months.get(name.get(i), {}))
    line("comments in December, median", lambda i: months.get(name.get(i), {}).get("12"), "{:.0f}", False)
    line("answers a post, not a person", lambda i: np.mean([(c["parent_id"] or "").startswith("t3_") for c in a[i]["comments"]]))
    line("subreddits, median", lambda i: len({c["subreddit"] for c in a[i]["comments"]}), "{:.0f}", False)
    line("share in its main subreddit", lambda i: max(np.unique([c["subreddit"] for c in a[i]["comments"]], return_counts=True)[1]) / len(a[i]["comments"]))
    line("median length", lambda i: np.median([len(c["body"]) for c in a[i]["comments"]]), "{:.0f}", False)
    line("comments with a link", lambda i: np.mean(["http" in c["body"] for c in a[i]["comments"]]), "{:.1%}")
    when = dict(con.execute("""SELECT regexp_extract(title, '^Overview for (?:/?u/)?([\\w-]+)', 1) AS n, max(created_utc) FROM read_parquet(?) WHERE title LIKE 'Overview for %' GROUP BY 1""",
                            [str(E / "bouncer_list" / "*.parquet")]).fetchall())
    told = lambda i: when.get(name.get(i))
    line("reported in October or November", lambda i: None if told(i) is None else told(i) < 1764547200)
    line("reported after its newest comment here", lambda i: None if told(i) is None else told(i) > a[i]["comments"][0]["created_utc"])
    line("  days from last comment to report, median", lambda i: None if told(i) is None else (told(i) - a[i]["comments"][0]["created_utc"]) / 86400, "{:.1f}", False)
    line("comments written before the report", lambda i: None if told(i) is None else np.mean([c["created_utc"] < told(i) for c in a[i]["comments"]]))
    site = lambda i: [w for c in a[i]["comments"] for w in re.findall(r"https?://(?:www\\.)?([\\w.-]+)", c["body"])]
    line("a third of the comments or more have a link", lambda i: np.mean(["http" in c["body"] for c in a[i]["comments"]]) >= 1 / 3)
    line("the same website 3 times or more, not Reddit", lambda i: any(n >= 3 and not re.search("redd|imgur|giphy|youtu|wikipedia", w) for w, n in Counter(site(i)).items()))
    line("score of the model, median (0 is the limit)", lambda i: model[i].score, "{:.2f}", False)
    out = [json.dumps({"i": int(i), "name": name.get(int(i)), "gemini": v[i], "score": model[i].score}) for i in np.flatnonzero(groups["missed"])]
    (HOME / "missed.jsonl").write_text("\n".join(out), encoding="utf-8")      # not public


if __name__ == "__main__":
    main()
