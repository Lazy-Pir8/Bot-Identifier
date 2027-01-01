# Whole Months of Reddit: New Signals, a New Model, and Bot Factories

<samp>300 million comments a month</samp>

Till here I only had small pieces of Reddit. Now whole months came in, around 300 million comments each, and with so much data you suddenly see things you can't see in one account. Like hundreds of accounts that were all made in the same hour and all behave the same, so basically a bot factory.

Started 2026-12-26 with October and December 2025 together. November was still downloading and nobody looked at it, so it could be the fair test of everything here.

| $`\Huge\mathbf{35.2\%}`$ | $`\Huge\mathbf{45.1\%}`$ |
|:---:|:---:|
| found before | found after |

> **Abstract.** The learned model is extended by 18 signals and trained on complete months of Reddit data. A coordination signal is introduced that groups accounts by hour of creation and similarity of behaviour, and exposes large clusters of related accounts. On September 2025, a month withheld from development, the resulting detector finds 45.1% of banned accounts, compared with 35.2% for its predecessor on the same accounts. Accounts older than two years remain the principal weakness.

### In short

- **18 new signals** went into the learned model. They help in both months.
- The model now judges accounts **from 10 comments** (before: 15).
- **Other languages:** 4.7% of random accounts were called BOT, now 1.4% (half B, 215 accounts).
- **Whole detector, half B of both months:** banned accounts found 42.5% → **51.7%**, random accounts flagged 2.8% → **3.3%**.
- The older test sets stay where they were. They caught a serious mistake, which got repaired (section 6).
- **And then: whole bot factories became visible,** just from the hour their accounts were made (sections 14 to 18). I really like this signal.

<details>
<summary><b>Contents</b></summary>

