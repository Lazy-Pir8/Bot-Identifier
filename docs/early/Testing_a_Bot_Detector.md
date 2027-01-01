


# How to Test a Bot Detector Without Fooling Yourself

> **V1 document.** The ideas here are good, and V2 still follows many of them. V1 just didn't live up to them: its own 100% was exactly the illusion described below. See [docs/08](../08_V1_Audit_and_V2_Research_Log.md) and [docs/09](../09_Data_Sources_and_Benchmark_V2.md).

**Document ID:** `RBI-REPORT-2026-03`  
**Date:** October 18, 2026  
**About:** how to know who is a bot, how to measure, and the tools for looking at accounts  

---

## 1. The "Benchmark Illusion"

Here's an easy way to fool yourself: test on accounts everybody knows (`u/AutoModerator`, `u/RemindMeBot`, `u/spez`), get 100%, celebrate.

100% on such a list shows that the code does what was typed in. **It says nothing about real Reddit**, which is a mess:
1. **Most accounts are people.** Roughly 90%–95% of commenters (an assumption). Even with 5% false alarms (FPR), thousands of innocent people get called a bot.
2. **Bots that hide.** They don't say what they are, let a model write, or copy old hits.
3. **People who seem like bots.** Moderators, power users and joke accounts can post inhuman amounts, or the same thing again and again.
4. **Almost nothing to see.** New accounts and hidden profiles may show only 1 or 2 comments.

So this page is about how to know who really is a bot, what to measure besides accuracy, and which tools help.

---

## 2. How do you know who is a bot?

A photo shows a dog or a cat, and everybody agrees. With an account nobody can look behind the screen. So the evidence is sorted into **three tiers**:

```mermaid
flowchart TD
    Candidate["Candidate Account in the Wild"] --> Check1{"Tier 1: Definitive Evidence Available?"}
    Check1 -- Yes --> T1["Tier 1: Hard Positive / Negative<br>• Self-declared programmatic disclaimer<br>• Reddit Admin CIB banwave listing<br>• Cryptographically or physically verified human (AMA, ID)"]
    Check1 -- No --> Check2{"Tier 2: Community Consensus Available?"}
    Check2 -- Yes --> T2["Tier 2: Verified Watchlists<br>• r/TheseFuckingAccounts records<br>• r/BotWatch registry<br>• Curated subreddit moderation blocklists"]
    Check2 -- No --> Check3["Tier 3: 5-Point Forensic Turing Audit<br>Structured manual inspection across 5 orthogonal vectors"]
    
    T1 --> Label["Enroll in Benchmark Dataset"]
    T2 --> Label
    Check3 --> Label
```

### 2.1 Three tiers of evidence

1. **Tier 1: as good as certain**
   * **Bots that say so** (*"I am a bot, and this action was performed automatically"* or *"Source: GitHub"*).
   * **People who proved who they are**: celebrities, journalists, Reddit's founders, AMAs with a photo.
   * **Accounts Reddit itself banned** as part of a coordinated group (CIB).

2. **Tier 2: the community says so**
   * **r/TheseFuckingAccounts**: people hunting bots for years, tracking rings and stolen posts. Respect.
   * **r/BotWatch & Bot-or-Not Archives**: lists of helpful bots.
   * **Ban lists** by moderators of big subreddits (e.g., `r/AskReddit`, `r/science`).

3. **Tier 3: look yourself, with 5 questions**
   For everything unclear, a person reads the account and answers five questions:

| # | Inspection Vector | Robotic Indicator | Human Indicator |
|---|---|---|---|
| **1** | **Circadian Sleep Lull** | Posts consistently 24 hours a day with uniform probability (Entropy $> 4.2 / 4.58$). | Clear 6–8 hour consecutive daily lull corresponding to human sleep in their time zone. |
| **2** | **Conversational Context** | Generic affirmations (*"Great point!"*, *"So true!"*) or reused sentence templates. | Specific, contextual references to niche details, typos, dialect, and spontaneous humor. |
| **3** | **Topical Dispersion** | Restricted to high-karma default subs (e.g., `r/AskReddit`, `r/memes`) without genuine interest. | Natural clustering in specific hobbies, local cities, niche gaming, or technical domains. |
| **4** | **Bidirectional Interaction** | Never replies to direct follow-up questions from other users; purely broadcast-oriented. | Engages in multi-turn debates, clarifies previous remarks, or defends viewpoints. |
| **5** | **Syntactic Variance** | Readability score standard deviation is mechanically low ($\text{FRE std} < 5$). | Readability fluctuates wildly depending on mood, length, and topic ($\text{FRE std} > 20$). |

