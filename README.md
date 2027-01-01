# Reddit Bot Identifier

<samp>What if we are just talking to bots?</samp>

[![Python: 3.11+](https://img.shields.io/badge/Python-3.11%2B-555?style=flat-square&labelColor=222&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Code: AGPL v3](https://img.shields.io/badge/Code-AGPL_v3-555?style=flat-square&labelColor=222)](LICENSE)
[![Docs: CC BY 4.0](https://img.shields.io/badge/Docs-CC_BY_4.0-555?style=flat-square&labelColor=222)](docs/LICENSE)
[![Comments read: 2.8 billion](https://img.shields.io/badge/Comments_read-2.8_billion-555?style=flat-square&labelColor=222)](docs/25_The_Project_in_Numbers.md)
[![Built with: Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-555?style=flat-square&labelColor=222)](https://claude.com/claude-code)

## How it started

So I always wondered, there are so many people discussing stuff on Reddit, and what if the person they are debating is not even a human but just a bot, who is there to farm engagement or for any other motive? That would be quite bad and surprising.

Then came the idea that there surely are bots on Reddit, but how many are there? Is this platform even human to human, or what if we are just talking to bots?

So I wanted to research on it, and make something which could identify whether a person is human or bot. Then it evolved into things, and now there are two questions:

> ### 1. Can you tell a bot from a human on Reddit, and how accurately?
> ### 2. How much of Reddit is still humans talking to humans?
> (Dead Internet Theory On Reddit)

## What this project is

So basically it's three things:

| What | How it works |
|---|---|
| **A detector** | It looks at how an account behaves: when it posts, how it writes, does it ever answer anybody, what it posts and where. Then it says how much that looks like the bots I already know |
| **A research study** | Reading whole months of Reddit from open archives, 2.8 billion comments till now, and testing the detector on accounts that got banned as bots and on random ones. The best one gets tested on a month it never learned from. For the second question instead of judging single accounts, I measure the whole crowd, so like how many comments are bot-written |
| **A browser extension** | It puts a score next to every username, right on Reddit. It still uses an older and smaller detector (might discontinue this) |

It's written in Python, the detector is mostly many small decision trees, and everything runs on my laptop. You don't need any API keys, it can use the public archives (Arctic Shift and PullPush) when they're up.

## Where it stands

| $`\Huge\mathbf{60\ of\ 100}`$ | $`\Huge\mathbf{1.2\ of\ 100}`$ | $`\Huge\mathbf{1.7\%}`$ | $`\Huge\mathbf{2.8\ billion}`$ |
|:---:|:---:|:---:|:---:|
| banned bots found, almost surely | random accounts hit | of comments by hidden bots | comments read |

```text
BANNED ACCOUNTS FOUND, "ALMOST SURELY"             January 2026, a month no detector learned from

Basanos        ██████████████████████░░░░░░░░░░░░░░░░░░   54.1%
Rhadamanthys   ████████████████████████░░░░░░░░░░░░░░░░   59.9%
  with maybe   ███████████████████████████████░░░░░░░░░   76.6%

RANDOM ACCOUNTS HIT, WHICH SHOULD STAY SHORT

Basanos        ▏                                           1.2%
Rhadamanthys   ▏                                           1.2%
  with maybe   ██                                          6.2%
```

- **Old school bots:** mostly caught. On a benchmark from June 2014 the detector finds 87.5% of them and doesn't call a single one of 209 humans a bot. I'm really happy with this one.
- **Modern bots:** Really hard, when I first tried it on accounts banned in 2025, it found only 8.9%. After a lot of work, the current version finds 45% of the banned accounts of September 2025, a month it had never seen (the version before: 35%, and that test was harder than it should be), and wrongly flags about 4% of random accounts (6.9% of those that show up in no other month). In the months it learned from it looks better, up to 68%, but that isn't the honest number. ([docs/18](docs/18_Two_Months_New_Signals.md), sections 23 and 24)
- **My best one is called Rhadamanthys,** after the strict judge of the dead in the Greek myths. He looks at how an account behaves, how it writes and what it posts, and he's very careful with the words "almost surely". In January 2026, a month he never learned from, he says them about 60 of 100 banned accounts and about 1.2 of 100 random ones. With "maybe" it's 77 and 6.2. Strangers he's never come across get hit a bit more often, about 2.3 of 100. ([docs/27](docs/27_The_Team.md), sections 17 and 18)
- **Before him came** Deckard, Argus and Basanos. Their stories and names are in [Where It Stands](docs/STATUS.md).
- **Careful:** he lives in the research scripts, because he's large and knows real accounts' writing. The live scan and the browser extension still use the older detector (the 45% one).
- **The dead internet question: my first real answer.** Between June 2025 and January 2026 roughly 2 to 3 of 100 comments came from bots of the kind I can recognise: 1.7 from hidden ones (0.9 to 2.6) and 0.6 from known, banned ones. If the hidden ones are mostly old accounts, it could be up to 10. So no, by that measure Reddit isn't dead. But an AI that writes like a person and that nobody has caught yet is invisible to me, so this isn't "97% human". ([docs/10](docs/10_Definition_and_Dead_Internet_Plan.md), sections 10 and 12) Posts look worse: accounts that are already banned wrote about 10% of the posts in January 2026 (among accounts with 10 or more comments), but only 1.2% of the comments (section 11).

Everything I try gets written down, including the stuff that failed. **Start with [Where It Stands](docs/STATUS.md)**, or if you just want a good read, take [The Story of the Open Record](docs/20_The_Story_of_the_Open_Record.md).

> **Heads up (last checked 2026-12-23):** all three free live sources (Reddit public JSON, Arctic Shift, PullPush) were down, so live scans mostly come back as UNKNOWN. The offline benchmark works fine. More in [docs/09](docs/09_Data_Sources_and_Benchmark_V2.md).

## Read more

The research, where most of the interesting and crazy stuff is:

### Start here

<samp>if you only read a few, read these</samp>

| | Page | What's in it |
|:---:|---|---|
| `★` | **[Where It Stands](docs/STATUS.md)** | The current state, decisions and next steps. Start here. |
| `27` | **[The Team](docs/27_The_Team.md)** | The whole way to Basanos and Rhadamanthys, with everything that failed in between. |
| `10` | **[Bot Definition and Dead Internet Plan](docs/10_Definition_and_Dead_Internet_Plan.md)** | What is a bot, really? Harder than it sounds. |
| `20` | **[The Story of the Open Record](docs/20_The_Story_of_the_Open_Record.md)** | The history of saving the internet, from 1980 to now. |

### The bots

<samp>what they are, how they behave, and the ones I made myself</samp>

| | Page | What's in it |
|:---:|---|---|
| `12` | **[Signals and Weights](docs/12_Signals_and_Weights.md)** | What gives a bot away, how well each sign works, and every version of every rule. |
| `15` | **[Bot Lab](docs/15_Bot_Lab.md)** | 824 bots made by Claude, Gemini and small free models, never posted anywhere, just to learn how they behave. One of my favourite parts. |
| `16` | **[Bot Lab Prompts](docs/16_Bot_Lab_Prompts.md)** | The exact prompts for them. |
| `14` | **[Label Check](docs/14_Label_Check.md)** | 50 accounts for a person to judge, to check the judge. |
| `21` | **[Can Another AI Spot the Bots Just by Reading?](docs/21_Can_an_AI_Spot_the_Bots.md)** | Gemini against my detector, on the same accounts. |

### The detectors

<samp>from a few rules to Rhadamanthys</samp>

| | Page | What's in it |
|:---:|---|---|
| `17` | **[Learned Model](docs/17_Learned_Model.md)** | Short comments, 36,000 accounts, and a model that learns the weights itself. |
| `18` | **[Two Months, New Signals](docs/18_Two_Months_New_Signals.md)** | Whole months of Reddit, and the group signal that catches bot factories. |
| `22` | **[Reading Instead of Counting](docs/22_Text_Network.md)** | A neural network and a simple phrase book against my detector's learned model. |
| `23` | **[What Others Already Published](docs/23_Data_From_Others.md)** | Word lists that don't help, and 23 real AI accounts from r/changemyview. My model catches 20 of them. |
| `28` | **[Every Idea](docs/28_Every_Idea.md)** | All concepts on one page. What my detector uses, what it doesn't, why, and which paper it comes from. |

### The record

<samp>for whoever wants to check every single thing</samp>

| | Page | What's in it |
|:---:|---|---|
| `08` | **[V1 Audit and V2 Research Log](docs/08_V1_Audit_and_V2_Research_Log.md)** | Everything that was wrong with V1, and a diary of every V2 experiment. If it disagrees with docs 00 to 07, this one is right. |
| `09` | **[Data Sources and Benchmark V2](docs/09_Data_Sources_and_Benchmark_V2.md)** | Where to get Reddit history when every door is closing, and how the benchmark was built. |
| `11` | **[Research Evidence](docs/11_Research_Evidence.md)** | Earlier studies, experiments and news, kept for a future paper. |
| `13` | **[Datasets and References](docs/13_Datasets_and_References.md)** | Every archive, dataset and bot list used, with credit. |
| `19` | **[Open Archives and Why They Matter](docs/19_Open_Archives_and_Why_They_Matter.md)** | Why I care, and what this project should leave behind. |
| `24` | **[The Work Plan](docs/24_Work_Plan.md)** | How one round of work goes, what helped, what didn't, and what comes next. |
| `25` | **[The Project in Numbers](docs/25_The_Project_in_Numbers.md)** | 2.8 billion comments read, 824 bots made, and more. |
| `26` | **[Methods in Detail](docs/26_Methods_in_Detail.md)** | Every exact setting, version and seed, and what can't be recovered. |

<details>
<summary><b>How V1 was built, and my very first notes</b></summary>

How the program itself is built (mostly from V1):

- [Architecture and System Overview](docs/00_Architecture_and_System_Overview.md)
- [Data Pipeline and Multi-Archive OSINT](docs/01_Data_Pipeline_and_Multi_Archive_OSINT.md)
- [Context-Aware Dynamic Weighting Engine](docs/02_Context_Aware_Dynamic_Weighting_Engine.md)
- [Four-Layer Behavioral Forensics](docs/03_Four_Layer_Behavioral_Forensics.md)
- [Three-Tier Evidence Hierarchy and Latency](docs/04_Three_Tier_Evidence_Hierarchy_and_Latency.md)
- [Browser Extension and DOM Architecture](docs/05_Browser_Extension_and_DOM_Architecture.md)
- [Benchmark Methodology and Validation](docs/06_Benchmark_Methodology_and_Validation.md)
- [Dormancy Calibration and Coordination Forensics](docs/07_Dormancy_Calibration_and_Coordination_Forensics.md)

From the very beginning, kept as they were:

- [My First Notes](docs/early/My_First_Notes.md)
- [What Bots Are Out There](docs/early/Bot_Behaviour_Patterns.md)
- [The First Technical Report](docs/early/First_Technical_Report.md)
- [How to Test a Bot Detector Without Fooling Yourself](docs/early/Testing_a_Bot_Detector.md)

</details>

## The technical part

Click on what you want to know, it's all in here. This is the detector in the program and the extension, not Rhadamanthys.

<details>
<summary><b>How the score works, and what the labels mean</b></summary>

Four layers each look at an account from a different angle, and their scores are added up:

$$\text{Score}_{\text{bot}} = w_1 S_{\text{meta}} + w_2 S_{\text{temporal}} + w_3 S_{\text{linguistic}} + w_4 S_{\text{network}}$$

| Layer | Standard Weight | What It Evaluates |
| :--- | :---: | :--- |
| **$S_{\text{meta}}$** | `0.25` | Auto-generated username patterns (`Adjective-Noun-1234`), sleeper dormancy periods (aged accounts suddenly posting), extreme karma asymmetry, and account age. |
| **$S_{\text{temporal}}$** | `0.25` | Longest time without a real break (a hard rule at 48 hours without 3 hours off, or 96 without 5), timing consistency ($CV < 0.15$), burst posting, and single-subreddit concentration. |
| **$S_{\text{linguistic}}$** | `0.30` | Bot phrase matching (exact, fuzzy, and regex patterns), LLM diplomatic hedging and formality patterns, readability score uniformity, how much comments resemble each other, very even comment length, agreeing far more than disagreeing, and never answering anyone. |
| **$S_{\text{network}}$** | `0.20` | Co-occurrence patterns across identical threads within short windows, reciprocal reply chains, and interactions with confirmed automated accounts. |

Next to the layers sits a **learned model**: 300 small decision trees that look at an account's habits (`data/learned_model.json`). It can lift an account to SUSPECT or just over the BOT line. It learned from accounts banned by BotBouncer compared with random ones. The first version used 64 habits, and on accounts from October and December 2025 that it had never seen, the detector called 51.7% of the banned and 3.3% of the random ones BOT ([docs/17](docs/17_Learned_Model.md), [docs/18](docs/18_Two_Months_New_Signals.md)).

#### What the labels mean

- **BOT**: score of 0.65 or more.
- **SUSPECT**: 0.40 up to 0.65. Something is off.
- **HUMAN**: below 0.40, *and* it shows signs of a person: its comments don't all resemble each other, and it answers people who reply to it. This needs whole threads.
- **UNSURE**: below 0.40 without those signs. Not looking like a bot doesn't prove you're a person, and I'd rather say "not sure" than make something up.
- **UNKNOWN**: fewer than 5 comments or posts found (`MIN_EVIDENCE_ITEMS`), or the scan failed. That's not a verdict.

People who spam are still HUMAN. Annoying, but human. The full definition is in [docs/10](docs/10_Definition_and_Dead_Internet_Plan.md).

</details>

<details>
<summary><b>Why the weights move</b></summary>

Fixed weights have a nasty hole. A bot that writes with a good language model has perfect, natural text, so its writing score is close to zero ($S_{\text{linguistic}} \approx 0.05$). In a plain average that clean text waters down the signs that really matter ($S_{\text{temporal}} = 0.90, S_{\text{meta}} = 0.85$) to $0.45$, and the bot walks free. So the weights shift with the situation:

1. **Nice writing is no alibi.** If the text looks clean ($S_{\text{linguistic}} < 0.25$) but timing or profile look suspicious ($\max \ge 0.50$), $w_{\text{linguistic}}$ drops to `0.08`, while $w_{\text{temporal}}$ goes up to `0.45` and $w_{\text{meta}}$ to `0.32`.
2. **Only one topic, ever.** Accounts with over 80% of their activity in one community or in heated political talk get more weight on timing and profile.
3. **Jumping around like crazy.** Hopping between unrelated subreddits within seconds puts more weight on timing.
4. **Never sleeping.** No natural sleep gap, more weight on timing.
5. **The sum stays 1.** After every change the weights are scaled back ($\sum w_i = 1.000$), so the score stays honest.

</details>

<details>
<summary><b>Keeping it fast</b></summary>

Nobody wants to wait while scrolling, so easy cases are answered at once and only the rest get the full treatment:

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

#### Strong evidence pushes, it doesn't slam

Really strong signs don't set every bot to the same fixed number. They push the score part of the way that is left to 1:

$$\text{Score}_{\text{final}} = \text{Score}_{\text{raw}} + (1.0 - \text{Score}_{\text{raw}}) \times \beta$$

An account that openly says it's a bot gets $\beta=0.85$, superhuman bursts $\beta=0.80$, the same template over and over $\beta=0.70$. So you can still see who has more evidence against them.

</details>

<details>
<summary><b>When an account hides its history</b></summary>

Reddit lets people hide their profile, which is fair for people and very handy for bots. Here is what the program does then:

1. **Ask around.** Reddit's public API first, then the archives of Arctic Shift and PullPush.
2. **Look at posts too, not only comments.** Some bots only ever post links.
3. **Use what's on the page.** If there is no history anywhere, the extension passes on the comment you can see.
4. **Be careful with little data.** With fewer than 5 comments the weights change to Metadata 40%, Linguistic 45%, Temporal 5%, Network 10%.

</details>

<details>
<summary><b>Benchmark results</b></summary>

305 accounts from June 2014 (96 bots, 209 humans), with the list of known accounts switched off:

| | Normal | Usernames and "bot" lines hidden |
| :--- | :---: | :---: |
| Bots found (BOT) | 87.5% | 84.0% |
| Humans wrongly called BOT | 0.0% | 0.0% |

Before you get too excited (I did):

- These are openly automated bots from public lists, the easy kind. **It doesn't carry over to modern bots.** Of accounts banned in 2025 and 2026 the detector found 168 of 429 (39%), and in the first look at a larger, newer sample only 8.9% of 2,392.
- One dumb little rule (30% of comments start with the same 3 tokens) finds as many here (87.5%). That was humbling. But let it loose on all of Reddit and most accounts it flags are people.
- V1 claimed 100% accuracy. That was totally wrong: every test account was already on the watchlist. a good lesson at least.

Method, confidence intervals and limits are in [docs/09](docs/09_Data_Sources_and_Benchmark_V2.md).

</details>

<details>
<summary><b>What's in the box</b></summary>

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
├── docs/                        # The research, written down
│   ├── STATUS.md                # Current state and next steps
│   ├── 00 to 07                 # How V1 was built
│   ├── 08 to 28                 # The research, listed above
│   ├── early/                   # My very first notes and reports
│   └── results/                 # Raw output of every experiment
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
├── scripts/                     # Over 200 study scripts. Each says at the top what it does and where its result is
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
├── LICENSE                      # AGPL-3.0, for the code (docs/LICENSE: CC BY 4.0)
└── README.md
```

</details>

## Try it

### 1. Install

```bash
git clone https://github.com/Lazy-Pir8/Bot-Identifier.git
cd Bot-Identifier

# Install dependencies
pip install -r requirements.txt

# Or install in editable mode
pip install -e .
```

### 2. Keys (optional)

You don't need any, but while the free sources are down, live scans only work with them. For the official Reddit API:

```bash
cp .env.example .env
# Edit .env with your REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET
```

### 3. Run the tests

```bash
python -m pytest tests/ -v
```

<details>
<summary><b>All commands</b></summary>

Use `python -m src.cli`, or `botid` once it's installed.

#### Scan an account

```bash
# Scan any Reddit account
python -m src.cli scan AutoModerator

# Output raw JSON for automated processing
python -m src.cli scan AutoModerator --json-out

# Skip the watchlist and run the detector itself
python -m src.cli scan AutoModerator --no-watchlist
```

#### See the full reasoning

```bash
# Detailed inspection showing sleep gaps, topical focus, and dynamic weights
python -m src.cli audit tippr
```

#### Run the benchmark

```bash
# Once: download the comment histories (about 1.2 GB of traffic, 10 MB kept)
pip install -e ".[research]"
python -m src.cli build-archive

python -m src.cli benchmark                # all 305 accounts
python -m src.cli benchmark --split dev    # the half to tune on
python -m src.cli benchmark --blind        # hide usernames and lines that mention a bot
```

#### Start the local server

```bash
# Starts the backend server for the browser extension on http://127.0.0.1:8000
python -m src.cli serve
```

#### Watch Reddit live

```bash
# Stream and analyze comments from r/all
python -m src.cli monitor

# Stream specific subreddits
python -m src.cli monitor --subreddits "AskReddit,technology,science"
```

#### Look into the database

```bash
# List accounts stored in the local database
python -m src.cli list-bots

# Filter by classification label
python -m src.cli list-bots --label BOT --limit 25

# Show summary statistics
python -m src.cli stats
```

#### Add your own bot phrases

```bash
python -m src.cli add-phrase "contact me on telegram" --type exact
python -m src.cli add-phrase "check out my bio for more" --type fuzzy
```

</details>

## Browser extension

This is the fun part to look at: a score next to every username, right on Reddit. It lives in [`extension/`](extension/).

### Load it

1. Start the local server:
   ```bash
   python -m src.cli serve
   ```
2. Open your browser's extension page (`chrome://extensions`, `brave://extensions` or `edge://extensions`).
3. Switch on **Developer mode** in the upper right.
4. Click **Load unpacked** and pick the [`extension/`](extension/) folder.

### What you see

- **One badge** with a percentage to the right of each username.
- **Colours**, from calm to alarm:
  - `0% - 14%`: Green (`#10b981`)
  - `15% - 29%`: Teal (`#14b8a6`)
  - `30% - 44%`: Sky Blue (`#06b6d4`)
  - `45% - 59%`: Amber (`#eab308`)
  - `60% - 74%`: Orange (`#f97316`)
  - `75% - 85%`: Red-Orange (`#f43f5e`)
  - `86% - 100%`: Bright Red (`#ff1744`)
  - `?`: Grey, not enough data
- **Hover over a badge** and a card tells you why: the verdict and its main reason, what was noticed (sleep, timing, subreddits, templates), and how the four layers were weighted.
- **It remembers** accounts it has already checked, so scrolling stays smooth.

## Thank you

None of this would exist without the people who keep the open record alive: Arctic Shift, Pushshift, the Internet Archive, everyone sharing datasets on Hugging Face and GitHub, and the BotBouncer team. I have huge respect for them. Their story is in [docs/20](docs/20_The_Story_of_the_Open_Record.md).

## License

Copyright (C) 2026 Lazy-Pir8

- **Code, model and everything else that isn't listed below:** [GNU AGPL, version 3](LICENSE) or later. Take it, use it, make it better. But if you change it and share it, or let others use it over the internet, share your version too, under the same license. This project stands on open data, so it should stay open.
- **Everything in `docs/`, results included:** [CC BY 4.0](docs/LICENSE). Use it for anything, just say where it's from.
- **Data made by others** stays under the terms of the people who made it (see [docs/13](docs/13_Datasets_and_References.md)). I don't publish Reddit comments or names of people here.

Versions from before 27 December 2026 came out under the MIT license, and those copies stay MIT.
