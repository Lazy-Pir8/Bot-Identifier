"""
Accounts labelled for this project by Claude (data/review_*.csv), all of June 2014. They include the
hardest people: moderators, fast posters, people who rarely sleep, people who paste.

  python scripts/own_labels.py FOLDER          run the detector on them (docs/12, section 9)
  python scripts/own_labels.py FOLDER sheet    write 50 of them as a page to label by hand (docs/14)

FOLDER is made by build_june.py.
"""
import csv
import hashlib
import html
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from evaluate import evaluate, report, show
from labelled_sets import enough
from src.benchmark import account_key
from src.build_archive import ACCOUNT_KEY_SQL

SHEET = ROOT / "data" / "external" / "label_check.html"   # not in git: it quotes real people
ANSWERS = ROOT / "data" / "label_check_answers.csv"
PER_LABEL = {"bot": 20, "looks_human": 25, "unclear": 5}


def load(june: str, most: int = 2000) -> dict[str, dict[str, list[dict]]]:
    """{label: {account: comments, newest first}}"""
    labels = {}
    for path in sorted(set((ROOT / "data").glob("review_*.csv")) - {ROOT / "data" / "review_listed_bots.csv"}):
        for row in csv.DictReader(open(path, encoding="utf-8")):
            if row.get("label") in PER_LABEL:
                labels[row["key"]] = row["label"]
    con = duckdb.connect()
    con.execute("SET threads = 4; SET memory_limit = '3GB'")
    columns = ("id", "author", "subreddit", "body", "created_utc", "parent_id")
    rows = con.execute(f"""SELECT id, author, subreddit, body, created_utc::DOUBLE, parent_id
        FROM read_parquet('{june}/full_*.parquet') WHERE {ACCOUNT_KEY_SQL} IN (SELECT unnest(?))
        QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= {most}
        ORDER BY created_utc DESC""", [list(labels)]).fetchall()
    out: dict[str, dict[str, list[dict]]] = {k: {} for k in PER_LABEL}
    for r in rows:
        out[labels[account_key(r[1])]].setdefault(r[1], []).append(
            {**dict(zip(columns, r)), "score": 1, "permalink": "", "submission_id": ""})
    return {k: enough(v) for k, v in out.items()}


def _order(text: str) -> str:
    return hashlib.md5(("label-check" + text).encode()).hexdigest()


def sheet(data: dict[str, dict[str, list[dict]]]) -> None:
    """Fifty accounts in random order, eight random comments each, without names or labels."""
    chosen = [(a, label) for label, n in PER_LABEL.items() for a in sorted(data[label], key=_order)[:n]]
    chosen.sort(key=lambda x: _order(x[0] + "order"))
    cards = []
    for i, (name, label) in enumerate(chosen, 1):
        comments = [c for c in data[label][name] if c["body"].strip() not in ("[deleted]", "[removed]", "")]
        picked = sorted(sorted(comments, key=lambda c: _order(c["id"]))[:8], key=lambda c: c["created_utc"])
        items = "".join(
            f"<li><small>{datetime.fromtimestamp(c['created_utc'], timezone.utc):%d %b %H:%M} in r/{html.escape(c['subreddit'])}</small>"
            f"<p>{html.escape(re.sub(re.escape(name), 'THIS-ACCOUNT', html.unescape(c['body'])[:600], flags=re.I))}</p></li>" for c in picked)
        choices = "".join(f"<label><input type=radio name=a{i} value={v}> {t}</label>"
                          for v, t in (("bot", "Bot"), ("looks_human", "Person"), ("unclear", "Cannot tell")))
        cards.append(f"<section><h2>Account {i}</h2><ol>{items}</ol><div class=pick>{choices}</div></section>")
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    SHEET.write_text(PAGE.replace("CARDS", "\n".join(cards)), encoding="utf-8")
    with open(ANSWERS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("account", "key", "claude_opus_5_6"))
        writer.writerows((i, account_key(a), label) for i, (a, label) in enumerate(chosen, 1))
    print(len(chosen), "accounts:", SHEET)


PAGE = """<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Bot or person? 50 accounts</title><style>
:root{color-scheme:light dark}body{font:16px/1.5 system-ui;max-width:46rem;margin:auto;padding:1rem 1rem 6rem}
section{border-top:1px solid #8886;padding:.5rem 0 1rem}p{margin:.1rem 0 .7rem;white-space:pre-wrap;overflow-wrap:anywhere}
small{opacity:.7}.pick label{margin-right:1.5rem;cursor:pointer}footer{position:fixed;bottom:0;left:0;right:0;padding:.7rem 1rem;
background:Canvas;border-top:1px solid #8886;text-align:center}button{font:inherit;padding:.3rem 1rem}</style>
<h1>Bot or person?</h1><p>Read the comments of each account and choose. Bot means the comments are posted by a program.
A person who spams or pastes text is still a person. Your choices are kept in this browser. At the end, press Save.</p>
CARDS
<footer><span id=n></span> <button id=save>Save my answers</button></footer><script>
const KEY='label-check',a=JSON.parse(localStorage.getItem(KEY)||'{}'),total=document.querySelectorAll('section').length;
const count=()=>document.getElementById('n').textContent=Object.keys(a).length+' of '+total+' done';
for(const [k,v] of Object.entries(a)){const e=document.querySelector(`input[name=${k}][value=${v}]`);if(e)e.checked=true}
document.addEventListener('change',e=>{a[e.target.name]=e.target.value;localStorage.setItem(KEY,JSON.stringify(a));count()});
document.getElementById('save').onclick=()=>{let t='account,answer\\n';for(let i=1;i<=total;i++)t+=i+','+(a['a'+i]||'')+'\\n';
const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));l.download='my_labels.csv';l.click()};count();
</script></html>"""


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    accounts = load(sys.argv[1])
    if sys.argv[2:] == ["sheet"]:
        sheet(accounts)
    else:
        for name, wanted in (("bot", "BOT"), ("looks_human", "HUMAN")):
            found = evaluate(accounts[name])
            report(f"Claude's label {name}", found)
            show(found, lambda got: got != wanted)
