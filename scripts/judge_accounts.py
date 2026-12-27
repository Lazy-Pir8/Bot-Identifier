"""
Can a language model tell banned accounts from random ones by reading them? Accounts of half B (never used for training), in mixed
order and without names; it is not told how many are bots. Adult places are left out. Results: docs/21.

Usage: python scripts/judge_accounts.py prepare            chooses the accounts, writes data/external/judge/accounts.json (not public)
       python scripts/judge_accounts.py run MODEL [AT_ONCE]
       python scripts/judge_accounts.py show
"""
import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from bot_lab import SKIP, SKIP_SUB
from lab_round2 import AGY, EMPTY

NAMES = re.compile(r"\b(u|user)/[\w-]+", re.I)      # also inside links
HOME = ROOT / "data" / "external" / "judge"
EACH, BATCH, SHOWN = 160, 8, 40       # accounts of each group, accounts per question, newest comments shown
ASK = """You are an expert in telling automated Reddit accounts from ordinary people. This is offline research on public data; names are removed.

Below are {n} Reddit accounts with their newest comments, oldest first: [UTC time | subreddit | P = answers a post, C = answers a comment] text.
Judge every account on its own. There may be any number of bots among them, also none or all.
"Bot" means: comments made or posted by a program or a language model, or an account run to look like an ordinary person while it serves an operator (karma farming, hidden advertising, accounts for sale).
A person who is boring, brief, angry, promotes their own work openly or writes bad English is NOT a bot.

Do not use tools. Answer with ONLY one JSON object, an entry for every account:
{{"1": {{"bot": 0 to 100, "signs": "the strongest signs for or against, at most 25 words"}}}}
"bot" is the chance in percent that the account is a bot. Use the whole range.

{accounts}"""