---

## 3. What to measure

Call everybody HUMAN and you're right 95% of the time, and completely useless. So accuracy alone won't do:

### 3.1 The formulas

$$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}$$

$$\text{Recall (Sensitivity)} = \frac{\text{TP}}{\text{TP} + \text{FN}}$$

$$\text{Specificity} = \frac{\text{TN}}{\text{TN} + \text{FP}}$$

$$\text{False Positive Rate (FPR)} = \frac{\text{FP}}{\text{FP} + \text{TN}} = 1 - \text{Specificity}$$

$$\text{F}_1\text{ Score} = 2 \times \frac{\text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$$

> [!IMPORTANT]
> **False alarms are the worst mistake (FPR)**:
> Telling a real person they're a bot is much worse than missing a clever bot. The goal in V1 was $\text{FPR} \le 1.0\%$. (In V2 I loosened that a bit: a few wrong humans are OK if it catches many more bots.)

### 3.2 Does 80% mean 80%? (Brier score)

The badge shows a number $P \in [0.0, 1.0]$ in 7 colours. If people read it as a probability, it should be one, and that can be checked:

$$\text{Brier Score} = \frac{1}{N} \sum_{i=1}^{N} (P_i - Y_i)^2 \quad \text{where } Y_i \in \{0, 1\}$$

If it's right, then of 100 accounts that get **80% (Coral Crimson)**, about 80 are bots and 20 are not.

---

## 4. Textbook accounts and real ones

How easy test accounts compare with what you really meet out there:

| Account Archetype | Example / Context | $S_{\text{meta}}$ | $S_{\text{temporal}}$ | $S_{\text{linguistic}}$ | $S_{\text{network}}$ | Composite Score & Behavior |
|---|---|---|---|---|---|---|
| **Textbook Utility Bot** | `u/RemindMeBot`<br>`u/AutoModerator` | `0.25` | `0.90` | `0.85` | `0.00` | **90%–95% (Blatant Bot)**<br>Uniform 24h schedule, automated disclaimers, programmatic timing. |
| **Crypto / Tipping Bot** | `u/tippr` | `0.01` | `0.70` | `0.90` | `0.00` | **85%–88% (Bot)**<br>Near-uniform circadian entropy (4.27/4.58), 79.5% template word overlap across comments. |
| **Media Downloader Bot** | `u/r2tg_bot` | `0.25` | `0.66` | `0.90` | `0.00` | **88%–90% (Bot)**<br>Explicit name suffix, 92.1% template repetition score. |
| **Average Human Commenter** | Typical user (2–5 comments/day) | `0.00` | `0.20` | `0.05` | `0.00` | **5%–15% (Pristine Human)**<br>Pronounced 8h sleep gap, varied syntax, organic subreddit history. |
| **Reddit Founder / Admin** | `u/spez`<br>`u/kn0thing` | `0.01` | `0.37` | `0.03` | `0.00` | **12%–14% (Pristine Human)**<br>Occasional 5-minute burst, but natural language and irregular gaps. |
| **Human Novelty Account** | `u/shittymorph`<br>`u/poem_for_your_sprog` | `0.00` | `0.15` | `0.35` | `0.00` | **10%–25% (Human)**<br>High repetition on punchlines, but manual authoring, irregular human timing. |
| **Active Power User / Mod** | High-karma moderator (80+ comments/day) | `0.15` | `0.45` | `0.10` | `0.00` | **25%–40% (Mild Inconsistency)**<br>Superhuman volume, but preserved sleep dip and non-template dialogue. |
| **Stealth Repost Bot** | Scrapes 2022 comments and reposts | `0.55` | `0.40` | `0.60` | `0.30` | **65%–75% (High Suspicion / Bot)**<br>Aged dormant account suddenly posting high-karma reposts. |
| **Cold-Start Account** | Fresh user or private history (1 comment) | `0.30` | `0.00` | `0.15` | `0.00` | **Dynamic Redistribution**<br>Redistributes weights to observable text/meta to avoid false alarms. |

---

## 5. Three tools to look for yourself

Numbers are nice, but looking at real accounts teaches more. Three commands for that:

### 5.1 Look at one account (`botid audit <username>`)

Somebody on Reddit seems odd? Take them apart:

```bash
python -m src.cli audit <username>
```

#### You get:
1. **The account**: age in days, karma, whether the name was suggested by Reddit, long silences.
2. **Time**: number of comments, entropy over the day (4.58 is flat, 24/7; people are $<3.8$), how regular the gaps are ($\text{CV} = \sigma / \mu$), and the busiest 5-minute stretch.
3. **Text**: known bot phrases, how much the comments repeat each other, how much the reading level varies, and AI manners.
4. **Company**: who shows up with it, and who keeps replying.
5. **A question at the end**, whether to add it to the benchmark:
   ```text
   Do you want to add this account to the ground-truth benchmark dataset? [b]ot / [h]uman / [s]kip:
   ```
   `b` or `h` saves name, category and notes in `data/benchmark_dataset.json`.

---

### 5.2 Look at a whole thread (`botid scan-page`)

Takes everybody who commented in one real thread:

```bash
# Scan 30 commenters from an active thread
python -m src.cli scan-page https://www.reddit.com/r/technology/comments/example_id/ --limit 30
```

#### You get:
A table from most suspicious to most human. You quickly see who was judged wrongly.

---

### 5.3 Run the benchmark (`botid benchmark`)

Tests all accounts with known answers:

```bash
python -m src.cli benchmark
```

```text
                           Benchmark Account Results                            
╭───────────────────────┬───────────┬──────────┬───────────┬──────────┬────────╮
│ Account               │ Category  │ Expected │ Predicted │    Score │ Status │
├───────────────────────┼───────────┼──────────┼───────────┼──────────┼────────┤
│ u/AutoModerator       │ official… │   BOT    │    BOT    │     0.95 │ ✓ PASS │
│ u/RemindMeBot         │ utility_… │   BOT    │    BOT    │     0.84 │ ✓ PASS │
│ u/tippr               │ crypto_t… │   BOT    │    BOT    │     0.87 │ ✓ PASS │
│ u/r2tg_bot            │ download… │   BOT    │    BOT    │     0.89 │ ✓ PASS │
│ u/haikusbot           │ entertai… │   BOT    │    BOT    │     0.89 │ ✓ PASS │
│ u/spez                │ admin_hu… │  HUMAN   │   HUMAN   │     0.13 │ ✓ PASS │
│ u/poem_for_your_sprog │ creative… │  HUMAN   │   HUMAN   │     0.11 │ ✓ PASS │
│ u/shittymorph         │ novelty_… │  HUMAN   │   HUMAN   │     0.11 │ ✓ PASS │
╰───────────────────────┴───────────┴──────────┴───────────┴──────────┴────────╯
```

Each run is saved in [`data/benchmark_history.json`](../../data/benchmark_history.json), so it shows when a change makes things worse.

---

## 6. How to get a better benchmark

15 accounts are far too few. The plan for 100+ (V2 took another road and used lists made by others, [docs/13](../13_Datasets_and_References.md)):

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Researcher
    participant Ext as Browser Extension
    participant CLI as botid audit
    participant DB as benchmark_dataset.json
    participant Bench as botid benchmark

    User->>Ext: Browses active subreddits (r/AskReddit, r/crypto, r/worldnews)
    Ext-->>User: Flags users with badges (e.g., 48% Amber or 82% Coral)
    User->>CLI: Runs "botid audit <username>" on interesting / borderline cases
    CLI-->>User: Displays Circadian Entropy, Template Overlap, Readability Std
    User->>DB: Approves Ground-Truth Label ([B]ot or [H]uman with category)
    User->>Bench: Runs "botid benchmark" to verify precision/recall over entire corpus
```

1. **Browse**:
   Go through busy subreddits (`r/AskReddit`, `r/cryptocurrency`, `r/worldnews`, `r/memes`) with the extension on. The interesting ones are in the middle, 30% to 70%.
2. **Look closer**:
   If a verdict seems wrong, run `botid audit <username>` and find out why.
3. **Collect a fair mix** of 5 kinds:
   * *Stratum A*: 20 Utility / Approved Bots (e.g., `RemindMeBot`, `WikiTextBot`).
   * *Stratum B*: 20 Stealth / Repost / Scam Bots (from `r/TheseFuckingAccounts`).
   * *Stratum C*: 30 Normal Casual Humans (low comment counts, natural sleep patterns).
   * *Stratum D*: 15 Human Outliers (moderators, high-karma power users, copypasta posters).
   * *Stratum E*: 15 Sparse / Cold-Start Accounts (new accounts, hidden histories).
4. **Test after every change**:
   Run `botid benchmark` and check that false alarms stay near 0.0% and that over 95.0% of the bots are found.

### Try it right now

```bash
python -m src.cli audit <username>
python -m src.cli scan-page <Reddit_Post_URL_or_ID> --limit 30
python -m src.cli benchmark
```

The first takes one account apart, the second judges 30 people of a real thread, the third runs all accounts with known answers. (Live scans need a data source that is up, and during V2 none was.)
