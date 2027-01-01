# Where It Stands

Last updated: 2026-12-31. **Start here.** This page gets updated at the end of every working day, so I (and Claude Code) can jump straight back in.

---

## What this is about

A research study that may one day become a paper, on two questions:

1. Can a bot be told from a human on Reddit, and how accurately?
2. How much of Reddit is humans talking to humans? Does the dead internet theory hold there?

## Done so far

- V1 went through a full audit, and most of what was wrong is fixed ([docs/08](08_V1_Audit_and_V2_Research_Log.md)).
- There's an offline benchmark: 96 automated bots and 209 humans from 11 days of June 2014 ([docs/09](09_Data_Sources_and_Benchmark_V2.md)).
- I settled what a bot *is*, after six surprisingly tricky questions ([docs/10](10_Definition_and_Dead_Internet_Plan.md), section 2).
- Every signal was measured on its own ([docs/12](12_Signals_and_Weights.md), section 2).
- Datasets, earlier studies and news are collected for a paper ([docs/11](11_Research_Evidence.md)).

## How far it has come (2026-12-27)

This is the table I like to look at when things feel slow. The first three rows compare exactly the same accounts.

All the big numbers of the project, from gigabytes to bots, are in [docs/25](25_The_Project_in_Numbers.md).

| Test | Early version | Now |
|---|---|---|
| Accounts banned in 2025 and 2026, 20+ comments (BotBouncer 2026) | 0 of 202 | 84 of 202 |
| Openly automated bots of 2014, names hidden | 58 of 94 | 79 of 94 |
| People in the 2014 benchmark called BOT | 2 of 209 | 0 of 209 |
| Banned accounts of October 2025 | 8.9% (first four days of the month) | 42.7% (whole month, half B) |
| Random accounts of October 2025 | 1.8% (first four days) | 3.3% (whole month, half B) |
| **Banned accounts of December 2025, unseen month and accounts** | | **49.4%** of 19,601 |
| **Random accounts of December 2025, unseen** | | **4.2%** of 9,066 |
| **November 2025 (11.6 days), unseen, both versions on the same accounts** | 56.4% banned, 6.0% random | 47.8% banned, 6.3% random. Without one factory of 561 accounts: 47.7% before, 57.4% now |
| **September 2025, unseen, both versions on the same accounts** (docs/18, sections 23 and 24) | 35.2% banned, 6.9% random | **45.1% banned, 6.9% random.** All accounts of half B: 43.4% and 4.4% |
| **August 2025, unseen, with the complete ban list** (docs/18, section 28) | 41.0% banned, 4.9% random | **46.1% banned, 5.9% random.** Reported in August itself: 57%. All accounts of half B: 40.0% and 3.2% |
| **AI accounts of the CMV experiment, made by strangers** (docs/23, section 4) | | 20 of 23, and 1 of 134 real debaters (habits without times, not the whole detector) |

| Goal | State |
|---|---|
| 1. Tell bots from humans, and how accurately | Well on the way. Old bots: most are found. Modern banned bots: a bit under half, on an unseen month (docs/18, section 23) |
| 2. How much of Reddit is human with human | I have the definition and a plan (docs/10), and a first, careful estimate: about 0.5% of the accounts with 10 or more comments a month are known and banned, at most about 0.8% more hidden ones of the same kind (docs/10, section 7). Bots that look like nobody known are missing in it |

## What I want, always

- **Leave something behind for the open internet:** an open count of bots on Reddit with an honest range, an open detector, and data without names (docs/19, and as a story docs/20).
- New signals and new weights from data, all the time.
- New behaviours for my own lab bots, and then a good look at what they do. Plan: docs/15, section 12.
- After every result, it should be clear where it's saved.
- **Every detector version gets its own cool name, and I choose it.** No numbers in a row, that's monotonous (2026-12-28).
- **Every exact detail goes into the records, at the same time as the work:** settings, versions, seeds, hardware, prompts, steps, sources, and mistakes. Whatever gets said or built is written down too. For research that's the important part (2026-12-28). The shared settings are in [docs/26](26_Methods_in_Detail.md).

## Decisions in force

