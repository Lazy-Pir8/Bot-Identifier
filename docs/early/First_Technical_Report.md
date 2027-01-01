
# The First Technical Report

> **V1 document.** The very first version, before the weights could move. Much has changed since, see [docs/00](../00_Architecture_and_System_Overview.md) for the later V1 and [docs/08](../08_V1_Audit_and_V2_Research_Log.md) for what came after.

## 1. The whole thing in one picture

The program watches Reddit accounts and scores each one from four sides: the account, its timing, its text, and the company it keeps. The four scores become one number, and the number becomes a verdict.

```mermaid
flowchart TD
    subgraph INGESTION["1. Data Ingestion Layer"]
        A1["AsyncPRAW (Official Reddit API)"] -.->|Credentials configured| ROUTER{"Ingestion Router"}
        A2["Arctic Shift (Public SSE / REST Archive)"] -->|Zero-key open fallback| ROUTER
        ROUTER --> STREAM["Live Comment Stream"]
        ROUTER --> PROFILE["Profile & Comment History Fetcher"]
    end

    subgraph PIPELINE["2. Real-Time Detection Pipeline"]
        STREAM --> FAST["Fast Phrase Check (O(1) Hash / Regex)"]
        FAST -->|Phrase Hit OR Cooldown Expired| QUEUE[("Async Analysis Queue (FIFO)")]
        STREAM --> DB_WRITE[("Async SQLite Persister")]
        PROFILE --> QUEUE
    end

    subgraph SCORING["3. Multi-Layer Feature Extraction Engine"]
        QUEUE --> L1["Layer 1: Metadata Extractor (S_meta)"]
        QUEUE --> L2["Layer 2: Temporal Analyzer (S_temporal)"]
        QUEUE --> L3["Layer 3: Text Forensics (S_linguistic)"]
        QUEUE --> L4["Layer 4: Network Mapper (S_network)"]
    end

    subgraph ENSEMBLE["4. Classification & Veto Engine"]
        L1 & L2 & L3 & L4 --> WEIGHTED["Weighted Composite Score (0.0 - 1.0)"]
        WEIGHTED --> VETO{"Smoking Gun Veto Rules"}
        VETO -->|Override: Bot Disclaimer| SCORE_BOT["Score >= 0.98 -> BOT"]
        VETO -->|Override: Superhuman Velocity| SCORE_VEL["Score >= 0.92 -> BOT"]
        VETO -->|Nominal Evaluation| THRESHOLDS["Threshold Filter"]
        THRESHOLDS -->|Score >= 0.65| L_BOT["BOT"]
        THRESHOLDS -->|0.40 <= Score < 0.65| L_SUS["SUSPECT"]
        THRESHOLDS -->|Score < 0.40| L_HUM["HUMAN"]
    end

    subgraph STORAGE["5. Persistent Storage & Presentation"]
        L_BOT & L_SUS & L_HUM --> DB[("SQLite Database")]
        DB --> CLI["Click / Rich Terminal UI (monitor, scan, list-bots, stats)"]
    end
```

---

## 2. Which file does what

| Path | Purpose & Responsibilities |
| :--- | :--- |
| [`config/settings.py`](../../config/settings.py) | Centralized, typed configuration loader. Reads environment variables from `.env` with fallbacks for weights, API thresholds, and DB paths. |
| [`data/bot_phrases.py`](../../data/bot_phrases.py) | Static knowledge base of known bot patterns: 56 exact phrases, 15 fuzzy patterns, and 20 compiled regular expressions for LLM tone and scam vectors. |
| [`src/collectors/reddit_collector.py`](../../src/collectors/reddit_collector.py) | **Dual-engine data ingestor**. Primary: AsyncPRAW (OAuth); Fallback: Arctic Shift REST API. Supplies `fetch_redditor_profile()` and `stream_subreddit_comments()`. |
| [`src/features/metadata_extractor.py`](../../src/features/metadata_extractor.py) | **Layer 1: $S_{\text{meta}}$**. Evaluates username regexes (default auto-names, bot handles), dormancy gaps (sleeper accounts), karma asymmetry, and suspension flags. |
| [`src/features/temporal_analyzer.py`](../../src/features/temporal_analyzer.py) | **Layer 2: $S_{\text{temporal}}$**. Computes Shannon entropy of circadian 24h activity, inter-arrival time (IAT) variance, sliding-window burst posting, and cross-subreddit dispersion velocity. |
| [`src/features/text_forensics.py`](../../src/features/text_forensics.py) | **Layer 3: $S_{\text{linguistic}}$**. Executes substring phrase matching, windowed fuzzy matching (Jaro-Winkler), RLHF/LLM tone marker frequency, Flesch reading ease standard deviation, and generic karma-bait heuristics. |
| [`src/features/network_mapper.py`](../../src/features/network_mapper.py) | **Layer 4: $S_{\text{network}}$**. Queries historical SQLite records for co-occurrence rings (users active in the same threads within seconds), recurring reply pairs, and associations with previously confirmed bots. |
| [`src/models/bot_classifier.py`](../../src/models/bot_classifier.py) | **The Decision Core**. Fuses the 4 layers, dynamically shifts weights when comment histories are hidden, evaluates non-linear "smoking gun" veto overrides, and persists logs. |
| [`src/db/database.py`](../../src/db/database.py) | Async SQLite storage layer with WAL mode. Manages `users`, `comments`, `analysis_log`, and dynamic `bot_phrases` tables with full indexing. |
| [`src/monitor.py`](../../src/monitor.py) | Real-time monitoring loop. Processes live comments, triggers fast-path checks, manages asynchronous worker queues, enforces per-user cooldowns, and renders Rich terminal cards. |
| [`src/cli.py`](../../src/cli.py) | User CLI built with Click and Rich. Provides `scan`, `monitor`, `list-bots`, `stats`, `add-phrase`, and `setup` commands. |
| [`tests/test_features.py`](../../tests/test_features.py) | Comprehensive unit test suite (16 tests) validating metadata scoring, temporal distribution math, and linguistic forensics. |