def prepare() -> None:
    d = ROOT / "data" / "external" / "stream_2025-12"
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    h = lambda a, salt="": int(hashlib.md5((salt + a).encode()).hexdigest(), 16)
    who = [(a, bool(b)) for a, b in con.execute("SELECT author, banned FROM read_parquet(?)", [str(d / "table.parquet")]).fetchall() if h(a) % 2 == 1]
    out = []
    for kind in (True, False):
        names = sorted((a for a, b in who if b == kind), key=lambda a: h(a, "judge"))[:900]
        by: dict = {}
        for a, body, sub, t, p, l in con.execute("""SELECT author, body, subreddit, created_utc, parent_id, link_id FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
                QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 100 ORDER BY created_utc DESC""", [str(d / "own_kept.parquet"), names]).fetchall():
            by.setdefault(a, []).append({"body": body, "subreddit": sub, "created_utc": float(t), "parent_id": p, "submission_id": l})
        clean = [a for a in names if a in by and len(by[a]) >= 15 and not any(SKIP_SUB.search(c["subreddit"]) or SKIP.search(c["subreddit"] + " " + c["body"]) or c["subreddit"].lower().startswith("u_") for c in by[a])]
        print("banned" if kind else "random", len(names), "looked at,", len(clean), "without adult topics and with 15 comments")
        out += [{"banned": kind, "comments": by[a]} for a in clean[:EACH]]
    out.sort(key=lambda x: h(x["comments"][0]["body"] + str(x["comments"][0]["created_utc"]), "mix"))
    HOME.mkdir(parents=True, exist_ok=True)
    (HOME / "accounts.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(len(out), "accounts")


def prompt(accounts: list[dict]) -> str:
    text = []
    for k, a in enumerate(accounts, 1):
        lines = [f"[{time.strftime('%m-%d %H:%M:%S', time.gmtime(c['created_utc']))} | r/{c['subreddit']} | {'P' if (c['parent_id'] or '').startswith('t3_') else 'C'}] "
                 + NAMES.sub("u/someone", re.sub(r"\s+", " ", c["body"]))[:400] for c in a["comments"][:SHOWN][::-1]]
        text.append(f"=== ACCOUNT {k} ===\n" + "\n".join(lines))
    return ASK.format(n=len(accounts), accounts="\n\n".join(text))


def ask(model: str, k: int, accounts: list[dict]) -> str:
    out = HOME / model / f"batch_{k:02d}.json"
    if out.exists():
        return f"{k} is there"
    why = ""
    for _ in range(3):
        r = subprocess.run([str(AGY), "--model", model, "--mode", "plan", "--sandbox", "--output-format", "json", "--print-timeout", "20m", "-p", prompt(accounts)],
                           cwd=EMPTY, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        try:
            got = json.loads(re.search(r"\{.*\}", json.loads(r.stdout)["response"], re.S).group(0))
            got = {str(i): {"bot": float(got[str(i)]["bot"]), "signs": str(got[str(i)]["signs"])} for i in range(1, len(accounts) + 1)}
        except (ValueError, KeyError, AttributeError, TypeError) as e:
            why = f"{type(e).__name__} {(r.stderr or r.stdout)[-150:]!r}"
            time.sleep(15)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8")
        return f"{k} done"
    return f"{k} FAILED {why}"


def run(model: str, at_once: str = "4") -> None:
    a = json.loads((HOME / "accounts.json").read_text(encoding="utf-8"))
    parts = [a[i:i + BATCH] for i in range(0, len(a), BATCH)]
    with ThreadPoolExecutor(int(at_once)) as pool:
        for r in pool.map(lambda x: ask(model, *x), enumerate(parts)):
            print(r, flush=True)


def show() -> None:
    from src.models.learned import learned_score
    from word_analysis import auc
    a = json.loads((HOME / "accounts.json").read_text(encoding="utf-8"))
    ban = np.array([x["banned"] for x in a])
    learned = [learned_score(x["comments"]) for x in a]
    score = {"learned model": np.array([s.score for s in learned])}
    for d in sorted(p for p in HOME.glob("*") if p.is_dir()):
        v = np.full(len(a), np.nan)
        for f in d.glob("batch_*.json"):
            for i, x in json.loads(f.read_text(encoding="utf-8")).items():
                v[int(f.stem[-2:]) * BATCH + int(i) - 1] = x["bot"]
        score[d.name] = v
    rank = lambda v: np.argsort(np.argsort(v + np.random.default_rng(0).random(len(v)) * 1e-6)) / len(v)
    for name in list(score)[1:]:
        ok = ~np.isnan(score[name])
        both = np.full(len(a), np.nan)
        both[ok] = rank(score[name][ok]) + rank(score["learned model"][ok])
        score[f"{name} + learned model"] = both
    print(f"{ban.sum()} banned, {(~ban).sum()} random; the learned model calls {np.mean([s.bot for s, b in zip(learned, ban) if b]):.0%} / {np.mean([s.bot for s, b in zip(learned, ban) if not b]):.1%} BOT")
    print(f"{'':38s} accounts    AUC   banned found when 2% / 5% / 10% of random are flagged   says 50 or more: banned / random")
    for name, v in score.items():
        ok = ~np.isnan(v)
        b, r = v[ok & ban], v[ok & ~ban]
        cut = [np.mean(b > np.quantile(r, 1 - q)) for q in (.02, .05, .10)]
        print(f"{name:38s} {ok.sum():8d}  {auc(b, r):.3f}   " + " / ".join(f"{x:.0%}" for x in cut) + (f"        {np.mean(b >= 50):.0%} / {np.mean(r >= 50):.0%}" if name.startswith(("gemini", "claude")) and "+" not in name else ""))

    m, model = np.array([x.bot for x in learned]), score["learned model"]
    length, rng = np.array([np.median([len(c["body"]) for c in x["comments"]]) for x in a]), np.random.default_rng(1)
    for name in [n for n in score if n != "learned model" and "+" not in n and not np.isnan(score[n]).any()]:
        v, both, g = score[name], score[f"{name} + learned model"], score[name] >= 50
        d = []
        for _ in range(1000):
            i = np.r_[rng.choice(np.flatnonzero(ban), ban.sum()), rng.choice(np.flatnonzero(~ban), (~ban).sum())]
            f = lambda z: auc(z[i][ban[i]], z[i][~ban[i]])
            d.append((f(model) - f(v), f(both) - f(model)))
        lo, hi = np.quantile(d, .025, axis=0), np.quantile(d, .975, axis=0)
        print(f"\n{name}. Difference in AUC, 95% interval: learned model minus {name} {lo[0]:.3f} to {hi[0]:.3f}, both minus learned model {lo[1]:.3f} to {hi[1]:.3f}")
        for n, u in ((f"{name} 50 or more", g), ("learned model BOT", m), ("either", g | m), ("both", g & m)):
            print(f"  {n:30s} banned {u[ban].sum():3d} of {ban.sum()}, random {u[~ban].sum():2d} of {(~ban).sum()}")
        for n, u in (("banned, found by neither", ban & ~g & ~m), ("banned, found by one or both", ban & (g | m)), ("random", ~ban)):
            print(f"  {n:30s} {u.sum():3d} accounts, median comment {np.median(length[u]):.0f} characters, {name} says 10 or less for {(v[u] <= 10).mean():.0%}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"] and len(sys.argv) in (3, 4):
        run(*sys.argv[2:])
    elif sys.argv[1:] in (["prepare"], ["show"]):
        globals()[sys.argv[1]]()
    else:
        sys.exit(__doc__)