| Topic | Decision |
|---|---|
| Free local models as bots | **Yes, a good trick.** Try several, better ones too, made smaller (quantised) so that they run on my 4 GB card (2026-12-28, docs/15, section 19) |
| Research or extension | **Research first.** The best detector may be large, as long as it runs on my laptop. A light version for the extension can follow (2026-12-28) |
| Storage | Months are kept whole in a separate folder on a second disk. Plan: a private Kaggle dataset as backup, public only without names and text (docs/13, last section) |
| Batches (same creation hour, same place) | **Goes into the detector.** Not by size alone: the accounts must also behave alike (docs/18, sections 14 and 16) |
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | A few people wrongly flagged are acceptable if many more bots are caught. Always report both |
| Very even comment length | Medium signal, in the code. Can decide alone |
| Agreeing, rarely saying "I" | Weak signal, in the code. Only supports fairly even length |
| Human words (I, was, would, you, numbers, swearing ...) | In the code. Only protect people, in the agreeing rule. Never label a bot |
| Plain style: never does what people do now and then | Medium signal, in the code. Can decide alone (docs/15, section 8) |
| Learned model | In the code, decides alone. Trained on half A of October to December 2025 and the bot lab (docs/18, sections 21 and 22). Limits: 3% of random accounts for BOT, 5% for SUSPECT (question 31, docs/17) |
| Where an account writes | Only support, never BOT alone (question 30, docs/17) |
| Build order | Automated single accounts first, groups working together later |
| Data | Use every useful source and year. I will free up storage |
| Live collection | Paused |
| Same comment every time, for 7 or more days | BOT, hard rule, in the code. Erased comments do not count |
| 48 hours without a 3-hour break, or 96 hours without a 5-hour break | BOT, hard rule, in the code |
| Comments that resemble each other | Strong signal, in the code. BOT only with a second sign |
| Bot-like name | Small signal, never enough |
| New data | Use every bot list and dataset I can find, and reference it in docs/13 |
| Template comments | Signal only. Moderators are HUMAN if they also write ordinary comments |
| Comments read per account | All available |
| Messages of games and apps | Ignored, like erased comments (`data/platform_messages.csv`) |
| Replies: whether and how fast | Only add to a score of 0.25 or more. Never lower one |
| Erased comments | Ignored. Use the conversation around them |
| Scoring weights | The four layer weights are **not changed yet**. Single signals have changed, see docs/12, section 10 |

## How this work goes on by itself

I decided on 2026-12-27 that this runs for a few days without me stepping in. Claude Code does everything without being told again, and only reports **major news**. The full plan, with the rules of a fair test, what helped, what didn't, and the open ideas, is in **[docs/24](24_Work_Plan.md)**. In short, every round: data, search for published work, something new, look at the misses, new bots with Claude and Gemini, train, test fairly, upgrade, write everything down, push.

## Start here next time

**Running again since 2026-12-28, midday:** the August download, and round 6 of the bot lab (docs/15, section 18; its bots go to `data/external/bot_lab_6`). **Gemini is complete since 2026-12-29: Deckard finds 74 of its 80 bots, the detector now 41 (docs/15, section 20).** The command was: `LAB_ROUND=6 .venv/bin/python scripts/lab_round2.py run MODEL 0-39 3`. First result: bought accounts, frozen detector 2 of 36, candidate 23 (docs/22, section 16).

- **Download:** August is complete, and the frozen detector is tested on it (docs/18, section 28). **July 2025 is being read now, and nobody looks at it before the next detector is frozen,** first its ban list, then its comments: the new month nobody may look at before the next detector is frozen. Start it again with step 1, with `2025-07` instead of `2025-08`.
- **REMINDER FOR 2026-12-30: measure the crowd** (docs/24, section 5, point 23; docs/10, section 8). Say it to me first thing. Until then, and beside it, the detector keeps getting better until nothing brings a significant gain any more (point 22).
- **STOPPED ON PURPOSE in the night to 2026-12-29, everything is saved. The plan for the next start:**
  1. Connect New Volume, then run `data/external/work/start.sh` in the background: June 2025 goes on, and its three frozen exams follow (docs/22, sections 31 and 33). Start the two Gemini runners and the hourly round again.
  2. **The survey lists are ready since 2026-12-29** (docs/14, last section; `data/external/survey/to_send`). The answers of the readers go into `data/external/survey/answers`, then `scripts/survey.py read`. Under 20 readers there's no conclusion.
  3. Go on with the best detector I can get: new clues from the posts, own bots of all times and kinds, old school ones from before ChatGPT too (docs/24, section 5, point 20), and the bought account that writes little. The regular process goes on the same way: new data sets, clues, signals, weights, fair tests.
  4. When it's as good as it gets: freeze it, measure both its errors, and count the bots (point 18).
