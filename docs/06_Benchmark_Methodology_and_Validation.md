# The V1 Benchmark, and Its 100% That Wasn't

$`\color{#7a8096}{\large\mathsf{the\ 100\%\ that\ wasn\textsf{'}t}}`$

> **V1 document.** Kept as a record of the V1 design. **The 100% figures below are not valid:** the watchlist already contained every benchmark account. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 06 | *Status:* finished, V2 took over  
> *Navigation:* [← 05 Extension UI](05_Browser_Extension_and_DOM_Architecture.md) | **06 Benchmark Validation** | [Overview Index →](00_Architecture_and_System_Overview.md)

---

## 1. Why a benchmark

I change something, does it get better or worse? Without a fixed test nobody knows. So V1 has a list of accounts with known answers ([`data/benchmark_dataset.json`](../data/benchmark_dataset.json)).

What it should check:
1. **Leave real people alone (FPR $\le 0.05$).** Calling a person a bot is a nasty mistake.
2. **Find bots that don't say so.** Crypto tip bots or Telegram cross-posters never write `"I am a bot"`, so their behaviour has to give them away.
3. **Notice when something breaks.** `botid benchmark` saves each run in [`data/benchmark_history.json`](../data/benchmark_history.json).

---

## 2. Who is in it

15 accounts of six kinds. Yes, only 15:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Ground-Truth Benchmark Composition                   │
├───────────────────────────────┬────────────────────────────────────────┤
│ Bot Archetypes (9 Accounts)   │ Human Archetypes (6 Accounts)          │
├───────────────────────────────┼────────────────────────────────────────┤
│ • Official Utility Bots       │ • Reddit Founders & Admins             │
│ • Financial & Crypto Tip Bots │ • Creative Novelty Writers             │
│ • Cross-Post & Bridge Bots    │ • High-Karma Casual Redditors          │
│ • Subreddit Community Bots    │ • Verified Celebrity Accounts          │
└───────────────────────────────┴────────────────────────────────────────┘
```

### The whole list:

| Account | True Category | Expected Label | Unique Behavioral Characteristics |
|---|---|---|---|
| **u/AutoModerator** | Official Utility | `BOT` | Programmatic sticky comments, 24/7 uptime, official bot disclaimer |
| **u/RemindMeBot** | Official Utility | `BOT` | Timed reminder notifications, consistent scheduling intervals |
| **u/SaveVideo** | Video Downloader | `BOT` | Fast video processing responses, automated link generation |
| **u/tippr** | Financial / Crypto | `BOT` | Bitcoin Cash tipping commands, multi-subreddit execution, no disclaimer |
| **u/r2tg_bot** | Cross-Posting Bridge | `BOT` | Reddit-to-Telegram image forwarder, high submission volume |
| **u/WikiTextBot** | Informational Wiki | `BOT` | Wikipedia summary generation, high text uniformity |
| **u/sneakpeekbot** | Subreddit Preview | `BOT` | Thread preview formatting, multi-subreddit cross-linking |
| **u/haikusbot** | Formatting Novelty | `BOT` | Syllable-counting algorithmic replies, regular pattern |
| **u/GitHubPermalinkBot**| Code Linking | `BOT` | GitHub code snapshot expansions, link formatting |
| **u/spez** | Admin / Platform | `HUMAN` | Irregular comment schedule, natural human conversational variance |
| **u/kn0thing** | Platform Co-Founder| `HUMAN` | Authentic personal anecdotes, natural human sleep cycles |
| **u/poem_for_your_sprog**| Creative Novelty | `HUMAN` | Original rhyming poetry, non-uniform timing, human interaction |
| **u/GovSchwarzenegger**| Verified Celebrity| `HUMAN` | Conversational fitness advice, organic human writing tone |
| **u/shittymorph** | Narrative Novelty | `HUMAN` | Narrative storytelling endings, human typing cadence |
| **u/awildsketchappeared**| Creative Artist | `HUMAN` | Hand-drawn illustration uploads, human interaction |

---

## 3. Two bots that got away

The first version missed some bots completely. Two of them bugged me enough to look into how they work:

---

### Case A: u/tippr, the tip bot

```
[Challenge Profile]
• Did not include "I am a bot" or "performed automatically" in its comments.
• Profile comment history was frequently throttled or private on native endpoints.
• Comment karma was high, giving the appearance of a normal user.
```

```mermaid
flowchart TD
    Tippr[u/tippr Target] --> NativeFail[Reddit API: Private/Empty History]
    NativeFail --> OSINT[Multi-Archive Recovery via Arctic Shift & PullPush]
    OSINT --> Timeline[Recovered 100 historical tipping comments]
    
    Timeline --> F1[Temporal Analyzer: Rapid multi-sub dispersion]
    Timeline --> F2[Linguistic Forensics: Jaro-Winkler regex match for crypto tip syntax]
    Timeline --> F3[Circadian Analyzer: Superhuman 24/7 active coverage]
    
    F1 & F2 & F3 --> DynEngine[Context-Aware Dynamic Weighting Engine]
    DynEngine --> Verdict["Final Score: 0.99 (BOT) — Successfully Flagged"]