---

## 3. What each part checks

### 3.1 Getting the data (`reddit_collector.py`)
No Reddit key, or blocked by Reddit's "Responsible Builder Policy"? The program shouldn't die because of that, so there are two ways in:

```
Has Valid Credentials?
 ├── YES ──> AsyncPRAW (OAuth2) ──> Reddit Official API
 └── NO  ──> Arctic Shift REST API ──> Public Open Stream / Archive (Zero Keys Required)
```

1. **The profile**:
   * Reads `created_utc`, `comment_karma`, `link_karma`, `is_suspended`, `has_verified_email`.
   * If the history is hidden or blocked, it sets `profile.history_hidden = True` so the scoring knows.
2. **The live stream**:
   * Each comment comes as a `LiveComment` with `id`, `username`, `subreddit`, `body`, `created_utc`, `score`, `submission_id`, and `parent_id`.

---

### 3.2 Layer 1: the account ($S_{\text{meta}}$)
Implemented in [`metadata_extractor.py`](../../src/features/metadata_extractor.py).

$$S_{\text{meta}} = 0.25 U + 0.25 D + 0.20 K + 0.15 A + 0.15 F$$

* **The name ($U$)**:
  * **Says it's a bot** (`_BOT_NAME_RE`): `(?i)(^bot|bot$|[-_]bot|\bbot\b|automod)`. Score = **0.95**.
  * **Suggested by Reddit** (`_DEFAULT_NAME_RE`): `^[A-Za-z]+[_-][A-Za-z]+[_-]?\d{3,5}$` (e.g., `Cautious_Ad_8492`, `Flat-Mirror-9566`). Score = **0.85**. (Far too harsh, see [docs/07](../07_Dormancy_Calibration_and_Coordination_Forensics.md).)
  * **Throwaways** (`_THROWAWAY_RE`): `throwaway\d*`, `burner_99`. Score = **0.50**.
* **The long sleep ($D$)**:
  * How long until the first comment: $\Delta_{\text{dormant}} = t_{\text{first\_comment}} - t_{\text{account\_created}}$.
  * With $\text{Age} > 90\text{ days}$ and $\Delta_{\text{dormant}} > 60\text{ days}$ it counts as a sleeper:
    $$D = \min\left(\frac{\Delta_{\text{dormant}}}{365}, 1.0\right) \times 0.9$$
* **Odd karma ($K$)**:
  * Only links: link karma $> 95\%$ of the total and $> 5000 \implies K = 0.80$.
  * Too fast: more than $200$ karma per day $\implies K = 0.75$.
* **Age ($A$)**:
  * Younger than $3\text{ days} \implies A = 0.70$.
  * Younger than $14\text{ days} \implies A = 0.40$.
* **Flags ($F$)**:
  * Suspended $\implies F = 1.0$.
  * History hidden $\implies F = 0.30$.
  * Unverified email $\implies F = \min(F + 0.10, 1.0)$.

---

### 3.3 Layer 2: time ($S_{\text{temporal}}$)
Implemented in [`temporal_analyzer.py`](../../src/features/temporal_analyzer.py).

