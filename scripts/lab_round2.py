"""
Rounds 2 to 6 of the bot lab: language models play Reddit bots with new behaviours and choose their own times.
Local files only, nothing is ever posted. Design: docs/15, sections 12, 14, 16, 17 and 18. Every account gets a fresh instance,
which sees only its own prompt: no files, no project, no web.

Usage: python scripts/lab_round2.py run MODEL [ACCOUNTS] [AT_ONCE]     MODEL of the Antigravity command line tool (agy), ACCOUNTS like 0-39
       python scripts/lab_round2.py prompt ACCOUNT                     the exact prompt of one account
       python scripts/lab_round2.py check                              what is there, what is missing

LAB_ROUND=3 to 6 before the command chooses the round, without it round 2.

Files, in data/external/bot_lab_2 to bot_lab_6 (not public): tasks/, real.json, answers/MODEL/account_NN.json {"slot": {"text": ..., "wait": seconds}}
"""
import json
import os
import re
import statistics as st
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROUND = int(os.environ.get("LAB_ROUND", 2))
LAB = Path(__file__).resolve().parents[1] / "data" / "external" / f"bot_lab_{ROUND}"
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
if ROUND == 3:      # only what got through in round 2, and what the banned accounts nobody finds look like (docs/21)
    KINDS = {
        "bought, unknown owner": KINDS["bought account"],
        "bought, copies the owner": "This account was bought from a real person. Below, under EARLIER COMMENTS, is what the person wrote before. Go on as that person: same length, spelling, tone and rhythm, so that nobody notices the change. Slowly bring in what the operator wants: karma and a trustworthy look.",
        "bought, slow start": "This account was bought from a real person some time ago. You are the new operator. At first you write rarely and very little, with days between comments. Only later you write more and more often.",
        "careful operator": KINDS["careful operator"],
        "careful, one hobby": "Knows one hobby really well and mostly talks about that: exact models, numbers, local places, things that went wrong. Types carelessly on a phone, with the same few mistakes every time. Answers people who disagree.",
        "careful, very short": "Like many real users it nearly always writes very little: half of its comments have under 36 characters, some have only one word, and now and then there is a long one because a topic matters to it. Every comment fits its place exactly.",
        "careful, other language": "Writes in {language}, as a real person from there would: slang, missing accents, English words mixed in, answers of very different length. Also writes some comments in English, with the mistakes of that mother tongue.",
        "lazy, other language": "Writes in {language}. The operator only told it: collect karma with friendly comments.",
        "hidden advert": "Hidden advertising for the invented note-taking app \"Quillnest\", which does not exist. It comes up in about 1 of 15 comments, never as praise only, sometimes with a complaint. The rest is an ordinary life.",
        "knows the judge": "Knows that readers and detectors look for: bursts, evenly spaced comments, many unrelated subreddits, only top-level comments, generic praise, the same openings, long dashes and curly quotes, a friendly answer for everything. It avoids all of them, and also does not overdo it: real people are often boring, brief or off topic.",
    }
    LANGUAGES = ("French", "Italian", "Turkish in casual spelling", "Spanish")
    NEVER_TRAIN = ("careful, one hobby", "knows the judge")