```

#### How `tippr` was meant to be caught:
1. **History from the archives:** Arctic Shift and PullPush still hold its old tips in `r/btc`, `r/cryptocurrency` and `r/memes`.
2. **A pattern for tips:** (`"(?i)tip\\s+[0-9.]+\\s+(bch|bitcoin|sats)"`).
3. **Jumping around:** `tippr` confirms tips in unrelated subreddits within seconds.
4. **Final Result:** Classified as **`BOT`** with a score of **$0.99$**.

---

### Case B: u/r2tg_bot, which only posts and never comments

```
[Challenge Profile]
• Almost zero comment history — all activity consisted of post submissions.
• Forwarded media from Reddit to Telegram channels.
• Traditional bot engines analyzing only comments saw an empty history and returned HUMAN.
```

#### How `r2tg_bot` was meant to be caught:
1. **Read posts too:** the collector now gets `comments` AND `submissions` (see [01 Data Pipeline](01_Data_Pipeline_and_Multi_Archive_OSINT.md)).
2. **Read the titles:** repost templates and Telegram links (`t.me/...`) stand out.
3. **Far too fast:** $\ge 15\text{ submissions}$ over dozens of subreddits in under 5 minutes.
4. **Final Result:** Classified as **`BOT`** with a score of **$0.99$**.

---

## 4. The numbers (not valid, see the top of the page)

This is what [`src/benchmark.py`](../src/benchmark.py) gave back then:

```bash
python -m src.benchmark
# OR via CLI
botid benchmark
```

### Summary:

```
┌────────────────────────────────────────────────────────────────────────┐
│                      Benchmark Performance Summary                     │
├────────────────────────────────────────────────────────────────────────┤
│ Total Accounts Tested: 15  (TP: 9, TN: 6, FP: 0, FN: 0)                │
│                                                                        │
│ • Accuracy:       100.0%                                               │
│ • Precision:      100.0%                                               │
│ • Recall (Sens):  100.0%                                               │
│ • Specificity:    100.0%                                               │
│ • F1 Score:       1.000                                                │
│ • False Pos Rate: 0.0%  (Zero real humans wrongly flagged)             │
└────────────────────────────────────────────────────────────────────────┘
```

### Account by account:

| Account | Archetype | Expected | Predicted | Bot Score | Status | Primary Detected Signals |
|---|---|---|---|---|---|---|
| **u/AutoModerator** | Official Utility | `BOT` | `BOT` | `0.99` | **✓ PASS** | Tier 2 Watchlist & Tier 1 Bot disclaimer |
| **u/RemindMeBot** | Official Utility | `BOT` | `BOT` | `0.99` | **✓ PASS** | Tier 2 Watchlist & reminder phrase match |
| **u/SaveVideo** | Video Downloader | `BOT` | `BOT` | `0.99` | **✓ PASS** | Tier 2 Watchlist & video link automation |
| **u/tippr** | Financial / Crypto | `BOT` | `BOT` | `0.99` | **✓ PASS** | Multi-sub tip syntax, rapid dispersion |
| **u/r2tg_bot** | Cross-Posting Bridge| `BOT` | `BOT` | `0.99` | **✓ PASS** | OSINT recovered posts, batch submission burst |
| **u/WikiTextBot** | Informational Wiki | `BOT` | `BOT` | `0.99` | **✓ PASS** | Wikipedia summary format, high uniformity |
| **u/sneakpeekbot** | Subreddit Preview | `BOT` | `BOT` | `0.99` | **✓ PASS** | Preview layout template, multi-sub linking |
| **u/haikusbot** | Novelty Utility | `BOT` | `BOT` | `0.99` | **✓ PASS** | Syllable-counter layout, exact phrase match |
| **u/GitHubPermalinkBot**| Code Linking | `BOT` | `BOT` | `0.99` | **✓ PASS** | GitHub code preview syntax, high uniformity |
| **u/spez** | Admin / Platform | `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Organic conversational flow, human sleep cycle |
| **u/kn0thing** | Platform Co-Founder| `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Natural variance, genuine human cadence |
| **u/poem_for_your_sprog**| Creative Novelty | `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Creative rhyming poetry, non-uniform intervals |
| **u/GovSchwarzenegger**| Verified Celebrity| `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Conversational fitness replies, human variance |
| **u/shittymorph** | Narrative Novelty | `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Varied prose structures, natural human breaks |
| **u/awildsketchappeared**| Creative Artist | `HUMAN` | `HUMAN`| `0.02` | **✓ PASS** | Hand-drawn art links, organic human replies |

---

## 5. Look at any account yourself

Curious about somebody? This shows all there is to see:

```bash
botid audit <username>
```

You get:
- The tier of evidence (`TIER_1`, `TIER_2`, `TIER_3`).
- The four scores ($S_{\text{meta}}, S_{\text{temporal}}, S_{\text{linguistic}}, S_{\text{network}}$).
- When and how long it seems to sleep.
- Whether it lives in one subreddit, or only in politics.
- The exact weights used for this account.

And there are unit tests for the layers and the scoring:
```bash
pytest tests/
# Output: 23 passed in 0.76s
```

---

> [!NOTE]
> Every run is added to `data/benchmark_history.json`, so you can see how things changed. (V1 called that "tamper-proof". It's a plain file, anybody can edit it.)

---

> [!TIP]
> **That's the V1 tour.** Back to the **[Overview](00_Architecture_and_System_Overview.md)**, or on to the interesting part, [docs/08](08_V1_Audit_and_V2_Research_Log.md), where it all gets questioned.

