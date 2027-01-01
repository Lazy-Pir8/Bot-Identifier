# How V1 Was Built: the Overview

<img src="images/00.svg" alt="how V1 was built" width="100%">

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Version:* 2.0  
> *Status:* finished, V2 took over  
> *Module Index:* [Index](00_Architecture_and_System_Overview.md) | [01 Data Pipeline](01_Data_Pipeline_and_Multi_Archive_OSINT.md) | [02 Dynamic Weighting](02_Context_Aware_Dynamic_Weighting_Engine.md) | [03 Behavioral Forensics](03_Four_Layer_Behavioral_Forensics.md) | [04 Evidence Hierarchy](04_Three_Tier_Evidence_Hierarchy_and_Latency.md) | [05 Extension UI](05_Browser_Extension_and_DOM_Architecture.md) | [06 Benchmark Validation](06_Benchmark_Methodology_and_Validation.md)

---

## 1. The idea

The **Reddit Bot Identifier** looks at Reddit accounts while you browse and tries to tell bots, organised fake crowds and propaganda accounts from real people. This is how V1 was meant to work. Not all of it worked out, and docs/08 tells that part honestly.

The simple script bots that post a hundred times an hour are the easy ones. These are the scary ones:
1. **Language model bots:** they write fluent, polite comments that fit the conversation. Looking for keywords or mood gets you nowhere.
2. **Sleepers:** accounts made years ago, left alone to get old, then woken up for political propaganda or stock manipulation.
3. **Hidden profiles:** Reddit lets anybody hide their comment history, so the public page (`/user/<username>/comments.json`) shows nothing. Handy for shy people, and just as handy for bots.
4. **Rings of accounts:** groups that upvote together, spread links over hundreds of subreddits, and reply to each other.

One fixed formula won't catch all of these. So V1 looks from several sides, gets hidden history back from public archives, and shifts its weights depending on the account (the **Context-Aware Dynamic Weighting Engine**).

```mermaid
flowchart TD
    subgraph Client ["Browser Layer (Chrome MV3)"]
        DOM[Reddit Page DOM] -->|MutationObserver| Extractor[DOM Author & Comment Scraper]
        Extractor -->|Batch REST POST| LocalAPI[Local API Server :8000]
        LocalAPI -->|Score + Color Hex| Injector[Single-Badge DOM Injector]
        Injector -->|Hover Event| Tooltip[Global Viewport Tooltip]
    end

    subgraph Server ["FastAPI Backend & Orchestration"]
        LocalAPI --> CacheCheck{In-Memory Cache & Watchlists?}
        CacheCheck -->|Hit <1ms| QuickReturn[Immediate Response]
        CacheCheck -->|Miss| Ingestion[Multi-Source Data Ingestion]
        Ingestion --> RedditAPI[AsyncPRAW Official API]
        Ingestion --> ArcticShift[Arctic Shift OSINT API]
        Ingestion --> PullPush[PullPush Archive API]
        Ingestion --> DOMContext[On-Page Visible Context]
    end

    subgraph Forensics ["Forensic Analysis Pipeline"]
        Ingestion --> L1[Layer 1: Account Metadata]
        Ingestion --> L2[Layer 2: Temporal Dynamics]
        Ingestion --> L3[Layer 3: Linguistic Forensics]
        Ingestion --> L4[Layer 4: Network Graph]
        
        L1 & L2 & L3 & L4 --> DynWeight[Context-Aware Dynamic Weighting Engine]
        DynWeight --> BayesianBoost[Bayesian Calibration & Evidence Tiers]
        BayesianBoost --> SQLite[(SQLite WAL Persistence)]
        BayesianBoost --> LocalAPI
    end
```

---

## 2. The five parts

Five parts, each with one job:

### A. The browser extension (`extension/`)
- **Manifest V3**, with no external dependencies at all. Fast and safe.
- Watches the page for new names with a `MutationObserver`, on Old Reddit, New Reddit and the newest one (Shreddit).
- **One badge only:** a small percentage next to the name. I didn't want to clutter the page.
- Hover over it and a card shows the scores of each layer, the signals found and how strong the evidence is, without being cut off by the page.

### B. The local server (`src/server.py`)
- A small `aiohttp.web` server on your own machine, at `http://127.0.0.1:8000`.
- Checks up to 50 users in one go (`/api/scan-users`).
- Remembers results for an hour (**LRU cache, $TTL = 3600\text{s}$**) and keeps known accounts in memory, looked up in $O(1)$, so they answer in $(<1\text{ms})$.

### C. Getting the history back (`src/collectors/reddit_collector.py`)
- When a profile is hidden, it asks one source after another. Huge respect to the people who run these archives:
  1. Primary: AsyncPRAW (Official Reddit API)
  2. Public OSINT 1: **Arctic Shift API** (Historical comments and submissions)
  3. Public OSINT 2: **PullPush API** (Alternative Pushshift archive)
  4. Real-Time Scraping: Direct On-Page DOM Comment Harvesting