- **The crowd can be measured now (`scripts/measure_crowd.py`, docs/10, section 8): first answer, roughly 1 to 5% hidden bots** among active accounts of July to December 2025. To be repeated with the final frozen detector.
- **July 2022 is read and tested (docs/22, section 38).** Deckard flags 1.7% of the random people of 2022. The old banned accounts he misses write like the same person as in 2022, so many may be real people. **Checked 32 by hand on 2026-12-29: none looks like a bot, not even those Deckard finds (docs/14). The control: I spot 5 of 10 sure bots, so the old ones are most likely people. Every result now gets a second number without these doubtful accounts (docs/14).**
- **THE BEST DETECTOR IS NOW THE STRICTER ARGUS (2027-01-01, docs/27, section 17), name still open.** January 2026, same accounts as Basanos: "almost surely" 59.9% of the banned and 1.19% of the random ones (Basanos 54.1 / 1.16), with "maybe" 76.6 / 6.17%. All four rules passed. Files `strict_argus.joblib` and `best_team.joblib`. February was stopped on purpose, its comments can go on from a saved point. **The detector is finished with the data I have. Next: the second question goes on, when I say so.**
- **The sharper count (2027-01-01, docs/10, section 12):** hidden bots write 1.7% of the comments (0.9 to 2.6), 1.6% of the accounts (1.1 to 2.3). New method, passed its exam on made-up crowds, a third narrower. With the older confirmed bots as ruler 5.7% (2.6 to 10).
- **Conversations, posts, communities (2027-01-01, docs/10, section 11):** hidden bots can't be counted there, the test failed twice. Known bots in January 2026: 1.15% of the comments, about 10% of the posts, 0.79% of the replies answer one. Calculated, not measured: both ends human in about 93 to 97 of 100 replies.
- **BASANOS PASSED JANUARY 2026, all five goals (2026-12-31, docs/27, section 4):** "almost surely" finds 54.1% of the banned accounts and hits 1.2% of the random ones, with "maybe" 72.9% / 5.8%. **Second Markov exam: failed two of four goals, the old judge stays for good. Quiet accounts: not passed for verdicts,** only for a count with their own ruler, if that passes a test (docs/27, section 13). **Five new clues, among them a language network that reads whole accounts: none passed (docs/27, section 14). So the final version is Basanos as he was frozen (docs/27, section 15).** **Comments can be counted, the test on mixed crowds passed (docs/10, section 9).** The last seven ideas brought nothing, all concepts are on one page now (docs/28). **A candidate waits: Argus alone with stricter limits, +5.9 points on 2025, not proven (docs/27, section 16).** His exam would be February 2026. **THE COUNT IS DONE (docs/10, section 10): hidden bots write about 2.75% of the comments (0.06 to 5.43%), the known ones 0.3 to 1.2% on top. About 3 of 100 comments, no trend, and invisible AIs aren't in it.** Next: the candidate's exam on February 2026 (needs space on New Volume), and the survey answers.
- **BASANOS IS FROZEN (2026-12-29, docs/27; called Gom Jabbar for a few hours): my best detector, a team of three judges.** `best_team.joblib`, sha256 `00045a45ce1c545d…`, on New Volume, never on GitHub. Mean of July to December: "almost surely" finds 40.8% of the banned accounts and hits 1.0% of people; the detector before found 50.5% but hit 3.8%. Old times: 98% of the real GPT-2 bots and all 28 real Markov bots of the exam. **The final proof is done, see the line above.**
- **JUNE IS READ AND TESTED (2026-12-29, docs/22, sections 40 and 41).** Argus who reads titles passed his own exam, but inside the complete detector he is only +0.9 points better (interval -0.8 to +2.8), so nothing is switched on. **Listening to the hand rules brought Argus nothing. Alone he's as good as the whole detector in June and much fairer to heavy posters; when both say BOT, only 0.9% of random accounts are hit (section 42). Next exam: January 2026, needs about 40 GB of space first (docs/24, point 16).** The surprise judge finds 98% of unseen real GPT-2 bots (docs/23, section 19), only for old months.
- **JULY IS PASSED (2026-12-28).** Deckard 40.3 instead of 35.5% (all accounts: 37.1 instead of 32.4%). Argus 42.8 instead of 37.1% at equal strictness; the 59.8% first reported were measured on too easy accounts (docs/22, sections 28 to 31). **Deckard is built in (`src/models/deckard.py`) but not switched on: alone he brings hardly anything to the complete detector (docs/22, section 32).** The hand rules with a calendar passed July too (docs/23, section 15). **Next: the exam on June 2025, the new untouched month: nobody looks at it before. Two frozen versions take it: Argus (`argus_six.joblib`, docs/22, section 31) and Argus that also reads the titles (`argus_reads.joblib`, +4.4 points in 6 of 6 months, section 33).**
- **Detector: frozen** (docs/18, section 22). It has passed August, and so has the candidate: the phrase book version finds 44.2% instead of 39.1%, equally strict (docs/22, section 17). **The next detector is built and frozen, and it's called Deckard** (docs/22, section 18, with its fingerprint; its file is `next_1.joblib`). In the lab it finds 83 of 96 new bots, the trees now 52. July is its exam. **It must not replace the hand rules:** Deckard finds only 14 to 18% of the bots from before ChatGPT, the hand rules get 75 to 86% (docs/23, section 14). They have to work together. With a judge for the **posts** beside it, it's called **Argus**. That one brought 3.7 points on August, and then **nothing on September** (sections 20 and 21). It still takes the July exam as promised, but I don't count on it. The frozen one stays in `src` until the new one has passed July.
- **Bot lab:** round 5 is complete. The frozen detector finds 82 of 120 (docs/15, section 17). The candidate finds 104, and 23 instead of 13 of the 36 bought accounts (docs/22, section 15). After that: round 6, against bought accounts.
- **Best new idea:** how close an account writes to known bots (docs/23, section 12), 6 points more on unseen September. The candidate for the next detector (`scripts/next_detector.py`, docs/22, section 14) puts it together with the phrase book, the twins (docs/22, section 13) and two judges. It's tested on September: 40% instead of 36%, equally strict, and four times fewer busy real people flagged. Next: round 5, then August.
- **Question 32 is still open** (docs/18, section 20): how much more often is it OK to wrongly flag new accounts, short writers and busy people? Working answer: up to 2 times. **Now it has a price** (docs/18, section 27): holding new accounts near twice costs 1.5 points of bots, treating every age the same costs 10.

