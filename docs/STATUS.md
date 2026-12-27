# Where It Stands

Last updated: 2026-12-27. **Start here.** This page gets updated at the end of every working day, so I (and Claude Code) can jump straight back in.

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

## How far it has come (2026-12-26)

This is the table I like to look at when things feel slow. The first three rows compare exactly the same accounts.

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
| 2. How much of Reddit is human with human | I have the definition and a plan (docs/10), but no measurement yet. For that I need to know how often the detector is wrong, and correct for it |

## What I want, always

- **Leave something behind for the open internet:** an open count of bots on Reddit with an honest range, an open detector, and data without names (docs/19, and as a story docs/20).
- New signals and new weights from data, all the time.
- New behaviours for my own lab bots, and then a good look at what they do. Plan: docs/15, section 12.
- After every result, it should be clear where it's saved.

## Decisions in force

| Topic | Decision |
|---|---|
| Storage | Months are kept whole in a separate folder on a second disk. Plan: a private Kaggle dataset as backup, public only without names and text (docs/13, last section) |
| Batches (same creation hour, same place) | **Goes into the detector.** Not by size alone: the accounts must also behave alike (docs/18, sections 14 and 16) |
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | A few people wrongly flagged are acceptable if many more bots are caught. Always report both |
| Very even comment length | Medium signal, in the code. Can decide alone |
| Agreeing, rarely saying "I" | Weak signal, in the code. Only supports fairly even length |
| Human words (I, was, would, you, numbers, swearing ...) | In the code. Only protect people, in the agreeing rule. Never label a bot |
| Plain style: never does what people do now and then | Medium signal, in the code. Can decide alone (docs/15, section 8) |
| Learned model | In the code, decides alone. Trained on half A of October 2025 and the bot lab. Limits: 3% of random accounts for BOT, 5% for SUSPECT (question 31, docs/17) |
| Where an account writes | Only support, never BOT alone (question 30). Tested, goes in after the December test (docs/17) |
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

## Start here next time

**Running again since 2026-12-27, 17:08.** September is complete and tested, the download is reading August, since 2026-12-27, 22:40, again from the start with the complete ban list (docs/18, section 24). For every new month: first `scripts/bouncer_list.py MONTH`, then the comments. If everything stops, go on with step 1. PyTorch is installed in `pytorch/packages` on the second disk (use it with `PYTHONPATH`), and the text network's data is in `pytorch/net`.

**Round 4 of the bot lab is done** (docs/15, section 16). The plan for the next detector: **two judges** (habits alone, or habits with the phrase book inside; one is enough, stricter limits), trained with the bots of all rounds (docs/22, sections 10 and 11). The lab needs more AI families than Claude and Gemini. Moltbook doesn't help with that (docs/23, section 6). Compare versions over several runs, luck alone is up to 2 points (docs/23, section 7). More counted habits of a single account bring nothing (docs/23, section 8): look for new kinds of information, such as groups of accounts. Meeting known bots in threads (docs/18, section 25) helps only in known months. Try it once more on August, after the frozen test. The 33 CMV accounts are a test for every version, never training.

**State on 2026-12-27:** for some days now the same loop just keeps running: read months, look for signals, make bots, train, test. November and September are complete, August is being read. Batches that behave alike are measured (docs/18, sections 17 and 18), and they're in the new detector together with account age.

**Question 32 is still open** (docs/18, section 20): how much more often is it OK to wrongly flag new accounts, short writers and busy people? Working answer: up to 2 times.

**When it starts again, in this order:**

1. **Check the download:** `tail logs/read_months.log`. If it stopped: `BIG_DISK="<second disk>/reddit-bot-data/months" sh scripts/read_months.sh 2025-08`. The second disk has to be mounted. A month that got cut off goes on from its last saved state, a few minutes back.
2. **Check that all is well** with the commands under "Setup" below. All 169 tests should pass.
3. **Gemini as a blind judge: done** (docs/21). Almost a tie with the learned model, and they catch the same bots. Next: who are the 57 banned accounts that neither finds? Look at their age, batch and posts.
4. **The new detector is built, compared and frozen** (docs/18, section 22). September is tested with it (docs/18, section 23): 45% of unseen banned accounts found, about 4% of random ones flagged. **Change nothing in `src`, `data/learned_model.json` and `data/batches.json` before August is tested too.** Studies beside it may use September, never August.
5. **Test the frozen detector on August** as soon as it is read, the same way as September: `scripts/compare_versions.py` with unseen accounts, then with `half`. Round 3 of the bot lab is done (docs/15, section 14).
   **Then make it better, everything is allowed** (models, libraries, signals, weights, new rules), as long as the test stays fair. In this order:
   - the signal for accounts that suddenly change into the model (bought accounts, tested in docs/15, section 15)
   - **first the phrase book inside the trees** (docs/22, section 8, `scripts/stack_book.py`): +4.1% banned accounts found, hard lab bots 89 instead of 71 of 120. Train it with lab bots too, plain trees outside of English, small version (5,000 to 20,000 pieces) for the extension
   - the small neural network (docs/22): only half of that gain, probably not worth it
   - short writers: better signals for them, so that they need no loose limit
   - **bots of rounds 2 to 4 in the training,** except the kinds kept out. That was the biggest step of all against new bots (docs/22, section 10). Then make a round 5 as the next unseen test
   - the banned accounts nobody recognises (docs/21): what else gives them away?
6. **For each finished month:** `scripts/banned_signals.py FOLDER/signals.parquet`, `scripts/sure_humans.py FOLDER/signals.parquet`, `scripts/human_rules.py FOLDER`. The output goes to `docs/results/MONTH`.
   **Months of 2026:** the Hugging Face copy I use ends with December 2025. I need a source that can be read in pieces (the download links of Arctic Shift), and soon, because the doors are closing (docs/19).
7. **Still to decide:** when to stop improving the detector and begin goal 2 (docs/18, section 15), and how strict to be with new accounts.
8. **Later:** the label check by hand (docs/14), `scripts/platform_messages.py`, October and December read again with account numbers, and the dead internet measurement.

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

- **The detector still misses about half of the modern bots.** In December 2025, on accounts it never saw, it finds 49.4% of the banned ones and flags 4.2% of the random ones (the first look in October gave 8.9% and 1.8%). Before the learned model it found 39% of accounts banned in 2025 and 2026, and 78% of simulated GPT-4o-mini bots (docs/12, section 9). This is the main problem.
- **A language model that plays a person well gets away.** The rules find 3 of 56 such Claude bots. The learned model finds about half of the kinds it never saw (docs/17, section 5), but none of 4 with very short comments.
- **People writing in other languages are flagged about three times as often** as English writers (10 of 106 against 3.3%, December). That's not fair to them, and it has to get better.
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