### D. The four layers (`src/features/`)
- **Metadata (`metadata_extractor.py`):** what the username looks like, account age, long sleep before the first comment, odd karma.
- **Time (`temporal_analyzer.py`):** is the account awake at all 24 hours, is there a sleep gap (looked for in a 48-hour circle), are the gaps between comments (IAT) too regular, are there bursts, is it all in one subreddit.
- **Text (`text_forensics.py`):** known bot phrases, exact or nearly (Jaro-Winkler), typical AI wording, how even the reading level is (Flesch), repeated templates.
- **Network (`network_mapper.py`):** who keeps turning up in the same threads, who keeps replying to whom, and are those known bots.

### E. The weights that move (`src/models/bot_classifier.py`)
- The weights change with what looks strange about the account.
- Good grammar shouldn't save a bot that never sleeps. So when the text is clean but the schedule isn't human, the text counts less (**Linguistic Decoupling**).
- It also adapts to accounts living in one subreddit, propaganda clusters and very short histories. The weights always add up to one ($\sum w_i = 1.000$).

---

## 3. Where to read what

Each part has its own page, so nobody has to read it all at once:

| Report | Document Title | Primary Focus & System Covered |
|---|---|---|
| **[01](01_Data_Pipeline_and_Multi_Archive_OSINT.md)** | **Data Pipeline & Multi-Archive OSINT** | API ingestion, Arctic Shift & PullPush fallbacks, post recovery, SQLite WAL storage. |
| **[02](02_Context_Aware_Dynamic_Weighting_Engine.md)** | **Context-Aware Dynamic Weighting Engine** | Mathematical formulation, Linguistic Decoupling, anomaly boosts, normalization proofs. |
| **[03](03_Four_Layer_Behavioral_Forensics.md)** | **Four-Layer Behavioral Forensics** | Algorithmic analysis of Metadata, Temporal Dynamics, Text Forensics, and Network Graph. |
| **[04](04_Three_Tier_Evidence_Hierarchy_and_Latency.md)** | **Three-Tier Evidence Hierarchy & Latency** | Deterministic vs Watchlist vs Forensics, $O(1)$ RAM registry, $<1\text{ms}$ query optimization. |
| **[05](05_Browser_Extension_and_DOM_Architecture.md)** | **Browser Extension & DOM Integration** | Chrome MV3 content script, single-badge UI, continuous 7-tier color gradient, DOM scraper. |
| **[06](06_Benchmark_Methodology_and_Validation.md)** | **Benchmark Methodology & Real-World Validation** | 15 ground-truth accounts, edge-case bots (`tippr`, `r2tg_bot`), 100% precision audit. |

---

## 4. Four decisions, and why

### 1. A local server, not everything in the browser
- *The other option:* do all of it inside the extension.
- *Why not:* extensions run into CORS, have little memory, no SQLite, and can't keep connections open for long. So the small server ([`server.py`](../src/server.py)) does the heavy work in Python and the extension only draws.

### 2. Three sources, not only Reddit's API
- *The other option:* only the official API (OAuth2 / AsyncPRAW).
- *Why not:* bots hide their history or are shadowbanned, and Reddit's rate limits keep breaking live scans. **Arctic Shift** and **PullPush** often still have the history, even of a private profile. (V1 said this was "guaranteed". It isn't, all three sources were down on the first day of V2.)

### 3. Moving weights, not a fixed sum
- *The other option:* a fixed sum (e.g. $0.25 \times S_{\text{meta}} + 0.25 \times S_{\text{temp}} + 0.30 \times S_{\text{ling}} + 0.20 \times S_{\text{net}}$).
- *Why not:* one good score can hide a terrible one. A bot running GPT-4 writes nearly perfect human text ($S_{\text{ling}} \approx 0.05$). In a fixed sum that pulls down a blatant sign like never sleeping ($S_{\text{temp}} = 0.90$), and the bot ends at $0.55$ (SUSPECT/HUMAN). With moving weights the behaviour gets the bigger say.

### 4. Known accounts in memory, not in the database
- *The other option:* ask SQLite for every name on the page.
- *Why not:* a thread can hold 200+ comments, and asking the disk each time meant waiting 10–15 seconds. Known bots and people now sit in memory ([`_WATCHLIST_MAP`](../src/server.py#L35)), found in $O(1)$, in under a millisecond.

---

> [!TIP]
> **Next:** how the data is collected, and what happens when a profile is hidden: **[01 Data Pipeline & Multi-Archive OSINT](01_Data_Pipeline_and_Multi_Archive_OSINT.md)**.

