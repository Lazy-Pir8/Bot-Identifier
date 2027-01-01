# Short Comments and the Learned Model

<samp>let the computer find out what counts</samp>

So many banned accounts write really short comments, like "lol same", and I thought maybe they are easy to catch. They are a massive part, that was right, but easy they are not. And while looking at them came the better idea: instead of me deciding how much every sign counts, let the computer learn it from thousands of real accounts. That changed everything after it.

Date: 2026-12-26. This is the first version of the model (October only, 46 habits). The later one is in [docs/18](18_Two_Months_New_Signals.md).

> **Abstract.** The manually weighted rules are supplemented by a model that learns the weights from 36,000 real accounts. Recall on banned accounts unseen during training rises from 16.9% to 32.1%, while the share of random accounts flagged rises from 1.9% to 2.9%. Accounts with very short comments constitute 54% of the banned accounts as against 22% of the random ones, and remain difficult to classify individually.

### In short

- **Over half of the banned accounts write very short comments:** 54%, against 22% of random accounts.
- **They are not easy to catch one by one.** The rules found 9.5% of them. Now 28.3% are found.
- **Weights learned from 36,000 real accounts doubled what the detector finds!** Banned accounts it never saw: 16.9% before, **32.1%** now. Random accounts called BOT: 1.9% before, 2.9% now. **With the looser limits of question 31, measured on another sample of October: 42.7% and 3.3%** (section "Added later: how loose").
- **Homemade bots really help.** With them in the training, the model finds 31 of 64 Claude bots of kinds it never saw, instead of 4, and loses nothing on real accounts.
- **More data helps too,** and isn't used up yet.

<details>
<summary><b>Contents</b></summary>