**In this order:**

0. **After a restart of the laptop:** connect New Volume first (click it in the file manager, or `udisksctl mount -b /dev/nvme0n1p4`). Without it nothing works.
1. **Check the download:** `tail logs/read_months.log`. If it stopped: `BIG_DISK="<second disk>/reddit-bot-data/months" sh scripts/read_months.sh 2025-08`. The second disk has to be mounted. A month that got cut off goes on from its last saved state, a few minutes back.
2. **Check that all is well** with the commands under "Setup" below. All 169 tests should pass.
3. **Go on with the bot lab and the open ideas** of docs/24, section 5, while the download runs. First: round 6 against bought accounts, and groups of accounts by one operator. (Own limits by account age: tested on 2026-12-28, no gain, docs/18, section 27.)
4. **When August is complete: test the frozen detector on it before anything else.** `scripts/compare_versions.py` with unseen accounts, then with `half`, and `scripts/report_dates.py`. Then `scripts/banned_signals.py FOLDER/signals.parquet`, `scripts/sure_humans.py FOLDER/signals.parquet` and `scripts/human_rules.py FOLDER`. The output goes to `docs/results/2025-08`.
   Last on August: **the partner rule**, fixed on 2026-12-28 before anybody looked (docs/23, section 13): same hour, likeness over 0.9, at least 1 point more for at most 0.3 points more random accounts flagged.
5. **Then build the next detector:** two judges (habits alone, or habits with the phrase book inside, docs/22, sections 8 and 11), taught by half A of all months and the lab bots of all rounds except the kinds kept out, plain trees outside of English, the full phrase book and the writing style model (docs/22, section 14), sudden change as a hint. It may be large: research on my laptop comes first, a light version for the extension later (docs/24). Freeze it, and test it on a month it hasn't seen.
6. **Then a new untouched month.** The Hugging Face copy of the comments ends with December 2025 (checked again on 2026-12-28; only the posts go on until February 2026). July 2025 is there, and for 2026 I need a source that can be read in pieces (the download links of Arctic Shift), and soon, because the doors are closing (docs/19).
7. **Still to decide:** when to stop improving the detector and begin goal 2 (docs/18, section 15).
8. **Later:** the label check by hand (docs/14), `scripts/platform_messages.py`, October and December read again with account numbers, and the dead internet measurement.

PyTorch is installed in `pytorch/packages` on the second disk (use it with `PYTHONPATH`), and the data of the text network and the phrase book is in `pytorch/net`.

**Before every push:** `.venv/bin/python data/external/check_before_push.py` looks for private data and names of real accounts. "users" and "00468" are harmless. The working files of 2026-12-26 are in `data/external/work_2026-12-26`.

**Reminder for later:** a really long run over much more data, either on bigger storage or by download, analyse, delete. Then fix the signals and weights with it.

**Setup, already on my laptop:** Python is in `.venv`, the June 2014 data in `data/external/june_2014`, and all comments of 1 to 11 June in `data/external/june_11days`. To check it:

