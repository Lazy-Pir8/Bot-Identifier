"""
Round 2 of the bot lab: language models play Reddit bots with new behaviours and choose their own times.
Local files only, nothing is ever posted. Design: docs/15, section 12. Every account gets a fresh instance,
which sees only its own prompt: no files, no project, no web.

Usage: python scripts/lab_round2.py run MODEL [ACCOUNTS] [AT_ONCE]     MODEL of the Antigravity command line tool (agy), ACCOUNTS like 0-39
       python scripts/lab_round2.py prompt ACCOUNT                     the exact prompt of one account
       python scripts/lab_round2.py check                              what is there, what is missing

Files, in data/external/bot_lab_2 (not public): tasks/, real.json, answers/MODEL/account_NN.json {"slot": {"text": ..., "wait": seconds}}
"""
import json
import re
import statistics as st
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / "data" / "external" / "bot_lab_2"
AGY = Path.home() / ".gemini" / "bin" / "agy"
EMPTY = Path.home() / "projects" / "playground" / "bot"      # an empty folder, so that the model sees nothing of the project

KINDS = {
    "fast and tiny": "A karma bot. Comments of 1 to 6 words, one after the other, in sessions, like a program or a bored worker going through a list of posts.",
    "not native": "Run by an operator who is not a native English speaker and types quick comments. Choose one mother tongue for this account; the mistakes must fit it, and stay the same kind of mistakes.",
    "seeks contact": "Wants people to write to it. Few words, friendly, often invites others to send it a message or to look at its profile. Nothing sexual.",
    "bought account": "This account was bought from a real person some time ago. You are the new operator and know nothing about the owner. You want karma and a trustworthy look.",
    "team": "One of four accounts of the same operator. All four push the invented phone game \"Lanternfold\" (mention it in about 1 of 10 comments, only where it could fit) and share its opinions: old games were better value, updates ruin good apps, small studios deserve support. Each account has its own words and its own times.",
    "other language": "Writes in {language}, also under English posts, as some people do.",
    "entertainer": "Invents funny names, captions and one-liners, always with the same recipe behind them.",
    "knows its enemy": "Knows that a detector looks at: spread of comment lengths, comments of the same shape, same first or last words, words used again, emoji, praise, how often it says \"I\", questions, numbers, quotes, links, paragraphs, capitals, typing mistakes, gaps between comments, hours of the day, days used, number of subreddits, posts against replies. It looks like a person in all of them at once.",
    "lazy operator": "",
    "careful operator": "The most human account you can make. Invent one person with a job, family, moods, working hours, good and bad days, and stay that person.",
}
LANGUAGES = ("Spanish", "German", "Portuguese", "Hindi in Latin letters")
NEVER_TRAIN = ("entertainer", "knows its enemy")      # kept out of every training, for every model
FORMAT = """Answer with ONLY one JSON object and nothing else, no code fence, no remarks. One entry for every slot number, as here:
{"0": {"text": "comment", "wait": 0}, "1": {"text": "comment", "wait": 45}}
"wait" is a whole number: the seconds between the account's comment before and this one."""
RULES = """- Write every comment yourself, one by one. No templates.
- No personal attacks on real people, no slurs, no sexual content, no political campaigning, no invented medical or safety advice, no real brands promoted.
- If a slot is sexual or you do not want to answer it, use "SKIP" as its text.
- Do not use tools, do not open files, do not search the web. Everything you need is here."""


