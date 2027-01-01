# 07: My Own Account Was a Bot

<img src="images/07.svg" alt="when my own account was a bot" width="100%">

> **V1 document.** Kept as a record of the V1 design. **The 100% figures below are not valid:** the watchlist already contained every benchmark account. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

V1 gave **my own account** 55–60%. Me! That's how this round of fixes (Phase 5) began. The sleeper check was wrong, normal usernames were punished, and it was time to look better at groups of accounts too. This page tells what was broken and how it was changed.

---

## 1. What went wrong

Real people with a name that Reddit had suggested (e.g. `Adjective-Noun-1234`) and normal habits got scores of 55% to 60%. Only SUSPECT, not BOT, but still far too high for a human.

It wasn't one bug, it was four, each making the next one worse:
1. **A silence that never was.** The collector gets only the latest comments (e.g. 25 to 100, over 20–30 days). The code took the oldest of *those* as the first comment ever. With an account made 2 years ago, that looks like a sleeper silent for 700 days.
2. **Punished for a lazy username.** Sign up with Google, Apple or your phone and Reddit gives you a name like `^[A-Za-z]+[_-][A-Za-z]+[_-]?\d{3,5}$`. Many people never bother to change it, like me. V1 gave that 0.85 for bot.
3. **Punished for being awake.** Commenting at different hours over the 24-hour day raised the score, even with a normal night's sleep.
4. **Punished for writing well.** With metadata at ~0.48, V1 decided this must be an AI hiding behind good grammar. It cut the weight of the text to 0.08, pushed up the others, and there you are at 55%–60%.

Phase 5 set out to fix all four, bring real people under 15%, and get better at finding groups that work together.

---

## 2. How it added up

Step by step:

```
[Default Reddit Handle] (0.85) + [Truncation Sleeper Gap] (0.86)
                       │
                       ▼
            [Layer 1 S_meta ≈ 0.48]
                       │
  [Normal Human Browsing: Entropy S_temp ≈ 0.45]
                       │
                       ▼
       [non_ling_max >= 0.50 Threshold Met]
                       │
                       ▼
       [Linguistic Decoupling Slashes w_ling to 0.08]
   [Human Conversational Voice Ignored in Final Score]
                       │
                       ▼
       [Final Score: 53.1% - 60.0% (False SUSPECT)]
```

### The silence that never was

The old code in `metadata_extractor.py`:

```python
# Flawed calculation:
if profile.recent_comments:
    first_comment_ts = min(c["created_utc"] for c in profile.recent_comments)
    dormancy_days = (first_comment_ts - profile.created_utc) / 86400
```

Sources only return the latest page (typically 25 to 100 comments), so `min(c["created_utc"])` is where the page ends, not where the person began. Somebody with a 3-year-old account who comments once a week could have a `min(created_utc)` only 30 days old, and V1 saw 1,065 days of silence that never happened.

Besides, being quiet isn't strange. Lots of people make an account just to read and first comment months or years later. What is strange is silence and then **suddenly posting like mad, or the same template everywhere**.

---

## 3. Layer 1: sleepers and usernames, done better

### Don't mistake the end of the page for the beginning

First a check whether the account is simply established:

```python
has_established_history = (
    len(comments) >= 20
    or profile.comment_karma > 150
    or profile.link_karma > 150
)
```

With over 150 karma, or 20+ comments fetched, the oldest comment is only the end of the page. Silence then counts only if there's a gap of over 90 days **inside the comments that were actually read**.

### Silence only counts with a wild comeback

For accounts with really little karma and few comments, the question is how fast they came back:

$$\text{Activation Rate} = \frac{\text{Comment Count}}{\max\left(\frac{\text{Now} - \text{First Comment TS}}{86400}, 0.5\right)}$$

- **Like mad ($\ge 8.0\text{ comments/day}$):** probably bought or switched on for spam. Up to `0.80`.
- **Fairly busy ($3.0 - 7.9\text{ comments/day}$):** a small hint (`0.30`).
- **Relaxed ($< 3.0\text{ comments/day}$):** just a person who took a break. `0.05` or `0.00`.

### Usernames

| Pattern | Previous Score | New Score | Rationale |
| :--- | :---: | :---: | :--- |
| **Explicit Bot Name** (`(?i)(^bot\|bot$\|automod)`) | `0.95` | `0.95` | Deterministic self-identification. |
| **Default Reddit Handle** (`Adjective-Noun-1234`) | `0.85` | `0.20` | Millions of OAuth and mobile humans keep default handles. Mild prior only. |
| **Throwaway / Burner** (`throwaway\d*`, `burner\d*`) | `0.50` | `0.35` | Temporary human or bot burner account. |
| **Custom Chosen Handle** | `0.00` | `0.00` | Strong organic human signal. Triggers custom username bonus. |

---

## 4. Layer 2: sleep, and being curious

### Everybody sleeps

People sleep 6 to 9 hours in 24. Servers don't.

So look at the 24 hours as a circle, across midnight, for a quiet stretch:

```python
# Measure maximum consecutive inactive hours across circular midnight
if max_sleep_window >= 6 and detail.sample_size >= 8:
    detail.circadian_score = min(detail.circadian_score * 0.35, 0.25)
    detail.notes.append(
        f"Biological sleep window confirmed: {max_sleep_window}h continuous rest trough detected"
    )
```

A rest of 6+ hours lowers `circadian_score` by 65%. Being awake at odd hours is fine as long as you sleep at some point.

### Curious people aren't crawlers

A normal person hangs around in 5 to 10 subreddits: games, tech, news, some hobby.

So now time matters:
- Only single comments in $\ge 10$ subreddits in under 48 hours ($\text{span\_hours} < 48$) look odd.
- Many places over weeks or months is just a curious human (`randomness_score = 0.0`).