- [1. Who writes short comments](#1-who-writes-short-comments)
- [2. What separates them](#2-what-separates-them)
- [3. The learned model](#3-the-learned-model)
- [4. Results](#4-results)
- [5. My questions, tested](#5-my-questions-tested)
- [6. Mistakes and repairs](#6-mistakes-and-repairs)
- [7. Limits](#7-limits)
- [8. What comes next](#8-what-comes-next)
- [Added later: do conversations make the model better?](#added-later-do-conversations-make-the-model-better)
- [Added later: where an account writes, only as support](#added-later-where-an-account-writes-only-as-support)
- [Added later: how loose should the limits be?](#added-later-how-loose-should-the-limits-be)
- [Added later: the big test on December 2025](#added-later-the-big-test-on-december-2025)

</details>

## 1. Who writes short comments

**Data:** 10,699 accounts banned by BotBouncer and 25,349 random accounts, with 15 to 1,500 comments each in October 2025 (2.3 million comments). "Short" means a median under 40 characters. Accounts are split into two halves by their name. Half A is for learning, half B only for testing.

**Types,** half B (`python scripts/short_types.py`). An account counts for the first type that fits:

| Type | Banned | Share of banned | Share of random | Found by the old rules | **Found now** | Random flagged |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Invents names for pictures | 221 | 7.3% | 0.9% | 21.3% | **67.9%** | 3.8% |
| Asks for contact ("dm me") | 355 | 11.7% | 7.2% | 3.9% | 16.6% | 3.2% |
| Mostly in adult subreddits | 726 | 24.0% | 13.9% | 11.2% | 28.4% | 4.7% |
| Animal pictures | 103 | 3.4% | 1.4% | 10.7% | 32.0% | 2.4% |
| Only emoji or marks | 99 | 3.3% | 2.3% | 4.0% | 32.3% | 12.9% |
| Other | 1,518 | 50.2% | 74.4% | 8.5% | 24.7% | 2.4% |
| **All short** | 3,022 | | | 9.5% | **28.3%** | 3.0% |
| All others | 2,317 | | | 20.4% | **42.8%** | 2.3% |

Random accounts that only write emoji are flagged disproportionately often (12.9% of 70). That's a known weak spot and I don't have a fix for it.

### A bot factory!

This one blew my mind a little. In r/BossFights people invent funny names for pictures. There, 301 banned accounts wrote 5 or more comments, and 270 of them wrote mostly there. Of the random accounts, only 10 did, although there are more than twice as many of them. And 89 of the 301 write names whose first letters are cut off, as if someone wrote "ragon King" for "Dragon King" (invented example). That looks like a faulty program that removes a list number or a quote mark and takes the first letter with it. A bug in their bot gave them away! The same accounts also turn up in other subreddits for naming things. And if you think about it, it's the perfect job for a language model: two or three words, no contextual understanding required, and nobody expects a conversation.

## 2. What separates them

AUC on half A / half B. 0.50 is useless. "Same place" compares only accounts with the same main subreddit, so the topic can't help (`python scripts/short_accounts.py look`):

| Sign, short accounts | A / B | Same place | Random, banned (median) |
|---|:---:|:---:|:---:|
| Comments less than 60 seconds apart | 0.70 / 0.68 | 0.62 | 9%, 24% |
| Usual gap within a session | 0.31 / 0.33 | 0.39 | 205 s, 96 s |
| Median length | 0.33 / 0.35 | 0.42 | 26, 17 characters |
| Has a number in it | 0.34 / 0.36 | 0.46 | 8%, 3% |
| Ends with a mark | 0.36 / 0.36 | 0.42 | 17%, 8% |
| Hours of the day used | 0.35 / 0.37 | 0.48 | |
| Answers under its own posts | 0.64 / 0.63 | 0.63 | 0%, 8% |
| Asks for contact | 0.55 / 0.55 | 0.54 | |

- **Speed is the best new sign,** and it also works within the same subreddits.
- **Useless:** how soon after a post an account comments (0.50 / 0.51), edited comments (0.50), links.
- **No sign is sufficient in isolation.** Real people write "nice" too. That's why the next step evaluates them jointly.
- "Answers under its own posts" isn't in the model, because the live sources don't deliver it.

## 3. The learned model

**What it reads:** 46 habits of the newest 100 comments (`src/features/habits.py`): length, variety, marks, words, speed, and how the comments are spread over posts and subreddits. It doesn't know *which* subreddits, names, or topics. Accounts need 15 comments.

**What it is:** 300 small decision trees. A tree can combine signs, such as short *and* fast *and* never a number. Training needs scikit-learn (`scripts/train_trees.py`), the detector itself only reads `data/learned_model.json` (about 36 ms per account).

**How it was chosen**

1. **Points per habit, simply added** (`scripts/points_model.py`). Easy to explain. AUC short / others: 0.82 / 0.78.
2. **Trees.** 0.85 / 0.80. At 1% of random accounts they found 23% / 40% of banned ones, the points 12% / 29%. This comparison used half B.
3. **Size of the trees:** compared inside half A only. Fewer leaves were worse, more leaves or trees made little difference.
4. **Limits:** from half A, with scores by trees that had not seen the account. 1% of random accounts for BOT, 2% for SUSPECT, separately for short writers and others. (Since question 31: 3% and 5%, see "Added later: how loose".)
5. **A stricter limit for busy accounts,** 12 or more comments a day (section 6).

**In the detector:** over the first limit it lifts the score just over the BOT line, like the rule for even length. Between the limits it gives SUSPECT. Every verdict names the three habits that mattered most, with the usual value, because "the computer says so" is not an explanation.

**The four layer weights are unchanged.** The model operates alongside them, and on modern bots it does most of the work.

## 4. Results

**Model and text rules, half B** (`python scripts/train_trees.py final`):

| Set | Accounts | Old text rules | Learned model | **Either** |
|---|:---:|:---:|:---:|:---:|
| **Banned** | 5,339 | 14.2% | 31.6% | **34.5%** |
| Random | 12,486 | 1.9% | 0.9% | 2.5% |
| Verified people: BotBouncer 2026, June 2014, Palmer 2020 | 587 | 1 | **0** | 1 |
| BotBouncer 2026, bots | 277 | 41.5% | 24.2% | 43.0% |
| BotSim-24, simulated bots | 486 | 77.2% | 1.0% | 77.8% |
| BotSim-24, people | 709 | 3.9% | 1.6% | 3.9% |
| Bots of 2014 and 2020 | 432 | 60.6% | 5.1% | 61.1% |

**The whole detector,** half B, 1,500 banned and 1,972 random accounts:

| | Banned: BOT | Random: BOT | Banned: HUMAN |
|---|:---:|:---:|:---:|
| Before | 16.9% | 1.9% | 3.3% |
| **Now** | **32.1%** | 2.9% | 2.9% |

**Limitation:** "before" was measured with fewer days and a slightly different choice of accounts.

**Accounts that came later** (`python scripts/later_accounts.py FOLDER`). None of them was in the training data, and only comments of 22 to 24 October were read:

| | Accounts | Learned model | Text rules | Either |
|---|:---:|:---:|:---:|:---:|
| Banned | 282 | **43.3%** | 27.7% | 45.7% |
| Random | 223 | **1.3%** | 5.8% | 5.8% |

These accounts wrote 15 or more comments in two days, so they are not a representative sample.

**Nothing old got worse:** benchmark 84 of 96 bots and 0 of 209 people, June 2014 0 of 120 experts, 2014 threads 104 of 117 bots and 0 of 531 people. One of 47 people with a verified tag is called BOT in the October data.

**It isn't just "old against new".** The model generalises poorly to classes absent from its training data: it finds nearly no simulated bots of BotSim-24 and few old bots. It knows the kinds it has seen, and that's it. So the old rules are still needed.

## 5. My questions, tested

### Does more data help?

Trained on a part of half A, tested on half B, at 2% of random accounts:

| Banned accounts in training | 159 | 533 | 1,599 | 5,332 |
|---|:---:|:---:|:---:|:---:|
| **Found** | 23.5% | 32.3% | 37.1% | 39.9% |

**Yes, but with diminishing returns.** Three times the data gave 9, then 5, then 3 points. Three more months may give a few points, but new *kinds* of signs would give more.

### Does it help to make my own bots?

104 lab bots (docs/15) added to the training with a weight of 3. Tested only on kinds or models that were left out:

| Training | Claude, kinds never seen | Gemini, never seen | Banned, half B | Random, half B |
|---|:---:|:---:|:---:|:---:|
| Real accounts only | 4 of 64 | 16 of 40 | 30.1% | 1.0% |
| **With my own bots** | **31 of 64** | **23 of 40** | 31.6% | 0.9% |

**Yes!** They supply examples of well-made AI accounts, a class that is underrepresented among banned accounts, probably because nobody notices them. And it costs nothing on real accounts. A higher weight of 10 found more lab bots and fewer banned accounts (30.4% against 33.3%, before the stricter limit), so 3 is used.

**How to use homemade bots from here**

1. **As training data for bots nobody reports.** Their best use.
2. **As an exam.** With a banned account you never know how it was made. With my own bots I know everything, so they show what the detector is blind to. At the moment that's AI bots with very short comments: 0 of 4.
3. **As a sparring partner.** Bots try to beat the current detector, it learns from them, and they try again.
4. **More authors, not more accounts.** Style doesn't carry over between models (docs/15, section 7). Ten accounts by a new cheap model teach more than a hundred more by Claude.
5. **For groups.** Several bots that support each other, since there are no labelled groups anywhere.

**What they can't do:** replace real data. Their timestamps are borrowed and not genuine, so their share of the model must stay small.

### Is it unfair to anyone?

Random accounts flagged, half B:

| | Accounts | Old text rules | Learned model |
|---|:---:|:---:|:---:|
| Mostly English | 11,241 | 1.5% | 0.9% |
| **Mostly another language** | 587 | **6.1%** | 0.9% |
| Mainly in adult subreddits | 708 | 6.4% | 2.4% |
| Other subreddits | 11,778 | 1.6% | 0.8% |

- **The old rules were unfair to people who don't write English,** because the "human words" are English. The agreeing rule and the plain rule now leave accounts in other languages alone. The rule "never answers anyone" uses the same words and hasn't been changed yet. Even length still counts in every language.
- **Adult subreddits still have a higher false positive rate,** but some of those accounts are unreported spam.

**Wrongly flagged?** 34 random accounts that an earlier version flagged were read. About ten look like spam or bots, for example one that repeats the same request about a website and one with an advertising link in most comments. So the reported rate is an upper bound on the true error, but nobody can say by how much.

## 6. Mistakes and repairs

- **Busy people were flagged.** The first version flagged 5.4% of random accounts with 12 to 25 comments a day, against 0.6% of quiet ones. The test on later accounts showed it. Busy accounts now have a stricter limit, set on half A. That cost about 2 points on banned accounts.
- **So half B and the later accounts are no longer fully untouched.** Both had been seen before this repair, and half B when choosing trees over points. The final test must use another month. November and December 2025 are planned.
- **Six tests failed** after the changes, because they use invented words that now count as another language. The test texts now hold some English. Tests of a single rule run without the learned model.
- **An older decision is affected.** Resemblance alone may not make a BOT (question 16). That rule still holds, but the learned model uses resemblance as one of 46 habits and may call such an account BOT together with other habits.

## 7. Limits

- **Two thirds of the banned accounts are still missed.** For many, the newest 100 comments may simply hold no sign.
- **"Banned" is not proof of a program.** It includes people who sell or advertise (question 25).
- **BotBouncer works only in some subreddits,** so the model learns the bots that are found there. Within the same main subreddit it separates less well: AUC 0.71 for the points model, against 0.82 overall.
- **Trees are harder to explain** than points. The three habits shown are the largest effects, not the whole calculation.
- **It will age.** Bots change, so the model must be trained again with new months.

## 8. What comes next

1. Test, without changing anything first, on November and December 2025.
2. Train again on all months.
3. More homemade bots by other models, above all short comments.
4. Look for groups that work together, starting from the factory in section 1.

## Added later: do conversations make the model better?

**Why try it.** On the whole of October, conversations were the best group of signals in a simple regression (AUC 0.81, docs/12, section 9). The learned model doesn't use them. So a clear gain seemed certain.

**Method** (`python scripts/talk_model.py FOLDER`, output in [results/2025-10/talk_model.txt](results/2025-10/talk_model.txt)). Only accounts with both the 46 habits and the conversation signals: 5,332 banned and 4,256 random ones in half A, 5,339 and 4,102 in half B. Same trees and settings as the model in force. Limits set inside half A, on accounts the trees had not seen. Lab bots are left out: they have no real conversations, so "not measured" would come to mean "bot". The number of comments is left out too, because it isn't a habit.

| Trees see | AUC, half B | Limit 1%: banned / random | Limit 2%: banned / random |
|---|:---:|:---:|:---:|
| 46 habits | 0.857 | 30.3% / 1.1% | 38.8% / 2.6% |
| Conversations only | 0.824 | 21.3% / 1.1% | 27.7% / 1.9% |
| Habits and conversations | 0.862 | 28.4% / 1.2% | 39.8% / 2.5% |
| Habits and only what the account itself does | 0.861 | 31.3% / 0.9% | 39.5% / 2.4% |
| Everything the detector measures | 0.862 | 27.9% / 1.1% | 43.4% / 2.8% |

Gain from conversations on banned accounts: -1.9 points at the 1% limit (95% interval -2.6 to -1.2), +1.0 point at the 2% limit (+0.3 to +1.8).

**Result: no real gain, not adopted.** A bit of a letdown. The information carried by conversations is largely redundant given the habits. "Everything" finds more at the 2% limit, but not at the 1% limit, so that isn't firm either. So my expectation was simply wrong.

**Limits.** The 1% limit rests on only about 43 random accounts of half A, so it moves by chance, and the intervals above don't include that. Habits were measured up to 22 October, conversations on the whole month. Half B has been used before. Conversations could be measured for 66.5% of banned and 86.7% of random accounts.

**Interpretation.** Reweighting the same measurements has reached the limit of what this method can extract. More likely to help: new kinds of signs (groups of accounts working together, where an account writes), more months, and more kinds of homemade bots.

## Added later: where an account writes, only as support

**My decision (2026-12-26, question 30):** the place can support other signs, but definitely never make an account a BOT by itself. That would flag way too many people. An example: 301 banned accounts were active in r/BossFights in October, but also 10 random ones. The random group is about 1 in 100 of all accounts, so very roughly 1,000 ordinary accounts write there too.

**Method** (`python scripts/place_support.py`, output in [results/2025-10/place_support.txt](results/2025-10/place_support.txt)). A "bot place" is a subreddit where, in half A, 5 or more banned accounts write mostly, and at least 5 times more banned than random accounts than usual. There are 69. An account there becomes BOT if the learned model is also over a looser limit. Tested on half B: 5,339 banned, 12,486 random. "Now" is the model or the text rules, not the whole detector.

| Rule | Banned found | Random flagged |
|---|:---:|:---:|
| Now | 34.5% | 2.47% |
| **Bot place and model over the 5% limit** | **37.5%** | **2.60%** |
| Bot place and model over the 20% limit | 40.1% | 2.96% |
| Place alone (not allowed, for comparison) | 16.0% | 1.31% |
| No places, limit 1.5% for everyone | 37.7% | 2.78% |
| No places, limit 2% for everyone | 40.8% | 3.13% |
| No places, limit 3% for everyone | 44.4% | 3.72% |
| No places, limit 5% for everyone | 51.0% | 5.38% |

**Result: a small, cheap gain.** 3.0 points more banned accounts for 0.13 points more random ones. At the same cost, a looser limit for everyone would give about half of that gain (read between the rows of the table). With a stricter list of 40 places, no more checked people are called BOT than now, but nearly none of them write in such places, so that proves little.

**Limits.** BotBouncer works only in some subreddits, so the list partly shows where it looks, not where bots are. Factories move, so the list ages and must be made again each month. Differences this small were not tested for chance.

**Not in the detector yet.** It goes in after the December test, which must use the detector as it is. It must also be checked on December with the list made from October.

## Added later: how loose should the limits be?

**Question 31.** My gut said "looser, that sounds good". Then I thought about it again: test every case, keep two limits, one for BOT and one for SUSPECT, and let the tests decide what works best.

**The rule for deciding,** written down before this test was run. A looser step counts for BOT if it finds at least 5 more banned accounts in 100 for each further random account in 100, and for SUSPECT at least 2. The two numbers are a judgement call on "a few wrong ones are fine for many more bots". The limits come from half A, with trees that had not seen the account. Some results of half B had already been seen (question 30), so it's a check, not an untouched test.

**Each option** (`python scripts/limits_study.py FOLDER`, output in [results/2025-10/limits_study.txt](results/2025-10/limits_study.txt)), model or text rules:

| Limit | Half A: banned / random | Half B: banned / random | Extra banned per extra random, half A / B |
|---|:---:|:---:|:---:|
| 1% (before) | 35.0% / 1.94% | 34.5% / 2.47% | |
| 2%, "a bit looser" | 42.1% / 2.60% | 40.8% / 3.13% | 10.8 / 9.5 |
| **3%, "looser"** | 45.8% / 3.34% | 44.4% / 3.72% | **5.0 / 6.1** |
| 4% | 49.7% / 4.04% | 48.8% / 4.60% | 5.6 / 5.0 |
| **5%, "much looser"** | 52.2% / 4.79% | 51.0% / 5.38% | **3.3 / 2.9** |
| 8% | 58.0% / 7.21% | 56.7% / 7.76% | 2.0 / 2.4 |
| 10% | 60.5% / 8.90% | 59.7% / 9.47% | 1.5 / 1.7 |

- **BOT: 3%.** It passes the rule, 5% does not. 4% lies on the line and wasn't one of the options.
- **SUSPECT: 5%.** It passes. 8% would also pass, but more than one random account in 20 would then carry a mark.
- **Chance:** with other draws of half A, the 3% limit finds 42.9% to 46.5% of banned accounts, and flags 3.56% to 3.99% of random ones.

**Another way was tested and rejected: one score for everybody.** Today short writers and others have their own limit. One common limit finds more: 54.0% instead of 44.4% at 3%, for 4.32% instead of 3.72% of random accounts. But it flags 11.1% of random people who write short comments, against 2.1% of others. It mostly learns "short writers are often banned", which is a correlation and not a reason. It also finds fewer bots of every other dataset (BotBouncer 2026: 23.1% instead of 33.6%). So it's unfair, and worse on new kinds of bots.

**The whole detector, before and after.** Run again on accounts of half B that the trees were not trained on: 1,500 banned ones and a fair sample of 1,440 random ones. With the old limits it gives exactly the old answers for all 2,940, so the difference comes only from the limits. Output: [results/2025-10/limits_detector.txt](results/2025-10/limits_detector.txt).

| | Banned, before | Banned, now | Random, before | Random, now |
|---|:---:|:---:|:---:|---|
| BOT | 35.2% | **42.7%** | 2.4% | **3.3%** (48 accounts, 95% interval 2.5% to 4.4%) |
| SUSPECT | 7.2% | 6.5% | 1.5% | 2.0% |
| HUMAN | 1.7% | 1.7% | 11.0% | 11.0% |

7.5 points more banned accounts for 0.9 points more random ones.

**All other test sets, called BOT:**

| Set | Before | Now |
|---|:---:|:---:|
| Benchmark, names visible: bots / people | 84 of 96 / 0 of 209 | 84 of 96 / 0 of 209 (2 people SUSPECT, 1 before) |
| Benchmark, names hidden | 79 of 94 / 0 | 79 of 94 / 0 |
| June 2014: bots / experts | 93 of 106 / 0 of 120 | 94 of 106 / 0 of 120 |
| 2014, whole threads: bots / people | 104 of 117 / 0 of 531 | 104 of 117 / 0 of 531 |
| Palmer 2020: bots / people | 229 of 315 / 1 of 109 | 232 of 315 / **3 of 109** |
| BotSim-24: bots / people | 367 of 426 / 25 of 600 | 372 of 426 / **30 of 600** |
| BotBouncer 2026: bots / people | 81 of 202 / 0 of 290 | 84 of 202 / 0 of 290 |
| Claude's labels: bots / people | 59 of 64 / 5 of 231 | 60 of 64 / **6 of 231** |
| Bot lab, Gemini | 38 of 40 with rules only | 40 of 40 (in training) |
| Bot lab, Claude | 11 of 64 with rules only | 59 of 64 (in training, so no proof) |

**The price:** 8 more labelled people are called BOT, 2 of Palmer 2020, 5 of BotSim-24 and 1 of Claude's labels.

**Limits**

- **"Random" is not "human".** Some of the 3.3% are bots nobody reported, so the share of wrongly flagged people is lower, but unknown.
- **The base rate: on all of Reddit most flagged accounts would not be known bots.** Banned accounts are a small part of all accounts, so 3.3% of everybody is far more accounts than 42.7% of the banned ones. For the dead internet question the share of flagged accounts must never be read as the share of bots.
- **Other languages:** 4.0% over the BOT limit, against 2.6% for English. Only 124 accounts, so the difference is not certain. To be watched in December.

**The December test stays fair.** The new limits were chosen before any result of December was seen. `month_signals.py` now also saves the label with the old limits ("label before" in `habits.parquet`), so both can be compared.

## Added later: the big test on December 2025

The first test on a month nobody had looked at. This is the moment where you find out whether you built something real or just fooled yourself.

The detector was frozen: trees from October half A, limits 3% and 5% chosen before any December result. December has 47,159 accounts with 10 or more comments (38.2 GB, 1,393 pieces). The 11,820 accounts in the model's data are left out. `python scripts/later_month_test.py FOLDER` and `later_month_more.py FOLDER`, output in [results/2025-12](results/2025-12). Ranges are 95%, by chance alone.

| Accounts the model never saw | Banned (19,601) | Random (9,066) |
|---|:---:|:---:|
| BOT, old limits (1%) | 40.5% | 3.2% |
| **BOT, limits now (3%)** | **49.4%** (48.7 to 50.0) | **4.2%** (3.8 to 4.7) |
| BOT or SUSPECT | 57.6% | 6.8% |
| HUMAN | 1.1% | 12.5% |
| Learned model alone | 37.8% | 2.2% |

**It holds on an unseen month!** With the old limits, the same kind of accounts gave 30.6% banned and 2.4% random in October. So December finds more, but also flags more random accounts. The 42.7% and 3.3% of October are half B, another kind of selection, and shouldn't be compared directly. Why both rose is not known.

| Kind of account | Banned called BOT | Random called BOT |
|---|:---:|:---:|
| Median comment under 40 characters | 50.7% | 6.8% |
| 40 characters and over | 70.6% | 4.5% |
| Too few comments for the model (under 15 usable) | 24.1% of 5,299 | 2.4% |
| 12 or more comments a day | 55.1% | 11.1% of 423 |
| At least half of the comments only emoji or marks | 71.2% | 5 of 31 |
| Mostly English | 51.8% | 3.3% of 1,572 |
| **Other language** | 57.9% | **9.4%** (10 of 106) |

**What is not good**

- **Other languages are flagged about three times as often** (Fisher's exact test, one-sided, p = 0.004). 8 of the 10 come only from the text rules, 2 from the learned model. Few accounts, but October pointed the same way. The rules are the first thing to repair.
- **Very active people:** 11.1% are flagged, in spite of their stricter limit.
- **Accounts reported and found organic:** 8 of 65 called BOT (October: 3 of 70). People of BotBouncer 2026: 2 of 128.
- **Interpretation.** A random account called BOT isn't always a false positive, because some are bots nobody reported.

**Place as support, with the list made on October half A.** Random: the fair fifth, 1,868 accounts.

| Rule | More banned found | More random flagged |
|---|:---:|:---:|
| 5 times more banned than expected, model over the 10% limit | 276 (+1.4 points) | 3 (+0.16 points) |
| 10 times, 10% limit | 157 (+0.8 points) | 0 |
| No place, 10% limit | 2,174 (+11.1 points) | 62 (+3.3 points) |

It holds, but the gain is smaller than in October (3.0 points), because the looser limits already find part of these accounts. Per extra random account it's still better than a looser limit. It is not in the detector yet.

**What this test doesn't show.** The label is a proxy: "banned" means banned by BotBouncer, in the places where it works. December is two months after the training month, so ageing over a longer time is unknown.

---

<sub>← [Bot Lab, Appendix](16_Bot_Lab_Prompts.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Whole Months of Reddit](18_Two_Months_New_Signals.md) →</sub>
