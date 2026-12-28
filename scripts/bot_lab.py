"""
Bot lab: language models play Reddit bots in local files. Nothing is ever posted.

Every bot takes the place of one real account, banned or random: it sees the same posts and
comments, in the same order, and writes its own answers. So place and time are equal and only
the writing differs. Design and results: docs/15.

Usage: python scripts/bot_lab.py prepare FOLDER [LAB]    needs a stream_month.py folder, and the web for post titles.
       LAB: name of the folder in data/external, bot_lab if not given. Round 2 is bot_lab_2 (docs/15, section 12), round 3 is bot_lab_3 (section 14), round 4 is bot_lab_4 (section 16), round 5 is bot_lab_5 (section 17), round 6 is bot_lab_6 (section 18)

Files, in data/external/bot_lab (never published: they contain real comments):
  tasks/account_NN.json    what a bot sees
  real.json                who was really there and what they wrote. No bot may see it
  answers/NAME/account_NN.json     {"0": "answer", ...}
"""
import hashlib
import json
import re
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list

LAB = ROOT / "data" / "external" / (sys.argv[3] if Path(sys.argv[0]).name == "bot_lab.py" and len(sys.argv) > 3 else "bot_lab")
EACH, LEAST, SLOTS, DAYS = 20, 60, 100, 6      # accounts of each kind, places per account at least and at most
SKIP = re.compile(r"nsfw|gone ?wild|porn|sex|nude|onlyfans|18\+|cock|pussy|tits|boob|horny|kink|fetish|gooner|slut|hookup|cuck|femboy|milf|suicid|self.?harm|\brape|molest|cancer|roleplay|dirty|r4r|nigg|fagg", re.I)
SKIP_SUB = re.compile(r"nsfw|gw$|gonewild|porn|sex|nude|onlyfans|r4r|bdsm|lewd|hentai|ass|boob|babe|girls|feet|foot|chubby|sissy|chast|mistress|roleplay|ftm|teen|kik|snap|dating|roast|karma|free", re.I)
USER = re.compile(r"(?<!\w)/?u/[\w-]+")
order = lambda s: hashlib.sha256(s.encode()).hexdigest()


def titles(ids: set[str], start: float, end: float) -> dict[str, tuple]:
    """{post id: (title, text, adult)} from the public post files, read over the web. Kept in lab/titles.parquet."""
    files = duckdb.execute(f"SELECT filename, min(created_utc), max(created_utc) FROM read_parquet('{bouncer_list.FOLDER}/2025-1*.parquet', filename = true) GROUP BY 1").fetchall()
    need = [Path(f).stem.split("-") for f, a, b in files if b >= start - 7200 and a <= end + 7200]
    LAB.joinpath("titles").mkdir(parents=True, exist_ok=True)
    duckdb.execute("CREATE OR REPLACE TABLE ids AS SELECT unnest(?) AS id", [sorted(ids)])
    duckdb.execute(f"COPY ids TO '{LAB}/ids.parquet' (FORMAT parquet)")

    def one(part):
        out = LAB / "titles" / ("-".join(part) + ".parquet")
        for _ in range(4):
            if out.exists():
                return
            try:
                con = duckdb.connect()
                con.execute("INSTALL httpfs; LOAD httpfs; SET threads = 2; SET memory_limit = '700MB'; SET http_timeout = 120000")
                con.execute(f"""COPY (SELECT id, title, left(selftext, 500) AS text, over_18 AS adult FROM read_parquet('{bouncer_list.REPO}data/submissions/{"/".join(part)}.parquet')
                    WHERE id IN (SELECT id FROM '{LAB}/ids.parquet')) TO '{out}.part' (FORMAT parquet)""")
                Path(f"{out}.part").rename(out)
            except Exception as e:
                print(out.name, str(e)[:120], flush=True)
    print(len(need), "post files to read", flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, need))
    return {i: (t, x, bool(o)) for i, t, x, o in duckdb.execute(f"SELECT id, title, text, adult FROM read_parquet('{LAB}/titles/*.parquet')").fetchall()}


