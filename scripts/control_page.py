"""
The control for the check by hand: does the reader see a bot when there surely is one? Lab bots (surely bots), young banned accounts reported in the same month, random people. Results: docs/14.
Page and answers stay on the laptop.

Usage: python scripts/control_page.py FOLDER NAME MONTH
"""
import csv
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from own_labels import PAGE

if len(sys.argv) != 4:
    sys.exit(__doc__)
OUT, EACH, SHOWN = ROOT / "data" / "external" / "control.html", 10, 9
folder, name, month = Path(sys.argv[1]), *sys.argv[2:]
order = lambda t: hashlib.sha256(("control" + t).encode()).hexdigest()
data = lambda f: str(ROOT / "data" / "external" / f"stream_{month}" / f"{f}.parquet")
code = "import sys,json;sys.path[:0]=['scripts'];from lab_round2_results import histories;from lab_round2 import kind;print(json.dumps([(w,int(n),kind(int(n)),c) for (w,n),c in histories().items() if not w.startswith('real')]))"
lab = json.loads(subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**os.environ, "LAB_ROUND": "6"}, capture_output=True, text=True, check=True).stdout)
lab = [r for r in lab if not r[2].startswith("bought")]                      # bought ones begin with a real person
rows = []
for w in sorted({r[0] for r in lab}):                                        # two or three of every writer
    rows += [(f"lab {w}, {k}", f"{w}{n}", [(c["created_utc"], c["subreddit"], c["body"]) for c in h]) for _, n, k, h in sorted((r for r in lab if r[0] == w), key=lambda r: order(r[0] + str(r[1])))[:3]]
rows = sorted(rows, key=lambda r: order(r[1]))[:EACH]
first = dict(duckdb.execute("""SELECT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))), strftime(to_timestamp(min(created_utc::BIGINT)) AT TIME ZONE 'UTC', '%Y-%m') FROM read_parquet(?, union_by_name = true) GROUP BY 1""",
                            [str(ROOT / "data" / "external" / "bouncer_list" / "*.parquet")]).fetchall())
adult = {a for a, in duckdb.execute("SELECT author FROM read_parquet(?) GROUP BY 1 HAVING avg(over_18::INT) > .2", [data("posts")]).fetchall()}
e = np.load(folder / f"exam_{name}_{month}.npz")
who = sorted(e["who"], key=order)
y = dict(zip(e["who"], e["y"]))
born = {a: n for a, n in duckdb.execute("SELECT author, any_value(author_fullname) FROM read_parquet(?) WHERE author IN (SELECT unnest(?)) GROUP BY 1", [data("own_kept"), list(who)]).fetchall()}
from src.features.account_number import created
start = datetime.fromisoformat(month + "-01T00:00:00+00:00").timestamp()
young = lambda a: (b := created(born.get(a))) is not None and start - b < 365 * 86400
real = [("banned, young, same month", a) for a in who if y[a] and first.get(a.lower()) == month and young(a) and a not in adult][:EACH] + [("random", a) for a in who if not y[a] and a.lower() not in first and a not in adult][:EACH]
for g, a in real:
    rows.append((g, a, [r for r in duckdb.execute("SELECT created_utc, subreddit, body FROM read_parquet(?) WHERE author = ?", [data("own_kept"), a]).fetchall() if r[2].strip() not in ("[deleted]", "[removed]", "")]))
rows.sort(key=lambda r: order(r[1] + "order"))
cards = []
for i, (_, a, c) in enumerate(rows, 1):
    c = sorted(sorted(c, key=lambda r: order(str(r[0]) + r[2][:40]))[:SHOWN], key=lambda r: r[0])
    # no dates: the lab bots answer in other months than the real accounts
    items = "".join(f"<li><small>r/{html.escape(s)}</small><p>{html.escape(re.sub(re.escape(a), 'THIS-ACCOUNT', html.unescape(b)[:600], flags=re.I))}</p></li>" for _, s, b in c)
    pick = "".join(f"<label><input type=radio name=a{i} value={v}> {t}</label>" for v, t in (("bot", "Bot"), ("person", "Person"), ("spammer", "Person who advertises or spams"), ("unclear", "Cannot tell")))
    cards.append(f"<section><h2>Account {i}</h2><ol>{items}</ol><div class=pick>{pick}</div></section>")
OUT.write_text(PAGE.replace("Bot or person? 50 accounts", f"Bot or person? {len(rows)} accounts").replace("KEY='label-check'", "KEY='control'").replace("my_labels.csv", "my_control.csv").replace("CARDS", "\n".join(cards)), encoding="utf-8")
with open(OUT.with_name("control_answers.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([("account", "group", "name"), *((i, g, a) for i, (g, a, _) in enumerate(rows, 1))])
print(len(rows), "accounts;", {g: sum(r[0].startswith(g) for r in rows) for g in ("lab", "banned", "random")}, "| fewest texts of one account:", min(min(len(r[2]), SHOWN) for r in rows))