- [1. Data](#1-data)
- [2. Why other languages were flagged](#2-why-other-languages-were-flagged)
- [3. New signals](#3-new-signals)
- [4. The new model](#4-the-new-model)
- [5. Text rules and places](#5-text-rules-and-places)
- [6. A mistake, found by the older test sets](#6-a-mistake-found-by-the-older-test-sets)
- [7. The older test sets](#7-the-older-test-sets)
- [8. Limits](#8-limits)
- [9. The test on November: better in general, and one factory lost](#9-the-test-on-november-better-in-general-and-one-factory-lost)
- [10. Double checking the numbers (2026-12-26)](#10-double-checking-the-numbers-2026-12-26)
- [11. The age of an account: a strong new signal that was there all along](#11-the-age-of-an-account-a-strong-new-signal-that-was-there-all-along)
- [12. The crowd in a place: a first group signal](#12-the-crowd-in-a-place-a-first-group-signal)
- [13. What age is really worth, with every age known](#13-what-age-is-really-worth-with-every-age-known)
- [14. Batches: catching a factory without reading a single word](#14-batches-catching-a-factory-without-reading-a-single-word)
- [15. Is this the right way, and what can I expect? (2026-12-26)](#15-is-this-the-right-way-and-what-can-i-expect-2026-12-26)
- [16. Batches after ten days: whole factories become visible](#16-batches-after-ten-days-whole-factories-become-visible)
- [17. Are the accounts of a batch alike? (2026-12-27)](#17-are-the-accounts-of-a-batch-alike-2026-12-27)
- [18. Batches on the whole of November, and what they add (2026-12-27)](#18-batches-on-the-whole-of-november-and-what-they-add-2026-12-27)
- [19. Training on three months: the model learned the month (2026-12-27)](#19-training-on-three-months-the-model-learned-the-month-2026-12-27)
- [20. What helps, and what being fair costs (2026-12-27)](#20-what-helps-and-what-being-fair-costs-2026-12-27)
- [21. The new detector: three months, new limits, batches (2026-12-27)](#21-the-new-detector-three-months-new-limits-batches-2026-12-27)
- [22. With everything in it, and then frozen (2026-12-27)](#22-with-everything-in-it-and-then-frozen-2026-12-27)
- [23. September: the honest test (2026-12-27)](#23-september-the-honest-test-2026-12-27)
- [24. A mistake in my September test (2026-12-27)](#24-a-mistake-in-my-september-test-2026-12-27)
- [25. The company an account keeps (2026-12-27)](#25-the-company-an-account-keeps-2026-12-27)
- [26. An account against its own past (2026-12-28)](#26-an-account-against-its-own-past-2026-12-28)
- [27. Own limits by account age (2026-12-28)](#27-own-limits-by-account-age-2026-12-28)
- [28. August: the second honest test (2026-12-28)](#28-august-the-second-honest-test-2026-12-28)
- [29. Old accounts are the hole (2026-12-28)](#29-old-accounts-are-the-hole-2026-12-28)

</details>

## 1. Data

So first the boring but important part. `python scripts/build_months.py FOLDER` compiles one table per month: all banned accounts, and the fair one in five of the random ones, with 10 or more comments.

| | Banned | Random |
|---|:---:|:---:|
| October 2025 | 19,367 | 2,950 |
| December 2025 | 24,781 | 3,050 |

Accounts are partitioned by a hash of the name: half A learns and chooses, half B tests, and an account that is in both months is always in the same half. Only a fifth of the random accounts is usable, because the comments of the others were deleted before these signals existed. From November on, every random account gets the new signals before deletion.

## 2. Why other languages were flagged

The language rule definitely needed some dedicated work. The rules that depend on English vocabulary already left other languages alone, so the false positives had to originate elsewhere, and they came from two others:

- **Resemblance of comments, with even length as the second sign.** It goes wrong with very short comments: an account that writes one emoji gets 0.97 of 1.
- **Even length alone,** which needs only 10 comments.

And it's not really about language: accounts with under 60 words exhibited the same problem in every language.

## 3. New signals

AUC in half A and half B of each month (0.5 = no difference). Full list: [new_signals_single.txt](results/2025-12/new_signals_single.txt).

| Signal | October A, B | December A, B | Banned, median | Random, median |
|---|:---:|:---:|:---:|:---:|
| Spread of the middle half of lengths | 0.35, 0.35 | 0.31, 0.31 | 0.96 | 1.33 |
| Different shapes (words replaced by "w") | 0.36, 0.35 | 0.32, 0.32 | 0.82 | 0.94 |
| Hours of the day used | 0.36, 0.35 | 0.36, 0.37 | 1.94 | 2.21 |
| Same shape again | 0.63, 0.63 | 0.65, 0.65 | 0.11 | 0.08 |
| Days used, of the days it was active | 0.61, 0.63 | 0.64, 0.64 | 0.69 | 0.52 |
| Same last word | 0.61, 0.61 | 0.62, 0.63 | 0.10 | 0.08 |
| Busiest 8 hours | 0.61, 0.62 | 0.60, 0.60 | 0.74 | 0.67 |
| Same first two words | 0.59, 0.58 | 0.61, 0.60 | 0.08 | 0.06 |

Also added: share of English words, letters outside ASCII, three words used again, busiest day, comments in its own thread, edited comments, whether length follows the length before, repeated letters ("soooo"), small "i", no apostrophe ("dont").

> **Banned accounts use fewer hours of the day, but more of the days.**

People come and go. These accounts work a shift nearly every day. Isn't that fascinating? They literally have a job.

**What each group adds to the 46 old habits** (half B, banned found when 3% of random accounts are flagged, [full table](results/2025-12/new_signals_groups.txt)):

| Added | October | December |
|---|:---:|:---:|
| Nothing | 49.8% | 63.6% |
| Language | 48.7% | 63.9% |
| Hours and days | 51.3% | 64.0% |
| Votes | 48.9% | 63.9% |
| Own thread, edited | 50.1% | 65.2% |
| **All new, without votes** | **52.3%** | **66.5%** |
| 90 common words | 51.0% | 65.2% |
| Conversations | 50.1% | 65.4% |
| Everything | 53.9% | 69.9% |

**Statistical caution.** These limits are set on half B itself, with about 1,470 random accounts a month. That is adequate for a relative comparison of the rows, but optimistic as an absolute result, and differences of about one point can be chance.

**Left out,** each for a reason: votes (they depend on when Reddit was read), the number of comments (an artefact of how a month is sampled), common words (about 90 more numbers, English only, for a small gain), conversations (small gain, need whole threads).

## 4. The new model

The model comprises 300 trees over 64 habits, trained on half A of both months and the 104 lab bots (`python scripts/train_months.py test`, then `final`). Output: [train_months.txt](results/2025-12/train_months.txt).

| Limit in training | Banned, half B | Random, half B |
|---|:---:|:---:|
| 1% | 30.8% | 0.6% |
| 2% | 42.7% | 1.7% |
| **3%, for BOT** | **47.4%** | **2.1%** |
| 5%, for SUSPECT | 56.1% | 4.3% |
| 8%, "leaning", new | 62.9% | 6.9% |

So the model alone now finds more than the whole detector did before (42.5%), and with fewer random accounts flagged. **People of other languages have their own limit** if they require a stricter one. With the present trees they don't.

**Temporal transfer.** Trained on one month and evaluated on the other, the 46 old habits attain an AUC of 0.857 (October) and 0.899 (December). With the new signals and conversations it is 0.867 and 0.908. So it carries over to another month, which is what I was hoping for.

## 5. Text rules and places

All choices were made exclusively on half A ([support_study.txt](results/2025-12/support_study.txt)). The new rule for the text rules:

1. **In English, with 60 or more words,** they decide alone, as before.
2. **In other languages, or with fewer words,** they count only if the model is over its 8% limit. Otherwise the account is at most SUSPECT.
3. **Copies count in every language:** resemblance of 0.70 or more, a second sign, and at least 1,000 characters. No random account of either half was flagged by this in addition.
4. **A bot place** (question 30) counts only if the model is over the 8% limit. The list has 24 subreddits, in `data/learned_model.json`. Profile pages are left out, because they are names of people.

Half B, banned / random called BOT:

| | Before | Now |
|---|:---:|:---:|
| **All** | 42.5% / 2.8% | **51.7% / 3.3%** |
| Other language | 48.5% / 4.7% | 40.0% / **1.4%** |
| Under 60 words | 34.5% / 4.5% | 37.1% / 5.5% |
| Short comments | 38.6% / 4.7% | 42.8% / 4.3% |

- **The price:** fewer bots are found in other languages.
- **Not solved:** accounts with under 60 words. Only 110 random ones, so 4.5% and 5.5% are 5 and 6 accounts.

**Tried and rejected: text rules always need the model.** On the two months it looked best (50.9% / 2.3%). But BotSim collapsed from 372 to 40 of 426 bots, because that class is absent from the training data. A model only knows the bots it was trained on, and the rules have to cover the others.

## 6. A mistake, found by the older test sets

So the first new model was excellent on both months and I was happy. Then it met the 2014 benchmark and called **137 of 209 people BOT**, plus 61 of 120 in June 2014 and 72 of 109 in Palmer 2020. A total disaster hiding behind beautiful numbers.

**Cause.** A confound in the missing values: two new signals, "in its own thread" and "edited", were missing for all lab bots and present for all real accounts. The trees learned "missing means bot", and the older sets don't have these fields either. A random account rose from -0.55 to 2.0 when the two fields were taken away.

**Repair.** Lab bots receive the values of random accounts, and during training the two fields are masked for 3 in 10 accounts of every kind. A test now verifies that a missing field changes little.

> **Lesson:** half B could not reveal this, because it is drawn from the same source as half A. Always test on sets made by others.

## 7. The older test sets

| Set | Bots before | Bots now | People called BOT, before | Now |
|---|:---:|:---:|:---:|:---:|
| The 2014 benchmark | 84 of 96 | 83 of 96 | 0 of 209 | 1 of 209 |
| June 2014 | 94 of 106 | 92 of 106 | 0 of 120 | 0 of 120 |
| Palmer 2020 | 232 of 315 | 232 of 315 | 3 of 109 | 2 of 109 |
| BotSim-24 | 372 of 426 | 369 of 426 | 30 of 600 | 28 of 600 |
| BotBouncer 2026, 20+ comments | 84 of 202 | 87 of 202 | 0 of 290 | 0 of 290 |
| Claude's labels | 60 of 64 | 58 of 64 | 6 of 231 | 6 of 231 |

New signals from 2025 yield no improvement on these sets, but they also do no harm. They keep them where they were.

## 8. Limits

- **Half B is not independent in time.** It's the same months as half A. November is the real test, and nothing here may be changed because of it.
- **Small samples.** There are 6,000 random accounts, half of them in half B. There, 215 write another language and 110 have under 60 words, so one percent is one or two people.
- **A choice made too late.** The rule for the split by language was chosen after the first look at half B and at the older sets, so those numbers are a little too kind.
- **The label is a proxy.** "Banned" means banned by BotBouncer, not proven automation.

## 9. The test on November: better in general, and one factory lost

**Procedure.** The detector was frozen and pushed (`54a8bd8`) before any November result was read. November had stopped after 11.6 days, because the disk was full (of course it was). Only accounts seen in no other month and in no training data were admitted: 3,207 banned and 697 random. The old version (`d1b1fd9`) and the new one judge exactly the same accounts: `python scripts/compare_versions.py`, output in [results/2025-11](results/2025-11/compare_versions.txt).

| | Banned: before | Banned: now | Random: before | Random: now |
|---|:---:|:---:|:---:|:---:|
| **All** | **56.4%** | **47.8%** | 6.0% | 6.3% |
| Only r/Catnames (561 banned) | 97.3% | 2.7% | none | none |
| **Without r/Catnames** | 47.7% | **57.4%** | 6.0% | 6.3% |
| English | 52.4% | 64.7% | 4.5% | 6.1% |
| Other language (141, 60) | 65.2% | 59.6% | 11.7% | 8.3% |
| Under 60 words (1,111, 42) | 62.2% | 16.7% | 19.0% | 7.1% |

**On all accounts the new version is worse.** Ugh. But the deterioration is attributable to one single factory, and it's a funny one: about 590 accounts in r/Catnames, nearly all from 5 to 11 November, that answer posts with one-word names for cats. Somebody built an army of bots to name cats. October had 17 banned accounts there, December 5.

- **Why the old version found them:** one-word comments receive a spuriously high resemblance, and are of even length. It's the same fault that was unfair to people who write very little. So it was right for a bad reason.
- **Why the new one doesn't:** the model had never encountered this kind, and doesn't lean towards bot.
- **Nothing was changed to win them back.** With a rule made after seeing them, this wouldn't be a test any more.

**Random accounts are flagged more often than in half B** (6.3% against 3.3%). These are accounts first seen in November, and among the flagged ones that don't write English many write in places for promotion, collecting karma or adult content. Some are probably unreported bots, but that was not verified. The objective for other languages is only partly confirmed: 11.7% to 8.3% is 7 against 5 of 60 people.

**What this taught me**

1. **Accounts of one factory are not statistically independent.** 561 accounts are one case, not 561. Consequently the ranges in these tables are too narrow, and half B is too kind, because the same factories are in both halves. From now on the largest factory is reported separately.
2. **One account of such a factory looks harmless.** A person may well write "Pebble" under a picture of a cat. But 590 accounts doing so in one week, that gives them away. **The next signal must look at groups, not at single accounts:** a place where many accounts of the same habits appear within days.
3. **Models age.** New kinds appear within weeks, so a model must be trained again often.

## 10. Double checking the numbers (2026-12-26)

I asked for the calculations to be checked properly, because remarkable results are worthless if they're wrong.

**Real detector against the study.** The numbers for half B in section 5 originate from a study that emulated the detector. So both real versions were run on half B: up to 4,000 banned accounts per month, and all 2,937 random ones (`compare_versions.py run ... half`, output in [compare_half_b.txt](results/2025-12/compare_half_b.txt)).

| BOT | Banned: before | Banned: now | Random: before | Random: now |
|---|:---:|:---:|:---:|:---:|
| October, half B | 42.0% | 46.3% | 3.3% | 3.8% |
| December, half B | 47.4% | 56.6% | 3.1% | 3.3% |

- **The gain is real**, and study and detector agree on 98% of the accounts. The detector flags a few more (10 random accounts), because it has more rules than the study.
- **"Other language" improved less than written above.** October 2.9% before and now, December 7.8% to 4.3%. The study said 4.7% to 1.4%. These are 104 and 116 people, so one or two accounts decide.
- **A fault in the export:** the limits inside the trees were rounded to six digits. Many of them sit exactly on a value (such as 1/3), so 26% of accounts got a slightly different score, 8% by more than 0.05. The rounding is removed; it takes effect with the next model.

**Better settings don't help.** 16 variants (more trees, larger trees, several models together, other weights, factories counted less, a second kind of model) were evaluated in subreddits withheld from training, so that no factory is on both sides: `python scripts/best_model.py`, [output](results/2025-12/best_model.txt). At 3% false flags all find 53% to 56%. The information content of these habits is exhausted.

> **Only new information can help.**

## 11. The age of an account: a strong new signal that was there all along

It started with a question about a field called author fullname. Reddit numbers accounts in the order they are made (`author_fullname`, such as `t2_abc123`), and my reader had been throwing this field away in every month! Like the best signal was in the bin the whole time.

**The number is a date.** To calibrate it, the first minutes of 31 months from July 2018 to December 2025 were read, and the newest number in each was taken (`scripts/account_dates.py`). The sequence rises in every single month, so a date is obtained by interpolation between two months (`src/features/account_number.py`). Accounts older than July 2018 only get "older".

**First test**, accounts of October and December whose number is known from the first hours of November: 12% of the banned, 16% of the random ones.

| Age | Banned | Random |
|---|:---:|:---:|
| under 30 days | 6.8% | 1.0% |
| 30 to 90 days | 19.1% | 2.3% |
| 90 to 180 days | 17.9% | 3.2% |
| 180 days to 1 year | 9.5% | 8.1% |
| 1 to 2 years | 10.4% | 12.0% |
| 2 to 4 years | 10.9% | 18.1% |
| older | 25.4% | 55.4% |

- Alone: AUC 0.73 in half A and 0.74 in half B. In a raw sample of December (2,913 banned, 26,276 others): 0.76.
- **With age the model finds 45.1% instead of 41.3%** of the banned at 3% false flags, and 38.0% instead of 30.1% at 1%. Same accounts, subreddits never seen in training, age known for one account in eight.
- Also in the raw data: 6% of the banned and 14% of the others wear a flair. Premium, saved replies and pictures say nothing.

**What to be careful about**

- **Circularity.** BotBouncer may itself look at the age. Then part of this signal reflects their habit and is not a fact about bots.
- **Fairness.** Every person is new once. So the age only counts inside the model, together with the other habits, and the false flags among young accounts must be shown apart.
- **Evasion.** Bought accounts are old.
- **Missingness.** The number is known only if the account also wrote in a month read with numbers. "Unknown" is a little more common for banned accounts, so in training it is made equally common in both groups.

**A mistake on the way.** The first test said that age is worthless (AUC 0.47). Turns out the word "None" is itself a number in base 36, so every missing number became a very old account. "100% have a number" couldn't be true, and that gave it away. There is a test for it now.

**For groups:** from now on the reader also retains, without names, one row per account and subreddit for everybody (a hash, number, comments, length). Because only with everybody can you see many young accounts of one kind meeting in one place.

## 12. The crowd in a place: a first group signal

So now the question changes from "who is this account" to "who else is there". For every subreddit, **everybody** who wrote there is counted: how many accounts are under about half a year old, and how many write mostly under 40 characters. An account is assigned the average of its places (`scripts/place_crowd.py`, `crowd()` in `src/features/habits.py`). Accounts without a known place get no value.

First test on 16 pieces (8 hours of November: 2.2 million rows, 1.3 million accounts, 14% made since April 2025), 5,040 banned and 12,672 random accounts (`python scripts/crowd_test.py`):

| | AUC, all | among old accounts | among young ones |
|---|:---:|:---:|:---:|
| Young accounts in its places | **0.708** | 0.649 | 0.587 |
| Young short writers in its places | 0.683 | 0.641 | 0.577 |
| Short writers in its places | 0.650 | 0.621 | 0.591 |
| The account itself is young | 0.722 | | |

On October and December, with the places counted in November: 0.74 in both halves. r/BossFights, the factory of October, is among the 25 places with the largest share of young accounts (44%), without anybody telling the program so.

**But conditional on the other habits it contributes almost nothing so far**: 54.3% against 54.8% at 3% false flags, AUC 0.897 against 0.895, in places never seen in training. The information is redundant, since other habits already tell the place (short comments, answers to posts). To be repeated with a whole month.

**To be fair about it:** places of young people, of countries where Reddit is new, and adult places also have many young accounts (r/TeenIndia 42%). The crowd characterises the place and not the person, so it must never decide alone.

**The same mistake twice:** in DuckDB `greatest(NULL, 0)` is 0, so every unknown age became "0 days old". "100% known" gave it away again. Lesson: after every new signal, look first at how many accounts have it.

## 13. What age is really worth, with every age known

The first two days of November, read with account numbers: 2,481 banned and 3,960 random accounts with 10 comments or more. The age is known for all of them, the crowd for 93% and 98%. Trees never saw the subreddits they are tested on (`python scripts/age_full_test.py FOLDER`, [output](results/2025-11/age_full_first_days.txt)). At 3% false flags:

| | AUC | Banned found | Random young flagged (555) | Random old flagged |
|---|:---:|:---:|:---:|:---:|
| Without both | 0.838 | 35.8% | 5.0% | 2.7% |
| With the crowd | 0.846 | 36.0% | 5.6% | 2.6% |
| With age | 0.851 | 42.3% | 10.5% | 1.8% |
| **With both** | **0.859** | **43.6%** | **11.0%** | **1.7%** |

The gain amounts to 7.8 points (6.2 to 9.3, whole subreddits drawn again).

**But newcomers pay for most of it.** "Young" is under 180 days: 48% of the banned and 14% of the random accounts. When an equal false positive rate is imposed on young and old accounts:

| Equal limits | Without both | With both | Gain |
|---|:---:|:---:|:---:|
| 3% of each | 32.3% | 33.9% | +1.6 |
| 5% of each | 38.3% | 43.9% | +5.6 |

- So age mainly says "there are more bots among young accounts". True, but that is a property of the group and not evidence about the individual.
- A real person's new account must not become BOT for being new. We were all new here once. **The next model gets its own limit for young accounts**, as for other languages. How strict is determined on half A, and the false flags among young accounts are always shown apart.
- Some of the flagged young "random" accounts may be bots nobody reported. Not checked yet.
- Two days give short histories, so all rates are lower than for whole months. The settings were not tuned. The place table was counted in the same days, which may favour the crowd rows a little.

## 14. Batches: catching a factory without reading a single word

**The idea.** Like if somebody runs a factory, the accounts get made one after the other and sent to the same places. So look for subreddits where a disproportionate number of accounts was created **within the same hour**. Counted over everybody who wrote on 1 to 3 November 2025, without names (4.2 million accounts made since July 2018).

**Definition.** A batch comprises at least N accounts of one hour in one subreddit, and at least 10 times the expected number. "Expected" is the larger of two: what the ages of all Reddit accounts give, and the 72 hours before and after in the same subreddit. So a place that just attracts new people is not a batch. Scripts: `scripts/batches.py FOLDER [chance]`, `scripts/batch_test.py`. Output: [against the list](results/2025-11/batches_against_list.txt), [chance](results/2025-11/batches_chance.txt).

| | Accounts | On BotBouncer's list | Explained by chance |
|---|:---:|:---:|:---:|
| All accounts | 4,162,101 | 0.39% | |
| Made in the last 180 days | | 1.75% | |
| Batch of 4 or more | 3,215 | 14.1% | 45% |
| **Batch of 5 or more** | **1,143** | **23.4%** | **13%** |
| Batch of 5, 30 times the expected | 441 | 29.7% | 1% |
| **Batch of 8 or more** | 281 | 30.6% | **0%** |
| Batch of 12 or more | 59 | 57.6% | 0% |

**Null model ("chance").** Every creation time is displaced at random by up to 36 hours, and the batches are counted again (on slightly newer data, so the counts differ a little).

**Interpretation**

- **Enrichment.** Accounts in batches of 5 are on the list **60 times as often** as others, and 13 times as often as other new accounts. And the program looked at no text and no label!
- **The unlisted majority.** About three in four are **not** on the list. Hardly any of these batches are chance, so many may be bots nobody reported. **This is not proven:** a viral post can also bring many new people to one place in one hour. Of 357 batches 152 have nobody on the list (r/LivingAlone, r/ExNoContact), 118 have half or more (r/labrador: 11 of 13). The unlisted ones must be read before anybody calls them bots.
- **It works with one comment per account.** Of 268 listed accounts in batches, 209 have fewer than 10 comments in these days, too few for the learned model. Of the other 59 the model calls 56 BOT (some may have been in its training). So the two methods are complementary: the model for long histories, batches for short ones.

**What it doesn't do**

- **Limited reach.** 268 of 15,921 listed accounts, 1.7%, in three days. A whole month will show more or not.
- **No use for a single account.** The detector requires a table of the batches of a month (hour and place, no names).
- **Weak as an individual feature.** AUC 0.65 for all, 0.64 among young accounts, 1% of random flagged finds 8.8% of the banned ([output](results/2025-11/batches_first_days.txt)).

**Tried and dropped: companions** (`scripts/companions.py`, [output](results/2025-11/companions_first_days.txt)). Accounts of the same hour that share two or more places. Chance accounts for 51% to 75% of them, and only 3% to 11% are on the list. Makes sense actually, people of one country or hobby share places too.

**A mistake on the way.** The first table said 33% for batches of 5 and 61% for 12. It counted an account once for each of its batches. Counted once per account it is 23% and 58%.

**My decision, 2026-12-26:** the group signal stays, definitely using it. It goes into the detector. Still to do at that point: build the table of batches from a whole month, and choose how much a batch counts for one account.

## 15. Is this the right way, and what can I expect? (2026-12-26)

I stopped for a moment and asked Claude exactly that. Where can this road lead, and is it worth more days? The answer, in short:

- **One account at a time is near its ceiling.** 16 model variants gave the same result (section 10), and age adds little once newcomers are treated fairly (section 13). A strong language model that reads the same accounts is, so far, about as good as this detector.
- **Further gains should derive from groups and from more months**, not from a cleverer model. Groups also reach accounts with few comments.
- **Expectation, a guess and not a measurement:** from about 50% to 55-65% of banned accounts found, at 3 to 4% of random accounts flagged. 90% is not realistic with public comments alone.
- **The dead internet question:** it waits for the better model, that's how I want it. But it requires known error rates more than a perfect model: given those, the share of bots can be corrected for what is missed and what is flagged wrongly.
- **Labels:** nothing more to do about them for now, they're taken as they are. Two things don't depend on them: my own bots, where the truth is certain, and batches, where chance is the comparison.
- **When to stop:** the suggestion is that if groups and new months add less than about 3 points on an unseen month, the detector is done and the second question gets answered with it. Not decided yet.

So the plan: give it a few more days, same way, and see how far it goes.

## 16. Batches after ten days: whole factories become visible

1 to 10 November 2025, accounts made since October 2024 (1.8 million). Scripts: `batches.py`, `batch_look.py`, `factories.py`. Output: [against the list](results/2025-11/batches_ten_days.txt), [chance](results/2025-11/batches_chance_ten_days.txt), [a closer look](results/2025-11/batch_look_ten_days.txt), [factories](results/2025-11/factories_ten_days.txt).

| Batch | Accounts | On the list | Explained by chance |
|---|:---:|:---:|:---:|
| 5 or more | 2,825 | 19.9% | 11% |
| 5 or more, 30 times the expected | 1,050 | 20.2% | 0% |
| 8 or more | 1,036 | 18.8% | 0% |
| 12 or more | 574 | 16.9% | 0% |

- With more days, chance accounts for even less, but large batches are listed **less** often than after three days (17% against 58% for 12 or more). The reason is the second factory below, which isn't on the list.
- **Reach stays small:** batches of 5 hold 3.0% of the listed accounts made since October 2024, batches of 3 hold 9.0%, but there chance explains 65%.

**Factory 1, known to BotBouncer in part.** 70 accounts made on 21 August 2025 between 09:00 and 10:00 UTC, in batches in 76 subreddits. 60% are listed. About 30 comments each in 25 places. The average comment length per account is 72 to 77 characters for the middle half of the accounts. Neighbouring hours look the same (28 accounts at 08:00, more on 20 August).

**Factory 2, almost unknown.** r/cats, r/OneOrangeBraincell, r/meme, r/anime_random: 249 accounts in r/cats in batches of single hours between 20 and 30 October. They waited a week or two, then wrote about 5 comments of about 62 characters in 3 or 4 places, nearly all under posts. **8 of 249 (3%) are listed.** Practically nobody had noticed them!

**Factory 3, mostly unknown.** Hours on 26 September, 4, 6 and 19 October: 15 to 20 accounts each, 24 to 59 comments per account in 15 to 26 places, average length 53 to 56 characters in the middle half. 7% to 27% listed.

Accounts that share the hour of creation, the places, the number of comments and the length to within two or three characters are not strangers to each other. I attribute each group to a single operator, which makes them BOT by my definition (docs/10). That is an inference from the numbers; nobody has read their comments, and the crowd data holds no names.

**Not every batch is a factory.** In r/CATpreparation (an exam in India, nothing to do with cats this time) 19 accounts wrote within the hour of their creation, 68% of them once, 249 characters. These look like people with one urgent question.

**Does waiting tell them apart? Only a little.** Of accounts in batches that wrote within 6 hours 14.7% are listed, after 6 to 48 hours 7.1%, after 2 to 14 days 20.9%, later 21.7%. For accounts made before November the observation is censored: the wait is only known to be "at most", since only comments from 1 November on are seen.

**Consequence for a batch rule.** It should rely on size (8 or more, where chance gives none) and on likeness inside the batch (number of comments, length, places), not on the size alone. To be built and tested with the whole month.

**Consequence for the second question.** BotBouncer's list misses whole factories. So "random" accounts in these tests hold some bots, and the false positive rates reported here constitute an upper limit.

## 17. Are the accounts of a batch alike? (2026-12-27)

Strangers who meet by chance should behave differently, and accounts from one factory shouldn't. So that's what gets tested here.

- **Habits.** For each batch three are taken: comments per account, characters per comment, share of answers to posts.
- **Reference distribution.** Their spread inside the batch is compared with 1,000 sets of the same size, drawn from up to 300 other young accounts of the same subreddit (made up to 30 days before or after, in no batch). For length and answers the drawn accounts have about the same number of comments.
- **Score.** The three chances are combined into one: strangers reach 12.6 in 5% of cases, 16.8 in 1%, 22.5 in 0.1%. This presupposes that the three habits are independent, which is only roughly true.
- **Blinding.** No name, text or label is used.

Script: `scripts/batch_alike.py`. [Output](results/2025-11/batch_alike_28_days.txt), 1 to 28 November.

| Size of the batch | Not alike (under 12.6): on the list | Very alike (22.5 or more): batches | strangers would give | on the list |
|---|:---:|:---:|:---:|:---:|
| 3 | 2.6% | 243 | 20 | 27.5% |
| 4 | 5.2% | 263 | 3 | 29.2% |
| 5 to 7 | 8.8% | 508 | 1 | 28.1% |
| 8 to 11 | 16.1% | 380 | 0 | 27.4% |
| 12 or more | 3.8% | 269 | 0 | 21.8% |

"Strangers would give" is counted for all batches of that size.

**Interpretation**

- **Likeness achieves what size alone could not.** Alike accounts are on the list 20% to 30% of the time at every size, and not only in large batches.
- **Small batches become usable.** Chance accounts for most batches of 3 or 4, but not the very alike ones.
- **Harmless waves drop out by themselves,** which is so satisfying: the least alike large batches are college forums (r/vitbhopal, r/mumbaicolleges) and a game forum (r/BingoBlitz_Official), all with nobody on the list. But a few mixed ones also drop out though 27% to 63% are listed (r/CollegeHomeworkTips, r/crafts, r/AnimalCrossing).
- **Unreported factories.** 616 very alike batches have nobody on the list (about 24 of all 1,663 would be chance). Most are probably factories that nobody reported, but nobody has read their comments.

**The rule.** Its thresholds are derived from chance and not from the list, but the table above had been seen when they were set. So September is its fair test: a batch counts if it has 3 or more accounts and a score of 22.5, or 4 and 16.8, or 8 and 12.6. Next: the whole month, and how many it adds to what the detector already finds.

## 18. Batches on the whole of November, and what they add (2026-12-27)

Output: [the rule](results/2025-11/batch_alike.txt), [against the detector](results/2025-11/batch_adds.txt), [batches by size](results/2025-11/batches_month.txt), [chance](results/2025-11/batches_chance_month.txt). Scripts: `batch_alike.py`, `batch_adds.py`. The rule of section 17 was not changed.

- The rule marks **6,754 accounts** made since October 2024. 24.3% are on the list. They are 4.7% of all listed accounts of that age. Of the random 1 in 100 that are not listed it marks 0.14%.

| Accounts with enough comments to be judged | Banned (23,131) | Random (15,000) |
|---|:---:|:---:|
| BOT by the detector | 50.6% | 3.36% |
| In an alike batch | 5.0% | 0.05% |
| BOT with both together | **51.3%** | 3.38% |

**Interpretation**

- **Super precise:** banned accounts are in alike batches about 100 times as often as random ones (7 random accounts, so this is a rough number).
- **Small marginal contribution: 0.7 points.** I had hoped for more. Of the 1,149 banned accounts in alike batches the detector already called 989 BOT. Two totally independent methods converge on the same accounts, which is good evidence that both are right, but it isn't many new bots.
- **Its real use is elsewhere:** accounts with too few comments for the detector, and factories that are on no list.
- **Not a fair test of the detector.** The numbers cover all accounts of November, also those the model learned from in other months.
- **The hypothesis of section 15 is not confirmed so far.** I hoped that groups would bring the big jump, but the banned accounts still missed are mostly not made in batches anybody can see.

## 19. Training on three months: the model learned the month (2026-12-27)

The first training on October, November and December looked better than ever (AUC 0.926 on half B). **It was wrong.** Disaggregated by month, at the 3% limit, it flagged 5.6% of the random accounts of October, 0.45% of November and 4.8% of December. The sneaky thing had learned to tell the months apart, and exploited that as a sign of a bot. Two causes were identified:

1. **Column names.** Habits that were new when October was read are called "new: ..." in the tables of October and December, and have no such prefix in November. The script took only one of the two columns, so 19 habits were missing for two months, and "missing" told the month.
2. **Unbalanced months.** 15,000 random accounts of November were kept, but about 3,000 of each other month. So anything typical for November looked human. Account age amplified it: it is known for 99% of the accounts of November, but for about 57 to 60% of the others.

**Repair.** Both names are joined into one column. Banned and random accounts carry the same weight against each other in every month. Account age is masked so that it is missing equally often for both groups within every month.

> **Lesson:** always look at each month alone. The overall number improved *because of* the mistake.

**A second correction, for the limits.** The stricter limits for busy people, new accounts and other languages were added one after the other, so a limit named 3% in reality flagged 1.1% of random accounts. They are now fitted jointly, in turns.

**The crowd in a place is left out of the model.** It added nothing (section 12), and counting it for a whole month needs more memory than my laptop has.

## 20. What helps, and what being fair costs (2026-12-27)

**What helps the model** (`scripts/what_helps.py`, [output](results/2025-11/what_helps.txt)). Every version is evaluated on the same accounts of half B, each month alone, with one limit that flags 3% of the random accounts of that month.

| Trained on | October | November | December |
|---|:---:|:---:|:---:|
| all months, with account age | 56.0% | 65.5% | 67.2% |
| all months, no age | 51.5% | 60.8% | 68.8% |
| without November, with age | 55.4% | 61.6% | 66.8% |

- **Account age** contributes about 4 to 5 points in October and November, none in December. Among accounts not known to be new it adds next to nothing, so the gain is confined to new accounts.
- **More months** add little for the older months: a month learned from the two others is judged almost as well as with itself in training. That's great for the future, because it means the model carries over from month to month.
- **Uncertainty.** The ranges are wide (about 4 points up or down for October and December, which have only 1,500 random accounts in half B).

**What the limits cost** (`scripts/limit_costs.py`, [3%](results/2025-11/limit_costs.txt), [2%](results/2025-11/limit_costs_2.txt)). Being fair isn't free, so I wanted to know the price. Until now every group (short comments, 12 or more comments a day, accounts under 180 days, other languages) had to be flagged no more often than everybody else. Limits set on half A for 3% of all random accounts, counted on half B, every month with the same weight:

| Limits | Banned found | Random flagged | random: short | busy | new | other language |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| every group equal | 41.1% | 3.1% | 2.9% | 4.0% | 1.0% | 1.4% |
| a group up to 1.5 times | 49.9% | 3.0% | 4.7% | 4.9% | 2.3% | 1.9% |
| **a group up to 2 times** | **56.9%** | **2.8%** | 6.8% | 6.9% | 3.9% | 2.1% |
| a group up to 3 times | 61.0% | 3.0% | 9.7% | 10.2% | 6.8% | 1.5% |
| one limit for all | 62.5% | 3.0% | 9.3% | 10.3% | 13.8% | 1.4% |

- **Strict parity costs 21 points.** Bots are mostly new accounts (44% of banned, 9% of random) and write short comments (56% against 26%). The limit for new accounts and the one for short comments cost the most.
- **A tolerance of twice the usual rate recovers most of it:** 16 of the 21 points, with the same number of random accounts flagged.
- Part of the random accounts flagged among new ones are bots that nobody has reported (sections 16 and 18), so the true error rate there is lower.
- The other language group requires no limit of its own in this model.
- **Limitation.** These numbers are for the model alone, and the text rules come on top. The choice between the rows was made after seeing half B, so September is the fair test.

**Question 32, still open for me to answer:** how much more often may new accounts, short writers and busy people be flagged by mistake than others? Until then the next detector is built with "up to 2 times".

## 21. The new detector: three months, new limits, batches (2026-12-27)

**What changed:** the model is trained on half A of October, November and December, with account age. A group may be flagged up to 2 times as often as everybody (working answer to question 32). Alike batches are in.

**Whole detector, old and new, on the same accounts of half B** (`scripts/compare_versions.py`; [October](results/2025-10/half_b_cap2.txt), [November](results/2025-11/half_b_cap2.txt), [December](results/2025-12/half_b_cap2.txt)). 4,000 banned and about 1,450 random accounts per month. The ages of October and December are not known here, only those of November.

| Month | Banned: BOT before | now | Random: BOT before | now |
|---|:---:|:---:|:---:|:---:|
| October | 46.3% | **60.6%** | 3.8% | 5.8% |
| November | 50.0% | **59.9%** | 2.7% | 2.9% |
| December | 56.6% | **69.2%** | 3.3% | 4.3% |

- That looks great! But these runs were made before the last two changes (few words, batches). **They must be repeated.** (Done, see section 22.)
- **Limitation.** Half B was never learned from, but the limits were chosen after seeing it. The fair test is September.
- **Weak spot found here:** random accounts with under 60 words in all were called BOT in 13.7% to 35.8% of cases (43 to 53 accounts per month). They now constitute a group with its own limit. For the model alone that is 4.1%, with the text rules 5.7%.

**Older test sets** (new model with all limits, before batches):

| Set | Bots found, before | now | People called BOT, before | now |
|---|:---:|:---:|:---:|:---:|
| Benchmark 2014 | 83 of 96 | 83 | 0 of 209 | 1 |
| June 2014 | 92 of 106 | 91 | 0 of 120 | 0 |
| Palmer 2020 | 232 of 315 | 235 | 2 of 109 | 3 |
| BotSim-24 | 369 of 426 | 367 | 28 of 600 | 25 |
| BotBouncer 2026 | 87 of 202 | 82 | 0 of 290 | 0 |
| Claude's labels | 58 of 64 | 58 | 6 of 231 | **11** |

No improvement there. These accounts have no known age, and most originate from other years. And five more people of Claude's labels are called BOT, a price to watch.

**Tried and taken back: text rules only when the model leans the same way.** On modern accounts it looked right (`scripts/rules_and_model.py`, [output](results/2025-11/rules_and_model.txt)): 56.9% banned at 3.0% random, against 57.3% at 3.8%. But of the simulated language model bots of BotSim-24 it found 15 of 426 instead of 367. Yikes. The text rules cover classes of bots that are not represented among the banned accounts.

> **Lesson:** never judge a change on banned accounts alone.

**Batches in the detector.** `data/batches.json` (made by `scripts/batch_table.py`) lists 2,482 alike batches of November in 979 subreddits: only subreddit and hour of creation, no account. An account made in that hour that writes in that place is BOT, or SUSPECT when it has too few comments to be judged. Check on 78,208 accounts: the detector finds 626 of the 627 accounts the study found, and no other. The table must be made again for every new month. November is no fair test for this signal, because the table comes from it.

## 22. With everything in it, and then frozen (2026-12-27)

**The same comparison again, now with all changes** (`scripts/compare_versions.py`; [October](results/2025-10/half_b_frozen.txt), [November](results/2025-11/half_b_frozen.txt), [December](results/2025-12/half_b_frozen.txt)). Half B, 4,000 banned and about 1,450 random accounts a month:

| Month | Banned: BOT before | now | Random: BOT before | now |
|---|:---:|:---:|:---:|:---:|
| October | 46.3% | **59.7%** | 3.8% | 5.4% |
| November | 50.0% | **59.1%** | 2.7% | 3.4% |
| December | 56.6% | **68.4%** | 3.3% | 4.1% |

It held! Against section 21 it finds about 1 point less, that's what the stricter limit for accounts with few words costs. The external sets are unaffected: June 2014 91 of 106 bots and 0 of 120 people, Palmer 2020 235 of 315 and 3 of 109, BotSim-24 367 of 426 and 25 of 600, BotBouncer 2026 82 of 202 and 0 of 290, Claude's labels 58 of 64 and 11 of 231.

**My mistake on the way:** I first compared October and December with saved results of an even older detector, so the gain was overstated. It was noticed because "before" didn't fit section 21, and the old side was run again.

**Who flags the short writers?** Random accounts that mostly write under 40 characters are called BOT in 10.3% of cases (106 of 1,030), all random accounts in 4.3% (189 of 4,373). That's 2.4 times as often, and I was aiming for at most 2. Is it the text rules? Mostly not (`scripts/who_flags.py`, [output](results/2025-12/who_flags.txt)):

| Random accounts with short comments | Whole detector | Learned model alone | Only the rules |
|---|:---:|:---:|:---:|
| October (316) | 13.9% | 10.8% | 3.2% |
| November (354) | 8.2% | 6.2% | 2.0% |
| December (360) | 9.2% | 7.5% | 1.7% |

The model's own limit allows them 6%. November is right there and October well above, and the rules put about 2 points on top. Some of these accounts will be unreported bots, but surely not all. It's a known cost and not a defect, and correcting it now would mean tuning on accounts I've already looked at.

**Frozen.** From here on nothing in the detector changes until September has been tested. No September result has been looked at, and round 3 of the bot lab had no result either when this was written. To check it later: `src` is tree `e46f3a3`, `data/learned_model.json` starts with sha256 `06ecd028d154`, `data/batches.json` with `cc92b3528426`.

**What I expect for September:** somewhat less than the numbers above, because half B helped to choose the limits, September has no batch table made from it, and the real world likes to surprise me.

## 23. September: the honest test (2026-12-27)

**Read section 24 with this one:** nearly all banned accounts in this test were only reported later, from October on, so it's harder than it should be.

The moment I was waiting for. The detector was frozen before anybody looked at September, and all three fingerprints from section 22 still matched before the test. 31,366 accounts were analysed.

**Accounts of September that appear in no other month I have** ([output](results/2025-09/frozen_test.txt)):

| | Accounts | Called BOT, old version | **Called BOT, frozen version** |
|---|:---:|:---:|:---:|
| Banned | 2,476 | 35.2% (33.4 to 37.2) | **45.1% (43.1 to 47.1)** |
| Random | 720 | 6.9% (5.1 to 8.8) | **6.9% (5.3 to 9.0)** |

Ten points more bots than the old version, for the same number of flagged random accounts. That's good. But 45% and 6.9% are clearly worse than I hoped, and I won't talk that away.

**Half B, the same measure as in section 22** ([September](results/2025-09/half_b_frozen.txt)):

| Month | Banned, old | Banned, frozen | Random, old | Random, frozen |
|---|:---:|:---:|:---:|:---:|
| **September (never seen)** | 36.0% | **43.4%** | 4.0% | **4.4%** |
| October | 46.3% | 59.7% | 3.8% | 5.4% |
| November | 50.0% | 59.1% | 2.7% | 3.4% |
| December | 56.6% | 68.4% | 3.3% | 4.1% |

**Why are the 6.9% higher than the 4.4%?** This is a selection effect: accounts that appear in no other month are special, because most of them are gone after September. In the frozen detector's labels for 2,943 fairly drawn random accounts, 3.1% of those seen again later are BOT, and 6.9% of those never seen again. Some may be bots that were removed, but I can't prove that. So 6.9% is the number for such accounts, and about 4% the number for everybody.

**Why so many fewer bots than in December?**

- **Training exposure is not the whole explanation.** The old version learned from October alone, and it still finds more in November and December than in October, and the least in September. So the banned accounts of September really are harder for my signals.
- **But part of it is.** The gain over the old version is 7 points here, and 9 to 13 in the months it learned from.
- **One place stands out.** In r/BossFights people invent names for funny pictures, in one or two words ("Gigglesnort"). 366 of the 2,476 banned accounts live there, with a median of 14 characters. The frozen version finds 135 of them, the old one 149. Like what can you even judge from two words.
- **Under 60 words in all it got worse:** 11.5% found instead of 24.1% (half B: 21.4% instead of 31.6%). It also flags fewer random accounts there, 4.1% instead of 14.3%, but that's only 49 accounts.
- **An open question:** 3,110 of the 4,000 banned accounts of half B were still active in later months. Some of them may only have become bots, or been sold, after September. In that case they're not really missed. Section 24 looks into it.

**What's good:** in other languages it finds 72.4% instead of 48.6%, and flags 2 of 50 random accounts.

**The usual studies of the month:** all signals together reach AUC 0.78 on half B ([banned signals](results/2025-09/banned_signals.txt), [sure humans](results/2025-09/sure_humans.txt), [human rules](results/2025-09/human_rules.txt)).

> **The number I now give when somebody asks how good it is:** on a month it has never seen, it finds 43 to 45% of the accounts that were banned later on, and flags about 4% of random ones.

The 68% of December is what it achieves on a month it partly learned from.

**What it means for the next version:** train on September too, watch the very short writers, and always keep one month nobody has touched. That's August now.

## 24. A mistake in my September test (2026-12-27)

I wanted to know whether the banned accounts of September were already bots in September. So I looked up when each one was first reported to BotBouncer (`scripts/report_dates.py`, [output](results/2025-09/report_dates.txt)). And there it was: **my list only had reports from October to December.** Not one from September.

So every bot that was reported and banned in September itself was absent from the test. What remained are the ones that went on for weeks or months without being noticed, so probably the harder ones, and maybe some that weren't bots yet. In October to December the list covers the same months as the comments. Consequently the decline from December to September is partly an artefact of my own making.

| First reported in | Accounts (half B) | Called BOT in September |
|---|:---:|:---:|
| October | 1,609 | 45.3% (±2.4) |
| November | 1,378 | 44.8% (±2.6) |
| December | 1,010 | 38.1% (±3.0) |

So detection decreases with the delay of the report. (Among the accounts seen in no other month, it isn't that orderly: 52%, 36%, 45%.)

**How would it look with the missing ones?** I fetched the reports of August and September, and the list grew from 163,992 banned accounts to 229,599. By luck, 33 of my 15,000 random accounts of September are among them, reported in August or September and banned. The frozen detector had called **18 of those 33 BOT (55%)**, without anybody knowing. The 95% interval extends from 38% to 70%, so this is indicative and not conclusive.

It also demonstrates that there are a few real bots among the "random" accounts that count as wrongly flagged. Not many: 3 of the 63 flagged ones in half B are on the list now, one of them still pending.

**What I did about it:**

- **August starts again from zero with the complete list.** Only 18 minutes of reading were lost. Nobody has looked at an August result, so it's still a clean test, and this time a fair one.
- **September keeps its number.** I won't replace it, but it always comes with this explanation. To repair it I'd have to read the whole month again, which I'll decide after August.
- **For every new month:** first the list of that month, then the comments.

## 25. The company an account keeps (2026-12-27)

Counting more habits of one single account yields nothing new (docs/23, section 8). So here's another kind of information, like in real life, look at who somebody hangs out with: **does an account meet known bots?** In the same threads, under the same comment, within 10 minutes, or by talking with them (`scripts/company.py`, [output](results/2025-09/company.txt)). Known bots are only the banned accounts of half A of the same month, and the test is on half B.

**They do meet more often.** Part of an account's threads with at least one known bot, mean of half B:

| | October | November | December | September |
|---|:---:|:---:|:---:|:---:|
| Banned | 25% | 27% | 24% | 18% |
| Random | 13% | 13% | 13% | 12% |

**But the place is a confounder.** Once compared with what's usual in each subreddit, no effect remains (AUC 0.48 to 0.50). Bots like certain communities, and that's where they meet. Talking with each other is rare: 2 to 3% of what banned accounts answer was written by a known bot, for random accounts it's under 1%.

**In the trees,** three runs each, limits from October to December. Banned found / random flagged:

| | October | November | December | September | September, equally strict (3%) |
|---|:---:|:---:|:---:|:---:|:---:|
| Habits | 51.0 / 3.5% | 54.9 / 2.9% | 60.0 / 3.2% | 39.6 / 3.6% | 36.1% (35.4 to 36.9) |
| **Habits and company** | 52.8 / 3.4% | **58.8 / 3.0%** | 62.5 / 2.9% | 35.8 / 2.7% | **36.5% (34.7 to 37.6)** |

- 2 to 4 points more in the months it learned from, **nothing sure on the unseen month.** So I don't take it in now.
- **It may deserve a second chance.** The signal depends on knowing current bots, and for September my list was missing the reports of that very month (section 24). August has the complete list. After the frozen detector is tested there, I can ask again.
- **A trap I fell into and noticed:** in my first count an account could meet itself in a thread. Banned accounts of half A showed 20% there and those of half B 4%. In training that would have been label leakage, so the answer on a plate. Comparing the two halves before every test is worth it.

## 26. An account against its own past (2026-12-28)

If an account gets sold, its habits should jump. One month is too short to see that (docs/15, section 15), but I have up to four. So: **how far have the habits of an account moved since the last month I have of it?** (`scripts/own_past.py`, [output](results/text_net/own_past.txt))

Accounts of November and December that were also there in an earlier month from October on. 11,392 banned and 2,118 random ones to learn from, 11,370 and 1,984 in half B. Three runs, 3% of random accounts flagged:

| | Banned found | Over a year old: banned found | Over a year old: random flagged |
|---|:---:|:---:|:---:|
| Habits of this month | 50.9% (50.6 to 51.2) | 23.0% | 1.1% |
| **And the change of all 65 habits** | 51.2% (50.7 to 51.7) | 23.0% | 1.2% |
| And the habits of the month before | 49.5% (49.2 to 49.7) | 23.5% | 1.2% |
| Only the change | 30.6% (30.1 to 30.9) | 15.7% | 2.6% |

Banned accounts do move a bit more (1.88 usual steps against 1.62, AUC 0.60). But the habits of the current month already subsume that information. **No gain, so it stays out.**

**Something else stands out here:** of the bots that are over a year old only 23% get found, and old real accounts get flagged only 1.1% of the time. For all accounts together it's 51% and 3%. So the trees have a strong prior in favour of old accounts. That's kind to real people, but it's exactly where bought accounts hide. Own limits by account age could be worth a test, together with question 32.

## 27. Own limits by account age (2026-12-28)

Section 26 showed that old bots are the blind spot. So what if every age gets its own limit? I use the stored scores of the candidate (docs/22, section 14), so nothing is trained again (`scripts/age_limits.py`).

**Published work first:** I found nobody who did exactly this for bots. The closest is FairOPT ([arXiv 2502.04528](https://arxiv.org/abs/2502.04528)): own limits by group for detectors of AI text, because one limit for all is unfair to some groups. For sold accounts there's work on Twitter ([arXiv 2010.10600](https://arxiv.org/abs/2010.10600)) and on review sites ([arXiv 2106.15352](https://arxiv.org/abs/2106.15352)), nothing on Reddit.

**The three ways,** all with 3% of random accounts flagged in total:

1. One limit for every age, as now.
2. Every age gets the same 3%.
3. The shares that find the most banned accounts in October to December, with at most 6% for any age (the "up to 2 times" of question 32).

**What I expect, written before the test:** way 2 finds more old bots, but fewer in all, because it takes flags away from new accounts, where most bots are. Way 3 wins about a point at most, because the trees know the age of an account already.

**The result** ([output](results/text_net/age_limits.txt)), candidate with phrase book, three runs, 3% of random accounts flagged in total. Every cell is banned found / random flagged, on unseen September:

| | All banned | Under 3 months | 3 to 12 months | 1 to 5 years | Over 5 years |
|---|:---:|:---:|:---:|:---:|:---:|
| **One limit** | **41.3%** | 65% / 8.8% | 53% / 4.2% | 26% / 2.8% | 11% / 1.7% |
| Same share for every age | 31.5% | 39% / 3.3% | 49% / 3.0% | 27% / 2.9% | 13% / 3.0% |
| Best shares, at most twice the total | 39.8% | 61% / 6.9% | 59% / 6.7% | 28% / 3.5% | 5% / 0.5% |

- **No way to find more bots.** One limit for all finds the most. I expected up to a point of gain from way 3, and it costs 1.5 points (1.0 to 1.9).
- **Looser limits don't uncover old bots.** Even with 3% of the accounts over 5 years flagged, only 13% of the banned ones are found. The threshold is not the problem, the trees simply don't see anything in them. Old bots require new information, not a new limit.
- **But now question 32 has a price.** New accounts get flagged by mistake about three times as often as everybody (8.8 against 3%). Holding that near twice costs 1.5 points of bots, and strict equality across ages costs 10. (In September it comes out a bit above twice, because the shares were chosen in other months.)

**A mistake on the way:** my first run showed a gain of up to 1 point. It was false. The stored table of ages was made while September was only partly read, so 70% of its accounts had no age. The large group "age unknown" gave it away. Now the ages of September come from the complete month. Any other script that takes September ages from `account_extra.parquet` has the same hole.

## 28. August: the second honest test (2026-12-28)

**Written while the last hours of August are still being read. No August result exists yet.** The frozen detector is the one of section 22: `src` is tree `e46f3a3`, `data/learned_model.json` starts with `06ecd028d154`, `data/batches.json` with `cc92b3528426`. This time the ban list was complete before the first comment was read (section 24), so the bots reported in August itself are in it.

**In this order:** the frozen detector on accounts seen in no other month, then on half B, both against the old version. Then the candidate (docs/22, section 14) on half B. Then the partner rule (docs/23, section 13).

**What I expect:** a bit more than in September, because the bots that get noticed quickly are in the list now. About 48% of the banned accounts seen in no other month, about 47% in half B, and about 4% of the random accounts of half B flagged. The candidate finds about 4 points more than the trees now have, equally strict.

### The frozen detector on August

All three fingerprints still matched right before the test. 39,164 accounts were analysed.

| | Accounts | BOT, old version | **BOT, frozen version** | What I expected |
|---|:---:|:---:|:---:|:---:|
| **Seen in no other month:** banned | 4,000 | 41.0% (39.5 to 42.5) | **46.1% (44.5 to 47.6)** | 48% |
| Seen in no other month: random | 695 | 4.9% (3.3 to 6.5) | **5.9% (4.2 to 7.8)** | |
| **Half B:** banned | 4,000 | 35.4% (34.0 to 36.9) | **40.0% (38.5 to 41.5)** | 47% |
| Half B: random | 1,437 | 2.4% (1.7 to 3.3) | **3.2% (2.4 to 4.2)** | 4% |

Output: [seen in no other month](results/2025-08/frozen_test.txt), [half B](results/2025-08/half_b_frozen.txt).

- **September wasn't luck.** The result replicates: two unseen months, nearly the same number, 45% and 46% of the banned accounts that appear in no other month.
- **For half B I was wrong,** 40% instead of 47%. Here is why.

**When were they reported?** (`scripts/report_dates.py`, [output](results/2025-08/report_dates.txt)) This time the list is complete, and it makes a huge difference:

| First reported in | Half B: accounts | Called BOT in August | Seen in no other month: accounts | Called BOT |
|---|:---:|:---:|:---:|:---:|
| **August** | 1,411 | **56.3% (±2.6)** | 2,416 | **57.2% (±2.0)** |
| September | 515 | 40.6% (±4.2) | 881 | 38.9% (±3.2) |
| October | 633 | 22.7% (±3.3) | 120 | 25.0% (±7.7) |
| November | 869 | 32.2% (±3.1) | 464 | 12.3% (±3.0) |
| December | 572 | 30.2% (±3.8) | 119 | 25.2% (±7.8) |

- **Of the bots that people noticed in that same month, the detector finds 56 to 57%,** without ever having seen the month.
- **Detection declines with the delay.** The later an account gets reported, the less there is to find in August. Some of them probably were still people then, or sleeping. I can't prove which ones. But some are also simply the harder bots, so 57% isn't "the real number", it's the number for bots that show themselves.
- **Composition.** Half B has more of the late ones (65% against 40%). That accounts for most of the gap between 40 and 46%.

**What got worse:** r/BossFights again, where people invent names for funny pictures in one or two words. The old version finds 25% of the 335 banned accounts there, the frozen one 5%. Under 60 words in all: 22% before, 11% now. I made it careful with people who write very little, and this is the price.

**The usual studies of the month:** all signals together have an AUC of 0.79 on half B, the detector's score 0.76 ([banned signals](results/2025-08/banned_signals.txt), [sure humans](results/2025-08/sure_humans.txt), [human rules](results/2025-08/human_rules.txt)).

> **The number I give from now on:** on months it has never seen, it finds about 46% of the banned accounts that show up in no other month, 57% of those reported in the same month, and flags 3 to 6% of random accounts.

## 29. Old accounts are the hole (2026-12-28)

I thought I was hunting a wave in August, and found something much more useful. The banned accounts that evade every signal are **old**, about three years in the median. The ones Deckard finds are one or two months old. So I counted it properly: half B, 3% of the random accounts flagged, Deckard as frozen (`scripts/found_by_age.py`, [output](results/2025-08/found_by_age.txt)). Deckard doesn't get to see the age.

| Age of the account | Share of all banned (August / September) | Banned found | Random flagged |
|---|:---:|:---:|:---:|
| Under 1 month | 23% / 16% | **69.5% / 76.9%** | 7.0% / 11.9% |
| 1 to 6 months | 23% / 30% | 62.4% / 74.6% | 6.5% / 7.0% |
| 6 months to 2 years | 15% / 15% | 39.0% / 37.3% | 3.7% / 3.8% |
| **Over 2 years** | **39% / 39%** | **21.1% / 15.0%** | 2.1% / 1.8% |

**Woah.** So on new accounts Deckard is already pretty good! The deficit is concentrated almost entirely in one group: old accounts, and they're two out of five. (A look at the other side, too: new random accounts get flagged more often. Some may be bots that nobody has reported, but that needs watching.)

**Are they old account farms?** For a moment it looked like it: about a quarter of the missed ones seemed to be made on just five days. I got excited, and it was nothing (`scripts/birthdays.py`, [output](results/2025-08/birthdays.txt)). It was an artefact of my calibration: everything from before July 2018 gets the same date in my table, and January 1st, 2023 is a jump in Reddit's own numbering, which random accounts have too. Without those:

| Accounts made in an hour with at least 4 others of the same group | August | September | November |
|---|:---:|:---:|:---:|
| Banned, under 180 days old | **51.1%** | **31.6%** | **61.2%** |
| Random, under 180 days old | 0.8% | 1.1% | 0.3% |
| Banned, over 2 years old | 1.5% | 1.7% | 1.7% |
| Random, over 2 years old | 1.8% | 1.9% | 1.5% |

(There are three to seven times as many banned young accounts as random ones, so a part of that gap comes from the numbers alone. The old groups are the fair comparison.)

**New bots are made in batches. Old banned accounts weren't:** the distribution of their birthdays is indistinguishable from that of normal people. So they probably *were* normal people's accounts once, and got bought or stolen, or a person is still behind them and got banned anyway. I can't tell which yet.

**And that fits with my idea from this afternoon** (random months from other years, docs/24, point 17). An account banned in 2025 that was already there in 2022 has a past, and there I could see who it used to be. Comparing with the month before brought nothing (section 26), but maybe a month is just too short and the account had changed hands long before. Three years back could be a different story.

---

<sub>← [Short Comments and the Learned Model](17_Learned_Model.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Open Archives, and Why This Project Needs Them](19_Open_Archives_and_Why_They_Matter.md) →</sub>
