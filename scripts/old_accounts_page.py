"""
A page to read by hand: are the old banned accounts that Deckard misses bots at all? Mixed with found ones and random people of the same age. Results: docs/14.
Page and answers stay on the laptop (data/external): they quote real people.

Usage: python scripts/old_accounts_page.py FOLDER NAME OLD_MONTH
"""
import csv
import hashlib
import html
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from own_labels import PAGE
from then_and_now import NEW

if len(sys.argv) != 4:
    sys.exit(__doc__)
OUT, PER = ROOT / "data" / "external" / "old_accounts.html", {"missed": 14, "found": 8, "random": 10}
folder, name, month = Path(sys.argv[1]), *sys.argv[2:]
data = lambda m, f: str(ROOT / "data" / "external" / f"stream_{m}" / f"{f}.parquet")
order = lambda t: hashlib.sha256(("old-accounts" + t).encode()).hexdigest()
limit = np.array(joblib.load(folder / f"{name}.joblib")["limits"]["book"][.03])
old, seen, over, kind = set(np.load(folder / f"styleall_{month}.npz")["key"]), {}, {}, {}
for m in NEW:
    e = np.load(folder / f"exam_{name}_{m}.npz")
    for a, f, y in zip(e["who"], e["scores"][-1] > limit[2 * e["other"] + e["short"]], e["y"]):
        seen.setdefault(a, []).append(m)
        over[a], kind[a] = over.get(a, False) or bool(f), bool(y)
adult = {a for m in NEW for a, in duckdb.execute("SELECT author FROM read_parquet(?) GROUP BY 1 HAVING avg(over_18::INT) > .2", [data(m, "posts")]).fetchall()}
group = lambda a: ("found" if over[a] else "missed") if kind[a] else "random"
banned = [a for a in seen if kind[a]]
print(f"banned accounts of half B in 2025: {len(banned)}, of them missed in every month {sum(not over[a] for a in banned)}; already writing in {month}: {sum(a in old for a in banned)}, of them missed {sum(a in old and not over[a] for a in banned)}")
pool = sorted((a for a in seen if a in old and a not in adult), key=order)
chosen = [a for g, n in PER.items() for a in [b for b in pool if group(b) == g and (g != "random" or not over[b])][:n]]
chosen.sort(key=lambda a: order(a + "order"))
cards = []
for i, a in enumerate(chosen, 1):
    hide = lambda t: html.escape(re.sub(re.escape(a), "THIS-ACCOUNT", html.unescape(t or "")[:600], flags=re.I))
    parts = []
    for text, m, n in (("July 2022", month, 6), ("2025", seen[a][-1], 9)):
        rows = [r for r in duckdb.execute("SELECT id, created_utc, subreddit, body FROM read_parquet(?) WHERE author = ?", [data(m, "own_kept"), a]).fetchall() if r[3].strip() not in ("[deleted]", "[removed]", "")]
        rows = sorted(sorted(rows, key=lambda r: order(r[0]))[:n], key=lambda r: r[1])
        parts.append(f"<h3>{text}</h3><ol>" + "".join(f"<li><small>{datetime.fromtimestamp(t, timezone.utc):%d %b %H:%M} in r/{html.escape(s)}</small><p>{hide(b)}</p></li>" for _, t, s, b in rows) + "</ol>")
    titles = duckdb.execute("SELECT DISTINCT subreddit, title FROM read_parquet(?) WHERE author = ?", [data(seen[a][-1], "posts"), a]).fetchall()
    titles = sorted(titles, key=lambda t: order(t[1] or ""))[:6]
    if titles:
        parts.append("<h3>Titles of its posts, 2025</h3><ul>" + "".join(f"<li>{hide(t)} <small>r/{html.escape(s)}</small></li>" for s, t in titles) + "</ul>")
    pick = "".join(f"<label><input type=radio name=a{i} value={v}> {t}</label>" for v, t in (("bot", "Bot"), ("person", "Person"), ("spammer", "Person who advertises or spams"), ("unclear", "Cannot tell")))
    cards.append(f"<section><h2>Account {i}</h2>{''.join(parts)}<div class=pick>{pick}</div></section>")
page = PAGE.replace("Bot or person? 50 accounts", f"Bot or person? {len(chosen)} old accounts").replace("KEY='label-check'", "KEY='old-accounts'").replace("my_labels.csv", "my_old_accounts.csv").replace("CARDS", "\n".join(cards))
OUT.write_text(page, encoding="utf-8")
with open(OUT.with_name("old_accounts_answers.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([("account", "group", "name"), *((i, group(a), a) for i, a in enumerate(chosen, 1))])
print(len(chosen), "accounts on the page,", f"{len(page) / 1000:.0f} KB,", page.count("<li>"), "texts")