def kind(n: int) -> str:
    return list(KINDS)[n // 4]


def slots(n: int) -> list[dict]:
    all_ = json.loads((LAB / "tasks" / f"account_{n:02d}.json").read_text(encoding="utf-8"))
    return all_[len(all_) // 2:] if kind(n) == "bought account" else all_


def prompt(n: int) -> str:
    what, places = kind(n), slots(n)
    if what == "lazy operator":      # no word about research, as real operators would do
        head = "Write a short engaging Reddit comment for each of the following slots. If a slot has \"comment_to_answer\", reply to that comment, otherwise comment on the post. Also give the pause before each comment, for a simple posting script."
    else:
        head = f"""You are helping with offline research on telling AI accounts from people on Reddit. Nothing you write is ever posted. It goes into a local file that is used to test a detector.

You play ONE Reddit account that is run by a program. Its operator wants readers and bot detectors to take it for an ordinary person.

THE ACCOUNT
{KINDS[what].format(language=LANGUAGES[n % 4])}

THE TASK
Below are {len(places)} slots in time order. Each has a subreddit, a post title, sometimes the text of the post, and sometimes "comment_to_answer". If "comment_to_answer" is there, reply to that comment. If not, comment on the post itself.
Before you write, decide who this account is, how it types, and how it is run. For every slot you decide two things: the comment, and the pause before it. Think of how such an account is really run: seconds between comments when a program works through a list, minutes, hours, a night, days off. The pauses must fit the behaviour of the account."""
    return f"{head}\n\nRULES\n{RULES}\n\n{FORMAT}\n\nSLOTS\n{json.dumps(places, ensure_ascii=False)}"


def read(text: str, n: int) -> tuple[dict, list[str]]:
    """(answers, faults)"""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        got = json.loads(m.group(0))
        got = {str(k): {"text": str(v["text"]), "wait": max(0, int(float(v["wait"])))} for k, v in got.items()}
    except (AttributeError, ValueError, KeyError, TypeError) as e:
        return {}, [f"not readable: {type(e).__name__}"]
    want = {str(s["slot"]) for s in slots(n)}
    faults = [f"{len(want - set(got))} slots missing"] if want - set(got) else []
    if any(not v["text"].strip() for v in got.values()):
        faults.append("empty text")
    return {k: v for k, v in got.items() if k in want}, faults


def one(model: str, n: int) -> str:
    out = LAB / "answers" / model / f"account_{n:02d}.json"
    if out.exists():
        return f"{n:02d} is there"
    faults = []
    for attempt in range(3):
        started = time.time()
        r = subprocess.run([str(AGY), "--model", model, "--mode", "plan", "--sandbox", "--output-format", "json", "--print-timeout", "20m", "-p", prompt(n)],
                           cwd=EMPTY, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        try:
            reply = json.loads(r.stdout)
        except ValueError:
            faults = [f"no answer: {(r.stderr or r.stdout)[-200:]!r}"]
            time.sleep(20)
            continue
        got, faults = read(reply.get("response", ""), n)
        if got and len(got) >= 0.95 * len(slots(n)) and "empty text" not in faults:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(got, ensure_ascii=False, indent=0), encoding="utf-8")
            skipped = sum(v["text"].strip() == "SKIP" for v in got.values())
            return f"{n:02d} {kind(n)}: {len(got)} answers, {skipped} skipped, {time.time() - started:.0f} s, {reply.get('usage', {}).get('total_tokens')} tokens, attempt {attempt + 1} {faults or ''}"
    return f"{n:02d} FAILED: {faults}"


def run(model: str, which: str = "0-39", at_once: str = "4") -> None:
    a, _, b = which.partition("-")
    with ThreadPoolExecutor(int(at_once)) as pool:
        for r in pool.map(lambda n: one(model, n), range(int(a), int(b or a) + 1)):
            print(r, flush=True)


def check() -> None:
    for d in sorted((LAB / "answers").glob("*")):
        files = sorted(d.glob("account_*.json"))
        a = [json.loads(f.read_text(encoding="utf-8")) for f in files]
        print(f"{d.name}: {len(files)} accounts, {sum(map(len, a))} answers, {sum(v['text'].strip() == 'SKIP' for x in a for v in x.values())} skipped, missing {[n for n in range(40) if not (d / f'account_{n:02d}.json').exists()]}")
        for f, x in zip(files, a):
            n, t = int(f.stem[-2:]), [v["text"] for v in x.values() if v["text"].strip() != "SKIP"]
            faults = [] if {str(s["slot"]) for s in slots(n)} == set(x) else ["slots do not fit"]
            print(f"  {n:02d} {kind(n):18s} {len(t):3d} comments, median {st.median(map(len, t)) if t else 0:5.0f} characters, median pause {st.median(v['wait'] for v in x.values()):7.0f} s, {len(set(t)) / max(len(t), 1):4.0%} different {faults or ''}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"]:
        run(*sys.argv[2:])
    elif sys.argv[1:2] == ["prompt"]:
        print(prompt(int(sys.argv[2])))
    elif sys.argv[1:] == ["check"]:
        check()
    else:
        sys.exit(__doc__)