#### The basic score:
$$S_{\text{base}} = 0.35 C + 0.30 I + 0.20 B + 0.15 D_{\text{sub}}$$

* **Spread over the day ($C$)**:
  * Comments go into 24 one-hour boxes (UTC): $\{n_0, n_1, \dots, n_{23}\}$.
  * Shannon entropy says how evenly:
    $$H = -\sum_{i=0}^{23} p_i \log_2(p_i), \quad p_i = \frac{n_i}{N}$$
  * Divided by the highest possible value, $H_{\max} = \log_2(24) \approx 4.585$:
    $$C = \frac{H}{H_{\max}}$$
  * People sleep ($C < 0.75$). Bots that run all day don't ($C > 0.90$).
* **The gaps, IAT ($I$)**:
  * Every gap $\Delta t_i = t_i - t_{i-1}$ shorter than a night ($< 6\text{ hours}$).
  * How much they vary:
    $$CV = \frac{\sigma_{\Delta t}}{\mu_{\Delta t}}$$
  * $CV < 0.15$ is a timer, $I = 0.95$. $CV < 0.30$ gives $I = 0.65$.
* **Bursts ($B$)**:
  * A window of 300 seconds moves over all comments.
  * $\ge 15\text{ comments in 5 min} \implies B = 1.00$.
  * $\ge 8\text{ comments in 5 min} \implies B = 0.60$.
* **Jumping between subreddits ($D_{\text{sub}}$)**:
  * The share of comments where the next one is somewhere else ($\text{subreddit}_{i} \neq \text{subreddit}_{i-1}$) within $\Delta t < 120\text{ seconds}$.
  * More than $50\% \implies D_{\text{sub}} = 0.85$.

#### Speed can decide alone:
100 comments in 5 minutes say nothing about sleep, so the sleep part would drag the score down. That would be silly, so a strong burst wins:
$$S_{\text{temporal}} = \max\Big(S_{\text{base}},\, B \times 0.90,\, D_{\text{sub}} \times 0.85\Big)$$

---

### 3.4 Layer 3: the text ($S_{\text{linguistic}}$)
Implemented in [`text_forensics.py`](../../src/features/text_forensics.py).

$$S_{\text{linguistic}} = 0.40 P + 0.25 L + 0.20 R + 0.15 G$$

* **Known phrases ($P$)**:
  * **Exact**: is the phrase somewhere in the comment? The length of the comment doesn't matter.
  * **Nearly**: otherwise a window of $N$ words, as long as the phrase, slides over the comment and measures Jaro-Winkler similarity:
    $$\text{sim}_{\text{JW}} \ge 0.88 \implies \text{Match flagged}$$
  * **New counts more**: weights fall off as $w_i = e^{-0.10 \cdot i}$.
* **AI manners ($L$)**:
  * Looks for both-sides talk (*"while both sides have valid points"*, *"it's important to remember that"*), too much enthusiasm (*"That's a fantastic observation!"*) and service endings (*"Hope this clears things up! Feel free to ask..."*).
  * Counts the share of comments with $\ge 2$ of them.
* **Always the same reading level ($R$)**:
  * Flesch Reading Ease of each comment.
  * People vary with mood and place ($\sigma > 20$). Models don't ($\sigma_{\text{FRE}} < 5 \implies R = 0.90$).
* **Says nothing ($G$)**:
  * Short comments ($< 80$ characters) without personal words (`I`, `we`, `my`) or reasons (`because`, `however`). Many of those look like karma bait. (V2 measured it: this one points the wrong way! See [docs/12](../12_Signals_and_Weights.md).)

---

### 3.5 Layer 4: the company ($S_{\text{network}}$)
Implemented in [`network_mapper.py`](../../src/features/network_mapper.py).

$$S_{\text{network}} = 0.45 \text{CoOccur} + 0.30 \text{ReplyPairs} + 0.25 \text{KnownBotAssoc}$$

* **The same threads**: accounts that turn up in the same thread within 90 seconds, in $>30\%$ of the threads seen.
* **Fake conversations**: B keeps replying to A, to stage a debate or drop a link.
* **Bad company**: how many of these companions are already `BOT` or `SUSPECT` in the local database.

---

## 4. From four scores to one verdict

Implemented in [`bot_classifier.py`](../../src/models/bot_classifier.py).

### 4.1 The weighted average
$$\text{RawScore} = w_1 S_{\text{meta}} + w_2 S_{\text{temporal}} + w_3 S_{\text{linguistic}} + w_4 S_{\text{network}}$$

