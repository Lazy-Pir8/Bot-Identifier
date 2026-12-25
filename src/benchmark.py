"""
src/benchmark.py — Benchmark Evaluation & Regression Test Runner

Runs the detector on labelled accounts and reports how often it is right.

Two datasets:
  - data/benchmark_v2.json (default): 305 accounts whose histories come from the
    local archive. Offline and repeatable. Build it once with `botid build-archive`.
  - data/benchmark_dataset.json: the 15 V1 accounts, fetched live.

The watchlist is off by default. With it on, the benchmark reads the answers
instead of testing the detector.

An account with too little data gets UNKNOWN. UNKNOWN is never counted as right
or wrong; it lowers coverage, which is reported next to the accuracy figures.

Usage: botid benchmark [--split dev|test|all] [--blind]
"""
import asyncio
import hashlib
import json
import math
import re
import sqlite3
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.panel import Panel
from rich import box

from config.settings import settings
from src.collectors.local_archive import get_user_history
from src.collectors.reddit_collector import RedditorProfile, close_shared_session
from src.features import network_mapper
from src.models.bot_classifier import analyze_user
from src.db import database as db

console = Console()
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
BENCHMARK_FILE = DATA_DIR / "benchmark_dataset.json"   # V1 accounts, live
BENCHMARK_V2_FILE = DATA_DIR / "benchmark_v2.json"     # offline
HISTORY_FILE = DATA_DIR / "benchmark_history.json"


@dataclass
class BenchmarkItemResult:
    username: str
    expected: str
    predicted: str
    bot_score: float
    category: str
    notes: list[str]


def account_key(username: str) -> str:
    """Pseudonym for an account in benchmark_v2.json."""
    return hashlib.sha256(username.lower().encode()).hexdigest()[:16]


def wilson_interval(hits: int, total: int) -> tuple[float, float]:
    """95% confidence interval for a proportion."""
    if total == 0:
        return 0.0, 1.0
    z, p = 1.96, hits / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return max(0.0, centre - half), min(1.0, centre + half)