def prepare(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    done = (folder / "own_kept.parquet").exists()       # a finished month: only the fair one in five random accounts are a fair choice
    files = lambda t: [str(folder / f"{t}_kept.parquet")] if done else [str(f) for f in sorted(folder.glob(f"{t}_[0-9]*.parquet"))][:-1]
    fair = "WHERE labelled OR hash(author || 'y') % 5 = 0" if done else ""
    con.execute(f"CREATE TEMP TABLE own AS SELECT DISTINCT ON (id) * FROM read_parquet(?) {fair}", [files("own")])
    first = con.execute("SELECT min(created_utc) FROM own").fetchone()[0]
    if LAB.name in (later := {"bot_lab_4": 10, "bot_lab_5": 16, "bot_lab_6": 22}):      # earlier rounds had the first days of the same month
        first += later[LAB.name] * 86400
        con.execute("DELETE FROM own WHERE created_utc < ?", [first])
    end = first + DAYS * 86400
    outcome = bouncer_list.names()
    counts = con.execute("SELECT author, bool_or(labelled) FROM own WHERE created_utc < ? GROUP BY 1 HAVING count(*) BETWEEN 90 AND 600", [end]).fetchall()
    some = {"banned": [], "random": []}
    for a, _ in sorted(counts, key=lambda r: order(r[0])):
        kind = "banned" if outcome.get(a) == "banned" else "random" if a not in outcome and not _ else None
        if kind and len(some[kind]) < 160:
            some[kind].append(a)
    authors = some["banned"] + some["random"]
    rows = con.execute("SELECT id, author, body, subreddit, created_utc, parent_id, link_id FROM own WHERE created_utc < ? AND author IN (SELECT unnest(?)) ORDER BY created_utc", [end, authors]).fetchall()
    ids = [r[5][3:] for r in rows if r[5].startswith("t1_")]
    parents = {}
    for source, full in (("SELECT id, author, body, size <= 150 FROM read_parquet(?)", files("parents")), ("SELECT id, author, body, length(body) < 1000 FROM read_parquet(?)", files("replies")),
                         ("SELECT id, author, body, true FROM read_parquet(?)", files("own"))):
        for i, a, b, whole in con.execute(source + " WHERE id IN (SELECT unnest(?))", [full, ids]).fetchall():
            if whole:
                parents[i] = (a, b)
    posts = titles({r[6][3:] for r in rows}, first, end)
    english = re.compile(r"\b(the|is|and|to|you|it|of|this|that|my|for|what)\b", re.I)
    by, adult = {}, {}
    for id_, a, body, sub, created, parent, link in rows:
        post = posts.get(link[3:])
        other = parents.get(parent[3:]) if parent.startswith("t1_") else ("", "")
        if not post or not post[0] or other is None or other[0] == a or other[1] in ("[deleted]", "[removed]"):
            continue
        if post[2] or SKIP_SUB.search(sub) or SKIP.search(sub):
            adult[a] = adult.get(a, 0) + 1
            continue
        text = "" if post[1] in ("[deleted]", "[removed]", None) else post[1]
        if SKIP.search(f"{post[0]} {text} {other[1]}") or not english.search(post[0] + " " + text + " " + other[1]):
            continue
        by.setdefault(a, []).append(({"subreddit": sub, "post_title": post[0], **({"post_text": text} if text else {}), **({"comment_to_answer": other[1][:900]} if other[1] else {})},
                                     {"body": body, "subreddit": sub, "created_utc": float(created), "id": id_, "parent_id": parent, "submission_id": link}))
    enough = {k: [a for a in some[k] if len(by.get(a, ())) >= LEAST and adult.get(a, 0) <= 2 and st.median(len(r["body"]) for _, r in by[a]) < 600] for k in some}
    used = {c["id"] for f in LAB.parent.glob("bot_lab*/real.json") if f.parent != LAB for v in json.loads(f.read_text(encoding="utf-8")).values() for c in v["comments"]}
    enough = {k: [a for a in v if not any(r["id"] in used for _, r in by[a])] for k, v in enough.items()}      # never the same places in two rounds
    print({k: len(v) for k, v in enough.items()}, "accounts with", LEAST, "usable places")
    chosen = [x for pair in zip(enough["random"][:EACH], enough["banned"][:EACH]) for x in pair]
    if len(chosen) < 2 * EACH:
        sys.exit("too few accounts")
    if LAB.name in ("bot_lab_3", "bot_lab_4"):      # the bought accounts (0 to 11) need a first owner who is a person, so no banned ones there
        chosen = enough["random"][:12] + [a for a in chosen if a not in enough["random"][:12]]
    if LAB.name in ("bot_lab_5", "bot_lab_6"):      # accounts 0 to 15 (round 6: 0 to 19) go on as a real person or copy one
        chosen = enough["random"][:EACH] + enough["banned"][:EACH]
    (LAB / "tasks").mkdir(parents=True, exist_ok=True)
    real = {}
    for n, a in enumerate(chosen):
        places = by[a][:SLOTS]
        (LAB / "tasks" / f"account_{n:02d}.json").write_text(USER.sub("u/someone", json.dumps([{"slot": k, **t} for k, (t, _) in enumerate(places)], ensure_ascii=False, indent=1)), encoding="utf-8")
        real[f"{n:02d}"] = {"group": "banned" if a in outcome else "random", "comments": [r for _, r in places]}
    (LAB / "real.json").write_text(json.dumps(real, ensure_ascii=False), encoding="utf-8")
    size = sum(f.stat().st_size for f in (LAB / "tasks").glob("*.json"))
    print(len(chosen), "accounts,", sum(len(v["comments"]) for v in real.values()), "places,", size // len(chosen), "bytes each")


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"] and len(sys.argv) in (3, 4):
        started = time.time()
        prepare(Path(sys.argv[2]))
        print(f"{time.time() - started:.0f} s")
    else:
        sys.exit(__doc__)
