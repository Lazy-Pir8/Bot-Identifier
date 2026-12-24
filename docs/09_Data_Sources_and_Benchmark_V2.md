# Data Sources and Benchmark V2

Date: 2026-12-23. This covers where user history can come from, how the V2 benchmark was built, what it shows, and what it cannot show.

---

## 1. Summary

- **Live history is still blocked.** Reddit's public JSON, Arctic Shift and PullPush all failed on every try. The code now reports this instead of guessing, but it cannot fix servers it does not control.
- **Offline history works.** A copy of the Arctic Shift archive on Hugging Face has full comments, and the benchmark now runs on it.
- **The benchmark has 305 accounts:** 96 bots and 209 humans, all from the same 11 days.
- **Update, 2026-12-24:** the archive now holds full histories (116,443 comments), and the sleep rule was added. Later that day the timing signals were rebuilt. The detector finds 87.5% (84.0% with names hidden), with 0% of humans called BOT. Details in [docs/12](12_Signals_and_Weights.md), section 5. The figures below are from 2026-12-23, with 100 comments per account.
- **The detector finds 87.5% of these bots and wrongly calls 1.0% of humans BOT.** With usernames and "bot" lines hidden, it finds 61.7%.
- **One simple rule does as well as the whole detector** (section 5). This is the most important result so far.
- **These numbers cover openly automated bots from 2014.** They say nothing about bots that hide or that use language models.

---

## 2. History sources

### Live sources

| Source | Needs a key | Result on 2026-12-23 |
|---|---|---|
| Reddit public JSON | No | HTTP 403 |
| [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift) API | No | HTTP 500, "Technical difficulties" |
| PullPush API | No | No reply in 25 s |
| Reddit official API | Yes | Not tested, no key |

Arctic Shift users opened outage reports on 22 and 23 December 2026, so its failure may be temporary.

**The official API may not last.** According to an [Arctic Shift issue](https://github.com/ArthurHeitmann/arctic_shift/issues/76), which links to Reddit's [app registration page](https://developers.reddit.com/app-registration), unregistered apps lose access on 2027-01-12 and public API access ends in March 2027. We did not read Reddit's original announcement. Check it before relying on this.

### Offline sources

| Source | Comments covered | Use |
|---|---|---|
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic) | 2005-12 to 2022-08 when we listed the files | **Chosen.** Original text, IDs and timestamps |
| fddemarco/pushshift-reddit-comments | 2012-01 to 2016-02 | Rejected: the text has been altered |
| HuggingFaceGECLM/REDDIT_comments | Selected subreddits | Rejected: histories would be incomplete |

The files are sorted by time, not by user. Finding one user means reading many large files, so this suits research and not live scans.

### How the code behaves now

- Order: Reddit official API (if a key is set), Reddit JSON, Arctic Shift, PullPush, then the local archive (`data/archive.sqlite`).
- A source that fails is skipped for 120 s.
- "All sources failed" and "this user has no history" are reported as different things.
- Fewer than 5 items gives UNKNOWN.

---

## 3. Bot lists