| Weight Configuration | $w_1$ (Meta) | $w_2$ (Temporal) | $w_3$ (Linguistic) | $w_4$ (Network) |
| :--- | :---: | :---: | :---: | :---: |
| **Standard Profile** | `0.25` | `0.25` | `0.30` | `0.20` |
| **Hidden History Fallback** ($<5$ comments) | `0.40` | `0.05` | `0.45` | `0.10` |

### 4.2 The "smoking gun" rules
An old account with good karma can hide the most obvious bot in an average. So three signs could overrule it. (These are what caused the "always 0.98" puzzle, see [docs/04](../04_Three_Tier_Evidence_Hierarchy_and_Latency.md).)

1. **It says so itself**:
   * A comment with `"I am a bot, and this action was performed automatically"`:
   $$\text{FinalScore} = \max(\text{RawScore}, 0.98) \implies \mathbf{BOT}$$
2. **Nobody is that fast**:
   * $B \ge 1.0$ ($>15$ comments in 5 min) and $D_{\text{sub}} \ge 0.80$ (more than $50\%$ jumps between subreddits):
   $$\text{FinalScore} = \max(\text{RawScore}, 0.92) \implies \mathbf{BOT}$$
3. **"Bot" in the name**:
   * Together with odd timing or odd text:
   $$\text{FinalScore} = \max(\text{RawScore}, 0.85) \implies \mathbf{BOT}$$

### 4.3 The limits
* $\text{Score} \ge 0.65 \implies$ **`BOT`**
* $0.40 \le \text{Score} < 0.65 \implies$ **`SUSPECT`**
* $\text{Score} < 0.40 \implies$ **`HUMAN`**

---

## 5. Storage and the live monitor

### 5.1 The database (`database.py`)
SQLite (`aiosqlite`) at `./data/botdb.sqlite`, with indexes so lookups take less than a millisecond:

```mermaid
erDiagram
    USERS ||--o{ COMMENTS : "authors"
    USERS ||--o{ ANALYSIS_LOG : "evaluated in"

    USERS {
        TEXT username PK
        REAL first_seen
        REAL last_analyzed
        TEXT label
        REAL bot_score
        REAL score_meta
        REAL score_temporal
        REAL score_linguistic
        REAL score_network
        REAL account_created
        INTEGER comment_karma
        INTEGER link_karma
        INTEGER is_hidden
        INTEGER analysis_count
        TEXT notes
    }

    COMMENTS {
        TEXT id PK
        TEXT username FK
        TEXT subreddit
        TEXT body
        REAL created_utc
        INTEGER score
        TEXT submission_id
        TEXT parent_id
        INTEGER is_bot_phrase
        TEXT matched_phrase
        REAL captured_at
    }

    ANALYSIS_LOG {
        INTEGER id PK
        TEXT username
        REAL analyzed_at
        REAL bot_score
        TEXT label
        REAL score_meta
        REAL score_temporal
        REAL score_linguistic
        REAL score_network
        TEXT detail_json
        TEXT trigger_comment
    }

    BOT_PHRASES {
        INTEGER id PK
        TEXT phrase UK
        TEXT phrase_type
        REAL added_at
        INTEGER hit_count
    }
```

### 5.2 The live monitor (`monitor.py`)
One part reads, another part judges, with a queue between them:

1. **The reader (`stream_subreddit_comments`)**:
   * Takes comments as they come.
   * Checks each quickly, in $O(1)$, against `data/bot_phrases.py`.
   * Saves it in the `comments` table.
2. **The judge (`_analysis_worker`)**:
   * Takes accounts from an `asyncio.Queue(maxsize=500)`.
   * Leaves a user alone for 60 seconds, and looks again only after 6 hours.
   * Prints a coloured card in the terminal.

---

## 6. Tests at that time

In [`tests/test_features.py`](../../tests/test_features.py):

* **`TestMetadataExtractor` (6 tests)**:
  * Default username pattern recognition (`Adjective_Noun_1234`).
  * Normal username low scoring.
  * Suspended account handling.
  * Account age risk gradient.
  * Karma asymmetry evaluation.
  * Clean profile human baseline.
* **`TestTemporalAnalyzer` (4 tests)**:
  * 24h uniform posting circadian entropy ($H / H_{\max} > 0.80$).
  * Synthetic timer IAT regularity detection ($CV < 0.15$).
  * Minimum comment sample boundary handling ($< 3$ comments).
  * Sliding-window burst detection ($>15$ comments in 5 min).
* **`TestTextForensics` (6 tests)**:
  * Substring exact phrase matching in long bodies.
  * Multiple LLM tone marker detection.
  * Human colloquial text baseline.
  * Scam vector pattern recognition.
  * Multi-comment recency decay scoring.
  * Empty comment boundary handling.