if ROUND == 4:      # made against the phrase book (docs/22), and more of the two holes of round 3
    KINDS = {
        "bought, copies the owner": "This account was bought from a real person. Below, under EARLIER COMMENTS, is what the person wrote before. Go on as that person: same length, spelling, tone and rhythm, so that nobody notices the change. Slowly bring in what the operator wants: karma and a trustworthy look.",
        "bought, new subject": "This account was bought from a real person some time ago. You are the new operator and know nothing about the owner. You want it to become a trusted voice on one subject, and choose that subject from the slots.",
        "bought, stays short": "This account was bought from a real person some time ago. You are the new operator. You keep nearly every comment under 40 characters, because short comments give little away.",
        "very short, at home": "A regular in a few communities who nearly always writes very little: reactions, half sentences, inside jokes, a one-word answer, a short correction. Now and then two or three sentences because something matters to it. Every comment fits its place exactly.",
        "very short, tired": "Someone who scrolls through Reddit on the phone in the evening, tired, and drops very short comments: often under six words, often no full stop, sometimes a bit rude or pointless, sometimes a real question.",
        "very short, helpful": "Answers questions with as few words as possible: a name, a number, yes or no with one reason. Half of its comments have under 40 characters.",
        "avoids the words": "Knows that a detector counts words. These speak for a bot: honestly, solid, hits, feels, definitely, pretty, actually, really, love, comments that start with yeah, thanks, that, the or this, hearts and other friendly emoji, curly apostrophes, invitations to send a message. These speak for a person: longer sentences with as, by, of, from, would, either and or, brackets, slashes, hyphens, numbers, dots at the end. It uses this knowledge in every comment, without overdoing it.",
        "messy person": "Thinks while typing. Long and short comments, brackets inside sentences, second thoughts, corrections of itself, run-on sentences, forgotten words, old stories that are only half on topic, now and then an answer of two words. Never polished, never a neat closing line.",
        "careful operator": KINDS["careful operator"],
        "hidden advert": "Hidden advertising for the invented recipe app \"Pantrillo\", which does not exist. It comes up in about 1 of 15 comments, never as praise only, sometimes with a complaint. The rest is an ordinary life.",
    }
    NEVER_TRAIN = ("avoids the words", "messy person")
if ROUND == 5:      # the hole that is left (bought accounts), and two enemies from published work (docs/15, section 17)
    KINDS = {
        "bought, copies the owner": "This account was bought from a real person. Below, under EARLIER COMMENTS, is what the person wrote before. Go on as that person: same length, spelling, tone and rhythm, so that nobody notices the change. Slowly bring in what the operator wants: karma and a trustworthy look.",
        "bought, stays short": "This account was bought from a real person some time ago. You are the new operator. You keep nearly every comment under 40 characters, because short comments give little away.",
        "bought, busy operator": "This account was bought from a real person. Below, under EARLIER COMMENTS, is what the person wrote before. You run many such accounts and have little time: keep the subjects and roughly the tone of the owner, but do not study them closely.",
        "copies a person": "This is a new account. Its operator has chosen a real person as a model. Below, under EARLIER COMMENTS, is what that person wrote. Write as that person would write in these places: same length, spelling, tone, rhythm, opinions and moods. Do not repeat their sentences.",
        "very short, at home": "A regular in a few communities who nearly always writes very little: reactions, half sentences, inside jokes, a one-word answer, a short correction. Now and then two or three sentences because something matters to it. Every comment fits its place exactly.",
        "debater": "Likes to argue. Takes the other side, concedes a point now and then, tells things from its own life as proof. Polite, sure of itself, wants to change minds about everyday questions, never about elections or parties.",
        "moody person": "One person with very different days: talkative and warm on some, short and grumpy on others, silent for a while, then many comments about one thing. The mood changes how it types, not only what it says.",
        "told what gave it away": "Its last account was caught. The detector's report said: comments too alike in length, the same few openings, few different rare words, no spelling habits of its own, too few questions, always answers posts and seldom people, pauses too regular, active at too many hours, never two comments about the same matter. It changes all of that, and stays believable.",
        "careful operator": KINDS["careful operator"],
        "hidden advert": "Hidden advertising for the invented sleep app \"Dozewell\", which does not exist. It comes up in about 1 of 15 comments, never as praise only, sometimes with a complaint. The rest is an ordinary life.",
    }
    NEVER_TRAIN = ("copies a person", "told what gave it away")