| List | Names | Notes |
|---|---|---|
| [lanapalmer/Reddit_Bot_Classifier](https://github.com/lanapalmer/Reddit_Bot_Classifier) | 366 | Taken from the r/autowikibot bot wiki. No licence |
| [almayor/reddit-mods-dataset](https://github.com/almayor/reddit-mods-dataset) | 1,495 | Moderators picked mostly by name, so candidates only |
| Davis-3450/RedditBotList | 22 | Moderation bots |
| [eliassjogreen/Reddit-Bot-List](https://github.com/eliassjogreen/Reddit-Bot-List) | 14 | |
| V1 watchlist | | Already in the repo |

[Botrank](https://botrank.pastimes.eu/) and BotDefense also exist but were not retrieved. We did not find a usable list of hidden or malicious bots.

Merged, these give 1,864 names in `data/bot_candidates.csv`:

- `verified_bot` (96): comments were read and the account is a bot.
- `uncertain` (5): comments were read and it is unclear.
- `unverified` (1,763): **not checked. Do not use as labels.** Of the 110 listed accounts we checked, 9 were ordinary people with "bot" in their name.

---

## 4. The benchmark

`data/benchmark_v2.json`

- **Window:** 1 to 11 June 2014, 12.2 million comments, leaving out those with a deleted author. Bots and humans come from the same period and source, so neither can be used as a shortcut.
- **History:** all comments per account since 2026-12-24, before that the newest 100. Minimum 20.

| Category | Accounts | Chosen how |
|---|---|---|
| `bot_not_declared` | 75 | On a bot list, comments read. Not detected as declaring itself in its comments |
| `bot_self_declared` | 21 | Same, and it repeatedly says it is a bot (a clear disclaimer in 20% or more of its comments, or shorter wording in half) |
| `random_human` | 200 | Random accounts not on any list, sample of comments read |
| `human_with_bot_name` | 9 | On a bot list, but the comments are clearly a person's |

- **Definition:** in this benchmark, bot means automated. Humans who spam are HUMAN. The project's definition was widened later the same day to include directed human accounts ([docs/10](10_Definition_and_Dead_Internet_Plan.md)). This benchmark contains none that we know of.
- **Split:** each category is divided in half into `dev` and `test`. Tune on `dev` only.
- **Privacy:** humans are listed by a hash of their name. This is a pseudonym, not anonymity, because someone could hash known usernames and compare. Comment text stays in the local archive, which git ignores.
- **Rebuild:** `botid build-archive`. A rebuild of the first version, from scratch, gave an identical archive (18,009 comments). The full version has 116,443.

---

## 5. Results

Watchlist off, all 305 accounts. Ranges are 95% confidence intervals.

| | Normal | Blind |
|---|---|---|
| Bots found (BOT) | 87.5% (79.4 to 92.7) | 61.7% (51.6 to 70.9) |
| Bots found (BOT or SUSPECT) | 96.9% (91.2 to 98.9) | 84.0% (75.3 to 90.1) |
| Humans called BOT | 1.0% (0.3 to 3.4) | 0.0% (0.0 to 1.8) |
| Humans called BOT or SUSPECT | 3.8% (2.0 to 7.4) | 2.9% (1.3 to 6.1) |
| Got a verdict | 305 of 305 | 303 of 305 |

**Blind** hides the username and every line that mentions a bot. It matters because the lists were partly built from names and self-descriptions, and the detector uses the same clues.

Of the 9 humans with bot-like names, 2 were called BOT. None were in blind mode. The username rule is part of the cause.

### Compared with simple rules

Run `python scripts/baselines.py`. Balanced accuracy is the average of bots found and humans cleared.

| Method | Bots found | Humans flagged | Balanced accuracy |
|---|---|---|---|
| Full detector (BOT) | 87.5% | 1.0% | 93.3% |
| Full detector (BOT), blind | 61.7% | 0.0% | 80.8% |
| Username contains "bot" | 76.0% | 4.3% | 85.9% |
| 30% or more of comments start with the same 3 tokens | 87.5% | 1.0% | 93.3% |
| Same rule, blind | 85.4% | 1.0% | 92.2% |

The rule's 30% cut-off was tried on the same accounts, so its figure is slightly optimistic. Cut-offs of 20% and 50% gave 93.6% and 92.2%.

**Meaning:** on these bots, the four layers and dynamic weights add nothing over checking for repeated openings.

**Correction, same day:** this holds only on the benchmark. On the whole population, only 4 of 60 accounts flagged by the simple rule were clear bots. See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.

### V1 and V2 on the same accounts

Both versions, watchlist off. In the 5 and 1 comment rows, the newest comment is also the one visible on the page, as when the extension scans a page. V1 also received an estimated account age and karma, as its collector did.

| History given | Accounts | V1 | V2 |
|---|---|---|---|
| Up to 100 comments | 209 humans | 2 BOT, 6 SUSPECT | 2 BOT, 6 SUSPECT |
| Up to 100 comments | 96 bots | 84 BOT | 84 BOT |
| 5 comments | 209 humans | **6 BOT, 1 SUSPECT** | 0 flagged |
| 5 comments | 96 bots | 86 BOT | **66 BOT** |
| 1 comment | 209 humans | **208 BOT** | 209 UNKNOWN |
| 1 comment | 96 bots | 94 BOT | 10 BOT, 86 UNKNOWN |

- V2 is **not** more accurate than V1 on full histories. The scoring weights were not changed.
- V2 fixes a serious V1 fault: with one or two comments, V1 called almost every human a bot.
- V2 finds fewer bots with only 5 comments. Part of V1's higher figure came from the same double counting that flagged humans.

---

## 6. Limits

1. **Only easy bots.** They come from public lists and mostly post fixed templates. The result does not carry over to hidden bots or language-model bots.
2. **2014 data.** Reddit and its bots have changed since.
3. **Humans are presumed.** They were chosen at random and a few comments of each were read. A well-hidden bot could be among them.
4. **One reviewer.** Labels were checked by Claude reading samples. A second person should review them.
5. **Small groups.** 9 humans with bot-like names is too few for a rate.
6. **Precision depends on the mix.** About 31% of these accounts are bots. On real Reddit the share is probably much lower, and precision would drop with it.
7. **The test half has been seen.** Its results were printed while this was written. No scoring was changed afterwards, but a final claim needs fresh accounts.
8. **Account age, karma and posts are missing** from this archive, so the metadata layer was only partly tested.
