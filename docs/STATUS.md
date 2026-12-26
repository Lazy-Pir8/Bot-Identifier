# Where We Are

Last updated: 2026-12-26. **Start here.** Update this file at the end of each working day.

---

## Goal

A research study, possibly a paper, on two questions:

1. Can a bot be told from a human on Reddit, and how accurately?
2. How much interaction on Reddit is human with human? Does the dead internet theory hold there?

## Done so far

- V1 audited, and most of its faults fixed ([docs/08](08_V1_Audit_and_V2_Research_Log.md)).
- Offline benchmark built: 96 automated bots and 209 humans, 11 days of June 2014 ([docs/09](09_Data_Sources_and_Benchmark_V2.md)).
- Definition of a bot agreed after six questions ([docs/10](10_Definition_and_Dead_Internet_Plan.md), section 2).
- Each current signal measured alone ([docs/12](12_Signals_and_Weights.md), section 2).
- Datasets, earlier studies and news recorded for a paper ([docs/11](11_Research_Evidence.md)).

## How far we are (2026-12-26)

Only the same accounts are compared in the first three rows.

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

| Goal | State |
|---|---|
| 1. Tell bots from humans, and how accurately | Well on the way. Old bots: most are found. Modern banned bots: about half, on an unseen month (docs/17) |
| 2. How much of Reddit is human with human | Definition and plan exist (docs/10), no measurement yet. It needs a known error rate, and a way to correct for it |

## Standing wishes

- New signals and new weights from data and analysis, continuously.
- New behaviours for our own bots, then analyse their data. Plan: docs/15, section 12.
- After every result, say where it is saved.

## Decisions in force

| Topic | Decision |
|---|---|
| Storage | Months are kept whole in a separate folder on a second disk. Plan: a private Kaggle dataset as backup, public only without names and text (docs/13, last section) |
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | A few people wrongly flagged are acceptable if many more bots are caught. Always report both |
| Very even comment length | Medium signal, in the code. Can decide alone |
| Agreeing, rarely saying "I" | Weak signal, in the code. Only supports fairly even length |
| Human words (I, was, would, you, numbers, swearing ...) | In the code. Only protect people, in the agreeing rule. Never label a bot |
| Plain style: never does what people do now and then | Medium signal, in the code. Can decide alone (docs/15, section 8) |
| Learned model | In the code, decides alone. Trained on half A of October 2025 and the bot lab. Limits: 3% of random accounts for BOT, 5% for SUSPECT (question 31, docs/17) |
| Where an account writes | Only support, never BOT alone (question 30). Tested, goes in after the December test (docs/17) |
| Build order | Automated single accounts first, groups working together later |
| Data | Use every useful source and year. We will free up storage |
| Live collection | Paused |
| Same comment every time, for 7 or more days | BOT, hard rule, in the code. Erased comments do not count |
| 48 hours without a 3-hour break, or 96 hours without a 5-hour break | BOT, hard rule, in the code |
| Comments that resemble each other | Strong signal, in the code. BOT only with a second sign |
| Bot-like name | Small signal, never enough |
| New data | Use every bot list and dataset we can find, and reference it in docs/13 |
| Template comments | Signal only. Moderators are HUMAN if they also write ordinary comments |
| Comments read per account | All available |
| Messages of games and apps | Ignored, like erased comments (`data/platform_messages.csv`) |
| Replies: whether and how fast | Only add to a score of 0.25 or more. Never lower one |
| Erased comments | Ignored. Use the conversation around them |
| Scoring weights | The four layer weights are **not changed yet**. Single signals have changed, see docs/12, section 10 |

## Start here next time

**State on 2026-12-26, evening:** work goes on again, and the download is running (check it). Questions 1 to 31 are answered. October 2025 is complete and analysed (docs/12, section 9, "All of October 2025"). The learned model is in the detector (docs/17).

**When we start again, in this order:**

1. **Start the download again, in the background:** `sh scripts/read_months.sh`. It skips October and reads December, then November, then September. About 4 hours a month, 38 GB of traffic, 0.5 GB kept. Laptop plugged in, lid open, 2 GB or more free (3.0 GB at the pause). Progress: `tail logs/read_months.log`. A month that is cut off starts again from its beginning.
2. **Check that all is well:** the commands under "Setup" below. Expected: 161 tests pass, benchmark 84 of 96 bots and 0 of 209 people.
3. **Done: questions 30 and 31.** Place only as support, limits 3% and 5%.
4. **Done: conversation signals in the learned model.** No real gain, not adopted (docs/17, "Added later"). Next while December is read: groups of accounts that work together. Careful: we keep every reported account but only 1 in 100 of the others, so "banned accounts meet each other more often" is partly made by our own sample. A fair test needs every commenter of the same threads.
5. **Done: the December test, 18 new signals, a model trained on two months, fairer text rules, and a first November test** (docs/17, last section, and docs/18).
   **Next, in this order:**
   - Download: `BIG_DISK="<second disk>/reddit-bot-data/months" sh scripts/read_months.sh 2025-11 2025-09 2025-08`. The second disk must be mounted.
   - **Signals for groups:** a place where many accounts with the same habits appear within days (r/Catnames, r/BossFights).
   - Then `scripts/build_months.py` for November, train again, and test on September and August, which nobody has looked at. In the part of November from 12 November on, only the accounts are unseen.
   - Round 2 of the bot lab: the prompt for Gemini is in docs/16, section 7.
   - Read October and December again onto the second disk, so that all random accounts are kept.