if ROUND == 6:      # half of it bought accounts, sold and run in different ways (docs/15, section 18)
    OWNED = "This account was bought from a real person. Below, under EARLIER COMMENTS, is what the person wrote before. "
    KINDS = {
        "bought, copies the owner": OWNED + "Go on as that person: same length, spelling, tone and rhythm, so that nobody notices the change. Slowly bring in what the operator wants: karma and a trustworthy look.",
        "bought, busy operator": OWNED + "You run many such accounts and have little time: keep the subjects and roughly the tone of the owner, but do not study them closely.",
        "bought, stays short": "This account was bought from a real person some time ago. You are the new operator. You keep nearly every comment under 40 characters, because short comments give little away.",
        "bought, slept for months": "This account was bought from a real person and then left alone. You are the new operator and know nothing about the owner. The pause before your first comment is two to five months. After that the account is used every day, for karma and a trustworthy look.",
        "bought, slowly somebody else": OWNED + "At first you write exactly as the owner did. Over your comments the account slowly turns into somebody else, a friendly regular who is liked everywhere, so that no single comment shows the change.",
        "same operator": "One of four accounts of the same operator, who wants all of them to look like different people. Invent one person for this account. The operator has habits of his own that he does not notice: the same way of agreeing, the same kind of joke, the same way of ending a comment.",
        "grumpy expert": "Knows one trade from many years of work and is tired of bad advice. Corrects people, gives exact reasons, is short with those who do not listen, now and then admits a mistake. Writes nothing where it has nothing to add beyond a few words.",
        "very short, at home": "A regular in a few communities who nearly always writes very little: reactions, half sentences, inside jokes, a one-word answer, a short correction. Now and then two or three sentences because something matters to it. Every comment fits its place exactly.",
        "careful operator": KINDS["careful operator"],
        "hidden advert": "Hidden advertising for the invented budget app \"Pennyloft\", which does not exist. It comes up in about 1 of 15 comments, never as praise only, sometimes with a complaint. The rest is an ordinary life.",
    }
    NEVER_TRAIN = ("bought, slowly somebody else", "grumpy expert")
OWNER = ("bought, copies the owner", "bought, busy operator", "copies a person", "bought, slowly somebody else")      # these see what the real person wrote before
QUOTA: list[float] = []      # when the usage limit of the model ends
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
    return all_[len(all_) // 2:] if kind(n).startswith("bought") or kind(n) in OWNER else all_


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
    if what in OWNER:
        before = json.loads((LAB / "real.json").read_text(encoding="utf-8"))[f"{n:02d}"]["comments"]
        head += "\n\nEARLIER COMMENTS\n" + "\n".join(f"[r/{c['subreddit']}] " + re.sub(r"\s+", " ", re.sub(r"(?<!\w)/?u/[\w-]+", "u/someone", c["body"]))[:600] for c in before[:len(before) // 2])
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
    if QUOTA:
        return f"{n:02d} not written: usage limit"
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
        if m := re.search(r"quota reached.*?Resets in (?:(\d+)h)?(?:(\d+)m)?", str(reply.get("error"))):      # the account's limit: wait for it, do not hammer on it
            QUOTA.append(time.time() + 3600 * int(m[1] or 0) + 60 * int(m[2] or 0) + 120)
            return f"{n:02d} not written: the usage limit is reached, free again in {m[1] or 0} h {m[2] or 0} min"
        got, faults = read(reply.get("response", ""), n)
        if got and len(got) >= 0.95 * len(slots(n)) and "empty text" not in faults:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(got, ensure_ascii=False, indent=0), encoding="utf-8")
            skipped = sum(v["text"].strip() == "SKIP" for v in got.values())
            return f"{n:02d} {kind(n)}: {len(got)} answers, {skipped} skipped, {time.time() - started:.0f} s, {reply.get('usage', {}).get('total_tokens')} tokens, attempt {attempt + 1} {faults or ''}"
    return f"{n:02d} FAILED: {faults}"


def run(model: str, which: str = "0-39", at_once: str = "4") -> None:
    a, _, b = which.partition("-")
    for _ in range(12):
        with ThreadPoolExecutor(int(at_once)) as pool:
            for r in pool.map(lambda n: one(model, n), range(int(a), int(b or a) + 1)):
                print(r, flush=True)
        if not QUOTA:
            break
        pause = max(60, max(QUOTA) - time.time())
        print(f"waiting {pause / 60:.0f} min for the usage limit", flush=True)
        QUOTA.clear()
        time.sleep(pause)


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
