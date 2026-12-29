"""
The survey: can people see the bots? Three lists of sure lab bots (six AIs, five kinds) and people, only made-up IDs, no names, dates or times.
Deckard judges exactly the same comments. All rules were fixed before the first answer: docs/14. Pages, key and answers stay on the laptop.

Usage: python scripts/survey.py make  FOLDER NAME     the three pages and the key
       python scripts/survey.py judge FOLDER NAME     Deckard on the same comments; prints only the fingerprint, so that nobody knows his result too early
       python scripts/survey.py read                  the result, from the answer files in data/external/survey/answers
       python scripts/survey.py test                  the check of the counting
"""
import csv
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
OUT = ROOT / "data" / "external" / "survey"
WRITERS = ("claude-opus-5-6", "gemini-4-hydrogen-high", "gemini-helium-high", "ministral-3-3b", "qwen-2.5-1.5b", "qwen-3.5-4b")
PEOPLE = {"A": 8, "B": 10, "C": 12}      # beside 10 bots each, so that nobody can count half and half
MONTHS, SHOWN, LONGEST, OTHERS = ("2025-11", "2025-12"), 10, 600, 400
UNFIT = (28, 32)      # lab accounts whose places (caste politics, sex tourism) are nothing for friends
ADULT = re.compile(r"nsfw|porn|gonewild|sex|nude|onlyfans|hentai|intercourse|fetish|kink|bdsm|milf|boob|escort", re.I)      # nothing for friends: such an account is left out as a whole
order = lambda t: hashlib.sha256(("survey" + t).encode()).hexdigest()
data = lambda month, f: str(ROOT / "data" / "external" / f"stream_{month}" / f"{f}.parquet")
KEYS = ("id", "body", "subreddit", "created_utc", "parent_id", "submission_id")

HEAD = """<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Bot or person? List LIST</title><style>
:root{color-scheme:light dark}body{font:16px/1.5 system-ui;max-width:46rem;margin:auto;padding:1rem 1rem 7rem}
section{border-top:2px solid #8886;padding:.5rem 0 1.2rem}li p{margin:.1rem 0 .7rem;white-space:pre-wrap;overflow-wrap:anywhere}
small{opacity:.7}label{display:inline-block;margin:.2rem 1.2rem .2rem 0;cursor:pointer}footer{position:fixed;bottom:0;left:0;right:0;padding:.7rem 1rem;
background:Canvas;border-top:1px solid #8886;text-align:center}button,input[type=text],input[type=number]{font:inherit;padding:.3rem .8rem}textarea{width:100%;height:6rem}</style>
<h1>Bot or person?</h1><p>These are Reddit accounts. Behind some of them is a real person, behind the others a program that writes by itself. How many are bots? That's a secret, and it's different in every list.</p>
<p>Read the comments of each account and trust your feeling. Please don't search for them and don't ask an AI or a friend. It takes about 30 minutes, and you can stop and go on later in the same browser. There are no trick questions, and nobody is good at this!</p>
<p><label>A made-up name for you (not your real one): <input type=text id=code maxlength=20></label></p>
<p>How often do you read Reddit?<br><label><input type=radio name=reddit value=never> Hardly ever</label><label><input type=radio name=reddit value=sometimes> Sometimes</label><label><input type=radio name=reddit value=daily> Nearly every day</label></p>
"""
TAIL = """<section><h2>Last question</h2><p><label>How many of the TOTAL accounts do you think you got right? <input type=number id=guess min=0 max=TOTAL></label></p>
<p><button id=save>Save my answers as a file</button></p><p>Or copy this text and send it back:</p><textarea id=text readonly></textarea></section>
<footer><span id=n></span></footer><script>
const KEY='survey-LIST',a=JSON.parse(localStorage.getItem(KEY)||'{}'),ids=[...document.querySelectorAll('section[data-id]')].map(s=>s.dataset.id);
const $=i=>document.getElementById(i),clean=t=>String(t||'').replace(/[^\\w-]/g,'_');
function show(){$('text').value='SURVEY,LIST\\nreader,'+clean(a.code)+'\\nreddit,'+(a.reddit||'')+'\\nguess,'+(a.guess||'')+'\\n'+ids.map(i=>i+','+(a[i]||'')).join('\\n')+'\\n';
$('n').textContent=ids.filter(i=>a[i]).length+' of '+ids.length+' accounts done';localStorage.setItem(KEY,JSON.stringify(a))}
for(const i of ['code','guess']){$(i).value=a[i]||'';$(i).oninput=e=>{a[i]=e.target.value;show()}}
for(const [k,v] of Object.entries(a)){const e=document.querySelector(`input[type=radio][name="${k}"][value="${v}"]`);if(e)e.checked=true}
document.addEventListener('change',e=>{if(e.target.type==='radio'){a[e.target.name]=e.target.value;show()}});
$('save').onclick=()=>{const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([$('text').value],{type:'text/csv'}));l.download='survey_LIST_'+(clean(a.code)||'reader')+'.csv';l.click()};show();
</script></html>"""
CHOICES = ((4, "Surely a bot"), (3, "Probably a bot"), (2, "Probably a person"), (1, "Surely a person"))