```
.venv/bin/python -m pytest -q
.venv/bin/python scripts/all_sets.py --june data/external/june_2014
.venv/bin/python scripts/all_sets.py --few
.venv/bin/python scripts/own_labels.py data/external/june_2014
.venv/bin/botid benchmark
```

The older plan, and how much of it is done:

1. **Decide on the signals**, one question at a time: keep, rebuild or drop. Repeated and erased comments are decided (docs/12, sections 3 and 4). The sleep rule is decided and in the code (section 5). Templates are only a signal (section 7). Bursts and sleep are gradients (section 5). Names count little (question 15). Accounts labelled by others are the new test (section 9): no expert or verified person is called BOT. Resemblance is in (question 16). Even comment length counts on its own (question 17). Agreeing and rarely saying "I" support fairly even length (question 18).
   - The same-comment rule is in the code and skips erased comments (question 19).
   - **Label check (question 20):** I'll do it by hand later, before the weights are final (docs/14).
   - **Being tested:** how accounts behave in conversations (docs/12, section 9). "Never answers anyone" is in the code. Replies only add to other signals. As a group, conversations are the best signals on modern bots.
   - Every version of every rule is in docs/12, section 10.
2. **Decide on the weights**, later, using only the `dev` half.
3. **Get newer data.** This one took off: whole months of 2025 are being read now. Still to do is a study of why and when people erase their comments, which I find kinda strange and fascinating. Arctic Shift has monthly downloads up to November 2026 (docs/11, section 2).
4. Rebuild the automated score, then test it on new accounts.

## What still bugs me

- **The detector still misses more than half of the modern bots.** On unseen accounts of September 2025 it finds 45.1% of the banned ones and flags 6.9% of the random ones (half B: 43.4% and 4.4%). The very first look, in October, gave 8.9% and 1.8%. This is the main problem.
- **Bought accounts get through:** 6 of 36 found in round 4 of the bot lab (docs/15, section 16).
- **A language model that plays a person well gets away.** If a whole family of AIs is missing from the training, the habits find 17 of 40 and the phrase book only 5 (docs/22, section 11).
- **People writing in other languages:** in December they were flagged about three times as often as English writers (10 of 106 against 3.3%). In September, with the newer version, it was 2 of 50 and 0 of 97. That looks repaired, but these are few accounts, so I keep watching it.
- No person has done the label check yet (docs/14).
- Reading full histories page by page is untested on live sources, because all of them were down on 2026-12-24.
- Accounts that erased most of their comments can't be judged by the replies they got yet. That needs whole threads.
- Hidden bots exist. Four were found that people really believed, and the detector only gives them SUSPECT (docs/12, section 6).
- Only 6 of 225 influence accounts are found.
- The benchmark labels come from one reviewer, Claude. A second pair of eyes should check them.
- The benchmark is old, short, and only has easy bots.
- The live sources were down when last checked on 2026-12-23.

## What is not in the repository

These files stay on my laptop, because they contain real people's names and comments:

| File | How to get it back |
|---|---|
| `data/archive.sqlite` | `botid build-archive` |
| `data/external/june_2014/` (325 MB) | `python scripts/build_june.py`, see the top of the script |
| `data/external/june_11days/` (1.1 GB) | `python scripts/identical_comments.py build FOLDER`. Run it again if the download breaks off |
| `data/external/reddit_ira_2018/` | [Download link](https://github.com/ALCC01/reddit-suspicious-accounts) |
| Full June 2014 window | `python scripts/population_2014.py build FILE` |

## The names

I like my projects alive, so the detectors have real names, and I pick them.

| Name | What it is | Where the name comes from |
|---|---|---|
| **Deckard** | The detector frozen on 2026-12-28. Reads comments: habits, writing style, phrase book. File `next_1.joblib` (docs/22, section 18) | Rick Deckard from *Blade Runner* (1982), who has to tell artificial humans from real ones. The film never quite says if he is one himself |
| **Argus** | Deckard plus the posts. Frozen the same day. The first version was good on August and useless on September (`posts_of_next_1.joblib`, docs/22, section 20). The second one learned from five months and helped in 5 of 5 (`argus_of_next_1.joblib`, docs/22, section 22). Measured cleanly the second one finds 42.8 instead of 37.1% in July and is much fairer to people who post a lot (docs/22, section 31). Its exam is June 2025 | Argus Panoptes, the giant with a hundred eyes from the Greek myths. Some of them are always awake |

The older versions never got a name. In the docs they're "the frozen detector" or "the trees now".
