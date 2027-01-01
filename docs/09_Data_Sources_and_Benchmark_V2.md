# Data Sources and Benchmark V2

<samp>where do you even get the history of an account</samp>

To say if an account is a bot you need its history, like hundreds of comments and not just one. And getting that turned out to be really hard, because most of the doors are closed or closing. So this page is about where history can still be found, and how the first proper benchmark was made out of it.

Date: 2026-12-23.

> **Abstract.** Publicly accessible sources of Reddit history are surveyed, and an offline benchmark of 305 accounts (96 automated, 209 human) from eleven days of June 2014 is constructed. The detector attains a recall of 87.5% (84.0% with usernames and self-disclosures masked) without misclassifying a human. A trivial baseline, which flags accounts that begin 30% of their comments with the same three tokens, attains the same recall. The benchmark therefore covers openly automated accounts only and does not generalise to contemporary bots.

<details>
<summary><b>Contents</b></summary>

- [1. The short version](#1-the-short-version)
- [2. Where to find history](#2-where-to-find-history)
- [3. Bot lists](#3-bot-lists)
- [4. The benchmark](#4-the-benchmark)
- [5. Results](#5-results)
- [6. Limits](#6-limits)

</details>

---

## 1. The short version

So first the bad news and then the good one.

- **Live history is blocked.** Reddit's public JSON, Arctic Shift and PullPush all failed on every try. The code now reports this explicitly instead of guessing, but it can't fix servers it doesn't control.
- **Offline history works!** A copy of the Arctic Shift archive on Hugging Face retains the complete comments, and the benchmark is built upon it.
- **The benchmark has 305 accounts:** 96 bots and 209 humans, all from the same 11 days.
- **Update, 2026-12-24:** the archive now holds full histories (116,443 comments), the sleep rule was added, and later that day the timing signals were rebuilt. The detector finds 87.5% (84.0% with names hidden), with 0% of humans called BOT. Details in [docs/12](12_Signals_and_Weights.md), section 5. The figures below are from 2026-12-23, with 100 comments per account.
- **The detector finds 87.5% of these bots and wrongly calls 1.0% of humans BOT.** With usernames and "bot" lines hidden, it finds 61.7%.
- **One dumb simple rule does as well as the whole detector** (section 5), which was quite humbling.
- **External validity is limited.** All of this concerns openly automated bots from 2014, and it says nothing about bots that hide or use language models.

---

## 2. Where to find history

### Live sources

| Source | Needs a key | Result on 2026-12-23 |
|---|---|---|
| Reddit public JSON | No | HTTP 403 |
| [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift) API | No | HTTP 500, "Technical difficulties" |
| PullPush API | No | No reply in 25 s |
| Reddit official API | Yes | Not tested, no key |

So every free door was closed on the same day. Arctic Shift users opened outage reports on 22 and 23 December 2026, so it may be temporary.

**The official API may not last either.** According to an [Arctic Shift issue](https://github.com/ArthurHeitmann/arctic_shift/issues/76), which links to Reddit's [app registration page](https://developers.reddit.com/app-registration), unregistered apps lose access on 2027-01-12 and public API access ends in March 2027. Reddit's original announcement wasn't read, so check it before relying on this.

### Offline sources

| Source | Comments covered | Use |
|---|---|---|
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic) | 2005-12 to 2022-08 when the files were listed | **Chosen.** Original text, IDs and timestamps |
| fddemarco/pushshift-reddit-comments | 2012-01 to 2016-02 | Rejected: the text has been altered |
| HuggingFaceGECLM/REDDIT_comments | Selected subreddits | Rejected: histories would be incomplete |

The files are ordered chronologically and not by user. Retrieving a single account therefore requires a pass over many large files, so this is great for research and useless for live scans.

### What the code does now

- It asks in this order: Reddit's official API (if there's a key), Reddit JSON, Arctic Shift, PullPush, then the local archive (`data/archive.sqlite`).
- A source that fails is skipped for 120 s.
- "All sources failed" and "this user has no history" are two different answers now. In V1 they were indistinguishable, which is quite bad if you think about it.
- Fewer than 5 items gives UNKNOWN.

---

## 3. Bot lists

| List | Names | Notes |
|---|:---:|---|
| [lanapalmer/Reddit_Bot_Classifier](https://github.com/lanapalmer/Reddit_Bot_Classifier) | 366 | Taken from the r/autowikibot bot wiki. No licence |
| [almayor/reddit-mods-dataset](https://github.com/almayor/reddit-mods-dataset) | 1,495 | Moderators picked mostly by name, so candidates only |
| Davis-3450/RedditBotList | 22 | Moderation bots |
| [eliassjogreen/Reddit-Bot-List](https://github.com/eliassjogreen/Reddit-Bot-List) | 14 | |
| V1 watchlist | | Already in the repo |

[Botrank](https://botrank.pastimes.eu/) and BotDefense also exist but weren't retrieved. And a usable list of hidden or malicious bots, the ones I actually want, was nowhere to be found (that changed later, see docs/13).

Merged, that gives 1,864 names in `data/bot_candidates.csv`:

- `verified_bot` (96): comments were read and the account is a bot.
- `uncertain` (5): comments were read and it's unclear.
- `unverified` (1,763): **not checked. Don't use as labels.** Of the 110 listed accounts that were checked, 9 were ordinary people with "bot" in their name.

---

## 4. The benchmark

`data/benchmark_v2.json`

- **Window:** 1 to 11 June 2014, 12.2 million comments, leaving out those with a deleted author. Bots and humans come from the same days and the same source, so neither can be used as a shortcut.
- **History:** all comments per account since 2026-12-24, before that the newest 100. Minimum 20.

| Category | Accounts | Chosen how |
|---|:---:|---|
| `bot_not_declared` | 75 | On a bot list, comments read. Not detected as declaring itself in its comments |
| `bot_self_declared` | 21 | Same, and it repeatedly says it is a bot (a clear disclaimer in 20% or more of its comments, or shorter wording in half) |
| `random_human` | 200 | Random accounts not on any list, sample of comments read |
| `human_with_bot_name` | 9 | On a bot list, but the comments are clearly a person's |

- **Definition:** in this benchmark, bot means automated. Humans who spam are HUMAN. I widened the definition later the same day to include directed human accounts ([docs/10](10_Definition_and_Dead_Internet_Plan.md)). As far as I know, none of those are in here.
- **Split:** each category is cut in half, `dev` and `test`. Tune on `dev` only.
- **Privacy:** humans are listed by a hash of their name. That's a pseudonym, not anonymity, because somebody could hash known usernames and compare. The comments stay in the local archive, which git ignores.
- **Rebuild:** `botid build-archive`. Rebuilding the first version from scratch gave an identical archive (18,009 comments). The full one has 116,443.

---

## 5. Results

Watchlist off, all 305 accounts. Ranges are 95% confidence intervals.

| | Normal | Blind |
|---|:---:|:---:|
| Bots found (BOT) | 87.5% (79.4 to 92.7) | 61.7% (51.6 to 70.9) |
| Bots found (BOT or SUSPECT) | 96.9% (91.2 to 98.9) | 84.0% (75.3 to 90.1) |
| Humans called BOT | 1.0% (0.3 to 3.4) | 0.0% (0.0 to 1.8) |
| Humans called BOT or SUSPECT | 3.8% (2.0 to 7.4) | 2.9% (1.3 to 6.1) |
| Got a verdict | 305 of 305 | 303 of 305 |

**Blind** hides the username and every line that mentions a bot. This controls for circularity: the lists were partly compiled from names and self-descriptions, and the detector exploits the same cues. Without the blind test it would be cheating a little.

Of the 9 humans with bot-like names, 2 were called BOT, and none in blind mode. The username rule is partly to blame.

### Against simple rules

Run `python scripts/baselines.py`. Balanced accuracy is the average of bots found and humans cleared.

| Method | Bots found | Humans flagged | Balanced accuracy |
|---|:---:|:---:|:---:|
| Full detector (BOT) | 87.5% | 1.0% | 93.3% |
| Full detector (BOT), blind | 61.7% | 0.0% | 80.8% |
| Username contains "bot" | 76.0% | 4.3% | 85.9% |
| 30% or more of comments start with the same 3 tokens | 87.5% | 1.0% | 93.3% |
| Same rule, blind | 85.4% | 1.0% | 92.2% |

The 30% cut-off was tried on the same accounts, so its figure is slightly optimistic. Cut-offs of 20% and 50% gave 93.6% and 92.2%.

> **Interpretation:** on these bots, four layers and dynamic weights provide no incremental value over checking whether comments begin the same way. All that work, and one line does the same.

**Correction, same day:** that holds only on the benchmark. On the whole population, only 4 of 60 accounts flagged by the simple rule were clear bots. See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.

### V1 and V2 on the same accounts

Both versions, watchlist off. In the 5 and 1 comment rows, the newest comment is also the one visible on the page, as when the extension scans a page. V1 also received an estimated account age and karma, as its collector did.

| History given | Accounts | V1 | V2 |
|---|:---:|:---:|:---:|
| Up to 100 comments | 209 humans | 2 BOT, 6 SUSPECT | 2 BOT, 6 SUSPECT |
| Up to 100 comments | 96 bots | 84 BOT | 84 BOT |
| 5 comments | 209 humans | **6 BOT, 1 SUSPECT** | 0 flagged |
| 5 comments | 96 bots | 86 BOT | **66 BOT** |
| 1 comment | 209 humans | **208 BOT** | 209 UNKNOWN |
| 1 comment | 96 bots | 94 BOT | 10 BOT, 86 UNKNOWN |

So what did the new version really bring?

- V2 is **not** more accurate than V1 on full histories, since the weights were left unchanged.
- V2 fixes a really bad V1 fault: with one or two comments, V1 called almost every human a bot. Imagine browsing with that!
- V2 finds fewer bots with only 5 comments. Part of V1's higher figure is attributable to the same double counting that flagged humans.

---

## 6. Limits

1. **Only easy bots.** They come from public lists and mostly post fixed templates. The result does not generalise to hidden or language-model bots.
2. **2014 data.** Reddit and its bots have changed a lot since.
3. **Humans are presumed.** They were sampled at random and a few comments of each were read. A well-hidden bot could be sitting among them and I wouldn't know.
4. **One reviewer.** Claude checked the labels by reading samples. A second person should review them.
5. **Small groups.** 9 humans with bot-like names is too few for a rate.
6. **Precision depends on prevalence.** About 31% of these accounts are bots. On real Reddit it's probably far less, and precision would decline accordingly.
7. **The test half has been seen.** Its results were printed while this was written. No scoring was modified afterwards, but a final claim requires fresh accounts.
8. **Account age, karma and posts are missing** from this archive, so the metadata layer was only partly tested.

---

<sub>← [V1 Audit and V2 Research Diary](08_V1_Audit_and_V2_Research_Log.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [What Is a Bot, Really? Definition and Dead Internet Plan](10_Definition_and_Dead_Internet_Plan.md) →</sub>