def usable(c: dict) -> bool:
    return c["body"].strip() not in ("", "[deleted]", "[removed]") and len(c["body"]) <= LONGEST


def shown(name: str, comments: list[dict]) -> list[dict]:
    """The comments a reader gets, oldest first, without account names. Deckard gets the same ones"""
    pick = sorted(sorted(filter(usable, comments), key=lambda c: order(str(c["created_utc"]) + c["body"][:40]))[:SHOWN], key=lambda c: c["created_utc"])
    hide = lambda t: re.sub(r"(?<!\w)/?u/[\w-]+", "u/someone", re.sub(re.escape(name), "THIS-ACCOUNT", html.unescape(t), flags=re.I))
    return [{**{k: c.get(k) for k in KEYS}, "body": hide(c["body"])} for c in pick]


def people(folder: Path, name: str, most: int) -> list[tuple[str, list[dict]]]:
    """Random accounts of 2025, never used for teaching, on no ban list, English, already writing in July 2022, before ChatGPT"""
    import duckdb
    ask = lambda q, *v: duckdb.execute(q, list(v)).fetchall()
    old = {a for a, in ask("SELECT DISTINCT author FROM read_parquet(?)", data("2022-07", "own_kept"))}
    listed = {a for a, in ask("""SELECT DISTINCT lower(trim(regexp_extract(title, '(?i)overview for (?:/?u/)?([\\w-]+)', 1))) FROM read_parquet(?, union_by_name = true)""", str(ROOT / "data/external/bouncer_list/*.parquet"))}
    used = {r["name"] for f in ("control_answers.csv", "old_accounts_answers.csv") for r in csv.DictReader(open(ROOT / "data" / "external" / f, encoding="utf-8"))}
    pool = {}
    for month in MONTHS:
        e = np.load(folder / f"exam_{name}_{month}.npz")
        banned = {a for a, y in zip(e["who"], e["y"]) if y}
        adult = {a for a, in ask("SELECT author FROM read_parquet(?) GROUP BY 1 HAVING avg(over_18::INT) > .2", data(month, "posts"))}
        for a, other in zip(map(str, e["who"]), e["other"]):
            if a in old and not other and a not in banned | adult | used and a.lower() not in listed:
                pool.setdefault(a, month)
    out = []
    for month in MONTHS:
        names, hist = sorted((a for a in pool if pool[a] == month), key=order)[:most], {}
        for a, *c in ask("SELECT author, id, body, subreddit, created_utc::DOUBLE, parent_id, link_id FROM read_parquet(?) WHERE author IN (SELECT unnest(?))", data(month, "own_kept"), names):
            hist.setdefault(a, []).append(dict(zip(KEYS, c)))
        out += [(a, c) for a, c in hist.items() if sum(map(usable, c)) >= 40 and not any(ADULT.search(x["subreddit"]) for x in c)]
    return sorted(out, key=lambda r: order(r[0]))