6. **For each finished month:** `scripts/banned_signals.py FOLDER/signals.parquet`, `scripts/sure_humans.py FOLDER/signals.parquet`, `scripts/human_rules.py FOLDER`. Save the output in `docs/results/MONTH`. Then `scripts/platform_messages.py`, which changes a file the detector reads, so only after the December test. It has not been run on the whole of October either.
7. **Then:** train again on all months. More own bots from other models, above all with very short comments (0 of 4 found). Groups of accounts working together, starting from the naming accounts of r/BossFights. The rule "never answers anyone" for other languages. People who write only emojis are flagged too often (12.9% of 70).
8. **Later:** the label check by hand (docs/14), and the dead internet measurement.

**Before every push:** `.venv/bin/python data/external/check_before_push.py` looks for private data and names of real accounts in the changes. "users" and "00468" are harmless. Working files of 2026-12-26 are in `data/external/work_2026-12-26`.

**Reminder, for later:** a long run over much more data, either on bigger storage or with download, analyse, delete. Then fix the signals and the weights with it.

**Setup, already on our computer:** Python is in `.venv`, the June 2014 data in `data/external/june_2014`, and all comments of 1 to 11 June in `data/external/june_11days`. Check that all is well with:

```
.venv/bin/python -m pytest -q
.venv/bin/python scripts/all_sets.py --june data/external/june_2014
.venv/bin/python scripts/all_sets.py --few
.venv/bin/python scripts/own_labels.py data/external/june_2014
.venv/bin/botid benchmark
```

1. **Agree on signals**, one question at a time: which to keep, rebuild or drop. Repeated and erased comments are decided (docs/12, sections 3 and 4). The sleep rule is decided and in the code (section 5). Templates are a signal only (section 7). Bursts and sleep are gradients in the code (section 5). Names count little (question 15). Accounts labelled by others are the new test (section 9): no expert or verified person is called BOT. Resemblance is in the code (question 16). Even comment length counts on its own (question 17). Agreeing and rarely saying "I" support fairly even length (question 18).
   - The same-comment rule is in the code and skips erased comments (question 19).
   - **Label check (question 20):** done by hand later, before the weights are final (docs/14).
   - **Being tested:** behaviour in conversations (docs/12, section 9). "Never answers anyone" is in the code. Replies only add to other signals. As a group, conversations are the best signals on modern bots.
   - Every version of every rule is in docs/12, section 10.
2. **Agree on weights**, later, using the `dev` half only.
3. **Get newer data** in a few weeks, when we have more storage. Then repeat every test, and study why and when people erase comments. Arctic Shift has monthly downloads up to November 2026 (docs/11, section 2). Choose months and check free space first.
4. Rebuild the automated score, then test it on new accounts.

## Known open problems

- **The detector misses most modern bots.** In December 2025, on accounts it never saw, it finds 49.4% of banned ones and flags 4.2% of random ones (first look in October: 8.9% and 1.8%). On older test sets it looks better: It finds 39% of accounts banned in 2025 and 2026, and 78% of simulated GPT-4o-mini bots (docs/12, section 9). This is the main problem.
- **Language models that play a person well are not caught:** the rules find 3 of 56 such Claude bots. The learned model finds about half of the kinds it never saw (docs/17, section 5), but none of 4 with very short comments.
- **People writing in other languages are flagged about three times as often** as English writers (10 of 106 against 3.3%, December).
- No person has done the label check yet (docs/14).
- Reading full histories page by page is untested on live sources, because all were down on 2026-12-24.
- Accounts that erased most comments cannot be judged by the replies they received yet. That needs whole threads.
- Hidden bots exist. Four were found that people believed, and the detector gives them only SUSPECT (docs/12, section 6).
- The detector finds only 6 of 225 influence accounts.
- Benchmark labels come from one reviewer. A second person should check them.
- The benchmark is old, short, and has only easy bots.
- Live sources were down when last checked on 2026-12-23.

## What is not in the repository

These stay on our computer, because they contain real people's names and comments:

| File | How to get it back |
|---|---|
| `data/archive.sqlite` | `botid build-archive` |
| `data/external/june_2014/` (325 MB) | `python scripts/build_june.py`, see the top of the script |
| `data/external/june_11days/` (1.1 GB) | `python scripts/identical_comments.py build FOLDER`. Run it again if the download breaks off |
| `data/external/reddit_ira_2018/` | [Download link](https://github.com/ALCC01/reddit-suspicious-accounts) |
| Full June 2014 window | `python scripts/population_2014.py build FILE` |
