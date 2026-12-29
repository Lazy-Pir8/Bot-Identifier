"""
Real bots from the years between: the Markov chain bots of r/SubredditSimulator and the GPT-2 bots of r/SubSimulatorGPT2. All of them say openly that they are bots,
so their labels are certain. Markov: from the open archive PullPush, one request a minute. GPT-2: the collection of Diwan et al. 2021. Results: docs/23, section 16.

Usage: python scripts/simulator_bots.py fetch              up to 100 comments of 60 Markov bots, goes on where it stopped
       python scripts/simulator_bots.py test FOLDER NAME   the frozen detector on them, with and without times and places
"""
import hashlib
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
GPT2 = ROOT / "data" / "external" / "gpt2_simulator" / "dataset.json"
PLACES = {"SubredditSimulator": ("Markov", lambda a: a.upper().endswith("SS"))}
FIND, SAMPLE = {"SubredditSimulator": range(1441065600, 1609459200, 86400 * 60)}, 60      # one look every two months


def ask(**what) -> list[dict]:
    url = "https://api.pullpush.io/reddit/search/comment/?" + urllib.parse.urlencode(what)
    for wait in (60, 300, 900, 1800, 3600, 3600):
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
                time.sleep(60)
            names.write_text(json.dumps(sorted(found)), encoding="utf-8")
        who = sorted(json.loads(names.read_text(encoding="utf-8")), key=lambda a: hashlib.sha256(a.encode()).hexdigest())[:SAMPLE]
        print(place, len(who), "bots", flush=True)
        for a in who:
            if (f := OUT / f"{kind}_{a}.json").exists():
                continue
            got = [{k: x.get(k) for k in ("id", "body", "subreddit", "created_utc", "parent_id", "link_id", "score")} for x in ask(author=a, size=100)]
            f.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
            time.sleep(60)
    print("done", flush=True)


def load() -> dict[str, list[dict]]:
    out = {}
    for f in sorted(OUT.glob("*_*.json")):
        if f.name.startswith("names_"):
            continue
        c = [{**x, "created_utc": float(x["created_utc"]), "submission_id": x["link_id"]} for x in json.loads(f.read_text(encoding="utf-8")) if (x["body"] or "").strip() not in ("", "[deleted]", "[removed]")]
        if len(c) >= 20:
            out[f.stem] = sorted(c, key=lambda x: -x["created_utc"])
    for bot in json.loads(GPT2.read_text(encoding="utf-8")).values():      # the last 30 days of every bot, like a month of the other data. Which comment they answer isn't recorded
        c = sorted(({"id": x["commentID"], "body": x["comment"], "subreddit": "SubSimulatorGPT2", "created_utc": float(x["creationts"]), "parent_id": None, "submission_id": None, "score": x["score"]}
                    for x in bot["data"].values()), key=lambda x: -x["created_utc"])
        c = [x for x in c if x["created_utc"] > c[0]["created_utc"] - 30 * 86400 and x["body"].strip() not in ("", "[deleted]", "[removed]")][:1000]
        if len(c) >= 20:
            out["GPT-2_" + next(iter(bot["data"].values()))["authorname"]] = c
    return out


def test(folder: str, name: str) -> None:
    from concurrent.futures import ProcessPoolExecutor
    from deckard_on import deckard_on
    from lab_results import _detect
    from src.features.habits import habits
    data = {a: c for a, c in load().items() if habits(c)}
    s = deckard_on(folder, name, data)
    with ProcessPoolExecutor(3) as pool:
        label = {list(data)[int(k[0])]: r["label"] for k, r, _ in pool.map(_detect, [((str(i), "x"), c) for i, c in enumerate(data.values())], chunksize=8)}      # no names: they say "bot"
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