def bots() -> dict[str, list[tuple[str, str, list[dict]]]]:
    """{list: ten bots}: every AI plays every kind once, two of a kind in each list, one or two of every AI in each list, never two with the same places"""
    os.environ["LAB_ROUND"] = "6"
    from lab_round2 import kind
    from lab_round2_results import histories
    h, out, ais = histories(), {k: [] for k in PEOPLE}, sorted(WRITERS, key=order)
    for i, first in enumerate(range(20, 40, 4)):
        free, used = [n for n in range(first, first + 4) if n not in UNFIT], {k: [] for k in PEOPLE}
        for j, w in enumerate(ais):
            which = "ABC"[(j + i + j // 3) % 3]
            n = next(n for n in sorted(free, key=lambda n: order(f"{w}{n}")) if n not in used[which] and sum(map(usable, h[w, f"{n:02d}"])) >= SHOWN)
            used[which].append(n)
            out[which].append((f"{w}, {kind(n)}", f"{w} {n}", h[w, f"{n:02d}"]))
    for v in out.values():
        assert len(v) == 10 and all(1 <= sum(r[1].startswith(w + " ") for r in v) <= 2 for w in WRITERS)
    return out


def make(folder: str, name: str) -> None:
    (OUT / "to_send").mkdir(parents=True, exist_ok=True)
    (OUT / "answers").mkdir(exist_ok=True)
    if any((OUT / "answers").iterdir()):
        sys.exit("there are answers already: the lists must not change any more")
    real, lab, key, texts, at = people(Path(folder), name, 700), bots(), [], {}, 0
    letters = "BCDFGHJKLMNPQRSTVWXZ23456789"
    for which, n in PEOPLE.items():
        rows = lab[which] + [("person", a, c) for a, c in real[at:at + n]]
        at += n
        rows.sort(key=lambda r: order(r[1] + "place"))
        cards = []
        for group, a, c in rows:
            code = "".join(letters[int(order(a + "id")[2 * i:2 * i + 2], 16) % len(letters)] for i in range(4))
            texts[code] = shown(a, c)
            assert len(texts[code]) == SHOWN and code not in [k[1] for k in key], a
            key.append((which, code, group, a))
            items = "".join(f"<li><small>r/{html.escape(x['subreddit'])}</small><p>{html.escape(x['body'])}</p></li>" for x in texts[code])
            pick = "".join(f'<label><input type=radio name="{code}" value={v}> {t}</label>' for v, t in CHOICES)
            cards.append(f"<section data-id={code}><h2>Account {code}</h2><ol>{items}</ol><div>{pick}</div></section>")
        page = HEAD.replace("LIST", which) + "\n".join(cards) + TAIL.replace("LIST", which).replace("TOTAL", str(len(rows)))
        (OUT / "to_send" / f"bot_or_person_{which}.html").write_text(page, encoding="utf-8")
        print(f"list {which}: {len(rows)} accounts, {sum(len(x['body'].split()) for r in key if r[0] == which for x in texts[r[1]])} words")
    with open(OUT / "key_do_not_send.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("list", "id", "group", "name"), *key])
    others = {f"other {i}": shown(a, c) for i, (a, c) in enumerate(real[at:at + OTHERS])}
    (OUT / "comments.json").write_text(json.dumps({"survey": texts, "others": others}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(real)} people to choose from, {len(others)} of them only as a measure for Deckard")


def judge(folder: str, name: str) -> None:
    from deckard_on import deckard_on
    both = json.loads((OUT / "comments.json").read_text(encoding="utf-8"))
    who = {a: c[::-1] for part in ("survey", "others") for a, c in both[part].items()}
    got = {k: v.tolist() for k, v in deckard_on(folder, name, who).items()}      # "no times" is the main one: a reader sees no times either
    out = OUT / "deckard_do_not_look.json"
    out.write_text(json.dumps({"who": list(who), **got}), encoding="utf-8")
    print(len(who), "accounts judged. Fingerprint:", hashlib.sha256(out.read_bytes()).hexdigest())


def auc(x, y) -> float:
    """How often a bot gets a higher mark than a person, a tie counts half"""
    x, y = np.asarray(x, float), np.asarray(y, bool)
    d = x[y][:, None] - x[~y][None]
    return float(((d > 0) + .5 * (d == 0)).mean())


def answers(path: Path) -> dict:
    r = [line.split(",", 1) for line in path.read_text(encoding="utf-8").splitlines() if "," in line]
    head = dict(r[:4])
    return {"list": head["SURVEY"].strip(), "reader": head["reader"], "reddit": head["reddit"], "guess": head["guess"], "marks": {k: int(v) for k, v in r[4:] if v.strip() in "1234" and v.strip()}}


def read() -> None:
    key = {r["id"]: r for r in csv.DictReader(open(OUT / "key_do_not_send.csv", encoding="utf-8"))}
    d = json.loads((OUT / "deckard_do_not_look.json").read_text(encoding="utf-8"))
    pos, size = {a: i for i, a in enumerate(d["who"])}, {k: sum(r["list"] == k for r in key.values()) for k in PEOPLE}
    got = [a for f in sorted((OUT / "answers").glob("*.csv")) if len((a := answers(f))["marks"]) >= .9 * size[a["list"]]]
    pilot, got = [a for a in got if a["reader"].lower().startswith("pilot")], [a for a in got if not a["reader"].lower().startswith("pilot")]
    bot = lambda i: key[i]["group"] != "person"
    print(f"{len(got)} readers, {len(pilot)} pilot lists (apart)" + ("" if len(got) >= 20 else ": UNDER 20 READERS, NO CONCLUSION"))
    for a in pilot + got:
        i = list(a["marks"])
        right = sum((a["marks"][k] >= 3) == bot(k) for k in i)
        print(f"  {a['reader']:20s} list {a['list']}, Reddit {a['reddit']:9s} right {right:2d} of {len(i)} (own guess {a['guess'] or '-'}), AUC {auc([a['marks'][k] for k in i], [bot(k) for k in i]):.2f}")
    if not got:
        return
    pairs = [[(k, a["marks"][k]) for k in a["marks"]] for a in got]
    others = {w: np.array([d[w][pos[a]] for a in d["who"] if a.startswith("other ")]) for w in ("no times", "with times")}
    flat = [(k, v) for p in pairs for k, v in p]
    alarm = np.mean([v >= 3 for k, v in flat if not bot(k)])
    print(f"readers: {np.mean([v >= 3 for k, v in flat if bot(k)]):.0%} of the bots found, {alarm:.0%} of the people called a bot")
    rng = np.random.default_rng(1)
    for w in ("no times", "with times"):
        s = {k: d[w][pos[k]] for k in key}
        line = np.quantile(others[w], 1 - alarm)
        gap = lambda ps: np.mean([auc([s[k] for k, _ in p], [bot(k) for k, _ in p]) - auc([v for _, v in p], [bot(k) for k, _ in p]) for p in ps])
        draws = []
        for _ in range(2000):      # other readers and other accounts by chance. The accounts of one list are drawn once for all its readers
            times = {k: 0 for k in key}
            for which in PEOPLE:
                for b in (True, False):
                    i = [k for k in key if key[k]["list"] == which and bot(k) == b]
                    for k in rng.choice(i, len(i)):
                        times[k] += 1
            ps = [[x for x in pairs[r] for _ in range(times[x[0]])] for r in rng.integers(0, len(pairs), len(pairs))]
            draws.append(gap([p for p in ps if len({bot(k) for k, _ in p}) == 2]))
        print(f"Deckard, {w}: AUC {np.mean([auc([s[k] for k, _ in p], [bot(k) for k, _ in p]) for p in pairs]):.3f}, readers {np.mean([auc([v for _, v in p], [bot(k) for k, _ in p]) for p in pairs]):.3f}, difference {gap(pairs):+.3f} (95% interval {np.quantile(draws, .025):+.3f} to {np.quantile(draws, .975):+.3f})")
        print(f"  as strict as the readers: {np.mean([s[k] > line for k, _ in flat if bot(k)]):.0%} of the bots, {np.mean([s[k] > line for k, _ in flat if not bot(k)]):.0%} of the people; frozen limit: {np.mean([s[k] > d['limit'][pos[k]] for k, _ in flat if bot(k)]):.0%} and {np.mean([s[k] > d['limit'][pos[k]] for k, _ in flat if not bot(k)]):.0%}")
    for part in (0, 1):
        for g in sorted({r["group"].split(", ", 1)[part] for r in key.values() if r["group"] != "person"}):
            v = [x >= 3 for k, x in flat if bot(k) and key[k]["group"].split(", ", 1)[part] == g]
            print(f"  {g:26s} readers found {np.mean(v) if v else float('nan'):.0%} of {len(v)} answers")


def test() -> None:
    assert auc([4, 3, 2, 1], [1, 1, 0, 0]) == 1 and auc([1, 1], [1, 0]) == .5 and auc([1, 4], [1, 0]) == 0
    c = shown("Some_Name", [{"id": str(i), "body": f"hi some_name and u/other-one {i}", "subreddit": "x", "created_utc": 100. - i} for i in range(30)])
    assert len(c) == SHOWN and c[0]["created_utc"] < c[-1]["created_utc"] and "THIS-ACCOUNT and u/someone" in c[0]["body"]
    print("ok")


if __name__ == "__main__":
    run = {"make": make, "judge": judge, "read": read, "test": test}.get((sys.argv[1:] or [""])[0])
    run(*sys.argv[2:]) if run else sys.exit(__doc__)