def compute_metrics(pairs: list[tuple[str, str]], suspect_is_bot: bool) -> dict:
    """
    pairs: (expected, predicted). UNKNOWN predictions are left out of every rate
    and reported as coverage. Rates with no data are None, never 0 or 1.
    """
    positive = {"BOT", "SUSPECT"} if suspect_is_bot else {"BOT"}
    judged = [(e, p) for e, p in pairs if p != "UNKNOWN"]
    tp = sum(e == "BOT" and p in positive for e, p in judged)
    fn = sum(e == "BOT" and p not in positive for e, p in judged)
    fp = sum(e == "HUMAN" and p in positive for e, p in judged)
    tn = sum(e == "HUMAN" and p not in positive for e, p in judged)

    def ratio(a: int, b: int):
        return round(a / b, 4) if b else None

    precision, recall, tnr = ratio(tp, tp + fp), ratio(tp, tp + fn), ratio(tn, tn + fp)
    return {
        "total": len(pairs), "judged": len(judged), "coverage": ratio(len(judged), len(pairs)),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "accuracy": ratio(tp + tn, len(judged)),
        "balanced_accuracy": round((recall + tnr) / 2, 4) if None not in (recall, tnr) else None,
        "precision": precision, "recall": recall, "fpr": ratio(fp, fp + tn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        # The other side: who got the firm answer HUMAN. tn and fn also contain UNSURE accounts
        "people_called_human": sum(e == p == "HUMAN" for e, p in judged),
        "bots_called_human": sum(e == "BOT" and p == "HUMAN" for e, p in judged),
        "unsure": sum(p == "UNSURE" for _, p in judged),
    }


@contextmanager
def isolated_database():
    """Run on an empty temporary database, so earlier scans cannot affect results."""
    old = db.DB_PATH, network_mapper.DB_PATH
    with tempfile.TemporaryDirectory() as folder:
        db.DB_PATH = network_mapper.DB_PATH = Path(folder) / "benchmark.sqlite"
        try:
            yield
        finally:
            db.DB_PATH, network_mapper.DB_PATH = old


def _archive_authors(path: str | None = None) -> dict[str, str]:
    """Map account key -> username for everyone in the local archive."""
    archive = Path(path or settings.ARCHIVE_DB_PATH)
    if not archive.exists():
        return {}
    con = sqlite3.connect(archive)
    try:
        return {account_key(a): a for (a,) in con.execute("SELECT DISTINCT author FROM history")}
    finally:
        con.close()


# "bot", "RemindMeBot", "bots", but not "both" or "bottom"
_MENTIONS_BOT = re.compile(r"bots?(?![a-z])", re.IGNORECASE)


def _blind(comments: list[dict]) -> list[dict]:
    """Drop every line that mentions a bot, so self-declaration cannot help."""
    out = []
    for c in comments:
        body = "\n".join(l for l in c["body"].splitlines() if not _MENTIONS_BOT.search(l)).strip()
        if body:
            out.append({**c, "body": body})
    return out


async def _evaluate(item: dict, authors: dict[str, str], use_watchlist: bool, blind: bool):
    if "key" not in item:  # V1 dataset: live lookup
        await asyncio.sleep(0.5)
        return await analyze_user(item["username"], bypass_watchlist=not use_watchlist)
    username = authors.get(item["key"])
    comments = get_user_history(username, settings.MAX_COMMENT_HISTORY) if username else []
    shown = username or "missing"
    if blind:
        comments, shown = _blind(comments), "account"
    profile = RedditorProfile(
        username=shown, recent_comments=comments, archive_source="Local archive",
        history_recovered_via_osint=bool(comments), history_hidden=not comments,
    )
    return await analyze_user(shown, bypass_watchlist=not use_watchlist, profile=profile)


async def run_benchmark(
    dataset_path: Path = BENCHMARK_V2_FILE,
    use_watchlist: bool = False,
    split: str = "all",
    blind: bool = False,
    save_history: bool = True,
) -> dict:
    """Evaluate the detector on a labelled dataset."""
    if not dataset_path.exists():
        console.print(f"[red]Benchmark dataset not found at: {dataset_path}[/red]")
        return {}
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    accounts = [a for a in data["accounts"] if split == "all" or a.get("split") == split]
    offline = any("key" in a for a in accounts)
    authors = _archive_authors() if offline else {}
    if offline and not authors:
        console.print("[red]The local archive is missing. Build it first:[/red] botid build-archive")
        return {}

    results: list[BenchmarkItemResult] = []
    errors = 0
    with isolated_database():
        await db.init_db()
        for item in accounts:
            name = item.get("username") or item["key"]
            try:
                res = await _evaluate(item, authors, use_watchlist, blind)
            except Exception as e:
                errors += 1
                console.print(f"[red]Error evaluating {name}: {escape(str(e))}[/red]")
                continue
            results.append(BenchmarkItemResult(
                username=name, expected=item["expected_label"].upper(), predicted=res.label,
                bot_score=res.bot_score, category=item.get("category", ""), notes=res.all_notes[:3],
            ))
    await close_shared_session()

    pairs = [(r.expected, r.predicted) for r in results]
    strict = compute_metrics(pairs, suspect_is_bot=False)
    lenient = compute_metrics(pairs, suspect_is_bot=True)
    entry = {
        "timestamp": time.time(), "dataset": dataset_path.name, "split": split, "blind": blind,
        "watchlist_bypassed": not use_watchlist, "errors": errors,
        "bot_only": strict, "bot_or_suspect": lenient,
    }
    _print_report(entry, results)

    if save_history:
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            history = []
        history.append(entry)
        HISTORY_FILE.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    return {**entry, "results": results}


def _pct(value) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _print_report(entry: dict, results: list[BenchmarkItemResult]) -> None:
    by_cat = Table(title="Predictions by category", box=box.ROUNDED, border_style="cyan")
    for col in ("Category", "Expected", "BOT", "SUSPECT", "UNSURE", "HUMAN", "UNKNOWN"):
        by_cat.add_column(col, justify="left" if col == "Category" else "center")
    for cat, exp in sorted({(r.category, r.expected) for r in results}):
        group = [r.predicted for r in results if (r.category, r.expected) == (cat, exp)]
        by_cat.add_row(cat, exp, *(str(group.count(x)) for x in ("BOT", "SUSPECT", "UNSURE", "HUMAN", "UNKNOWN")))
    console.print(by_cat)

    wrong = [r for r in results if r.predicted not in ("UNKNOWN", r.expected) and (r.expected, r.predicted) != ("HUMAN", "UNSURE")]
    if wrong:
        table = Table(title="Not matched", box=box.ROUNDED, border_style="yellow")
        for col in ("Account", "Category", "Expected", "Predicted", "Score"):
            table.add_column(col)
        for r in sorted(wrong, key=lambda r: (r.expected, r.bot_score)):
            table.add_row(r.username, r.category, r.expected, r.predicted, f"{r.bot_score:.2f}")
        console.print(table)

    lines = []
    if not entry["watchlist_bypassed"]:
        lines.append("[red]Watchlist ON: this measures the lookup, not the detector.[/red]")
    for title, m in (("Counting only BOT as a bot verdict", entry["bot_only"]),
                     ("Counting BOT or SUSPECT as a bot verdict", entry["bot_or_suspect"])):
        r_lo, r_hi = wilson_interval(m["tp"], m["tp"] + m["fn"])
        f_lo, f_hi = wilson_interval(m["fp"], m["fp"] + m["tn"])
        lines += [
            f"[bold]{title}[/bold]",
            f"  TP {m['tp']}  FN {m['fn']}  FP {m['fp']}  TN {m['tn']}",
            f"  Recall:              {_pct(m['recall'])}  (95% CI {_pct(r_lo)} to {_pct(r_hi)})",
            f"  False positive rate: {_pct(m['fpr'])}  (95% CI {_pct(f_lo)} to {_pct(f_hi)})",
            f"  Precision: {_pct(m['precision'])}   Balanced accuracy: {_pct(m['balanced_accuracy'])}",
        ]
    m = entry["bot_only"]
    lines.append(f"Coverage: {_pct(m['coverage'])} ({m['judged']} of {m['total']} had enough data)   Errors: {entry['errors']}")
    lines.append(f"Called HUMAN: {m['people_called_human']} people, {m['bots_called_human']} bots.   Not sure: {m['unsure']}   (TN and FN include these)")
    console.print(Panel("\n".join(lines), title="[bold]Benchmark Summary[/bold]", border_style="cyan"))


def add_to_benchmark(username: str, expected_label: str, category: str = "in_the_wild", notes: str = "") -> bool:
    """Add or update an account in the ground-truth benchmark dataset."""
    if not BENCHMARK_FILE.exists():
        data = {"description": "Benchmark test dataset for validation", "version": "1.0", "accounts": []}
    else:
        with open(BENCHMARK_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

    accounts = data.get("accounts", [])
    existing = [a for a in accounts if a["username"].lower() == username.lower()]
    clean_label = expected_label.upper()

    if existing:
        existing[0]["expected_label"] = clean_label
        existing[0]["category"] = category
        if notes:
            existing[0]["notes"] = notes
    else:
        accounts.append({
            "username": username,
            "expected_label": clean_label,
            "category": category,
            "notes": notes or f"Audited on {time.strftime('%Y-%m-%d')}"
        })

    data["accounts"] = accounts
    with open(BENCHMARK_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    return True


async def audit_user(username: str, interactive: bool = True):
    """Deep forensic inspection of an account to audit features and compare with ground truth."""
    await db.init_db()
    console.print(f"[cyan]Gathering forensic evidence for u/{username}...[/cyan]\n")

    # The watchlist skips the analysis, which is the whole point of an audit
    try:
        res = await analyze_user(username, bypass_watchlist=True)
    finally:
        await close_shared_session()
    score_pct = int(round(res.bot_score * 100))
    color = "red" if res.bot_score >= 0.65 else ("yellow" if res.bot_score >= 0.40 else "green")
    if res.label == "UNKNOWN":
        color = "dim"

    # Layer details
    meta = res.meta_detail
    temp = res.temporal_detail
    ling = res.linguistic_detail
    net = res.network_detail

    # Safe field accessors
    tier_label = getattr(res, "evidence_tier", "TIER_3_BEHAVIORAL_FORENSICS")
    meta_u = getattr(meta, "username_score", 0.0) if meta else 0.0
    meta_d = getattr(meta, "dormancy_score", 0.0) if meta else 0.0
    meta_k = getattr(meta, "karma_score", 0.0) if meta else 0.0

    temp_s = getattr(temp, "sample_size", 0) if temp else 0
    temp_c = getattr(temp, "circadian_score", 0.0) if temp else 0.0
    temp_i = getattr(temp, "iat_score", 0.0) if temp else 0.0
    temp_b = getattr(temp, "burst_score", 0.0) if temp else 0.0
    temp_d = getattr(temp, "dispersion_score", 0.0) if temp else 0.0

    ling_p = getattr(ling, "phrase_score", 0.0) if ling else 0.0
    ling_m = len(getattr(ling, "matches", [])) if ling else 0
    ling_t = getattr(ling, "resemblance_score", 0.0) if ling else 0.0
    ling_l = getattr(ling, "llm_tone_score", 0.0) if ling else 0.0
    ling_r = getattr(ling, "readability_score", 0.0) if ling else 0.0

    net_c = getattr(net, "cooccurrence_score", 0.0) if net else 0.0
    net_r = getattr(net, "reply_pair_score", 0.0) if net else 0.0

    temp_m = getattr(temp, "monomania_score", 0.0) if temp else 0.0
    temp_p = getattr(temp, "propaganda_risk_score", 0.0) if temp else 0.0
    temp_shift = getattr(temp, "shift_pattern_score", 0.0) if temp else 0.0
    dyn_w = getattr(res, "dynamic_weights", None)

    # Evidence Panel
    lines = [
        f"[bold]Account:[/bold] u/{res.username}  │  [bold]Bot Probability:[/bold] [{color}][bold]{score_pct}% ({res.label})[/bold][/{color}]  │  [cyan]{tier_label}[/cyan]",
        f"[dim]{escape(res.verdict_summary)}[/dim]",
        f"[dim]Items analysed: {res.evidence_items}[/dim]\n",
        "[bold cyan]1. Account Metadata (S_meta):[/bold cyan]",
        f"   • Score: {res.score_meta:.3f}",
        f"   • Username pattern score: {meta_u:.2f}",
        f"   • Dormancy score: {meta_d:.2f}  │  Karma asymmetry score: {meta_k:.2f}",
        "",
        "[bold cyan]2. Temporal & Posting Velocity (S_temporal):[/bold cyan]",
        f"   • Score: {res.score_temporal:.3f}  (Sample size: {temp_s} comments)",
        f"   • Circadian uniformity: {temp_c:.3f} (1.0 = 24/7 robotic, 0.0 = human sleep trough)",
        f"   • Regularity (IAT CV): {temp_i:.3f}  │  Burst density: {temp_b:.3f}",
        f"   • Subreddit dispersion speed: {temp_d:.3f}  │  Scatter/Monomania: {getattr(temp, 'randomness_score', 0.0):.2f}/{temp_m:.2f}",
        f"   • Propaganda/Astroturf risk: {temp_p:.3f}  │  Shift pattern/24-7 score: {temp_shift:.3f}",
        "",
        "[bold cyan]3. Linguistic & Content Forensics (S_linguistic):[/bold cyan]",
        f"   • Score: {res.score_linguistic:.3f}",
        f"   • Known bot phrase matches: {ling_p:.3f} ({ling_m} hits)",
        f"   • Template repetition score: {ling_t:.3f} (word/structure overlap across comments)",
        f"   • LLM stylometric tone score: {ling_l:.3f}  │  Readability variance: {ling_r:.3f}",
        "",
        "[bold cyan]4. Network Coordination (S_network):[/bold cyan]",
        f"   • Score: {res.score_network:.3f}",
        f"   • Co-occurrence: {net_c:.3f}  │  Reply pairs: {net_r:.3f}",
    ]

    if dyn_w:
        lines.append(
            f"\n[bold magenta]Dynamic Weight Distribution:[/bold magenta] "
            f"w_meta={dyn_w.get('meta', 0):.2f} │ w_temporal={dyn_w.get('temporal', 0):.2f} │ "
            f"w_linguistic={dyn_w.get('linguistic', 0):.2f} │ w_network={dyn_w.get('network', 0):.2f}"
        )

    lines.append("\n[bold yellow]Signals & Detections Flagged:[/bold yellow]")

    if res.all_notes:
        for n in res.all_notes:
            lines.append(f"   • {escape(n)}")
    else:
        lines.append("   • [dim]No suspicious behavioral flags triggered.[/dim]")

    console.print(Panel("\n".join(lines), title="[bold]Deep Behavioral Forensic Audit[/bold]", border_style=color))

    # Show recent comments sample
    recent = await db.get_user_comments(username, limit=3)
    if recent:
        console.print("\n[bold]Sample Recent Comments from u/" + username + ":[/bold]")
        for i, c in enumerate(recent, 1):
            body_snippet = c.get("body", "").replace("\n", " ")[:140]
            console.print(f"  [dim]{i}.[/dim] in [cyan]r/{c.get('subreddit')}[/cyan]: \"{body_snippet}...\"")
        console.print("")

    if interactive:
        from rich.prompt import Prompt
        choice = Prompt.ask(
            "Do you want to add this account to the ground-truth benchmark dataset?",
            choices=["b", "h", "s"],
            default="s"
        )
        if choice in ("b", "h"):
            expected = "BOT" if choice == "b" else "HUMAN"
            cat = Prompt.ask("Enter benchmark category", default="in_the_wild")
            notes = Prompt.ask("Enter audit notes", default="")
            add_to_benchmark(username, expected_label=expected, category=cat, notes=notes)
            console.print(f"[green]✓ Added u/{username} as [{expected}] ({cat}) to benchmark_dataset.json[/green]")
        else:
            console.print("[dim]Skipped benchmark addition.[/dim]")

    return res


if __name__ == "__main__":
    asyncio.run(run_benchmark())

