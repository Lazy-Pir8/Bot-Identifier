"""
Real bots from the years between: the Markov chain bots of r/SubredditSimulator and the GPT-2 bots of r/SubSimulatorGPT2. All of them say openly that they are bots,
so their labels are certain. From the open archive PullPush, one request at a time. Results: docs/23.

Usage: python scripts/simulator_bots.py fetch              up to 100 comments of every bot, goes on where it stopped
       python scripts/simulator_bots.py test FOLDER NAME   the frozen detector on them, with and without times and places
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
OUT = ROOT / "data" / "external" / "simulators"
PLACES = {"SubredditSimulator": ("Markov", lambda a: a.upper().endswith("SS")), "SubSimulatorGPT2": ("GPT-2", lambda a: a.lower().endswith("gpt2bot"))}
FIND = {"SubredditSimulator": range(1441065600, 1609459200, 86400 * 60), "SubSimulatorGPT2": range(1559347200, 1656633600, 86400 * 30)}      # one look every two months, or every month


def ask(**what) -> list[dict]:
    url = "https://api.pullpush.io/reddit/search/comment/?" + urllib.parse.urlencode(what)
    for wait in (15, 60, 120, 300, 600, 1200):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script/1.0"}), timeout=60) as r:
                return json.load(r)["data"]
        except (OSError, ValueError, KeyError) as e:
            print("  again in", wait, "s:", type(e).__name__, getattr(e, "code", ""), flush=True)
            time.sleep(wait)
    raise SystemExit("PullPush does not answer. Start it again later, everything so far is kept")


def fetch() -> None:
    OUT.mkdir(exist_ok=True)
    for place, (kind, mine) in PLACES.items():
        names = OUT / f"names_{place}.json"
        if not names.exists():
            found = set()
            for t in FIND[place]:
                found |= {x["author"] for x in ask(subreddit=place, after=t, before=t + 86400 * 5, size=100) if mine(x["author"])}
                time.sleep(15)
            names.write_text(json.dumps(sorted(found)), encoding="utf-8")
        who = json.loads(names.read_text(encoding="utf-8"))
        print(place, len(who), "bots", flush=True)
        for a in who:
            if (f := OUT / f"{kind}_{a}.json").exists():
                continue
            got = [{k: x.get(k) for k in ("id", "body", "subreddit", "created_utc", "parent_id", "link_id", "score")} for x in ask(author=a, size=100)]
            f.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
            time.sleep(15)
    print("done", flush=True)


def load() -> dict[str, list[dict]]:
    out = {}
    for f in sorted(OUT.glob("*_*.json")):
        if f.name.startswith("names_"):
            continue
        c = [{**x, "created_utc": float(x["created_utc"]), "submission_id": x["link_id"]} for x in json.loads(f.read_text(encoding="utf-8")) if (x["body"] or "").strip() not in ("", "[deleted]", "[removed]")]
        if len(c) >= 20:
            out[f.stem] = sorted(c, key=lambda x: -x["created_utc"])
    return out


def test(folder: str, name: str) -> None:
    from concurrent.futures import ProcessPoolExecutor
    from deckard_on import deckard_on
    from lab_results import _detect
    from src.features.habits import habits
    data = {a: c for a, c in load().items() if habits(c)}
    s = deckard_on(folder, name, data)
    with ProcessPoolExecutor(3) as pool:
        label = {k[0]: r["label"] for k, r, _ in pool.map(_detect, [((a, "x"), c) for a, c in data.items()], chunksize=8)}
    kind, lab = np.array([a.split("_")[0] for a in data]), np.array([label[a] for a in data])
    print(f"{'':8s} accounts | detector now BOT, also SUSPECT | Deckard BOT | Deckard without times and places | one of the two")
    for k in sorted(set(kind)):
        i, bot = kind == k, s["with times"] > s["limit"]
        print(f"{k:8s} {i.sum():8d} | {(lab[i] == 'BOT').mean():6.1%} {(lab[i] == 'SUSPECT').mean():6.1%} | {bot[i].mean():6.1%} | {(s['no times'] > s['limit'])[i].mean():6.1%} | {(bot | (lab == 'BOT'))[i].mean():6.1%}")


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    elif sys.argv[1:2] == ["test"] and len(sys.argv) == 4:
        test(*sys.argv[2:])
    else:
        sys.exit(__doc__)
