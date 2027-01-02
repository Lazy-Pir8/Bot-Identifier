# Research Evidence

<samp>what did others find before me</samp>

If this becomes a real research paper one day, then everything a paper needs has to be somewhere. So it's collected here from the beginning: datasets, experiments, earlier studies, news about the platform, and the gaps I know about.

Started 2026-12-23.

> **Abstract.** This document collects the evidence required for a scholarly publication: datasets, experiments, related work, platform events and anticipated objections by reviewers. For each source the depth of verification is stated, since citing from summaries is a common origin of error.

**How far was each source checked?** It says so every time, because citing something from a summary is how wrong facts spread:

- **Full text:** the relevant parts were read.
- **Abstract:** only the abstract was read.
- **Record:** only confirmed that it exists, its authors and its DOI.
- **News summary:** only search summaries were seen, not the article.

<details>
<summary><b>Contents</b></summary>

- [1. Where each part of the paper is recorded](#1-where-each-part-of-the-paper-is-recorded)
- [2. Datasets](#2-datasets)
- [3. Experiments](#3-experiments)
- [4. Earlier studies](#4-earlier-studies)
- [5. Platform news and events](#5-platform-news-and-events)
- [6. Points a reviewer will raise](#6-points-a-reviewer-will-raise)

</details>

---

## 1. Where each part of the paper is recorded

| Part | Where |
|---|---|
| Questions and definition of a bot | [docs/10](10_Definition_and_Dead_Internet_Plan.md), sections 1, 2 and 6 |
| Detector design (V1) | docs 00 to 07 |
| Faults found and fixed | [docs/08](08_V1_Audit_and_V2_Research_Log.md) |
| Benchmark, results, limits | [docs/09](09_Data_Sources_and_Benchmark_V2.md) |
| Signals and weights | [docs/12](12_Signals_and_Weights.md) |
| Population measurements | docs/10, section 4 |
| Data, literature, news | This file |
| Order of events and decisions | docs/08, section 7 |

---

## 2. Datasets

**The full reference list, with versions and licences, is in [docs/13](13_Datasets_and_References.md).**

### Used

| Dataset | What was used | Licence | Notes |
|---|---|---|---|
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic), version `da567f94` seen 2026-12-23 | 28 comment files, 1 to 11 June 2014 | "other" | 14,000,000 comments. 1,772,302 have a deleted author, leaving 12,227,698 |
| [lanapalmer/Reddit_Bot_Classifier](https://github.com/lanapalmer/Reddit_Bot_Classifier) | 366 bot names | None given | Names only |
| [almayor/reddit-mods-dataset](https://github.com/almayor/reddit-mods-dataset) | 1,495 names | "other" | Picked mostly by name. Not proof |
| Davis-3450/RedditBotList | 22 names | Not checked | |
| [eliassjogreen/Reddit-Bot-List](https://github.com/eliassjogreen/Reddit-Bot-List) | 14 names | Not checked | |
| [ALCC01/reddit-suspicious-accounts](https://github.com/ALCC01/reddit-suspicious-accounts) | 940 accounts, 6,711 comments, 10,110 posts | CC0, "where applicable" | Reddit's 2018 list. Reddit *suspected* a link to the Internet Research Agency |

### Found, not used yet

| Dataset | Why it matters | Caution |
|---|---|---|
| [Arctic Shift monthly downloads](https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md) | Every month up to November 2026, comments and posts. Covers the ChatGPT era | 72.1 GB for November 2026, 58.7 GB for April 2024. Torrents. Not downloaded yet |
| [BotSim-24](https://github.com/QQQQQQBY/BotSim) | 1,907 human Reddit accounts and 1,000 language-model bots, June 2023 to June 2024 | The bots are **simulated**. They never ran on Reddit. Downloaded and used since 2026-12-24 (E27) |
| 114 human accounts in Reddit_Bot_Classifier | Labelled by hand. Used since 2026-12-24 (E24) | Mostly 2020, so a different period from the bots |
| Botrank, BotDefense | More bot names | Not retrieved |

### Made by this project

| File | Content |
|---|---|
| `data/benchmark_v2.json` | 305 labelled accounts |
| `data/bot_candidates.csv` | 1,864 names with check status |
| `data/review_simple_rule.csv` | Claude's labels for 60 random flagged accounts, by hash |
| `data/review_identical_rule.csv` | Claude's labels for the 23 accounts in E12, by hash |
| `data/review_never_sleeps.csv` | Claude's labels for the 102 accounts in E14 and E16, by hash |
| `data/review_sleep_blind.csv` | Claude's labels for 154 accounts in E17, made with names hidden, by hash |
| `data/review_fast_posters.csv` | Claude's labels for 78 accounts in E20, made with names hidden, by hash |
| `data/review_listed_bots.csv` | Claude's check of 46 listed bots that the detector missed, by hash |
| [Palmer, Reddit_Bot_Classifier](https://github.com/lanapalmer/Reddit_Bot_Classifier) | Comments of 366 listed bots and 114 people. Not copied here |
| `data/label_check_answers.csv` | The model's labels for the 50 accounts in docs/14, by hash |
| `data/benchmark_history.json` | Every recorded benchmark run |

---

## 3. Experiments

Every single one, good or bad. Selective reporting of successes would be the easiest way to fool a reader, and myself too.

| No. | Experiment | Main result | Reproduce |
|---|---|---|---|
| E1 | V1 benchmark check | The 100% claim was invalid: the watchlist held every answer | docs/08 |
| E2 | Detector on 305 accounts, 100 comments each | 84 of 96 bots found, 2 of 209 humans called BOT | `botid benchmark` |
| E3 | Same, names and "bot" lines hidden | 58 of 94 bots found, 0 of 209 humans called BOT | `botid benchmark --blind` |
| E4 | Simple rules on the same accounts | "Same opening" rule: 84 of 96 found, 2 of 209 wrong | `python scripts/baselines.py` |
| E5 | V1 against V2 by history length | V1 called 208 of 209 humans BOT from 1 comment | Not scripted in the repo. Needs the V1 code |
| E6 | Known bots in the population | 0.85% of comments, 0.41% of replies | `python scripts/population_2014.py` |
| E7 | Simple rule on the population | 2,470 flagged. Of 60 checked: 4 bots, 54 humans, 2 unclear | Same script |
| E8 | Detector on influence accounts | 6 of 225 flagged | `python scripts/influence_accounts.py` |
| E9 | Subreddit variety by group | Median 1 for automated bots, 6 for humans, 6 for influence accounts | `python scripts/variety.py` |
| E10 | AI-like writing forced on 209 humans | BOT verdicts rose from 2 to 9 | `python scripts/ai_writing_stress.py tone` |
| E11 | Each signal alone, dev half | Templates 0.86 AUC, no rest gap 0.76, generic comments 0.12 | `python scripts/signal_strength.py` |
| E12 | Identical comments, 20+ on 7+ days | 23 accounts: 17 bots, 5 people who erased, 1 unclear | `python scripts/identical_comments.py` |
| E13 | Judging accounts from replies alone | 25 of 30 open bots are called "bot" by others, against 3 of 104 humans. Fails on hidden bots | `python scripts/context_only.py` |
| E14 | Time without a 5-hour pause | 72+ hours: 24 of 49 bots, 0 of 105 humans, 74 accounts overall | `python scripts/never_sleeps.py` |
| E15 | Four hidden bots | Detector says SUSPECT 0.41 for all four | `python scripts/hidden_bots.py` |
| E16 | Versions of the sleep rule, and hard rules together | 48 hours with a 5-hour pause flags 15 likely people, with a 3-hour pause none. Hard rules find 45 of 96 bots, 0 of 209 humans | `python scripts/hard_rules.py` |
| E17 | Best fit for the sleep rule, 11 break lengths | 48 h / 3 h break or 96 h / 5 h break: 68 of 141 bots, 0 likely people. Nothing under 36 hours is safe | `python scripts/fit_sleep_rule.py` |
| E18 | Detector on full histories, with the sleep rule | 87 of 96 bots, 2 of 209 humans wrong. Names hidden: 70 of 94, 0 of 209 | `botid benchmark`, `--blind` |
| E19 | Telling moderators from removal bots | 77 of 80 other accounts write 5+ different ordinary comments, against 3 of 12 known bots | `python scripts/moderators.py` |
| E20 | Burst gradient over eight windows | Most of the fastest accounts are people: 70 of 78 reviewed | `python scripts/fast_posters.py` |
| E21 | Detector with the new sleep and burst signals | 75 of 96 bots, 0 of 209 humans wrong. Names hidden: 70 of 94, 0 of 209 | `botid benchmark`, `--blind` |
| E22 | Same, with a softer burst and names as a small signal | 74 of 96 bots, 0 of 209 humans wrong. Names hidden: 70 of 94, 0 of 209 | `botid benchmark`, `--blind` |
| E23 | Accounts labelled by others, June 2014 after the fitting window | Experts wrong: 0 of 120. New listed bots found: 13 of 23 | `python scripts/outside_labels.py` |
| E24 | Palmer dataset, 2020 | People wrong: 0 of 109. Bots found: 194 of 315 | `python scripts/palmer_test.py` |
| E25 | Nine behaviours on known bots and people | Resemblance between comments is best: AUC 0.985 and 0.938 | `python scripts/known_behaviour.py` |
| E26 | Sleep rule on the full month, 360,432 accounts | The 48 and 96 hour limits flag 1 likely person. 66 and 192 flag none, and 58 bots | `python scripts/sleep_full_month.py` |
| E27 | Detector on five sets labelled by others, with resemblance in the code | Simple bots: 88 of 106 and 203 of 315. **Modern bots: 0 of 426 and 0 of 202** | `python scripts/all_sets.py` |
| E28 | Detector on the hardest labels of this project | Bots 56 of 64. Likely people wrong: 2 of 231 | `python scripts/own_labels.py` |
| E29 | Sleep limits, bots gained against people flagged | 48 and 96 hours: 77 bots, 1 likely person. 66 and 192: 58 and 0 | `python scripts/sleep_full_month.py` |
| E30 | Even comment length among 34,752 random accounts | 95 meet the rule, about 47 of them ordinary people (1.4 in 1,000) | `python scripts/even_length.py` |
| E31 | Detector with even length | BotBouncer 2026: 123 of 429 bots, 0 of 458 people. BotSim-24: 0 of 563 bots | `python scripts/all_sets.py`, `--few` |
| E32 | 23 writing habits on modern and older sets | Best on both modern sets: rarely saying "I" (AUC 0.12 and 0.26, people do it more) and agreeing more than disagreeing (0.76 and 0.60) | `python scripts/writing_habits.py` |
| E33 | Cost of the agreeing signal | 39 of 46,343 random accounts | `python scripts/agreeable.py` |
| E34 | Detector with the agreeing signal | Modern bots: 413 of 992. People wrong: 29 of 1,355 | `python scripts/all_sets.py`, `--few` |
| E35 | Same-comment rule as the detector applies it | 17 of 17 bots, 1 of 5 people who erased | `python scripts/identical_comments.py measure` |
| E36 | 3,473 words, word pairs and symbols, bots against people | 230 point to people, 5 to bots, in both modern sets | `python scripts/word_analysis.py` |
| E37 | Score of seven groups of human words | A person scores above a bot in 76 to 100% of pairs, 90 to 92% in the set not used to choose the words | `python scripts/word_analysis.py score` |
| E38 | Cost of the agreeing rule with that protection | 14 of 46,343 random accounts, 256 without it | `python scripts/agreeable.py` |
| E39 | Detector with human words | Modern bots: 521 of 992. People wrong: 29 of 1,355 | `python scripts/all_sets.py`, `--few` |
| E40 | 18 conversation habits, threads of June 2014, 117 bots and 531 people | People answer 31% of the replies they get, the median bot 0%. AUC 0.11 | `python scripts/conversations.py 2014 FOLDER` |
| E41 | Habits from own comments only | Never answers a person: 99 of 429 banned accounts, 1 of 458 people | `python scripts/own_habits.py` |
| E42 | Detector with "never answers anyone" | Modern bots: 605 of 992. People wrong: 38 of 1,355 | `python scripts/all_sets.py`, `--few` |
| E43 | First day of October 2025, preliminary | Banned accounts answer 29% of replies, people 34%. 30 and 36 accounts | `python scripts/conversations.py stream FOLDER` |
| E44 | The rule on random accounts of that day | 28 of 2,097, of which 15 are players of one game | `python scripts/never_answers.py FOLDER --read` |
| E45 | Replies as support, 2014 | 103 of 117 bots, from 97. People: 0 of 531 | `python scripts/conversations.py 2014 FOLDER`, `reply_support` |
| E46 | Messages that games post in people's names | 13 texts from 8+ sampled accounts in at most 3 subreddits, 11 in use | `python scripts/platform_messages.py FOLDER` |
| E47 | Accounts reported to BotBouncer, October to December 2025 | 180,842, of which 163,992 banned | `python scripts/bouncer_list.py 2025-10 2025-11 2025-12` |
| E48 | Detector on newly named banned accounts, 1 to 4 October 2025, preliminary | BOT: 8.9% of 2,392 banned, 1.8% of 4,000 random | `python scripts/month_signals.py FOLDER 10 look` |
| E49 | All signals together on the same accounts | AUC 0.79. 21% found at 2% of random accounts. Conversations are the best group | `python scripts/banned_signals.py FILE` |
| E50 | How surely humans can be recognised, preliminary | The detector calls 85.4% of banned accounts HUMAN. Among the 25% of random accounts that look most human, 5.9% of banned slip in | `python scripts/sure_humans.py FILE` |
| E51 | Variety as a sign of a human, preliminary | 3+ subreddits and 95%+ different messages: 53.4% of banned, 72.3% of random. Low resemblance and answering people: 4.3% and 15.9% | `python scripts/human_rules.py FOLDER` |
| E52 | Three answers of the detector | HUMAN: 3.7% of 2,727 banned, 13.7% of 4,000 random (1 to 9 October 2025). 2014: 0 of 117 bots, 151 of 531 people | `python scripts/check_labels.py month FILE`, `python scripts/check_labels.py 2014 FOLDER` |
| E53 | My own lab bots, Claude Opus 5.6, first try | BOT: 8, 4 and 0 of 8 accounts at three levels. Length spread separates all levels from the real accounts | `python scripts/own_bots.py compare` |
| E54 | How banned accounts write, preliminary | Median comment 36 characters, random accounts 78. Under 40 characters: AUC 0.66 / 0.69 | `python scripts/own_bots_check.py FOLDER` |
| E55 | Bot lab, detector on 104 bots of two models | BOT: Gemini 38 of 40, plain Claude 8 of 8, other Claude 3 of 56 | `python scripts/lab_results.py` |
| E56 | Even length for short comments | Banned 5.9% to 11.8% of 4,910, random 0.6% to 1.0% of 4,905 | `python scripts/even_short.py FOLDER` |
| E57 | All habits together on lab bots | Kinds and places never seen: 64 of 64 Claude bots at about 1% of random accounts. Banned: 3% | `python scripts/lab_models.py`, `python scripts/lab_checks.py FOLDER` |
| E58 | The same from one model to the other | Claude to Gemini 15 of 40, Gemini to Claude 13 of 64. Formatting does not explain E57 | `python scripts/lab_robust.py FOLDER` |
| E59 | Plain style | Half B: 3.8% of 1,534 banned, 0.8% of 1,451 random, beyond even length | `python scripts/plain_rule.py FOLDER` |
| E60 | Closeness to the answered comment | Rephrasing bots 0.33, real accounts 0.08. Banned against random: AUC 0.51 / 0.50 | `python scripts/lab_context.py`, `python scripts/close_to_parent.py FOLDER` |
| E61 | Detector after both rules, 1 to 14 October 2025 | BOT: 17.8% of 2,843 banned, 1.9% of 4,000 random | `python scripts/check_labels.py month FILE` |
| E62 | Banned accounts with short comments | Median under 40 characters: 54% of 10,699 banned, 22% of 25,349 random | `python scripts/short_accounts.py build FOLDER` |
| E63 | Speed as a sign, short accounts | Gaps under 60 seconds: AUC 0.70 / 0.68, within the same subreddits 0.62 | `python scripts/short_accounts.py look` |
| E64 | Learned model and text rules, half B | Banned 34.5% of 5,339, random 2.5% of 12,486. Rules alone 14.2% and 1.9% | `python scripts/train_trees.py final` |
| E65 | Whole detector with the learned model, half B | BOT: 32.1% of 1,500 banned, 2.9% of 1,972 random | `python scripts/check_labels.py month FILE` |
| E66 | Learned model on accounts that came later | 43.3% of 282 banned, 1.3% of 223 random | `python scripts/later_accounts.py FOLDER` |
| E67 | Does more data help? | At 2% of random accounts: 23.5%, 32.3%, 37.1%, 39.9% with 159, 533, 1,599, 5,332 banned accounts | `python scripts/train_trees.py study` |
| E68 | Do own bots help? | Kinds never seen: Claude 4 to 31 of 64, Gemini 16 to 23 of 40. Banned 30.1% to 31.6% | `python scripts/train_trees.py study` |
| E69 | Unfairness by language | Old text rules flag 6.1% of random accounts in other languages, 1.5% in English. Learned model 0.9% both | `python scripts/train_trees.py study` |

**Negative results worth reporting:** E1, E4, E7, E8, E9, E11, E58, E60, and the hidden bots in E13 and E15. I'm keeping these on purpose. An idea that didn't work is still something learned, and omitting it would constitute publication bias.

---

## 4. Earlier studies

| Study | What it says | Why it matters here | Checked |
|---|---|---|---|
| La Cava, Aiello, Tagarelli (2025), [Machines in the Crowd?](https://arxiv.org/abs/2510.07226) | See below | Closest study to my second question | Full text, in part |
| Im et al. (2019), [Still out there](https://arxiv.org/abs/1901.11162) | Russian trolls on Twitter "are not merely software-controlled bots". Trolls were told apart with 78.5% precision, AUC 98.9% | Supports treating them as a separate kind, and shows they can be detected | Abstract |
| Crothers, Japkowicz, Viktor (2019), [Towards Ethical Content-Based Detection](https://arxiv.org/abs/1908.11030) | Uses Reddit's 2018 list. Text models wrongly flag more English written by native Russian speakers | Warning about bias against non-native writers | Abstract, parts of text |
| Li, Kang, De Bie (2026), [Current Data and Evaluation Practice](https://arxiv.org/abs/2612.16595) | No existing dataset meets their four criteria for testing detection of language-model bots from text. Single posts are often too short for AI-text detectors | Very recent. Read in full before designing the next test | Abstract |
| Qiao et al. (2024), [BotSim](https://arxiv.org/abs/2412.13420) | Older detection methods do worse on language-model bots | Possible test set | Abstract, parts of text |
| Feng et al. (2024), [What Does the Bot Say?](https://arxiv.org/abs/2402.00371) | Language models help detection, but also cut detector performance by up to 29.6% when used to evade | Limits of any detector | Abstract |
| Ng, Carley (2025), [Are LLM-Powered Social Media Bots Realistic?](https://arxiv.org/abs/2508.00998) | Simulated bots differ from real bots and humans | Caution about BotSim-24 | Abstract |
| Muzumdar et al. (2025), [The Dead Internet Theory: A Survey](https://arxiv.org/abs/2502.00007) | Reviews the origin and claims of the theory | Background | Abstract |
| Sun, Gaskin, Blagojevic, Tsvetkova (2026), [Mapping the Reddit Bot Ecosystem](https://arxiv.org/abs/2607.23941) | Sorts 3,389 Reddit bots into 18 types by their activity | Closest study of openly known Reddit bots. Read in full | In part |
| Katyal (2026), [Account-History Features](https://arxiv.org/abs/2606.26127) | On 2,432 Twitter accounts, account details beat text (AUC 0.977 against 0.830), and rewriting text with a language model does not hurt them | Suggests that account details may find modern bots where text cannot | Abstract |
| Baumgartner et al. (2020), [The Pushshift Reddit Dataset](https://arxiv.org/abs/2001.08435) | Describes a widely used Reddit archive | Cite for archive background | Abstract |
| Rauchfleisch, Kaiser (2020), [False positive problem of automatic bot detection](https://doi.org/10.1371/journal.pone.0241045) | Title matches result E7 here | Read next | Record |
| Pacheco et al. (2021), [Uncovering Coordinated Networks](https://doi.org/10.1609/icwsm.v15i1.18075) | Methods for finding coordinated accounts | Read before designing swarm detection | Record |
| Hurtado, Ray, Marculescu (2019), [Bot Detection in Reddit Political Discussion](https://doi.org/10.1145/3313294.3313386) | Same platform and topic | Read next | Record |
| Ferrara et al. (2016), [The rise of social bots](https://doi.org/10.1145/2818717) | Common reference | Compare definitions | Record |
| Cresci (2020), [A decade of social bot detection](https://doi.org/10.1145/3409116) | Overview of the field | Compare definitions | Record |
| Reagle (2023), [Even pseudonyms and throwaways delete their Reddit posts](https://doi.org/10.5210/fm.v28i6.13193) | About half of posts in three advice subreddits are deleted by their authors | Erasing is normal human behaviour. Read in full, since the figures seen did not all match | Search summary |
| Minaei, Mondal, Kate, [Empirical Understanding of Deletion Privacy](https://arxiv.org/abs/2008.11317) | 82% of 191 people had deleted posts. Main reason: no longer relevant | Reasons for erasing, though not about Reddit | Full text, in part |
| Torres-Lugo et al. (2022), [Manipulating Twitter Through Deletions](https://arxiv.org/abs/2203.13893) | Studied over a billion deletions by 11 million accounts, and found abuse | Bots can erase to hide | Abstract |

### The 51-subreddit study in detail

This is the closest thing to my dead internet question that anybody has done, so it deserves a closer look.

- **Data:** 38,074,021 comments and 4,073,586 submissions, 2022 to 2024, from 51 popular subreddits (totals from a search summary).
- **Method:** a statistical detector of machine-made text, set to be careful. It works better on longer text.
- **Amount:** the monthly average peaked at about 2%, and the highest values reached 3%. Some communities reached up to 9% in some months.
- **By community:** `askscience` peaked at 6.33% (July 2023), `malefashionadvice` at 7.69% (July 2023), `teenagers` at 8.46%, `funny` at 3.13% (May 2023), `politics` at no more than 1.28% (September 2023).
- **Who:** about 2% of active users produced all of it.
- **Engagement:** similar to human text, and sometimes higher.
- **How mine is different:** the unit of measurement. They measure AI-written *text*, not bots. A person who pastes AI text counts, and a template bot may not. They also don't measure humans replying to humans.

---

## 5. Platform news and events

| Date | Event | Source | Checked |
|---|---|---|---|
| 2018-04 | Reddit published 944 suspected influence accounts | [TechCrunch](https://techcrunch.com/2018/04/11/reddit-bans-944-accounts-linked-to-russian-internet-research-agency) | News summary, plus the dataset itself |
| 2022-11 | ChatGPT released | General knowledge | Not checked |
| 2023-04 | Reddit announced it would charge for its API | [Fortune](https://fortune.com/2023/04/19/reddit-charge-api-access-ceo-steve-huffman-artificial-intelligence-chatgpt) | News summary |
| 2023-05 | Reddit cut off Pushshift, the main research archive | [Forum post](https://reddit.rtrace.io/r/RedditAPIAdvocacy/comments/13esznz/reddit_has_cut_off_historical_data_access_help_us/jmccyzn/?context=3) | News summary, secondary source |
| 2023-07-01 | Paid API access began | [TechTarget](https://www.techtarget.com/whatis/feature/Reddit-pricing-API-charge-explained) | News summary |
| 2024-11 to 2025-03 | University of Zurich researchers secretly ran AI accounts in r/changemyview, posting over 1,700 comments. The results were not published | [404 Media](https://www.404media.co/researchers-secretly-ran-a-massive-unauthorized-ai-persuasion-experiment-on-reddit-users/), [The Register](https://www.theregister.com/2025/04/29/swiss_boffins_admit_to_secretly) | News summary |
| 2026-03-25 | Reddit announced human checks for suspected bots and an [App] label for approved ones. It said it removes about 100,000 accounts a day | [TechCrunch](https://techcrunch.com/2026/03/25/reddit-bots-new-human-verification-requirements), [Engadget](https://www.engadget.com/social-media/reddit-will-prompt-some-accounts-to-verify-humanness-in-latest-bot-crackdown-161000181.html) | News summary |
| 2026-12-22 to 23 | Arctic Shift live search outage. Its monthly downloads are separate. All keyless sources failed | docs/09 | Tested here |
| 2027-01 to 03 | Public Reddit API access reported to end | [Arctic Shift issue](https://github.com/ArthurHeitmann/arctic_shift/issues/76) | Not confirmed with Reddit |
| 2025-06 to 2026-12 | Hidden profiles, the Internet Archive limited, comment numbers out of order, Arctic Shift stopped on 2026-12-17 | [docs/19](19_Open_Archives_and_Why_They_Matter.md), sections 2 and 3 | See there |

The Zurich accounts would be real language-model bots on real Reddit, which is super rare to have. A full list of them was nowhere to be found when this was written. Comments of 33 such accounts were published later and serve as a test set only ([docs/13](13_Datasets_and_References.md), section 2).

---

## 6. Points a reviewer will raise

Better to say them myself first. These are the principal threats to validity, as far as I can see them.

1. **My definition is wider than usual.** Coordinated people typing by hand count as bots here. Im et al. treat such trolls as different from software bots. The paper must give the definition early and report the two kinds separately.
2. **Labels come from one reviewer.** Claude Opus 5.6 read samples. A second person should label the same accounts so agreement can be reported.
3. **The benchmark is old and easy.** 2014, openly automated bots.
4. **Presumed humans.** Random accounts may include hidden bots.
5. **The archive misses deleted accounts.** 12.7% of comments in the window have a deleted author. Removed bots may be over-represented among them.
6. **Privacy and ethics.** This studies public posts of real people without asking them. Names of humans are not published, but the hashes can be matched to known names. The ethics rules of an institution have to be checked before publishing.
7. **AI assistance.** This is my project, and I built it along with Claude Code, Anthropic's AI. In these notes "I" means me. The questions were discussed one at a time, and the final decisions were mine. Claude Code wrote the code, labelled accounts, and wrote these notes in my voice, based on my own messages. Claude also wrote 64 of the 104 lab bots and then analysed them, so it judged its own text. Gemini Helium (High) wrote the other 40. Many venues want this disclosed, and I don't see any reason to hide it.

---

<sub>← [What Is a Bot, Really? Definition and Dead Internet Plan](10_Definition_and_Dead_Internet_Plan.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Signals and Weights](12_Signals_and_Weights.md) →</sub>