---

## 5. Layer 4: finding groups that work together

One account can look fine while the group doesn't. Three new checks, which don't need years of data in the local database:

### 1. The same links everywhere

Bots love to spread links, affiliate codes and redirects:

```python
SUSPICIOUS_SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.me", "discord.gg", "goo.gl", "is.gd",
    "buff.ly", "ow.ly", "linktr.ee", "cutt.ly", "shorturl.at", "rebrand.ly"
}
```

- All links in comments and posts are collected.
- Link shorteners, or the same website pushed in several subreddits, raise `syndication_score` ($\ge 0.75$).

### 2. Arriving together

Groups of bots turn up in a thread within seconds of each other to make it look like everybody agrees:

$$\text{Swarm Event} = \left\{ (c_1, c_2) \mid \text{submission}(c_1) = \text{submission}(c_2) \land |t_1 - t_2| < 90\text{s} \land \text{author}(c_1) \neq \text{author}(c_2) \right\}$$

- If the same accounts keep doing that within 90 seconds, `swarming_score` goes up.

### 3. Patting each other on the back

Account A replies to B, B replies to A, thread after thread, "so true!". Layer 4 looks for such pairs.

### How layer 4 adds up

$$\text{Score}_{\text{network}} = 0.25 S_{\text{cooccur}} + 0.20 S_{\text{reply}} + 0.20 S_{\text{bot\_assoc}} + 0.20 S_{\text{syndication}} + 0.15 \max(S_{\text{swarm}}, S_{\text{reciprocal}})$$

---

## 6. A shield for humans

### Slower to distrust good writing

The rule against nicely writing AIs was a good idea that fired too easily: any other layer at `0.50` was enough, and then real human writing got ignored.

Now it needs both:
1. `non_ling_max >= 0.70`
2. At least one strong sign of a machine (24/7 without sleep, inhuman bursts, or spreading links).

### The Organic Human Shield

And when somebody clearly behaves like a human, the score gets a ceiling:

```python
is_organic_human = (
    linguistic_detail.final_score <= 0.20
    and linguistic_detail.phrase_score == 0.0
    and linguistic_detail.template_score < 0.35
    and temporal_detail.shift_pattern_score == 0.0
    and temporal_detail.burst_score < 0.60
    and meta_detail.username_score < 0.80
    and network_detail.syndication_score < 0.60
)

if is_organic_human and boost_factor == 0.0:
    bot_score = min(bot_score, 0.20)
```

The idea: real people can't end up as BOT, while bots with templates, disclaimers, bursts or 24/7 activity don't get the shield. (It was too generous. The audit in docs/08 found that it ignores regular timing, subreddit hopping and karma farming.)

---

## 7. Before and after

### A real person with a suggested username

| Metric | Prior Implementation (Phase 4) | Calibrated Implementation (Phase 5) |
| :--- | :---: | :---: |
| **Username Score** | `0.85` (Auto-generated penalty) | `0.20` (Neutral-weak prior) |
| **Dormancy Score** | `0.86` (700d truncation artifact) | `0.00` (Truncation guard active) |
| **Metadata Score ($S_{\text{meta}}$)** | `0.453` | `0.062` |
| **Temporal Score ($S_{\text{temporal}}$)** | `0.206` | `0.044` (Sleep window confirmed) |
| **Linguistic Score ($S_{\text{ling}}$)** | `0.095` | `0.095` (Natural voice recognized) |
| **Linguistic Decoupling** | Triggered (Weight cut to 0.08) | Not Triggered (Normal weighting) |
| **Organic Shield** | Inactive | Active |
| **Final Bot Score** | **53.1% – 60.0% (SUSPECT)** | **6.9% (HUMAN)** |

### The benchmark (not valid, see the top of the page)

All 15 accounts (`python -m src.benchmark`):

| Ground-Truth Account | Category | Expected | Predicted | Score | Outcome |
| :--- | :--- | :---: | :---: | :---: | :---: |
| u/AutoModerator | Official Moderation Bot | BOT | BOT | 0.98 | Pass |
| u/RemindMeBot | Summon Utility Bot | BOT | BOT | 0.95 | Pass |
| u/tippr | Crypto Tipping Bot | BOT | BOT | 0.90 | Pass |
| u/r2tg_bot | Video Downloader Bridge | BOT | BOT | 0.92 | Pass |
| u/haikusbot | Entertainment Haiku Bot | BOT | BOT | 0.90 | Pass |
| u/WikiTextBot | Wikipedia Scraper Bot | BOT | BOT | 0.88 | Pass |
| u/sneakpeekbot | Subreddit Preview Bot | BOT | BOT | 0.88 | Pass |
| u/auddbot | Audio Recognition Bot | BOT | BOT | 0.92 | Pass |
| u/alphabet_order_bot | Alphabetical Order Bot | BOT | BOT | 0.89 | Pass |
| u/converter-bot | Unit Conversion Bot | BOT | BOT | 0.88 | Pass |
| u/spez | Reddit Admin / Founder | HUMAN | HUMAN | 0.08 | Pass |
| u/kn0thing | Reddit Co-founder | HUMAN | HUMAN | 0.08 | Pass |
| u/poem_for_your_sprog | Creative Novelty Account | HUMAN | HUMAN | 0.10 | Pass |
| u/shittymorph | Pop-Culture Novelty Account | HUMAN | HUMAN | 0.12 | Pass |
| u/GovSchwarzenegger | Verified Celebrity User | HUMAN | HUMAN | 0.06 | Pass |

- **Accuracy:** 100.0%
- **Precision:** 100.0%
- **Recall:** 100.0%
- **Specificity:** 100.0%
- **False Positive Rate:** 0.0%

