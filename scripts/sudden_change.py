"""
Does an account suddenly write like somebody else? For bought accounts (docs/15, sections 13 and 14). Results: docs/15, section 15.

Every comment becomes 16 simple numbers. For every point between a quarter and three quarters of the history: how far apart are the
comments before and after it? The largest distance is compared with the same history in shuffled order (in blocks of 5, because people
stay with a topic for a while). Control: the same real accounts without a bot, and random accounts of half B.

Usage: [LEFT_OUT="pause,link"] python scripts/sudden_change.py    lab accounts and random accounts of December, without some of the NAMES
       python scripts/sudden_change.py detector FILE.json [months]    which banned accounts it adds to the detector (FILE from compare_versions.py, December; months: October to December together)
"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
warnings.filterwarnings("ignore", "Mean of empty slice")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
NAMES = ("length", "words in capitals", "starts small", "ends with a mark", "commas", "apostrophes", "curly or long dash", "exclamation", "question", "emoji",
         "says I", "length of words", "link", "line breaks", "answers a post", "pause")
LEFT_OUT = [NAMES.index(x) for x in os.environ.get("LEFT_OUT", "").split(",") if x]


def numbers(comments: list[dict]) -> np.ndarray:
    """comments oldest first -> one row per comment"""
    rows, before = [], None
    for c in comments:
        b = c["body"].strip()
        w = re.findall(r"[^\W\d_]+", b)
        gap = math.log1p(max(0, c["created_utc"] - before)) if before else np.nan
        before = c["created_utc"]
        rows.append([math.log1p(len(b)), sum(x.isupper() and len(x) > 1 for x in w) / max(len(w), 1), b[:1].islower(), b[-1:] in ".!?", b.count(",") / max(len(w), 1),
                     b.count("'") / max(len(w), 1), bool(re.search("[\u2019\u201c\u201d\u2014]", b)), "!" in b, "?" in b, bool(EMOJI.search(b)), bool(re.search(r"\bi\b", b, re.I)),
                     np.mean([len(x) for x in w]) if w else np.nan, "http" in b, "\n" in b, (c.get("parent_id") or "").startswith("t3_"), gap])
    x = np.delete(np.array(rows, float), LEFT_OUT, axis=1)
    mean = np.nanmean(x, axis=0)
    x = np.where(np.isnan(x), np.where(np.isnan(mean), 0, mean), x)
    sd = x.std(axis=0)
    return (x - x.mean(axis=0)) / np.where(sd > 1e-9, sd, 1)


def largest(x: np.ndarray) -> tuple[float, int]:
    """(largest distance between before and after, where)"""
    n = len(x)
    k = np.arange(max(8, n // 4), n - max(8, n // 4) + 1)
    s = np.cumsum(x, axis=0)[k - 1]
    d = ((s / k[:, None] - (x.sum(axis=0) - s) / (n - k)[:, None]) ** 2).sum(axis=1) * k * (n - k) / n
    return float(d.max()), int(k[d.argmax()])


def change(comments: list[dict]) -> tuple[float, float]:
    """(how many spreads over shuffled histories, where: 0 to 1). comments newest first"""
    c = [x for x in comments[::-1] if x["body"].strip() not in ("", "[deleted]", "[removed]")][-300:]
    if len(c) < 24:
        return math.nan, math.nan
    x = numbers(c)
    d, k = largest(x)
    rng = np.random.default_rng(0)
    blocks = [x[i:i + 5] for i in range(0, len(x), 5)]
    by_chance = [largest(np.concatenate([blocks[j] for j in rng.permutation(len(blocks))]))[0] for _ in range(100)]
    return (d - np.mean(by_chance)) / (np.std(by_chance) + 1e-9), k / len(c)


def lab(round_: int) -> list:
    """[(kind of row, writer, account, comments newest first)], in a process of its own because the round is set when the module is read"""
    code = "import json,sys;sys.path[:0]=['scripts'];from lab_round2_results import histories;from lab_round2 import kind;print(json.dumps([(kind(int(n)),w,n,c) for (w,n),c in histories().items()]))"
    return json.loads(subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**os.environ, "LAB_ROUND": str(round_)}, capture_output=True, text=True, check=True).stdout)


def three_months(names: list[str]) -> list:
    """Accounts with at least 12 comments in December and 12 in October and November together: the change may be older than a month"""
    import duckdb
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.execute("CREATE TABLE n AS SELECT unnest(?) AS author", [names])
    out = {}
    for m in ("12", "11", "10"):
        for a, b, t, p in con.execute("""SELECT author, body, created_utc, parent_id FROM read_parquet(?) SEMI JOIN n USING (author)
                QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 150 ORDER BY created_utc DESC""", [str(ROOT / "data" / "external" / f"stream_2025-{m}" / "own_kept.parquet")]).fetchall():
            out.setdefault(a, []).append({"body": b, "created_utc": float(t), "parent_id": p})
    start = 1764547200      # 2025-12-01
    return [(a, c) for a, c in out.items() if sum(x["created_utc"] >= start for x in c) >= 12 and sum(x["created_utc"] < start for x in c) >= 12]


def everybody() -> list:
    import duckdb
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    con.create_function("half", lambda a: int(hashlib.md5(a.encode()).hexdigest(), 16) % 2, ["VARCHAR"], "INTEGER")
    d = ROOT / "data" / "external" / "stream_2025-12"
    out = {}
    for a, r, b, t, p in con.execute("""WITH w AS (SELECT author, "group" = 'random' AS r FROM read_parquet(?) WHERE half(author) = 1 AND "group" IN ('random', 'BotBouncer list, banned')
            AND author IN (SELECT author FROM read_parquet(?) GROUP BY 1 HAVING count(*) BETWEEN 40 AND 300) QUALIFY row_number() OVER (PARTITION BY "group" ORDER BY hash(author || 'q')) <= 1200)
            SELECT o.author, r, body, created_utc, parent_id FROM read_parquet(?) o JOIN w USING (author) ORDER BY created_utc DESC""",
                                     [str(d / "signals.parquet"), str(d / "own_kept.parquet"), str(d / "own_kept.parquet")]).fetchall():
        out.setdefault((r, a), []).append({"body": b, "created_utc": float(t), "parent_id": p})
    return [("December", "random" if r else "banned", a, c) for (r, a), c in out.items()]


def one(row):
    return (*row[:3], *change(row[3]))


def beside(file: str) -> None:
    """Does it find banned accounts the detector is not sure about?"""
    says = {x[1]: x[2] for x in json.loads(Path(file).read_text(encoding="utf-8"))}
    import duckdb
    age = dict(duckdb.execute("SELECT author, max(age) FROM read_parquet(?) WHERE age IS NOT NULL GROUP BY 1", [str(ROOT / "data" / "external" / "account_extra.parquet")]).fetchall())
    if "months" in sys.argv:
        who = {x[1]: "random" if x[0] else "banned" for x in json.loads(Path(file).read_text(encoding="utf-8"))}
        rows = [("three months", who[a], a, c) for a, c in three_months(list(who))]
    else:
        rows = [r for r in everybody() if r[2] in says]
    with ProcessPoolExecutor(4) as pool:
        got = [x for x in pool.map(one, rows, chunksize=20) if x[3] == x[3]]
    for name, inside in (("all", lambda a: True), ("detector says BOT", lambda a: says[a] == "BOT"), ("detector does not say BOT", lambda a: says[a] != "BOT"),
                         ("  not BOT, account over 1 year", lambda a: says[a] != "BOT" and age.get(a, 0) > 365)):
        cells = []
        for g in ("banned", "random"):
            s = np.array([x[3] for x in got if x[1] == g and inside(x[2])])
            cells.append(f"{g} {len(s):4d}: over 3 / 4 / 5 / 7: " + " / ".join(f"{(s > k).mean():5.1%}" for k in (3, 4, 5, 7)))
        print(f"{name:34s}" + "    ".join(cells))


if __name__ == "__main__":
    if sys.argv[1:2] == ["detector"]:
        beside(sys.argv[2])
        sys.exit()
    rows = [(f"round {r}: {k}", w, n, c) for r in (2, 3) for k, w, n, c in lab(r)] + everybody()
    with ProcessPoolExecutor(4) as pool:
        got = [x for x in pool.map(one, rows, chunksize=20) if x[3] == x[3]]
    rnd = np.array([x[3] for x in got if x[:2] == ("December", "random")])
    lines = [np.quantile(rnd, 1 - q) for q in (.03, .05, .10)]
    print(f"{len(rnd)} random accounts of December with 40 to 300 comments. Limits for 3% / 5% / 10% of them: " + " / ".join(f"{x:.1f}" for x in lines))
    print(f"{'':58s} accounts  median   over the 3% / 5% / 10% limit   change found at")
    groups = {}
    for k, w, n, s, at in got:
        bought = "bought" in k
        who = "real, " + w[5:] if w.startswith("real") else "bot"
        name = f"December, {w}" if k == "December" else f"{k.split(':')[0]}, {'bought: ' + k.split(': ')[1] if bought else 'other kinds'}, {who}"
        groups.setdefault(name, []).append((s, at))
    for name in sorted(groups):
        s, at = np.array(groups[name]).T
        print(f"{name:58s} {len(s):8d}  {np.median(s):6.1f}   " + " / ".join(f"{(s > x).mean():4.0%}" for x in lines) + f"            {np.median(at):.0%}")
