# Reddit Bot Identifier

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests: Pytest](https://img.shields.io/badge/tests-pytest-green.svg)](tests/)

A real-time Reddit bot detection and monitoring engine. It can monitor live pages on reddit, specific users/subreddits and from their behaviour identify whether the user is a human or a bot. It creates a score on a 0-100 scale where a higher score means BOT. The score is calculated using a multi-factor behavioural algorithm along with some pre-determined constraints.

It doesn't require any API keys or credentials, as it falls back to third party sources (Arctic Shift and PullPush) that provide public archives without credentials.

> **Status, 2026-12-23:** this is a research study: can a bot be told from a human on Reddit, and how accurately? All three keyless live sources (Reddit public JSON, Arctic Shift, PullPush) failed when last checked, so live scans mostly return UNKNOWN. The offline benchmark works. See [docs/09](docs/09_Data_Sources_and_Benchmark_V2.md).

---

## Documentation

Detailed architectural, mathematical, and design reports are available in the [`docs/`](docs/) directory:

- **[Where We Are](docs/STATUS.md): current state, decisions and next steps. Start here.**
- [Architecture and System Overview](docs/00_Architecture_and_System_Overview.md): Core design decisions, system components, and data flow.
- [Data Pipeline and Multi-Archive OSINT](docs/01_Data_Pipeline_and_Multi_Archive_OSINT.md): Dual-entity ingestion, public archive fallback strategies, and local caching.
- [Context-Aware Dynamic Weighting Engine](docs/02_Context_Aware_Dynamic_Weighting_Engine.md): Dynamic weight rebalancing, linguistic decoupling for LLMs, and unity normalization.
- [Four-Layer Behavioral Forensics](docs/03_Four_Layer_Behavioral_Forensics.md): Implementation details of metadata, temporal, linguistic, and network layers.
- [Three-Tier Evidence Hierarchy and Latency](docs/04_Three_Tier_Evidence_Hierarchy_and_Latency.md): Deterministic rules, watchlist caching, probabilistic scoring, and Bayesian boost calibration.
- [Browser Extension and DOM Architecture](docs/05_Browser_Extension_and_DOM_Architecture.md): Chromium extension structure, DOM observer, single-badge UI, and hover cards.
- [Benchmark Methodology and Validation](docs/06_Benchmark_Methodology_and_Validation.md): Ground-truth dataset, evaluation framework, and performance metrics across bot archetypes.
- [Dormancy Calibration and Coordination Forensics](docs/07_Dormancy_Calibration_and_Coordination_Forensics.md): Remediation of sample truncation dormancy false positives, username recalibration, biological sleep trough confirmation, domain syndication, and the Organic Human Shield.
- [V1 Audit and V2 Research Log](docs/08_V1_Audit_and_V2_Research_Log.md): Faults found in V1, and a log of every V2 experiment and decision. Where it disagrees with docs 00 to 07, it is the current one.
- [Data Sources and Benchmark V2](docs/09_Data_Sources_and_Benchmark_V2.md): Which history sources work, how the benchmark was built, results and limits.
- [Bot Definition and Dead Internet Plan](docs/10_Definition_and_Dead_Internet_Plan.md): What we count as a bot, first measurements, and the plan to measure human and bot interaction.
- [Research Evidence](docs/11_Research_Evidence.md): Datasets, experiments, earlier studies and news, kept for a future paper.
- [Signals and Weights](docs/12_Signals_and_Weights.md): What we measure, how well each signal works, and every version of every rule.
- [Datasets and References](docs/13_Datasets_and_References.md): Every archive, dataset and bot list used, with source, version and licence.
- [Label Check](docs/14_Label_Check.md): 50 accounts for a person to label, to test the labels made by a language model.
- [Bot Lab](docs/15_Bot_Lab.md): 104 bot accounts written by two language models in local files, never posted, and what they teach.
- [Bot Lab Prompts](docs/16_Bot_Lab_Prompts.md): The exact prompts and procedure.
- [Learned Model](docs/17_Learned_Model.md): Banned accounts with short comments, weights learned from 36,000 accounts, and tests.
- [Status](docs/STATUS.md): Where the work stands. Start here.

---

## System Architecture

```
reddit-bot-identifier/
├── config/
│   ├── __init__.py
│   └── settings.py              # Environment configuration loader
├── data/
│   ├── __init__.py
│   ├── bot_phrases.py           # Exact, fuzzy and regex bot phrases
│   ├── watchlists.json          # Known bots and humans
│   ├── benchmark_v2.json        # 305 labelled accounts, offline
│   ├── bot_candidates.csv       # Names from public bot lists, mostly unverified
│   ├── benchmark_dataset.json   # 15 V1 accounts, live
│   └── benchmark_history.json   # Historical benchmark evaluation logs
├── docs/                        # Technical documentation suite
│   ├── STATUS.md                # Current state and next steps
│   ├── 00_Architecture_and_System_Overview.md
│   ├── 01_Data_Pipeline_and_Multi_Archive_OSINT.md
│   ├── 02_Context_Aware_Dynamic_Weighting_Engine.md
│   ├── 03_Four_Layer_Behavioral_Forensics.md
│   ├── 04_Three_Tier_Evidence_Hierarchy_and_Latency.md
│   ├── 05_Browser_Extension_and_DOM_Architecture.md
│   ├── 06_Benchmark_Methodology_and_Validation.md
│   ├── 07_Dormancy_Calibration_and_Coordination_Forensics.md
│   ├── 08_V1_Audit_and_V2_Research_Log.md
│   ├── 09_Data_Sources_and_Benchmark_V2.md
│   ├── 10_Definition_and_Dead_Internet_Plan.md
│   ├── 11_Research_Evidence.md
│   ├── 12_Signals_and_Weights.md
│   ├── 13_Datasets_and_References.md
│   ├── 14_Label_Check.md
│   ├── 15_Bot_Lab.md
│   ├── 16_Bot_Lab_Prompts.md
│   ├── 17_Learned_Model.md
│   ├── Benchmark Methodology & Real World Validation.md
│   ├── Bot Behavior Patterns & Indentification.md
│   ├── Bot Identifer Architecture & Design.md
│   └── Changes and Improvements.md
├── extension/                   # Chromium MV3 browser extension
│   ├── manifest.json
│   ├── content.js               # Page scanner, in-memory cache, and badge renderer
│   ├── styles.css               # Badge styling, color spectrum, and hover cards
│   ├── popup.html & popup.js    # Extension connection status popup
│   └── README.md
├── src/
│   ├── __init__.py
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── reddit_collector.py  # Live sources: Reddit, Arctic Shift, PullPush
│   │   └── local_archive.py     # Offline history store
│   ├── features/
│   │   ├── __init__.py
│   │   ├── metadata_extractor.py  # Layer 1 (S_meta): Username regex, dormancy, karma ratios
│   │   ├── temporal_analyzer.py   # Layer 2 (S_temporal): Circadian entropy, intervals, burst rates
│   │   ├── text_forensics.py      # Layer 3 (S_linguistic): Bot phrases, LLM style, readability
│   │   └── network_mapper.py      # Layer 4 (S_network): Co-occurrence and reply relationships
│   ├── models/
│   │   ├── __init__.py
│   │   └── bot_classifier.py    # Dynamic Weighting Engine and composite scoring
│   ├── db/
│   │   ├── __init__.py
│   │   └── database.py          # Asynchronous SQLite storage layer
│   ├── monitor.py               # Live subreddit comment stream monitor
│   ├── server.py                # Local REST API server for extension communication
│   ├── build_archive.py         # Downloads the benchmark's comment histories
│   ├── benchmark.py             # Evaluation harness for testing classifier accuracy
│   └── cli.py                   # Command-line interface
├── scripts/
│   ├── baselines.py             # Simple rules to compare the detector with
│   ├── ai_writing_stress.py     # Does AI-like writing alone flag real people?
│   ├── signal_strength.py       # How well each signal works alone
│   ├── variety.py               # Subreddit variety of bots, humans and influence accounts
│   ├── population_2014.py       # Known bots across 12.2 million comments
│   └── influence_accounts.py    # Runs the detector on Reddit's 2018 list
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Keeps tests off the real database
│   ├── test_features.py         # Feature unit tests
│   └── test_v2_regressions.py   # One test or more per docs/08 fault
├── logs/                        # Application logs
├── .env.example                 # Configuration template
├── .gitignore                   # Ignored files and local databases
├── pyproject.toml               # Package build configuration
├── requirements.txt             # Project dependencies
├── LICENSE                      # MIT License
└── README.md
```

---

## Multi-Factor Scoring Formula

The baseline score combines four independent behavioral layers:

$$\text{Score}_{\text{bot}} = w_1 S_{\text{meta}} + w_2 S_{\text{temporal}} + w_3 S_{\text{linguistic}} + w_4 S_{\text{network}}$$

| Layer | Standard Weight | What It Evaluates |
| :--- | :---: | :--- |
| **$S_{\text{meta}}$** | `0.25` | Auto-generated username patterns (`Adjective-Noun-1234`), sleeper dormancy periods (aged accounts suddenly posting), extreme karma asymmetry, and account age. |
| **$S_{\text{temporal}}$** | `0.25` | Longest time without a real break (a hard rule at 48 hours without 3 hours off, or 96 without 5), timing consistency ($CV < 0.15$), burst posting, and single-subreddit concentration. |
| **$S_{\text{linguistic}}$** | `0.30` | Bot phrase matching (exact, fuzzy, and regex patterns), LLM diplomatic hedging and formality patterns, readability score uniformity, how much comments resemble each other, very even comment length, agreeing far more than disagreeing, and never answering anyone. |
| **$S_{\text{network}}$** | `0.20` | Co-occurrence patterns across identical threads within short windows, reciprocal reply chains, and interactions with confirmed automated accounts. |

Next to the layers, a **learned model** (300 small decision trees over 64 habits, `data/learned_model.json`) can lift an account to SUSPECT or just over the BOT line. It was trained on accounts banned by BotBouncer against random accounts. On accounts it never saw, from October and December 2025, the detector calls 51.7% of banned and 3.3% of random accounts BOT ([docs/17](docs/17_Learned_Model.md), [docs/18](docs/18_Two_Months_New_Signals.md)).

### Classification Thresholds

- **BOT**: Score >= 0.65
- **SUSPECT**: 0.40 <= Score < 0.65
- **HUMAN**: Score < 0.40, and signs of a person: its comments do not resemble each other, and it answers people who reply to it. This needs whole threads
- **UNSURE**: Score < 0.40 without those signs. No sign of a bot is not proof of a person
- **UNKNOWN**: fewer than 5 comments or posts found (`MIN_EVIDENCE_ITEMS`), or the scan failed. This is not a verdict.

Humans who spam are still HUMAN. The definition of a bot is being refined in [docs/10](docs/10_Definition_and_Dead_Internet_Plan.md).

---

## Context-Aware Dynamic Weighting Engine

A static linear weighted average can fail against modern automated accounts. For example, an LLM-assisted bot generating natural, grammatically correct text will receive a very low linguistic score ($S_{\text{linguistic}} \approx 0.05$). Under static weighting, this clean text dilutes strong behavioral signals ($S_{\text{temporal}} = 0.90, S_{\text{meta}} = 0.85$) down to $0.45$, wrongly classifying the account as human.

The Context-Aware Dynamic Weighting Engine addresses this through contextual adaptations:

1. **Linguistic Decoupling**: If text appears clean ($S_{\text{linguistic}} < 0.25$) but temporal or metadata signals are elevated ($\max \ge 0.50$), $w_{\text{linguistic}}$ drops to `0.08` while $w_{\text{temporal}}$ increases to `0.45` and $w_{\text{meta}}$ to `0.32`. Clean writing alone cannot mask automated activity schedules.
2. **Topical Monomania and Propaganda Clusters**: Accounts with over 80% of their activity concentrated in a single community or politically sensitive discussions receive targeted temporal and metadata weight adjustments.
3. **High-Entropy Subreddit Dispersion**: Accounts rapidly switching across unrelated subreddits within seconds receive an increased temporal velocity weight.
4. **Continuous 24/7 Activity**: Accounts operating continuously without a natural human sleep gap receive elevated temporal weights.
5. **Strict Unity Normalization**: All weight adjustments are re-normalized ($\sum w_i = 1.000$) so the final score remains mathematically sound without arbitrary score clamping.

---

## Three-Tier Evidence Hierarchy and Latency

To provide fast responses on live web pages without waiting for redundant network requests, the system organizes evaluation into three tiers:

```
[Target Account]
       │
       ├── Tier 1: Deterministic Ground Truth (<1ms)
       │     Direct matches for official bot disclaimers on-page.
       │
       ├── Tier 2: Community Consensus & Watchlists (<1ms)
       │     In-memory cache of verified bots and recognized human accounts.
       │
       └── Tier 3: Probabilistic Forensics (Dynamic Evaluation)
             Full four-layer dynamic evaluation for uncataloged accounts.
```

### Bayesian Boost Calibration

Rather than applying rigid score overrides that set every bot to an identical value, decisive indicators use a smooth Bayesian calibration curve:

$$\text{Score}_{\text{final}} = \text{Score}_{\text{raw}} + (1.0 - \text{Score}_{\text{raw}}) \times \beta$$

Decisive signals (such as explicit disclaimers with $\beta=0.85$, superhuman burst speeds with $\beta=0.80$, or repetitive comment templates with $\beta=0.70$) cleanly move the score into the bot classification range while preserving variance reflecting the underlying evidence.

---

## Multi-Source OSINT and Hidden History Handling

When Reddit accounts hide their comment or post history:

1. **Tri-Source Public Retrieval**: The system queries the Reddit public API first. If history is hidden or throttled, it queries public archives from Arctic Shift and PullPush.
2. **Dual-Entity Analysis**: The engine collects both comments and submissions. This ensures that accounts that post submissions rather than comments (such as automated bridge bots or content syndicators) are identified.
3. **On-Page DOM Scraping**: If an account has no public archive history, the browser extension captures the visible on-page comment and passes it to the server for text forensics.
4. **Weight Redistribution for Sparse Data**: When an account's history is completely private and fewer than 5 comments exist in storage, weights adjust to reflect observable data:
   - Metadata: 40%
   - Linguistic: 45%
   - Temporal: 5%
   - Network: 10%

---

## Benchmark Results

305 accounts from June 2014 (96 bots, 209 humans), watchlist off:

| | Normal | Usernames and "bot" lines hidden |
| :--- | :---: | :---: |
| Bots found (BOT) | 87.5% | 84.0% |
| Humans wrongly called BOT | 0.0% | 0.0% |

- These are openly automated bots from public lists. **The result does not apply to modern bots: the detector finds 168 of 429 accounts (39%) that were banned in 2025 and 2026, and only 8.9% of 2,392 banned accounts in a newer, larger sample.**
- One simple rule (30% of comments start with the same 3 tokens) finds as many here (87.5%), but most accounts it flags on the whole population are people.
- The 100% accuracy reported for V1 was not valid, because the watchlist contained every test account.

Method, confidence intervals and limits: [docs/09](docs/09_Data_Sources_and_Benchmark_V2.md).

---

## Quick Start

### 1. Installation

```bash
git clone https://github.com/Lazy-Pir8/Bot-Identifier.git
cd Bot-Identifier

# Install dependencies
pip install -r requirements.txt

# Or install in editable mode
pip install -e .
```

### 2. Environment Configuration (Optional)

Keys are optional, but live scans currently need them because the keyless sources are down. To use the official Reddit API:

```bash
cp .env.example .env
# Edit .env with your REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET
```

### 3. Run the Test Suite

```bash
python -m pytest tests/ -v
```

---

## Command-Line Interface

Commands can be run using `python -m src.cli` or the installed entrypoint `botid`.

### Scan an Account

```bash
# Scan any Reddit account
python -m src.cli scan AutoModerator

# Output raw JSON for automated processing
python -m src.cli scan AutoModerator --json-out

# Skip the watchlist and run the detector itself
python -m src.cli scan AutoModerator --no-watchlist
```

### Forensic Audit

```bash
# Detailed inspection showing sleep gaps, topical focus, and dynamic weights
python -m src.cli audit tippr
```

### Run Benchmark Suite

```bash
# Once: download the comment histories (about 1.2 GB of traffic, 10 MB kept)
pip install -e ".[research]"
python -m src.cli build-archive

python -m src.cli benchmark                # all 305 accounts
python -m src.cli benchmark --split dev    # the half to tune on
python -m src.cli benchmark --blind        # hide usernames and lines that mention a bot
```

### Start Local API Server

```bash
# Starts the backend server for the browser extension on http://127.0.0.1:8000
python -m src.cli serve
```

### Live Stream Monitor

```bash
# Stream and analyze comments from r/all
python -m src.cli monitor

# Stream specific subreddits
python -m src.cli monitor --subreddits "AskReddit,technology,science"
```

### Database Inspection

```bash
# List accounts stored in the local database
python -m src.cli list-bots

# Filter by classification label
python -m src.cli list-bots --label BOT --limit 25

# Show summary statistics
python -m src.cli stats
```

### Add Custom Bot Phrases

```bash
python -m src.cli add-phrase "contact me on telegram" --type exact
python -m src.cli add-phrase "check out my bio for more" --type fuzzy
```

---

## Browser Extension

The repository includes a Chromium browser extension in the [`extension/`](extension/) directory.

### Loading the Extension

1. Start the local server:
   ```bash
   python -m src.cli serve
   ```
2. Navigate to your browser's extension management page (`chrome://extensions`, `brave://extensions`, or `edge://extensions`).
3. Enable **Developer mode** in the upper right.
4. Click **Load unpacked** and select the [`extension/`](extension/) directory.

### Visual Indicators and Hover Details

- **Single Badge**: A percentage indicator is placed to the right of each username on Reddit pages.
- **Color Spectrum**:
  - `0% - 14%`: Green (`#10b981`)
  - `15% - 29%`: Teal (`#14b8a6`)
  - `30% - 44%`: Sky Blue (`#06b6d4`)
  - `45% - 59%`: Amber (`#eab308`)
  - `60% - 74%`: Orange (`#f97316`)
  - `75% - 85%`: Red-Orange (`#f43f5e`)
  - `86% - 100%`: Bright Red (`#ff1744`)
  - `?`: Grey, not enough data
- **Hover Menu**: Hovering over a badge displays a floating details card. This card explains the exact basis of the score, including:
  - Overall verdict summary and primary driver
  - Specific behavioral observations (e.g. sleep window duration, interval regularity, subreddit concentration, template phrasing)
  - Breakdown across all four layers with active dynamic weights
- **Performance**: In-memory tab caching prevents duplicate network lookups during page scrolling, providing immediate badge rendering for previously evaluated authors.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
