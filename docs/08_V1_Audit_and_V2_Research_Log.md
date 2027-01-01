# V1 Audit and V2 Research Diary

<samp>everything that was wrong, and everything I tried after</samp>

So this is where V1 ends and V2 begins. Everything up to commit `1c59998` is V1, and from there on every experiment, decision and result is written down here, also the ones that totally failed. It's a diary, so it's long, and some older entries say things that later turned out to be wrong. I left them like that, because that's how it really went.

> **Abstract.** This document comprises (i) a systematic audit of the first version of the detector and (ii) a chronological log of all subsequent experiments. Its central finding is that the accuracy of 100% reported for V1 was invalid, since every benchmark account was already contained in the watchlist. Entries are preserved in their original form; where they conflict with later documents, the later documents take precedence.

<details>
<summary><b>Contents</b></summary>

- [1. What I want to know](#1-what-i-want-to-know)
- [2. Where V1 stood](#2-where-v1-stood)
- [3. How the audit was done](#3-how-the-audit-was-done)
- [4. What was found](#4-what-was-found)
- [5. What to fix first](#5-what-to-fix-first)
- [6. Open questions at that point](#6-open-questions-at-that-point)
- [7. The diary](#7-the-diary)
- [8. Old notes from the status page (moved here on 2027-01-01)](#8-old-notes-from-the-status-page-moved-here-on-2027-01-01)

</details>

---

## 1. What I want to know

**Question:** Is it possible to tell a Reddit bot from a human using publicly visible data, and if so, how accurately?

It's a study, and the tool is just how the question gets tested. I'll keep improving it and see where it takes me. "No" or "only some kinds of bots" are valid answers too.

---

## 2. Where V1 stood

V1 is a four-layer weighted scorer (metadata, temporal, linguistic, network) with a watchlist, a local API server, a CLI and a browser extension. Docs 00 to 07 describe how it was meant to work.

Before building on it, I asked Claude Code to go through all of it and tell me honestly whether it does what it says.

**Conclusion of the audit:** the structure is good, but V1 doesn't answer the question. Its proud 100% accuracy didn't measure the detector at all, and the scoring had faults in both directions: humans flagged as bots, and bots passed as humans.

**V1's real accuracy is unknown.** The performance figures in the old README and doc 06 should not be cited.

---

## 3. How the audit was done

- Date: 2026-12-23. Commit: `1c59998`. Python 3.14.7, Linux.
- All source, tests and extension code were read.
- The test suite was run: 31 passed. But no test calls `analyze_user`, the function that produces the final score.
- Made-up accounts were sent through the full `analyze_user` pipeline, with the profile fetch replaced by fixed data.
- The benchmark accounts were run again with `bypass_watchlist=True`.
- Each public data source was asked directly, twice, with a control site.
- `content.js` was run against a simulated old Reddit page (jsdom).

**Limits**

- Synthetic accounts show that a fault exists, not how often it happens on Reddit.
- No real account history was scored, because no data source returned data.
- Official Reddit API access was not tested (no keys).
- The extension was not tested in a real browser or on new Reddit.
- The test scripts were temporary and are not in the repo. The inputs are described below so they can be rebuilt as tests.

---

## 4. What was found

Evidence: **Tested** = reproduced by running it. **Read** = found by reading the code.

### 4.1 Validity of the results

| ID | Finding | Location | Evidence |
|---|---|---|---|
| A1 | All 15 benchmark accounts are also in `data/watchlists.json`, and the benchmark uses the watchlist first. It looks up the answers instead of testing the detector. | `src/benchmark.py:82` | Tested |
| A2 | No public source worked: Reddit public JSON returned 403, Arctic Shift returned 500, PullPush timed out at 25 s. The control site loaded normally. The archive failures may be temporary. | `src/collectors/reddit_collector.py` | Tested |

With the watchlist bypassed, all 15 accounts came back HUMAN with zero items fetched. That is a result of A2 and **is not an accuracy measurement**.

### 4.2 Scoring

| ID | Finding | Location | Evidence |
|---|---|---|---|
| B1 | The on-page comment is counted twice, so it looks like repeated template text and triggers a bot boost. Page IDs (`t1_abc`) also never match archive IDs (`abc`), so it can be counted a third time. | `src/features/text_forensics.py:166`, `src/models/bot_classifier.py:580` | Tested |
| B2 | The "organic human shield" caps scores at 0.20 and ignores interval regularity, subreddit hopping, karma farming and topic concentration. | `src/models/bot_classifier.py:610` | Tested |
| B3 | With no data, the result is HUMAN with the note "Verified biological sleep pattern". | `src/models/bot_classifier.py:610` | Tested |
| B4 | If analysis crashes, the server returns HUMAN 0.08, "No automated bot traits detected", and caches it for an hour. | `src/server.py:347` | Tested |
| B5 | The `notes` column is never written, so results loaded from the database show made-up reasons such as "24/7 uptime". | `src/server.py:300` | Tested |
| B6 | Any on-page comment containing "i am a bot" scores 0.98, including jokes. | `src/models/bot_classifier.py:451` | Tested |
| B7 | Everyday phrases ("go outside", "you deserve better", "skill issue") count as full bot-phrase matches. | `data/bot_phrases.py` | Tested |
| B8 | Without API keys, account creation date is the oldest fetched item minus 30 days. Karma is only the sum over fetched items, and verified email is always false. | `src/collectors/reddit_collector.py:418` | Read |
| B9 | The network layer compares against stored comments, but fetched histories are never stored. It has almost nothing to work with outside `monitor`. | `src/features/network_mapper.py` | Read |

Synthetic results (thresholds: BOT >= 0.65, SUSPECT >= 0.40):

| Input | Expected | V1 result |
|---|---|---|
| Human, 1 old comment, no on-page comment | HUMAN | HUMAN 0.00 |
| Same history, plus a different on-page comment | HUMAN | **BOT 0.79** |
| Human, 2 old comments, plus a different on-page comment | HUMAN | HUMAN 0.05 |
| Human, 3 old comments, one of them also the on-page comment | HUMAN | **BOT 0.79** |
| Human writing "lol why does everyone think I am a bot, I just type fast" | HUMAN | **BOT 0.98** |
| 40 clean comments, exactly 60 s apart, 40 subreddits | BOT | **HUMAN 0.20** |
| 30 clean comments, all in r/FreeKarma4U, 2 h apart within blocks | BOT | **HUMAN 0.20** |
| 50 clean comments, all in r/politics, hourly in daily blocks | BOT | **HUMAN 0.17** |
| No data at all | No verdict | **HUMAN 0.02** |

### 4.3 Commands, install and extension

| ID | Finding | Location | Evidence |
|---|---|---|---|
| C1 | `pip install -e .` fails: the build backend does not exist. | `pyproject.toml:3` | Tested |
| C2 | `add-phrase` saves phrases that the detector never reads. | `src/db/database.py:263` | Tested |
| C3 | `scan --json-out` prints a text line first, so the output is not valid JSON. | `src/cli.py:112` | Tested |
| C4 | `list-bots --label HUMAN` is always empty, and the layer columns are always blank. | `src/db/database.py` | Tested |
| C5 | Without API keys, `monitor` uses only the first subreddit listed. | `src/collectors/reddit_collector.py:479` | Read |
| C6 | A comment gets no badge if one of its replies was badged first. | `extension/content.js:338` | Tested |
| C7 | Only the first 50 users on a page are sent. With 60 users, 10 got no badge. | `extension/content.js:559` | Tested |
| C8 | If the server starts after the page loads, badges do not appear until a reload. | `extension/content.js:459` | Tested |

### 4.4 Worth keeping

It wasn't all bad!

- Collection, features, scoring, storage and interface are cleanly separated.
- Scores can be broken down by layer, which helps to understand mistakes.
- The extension escapes the text it displays.
- My own notes in `early/My_First_Notes.md` had already suspected the overrides, the network maths and the human false positives.

---

## 5. What to fix first

Proposed at the end of the audit. Entry 2 in section 7 tells what happened with it.

**Easy: the right behaviour is clear**

| Fix | Findings |
|---|---|
| Count the on-page comment once and normalise IDs | B1 |
| Return and display errors as errors, and do not cache them | B4 |
| Store the real reasons and show those | B5 |
| Add an UNKNOWN label for too little data (the minimum amount is a judgement call) | B3 |
| Run the benchmark with the watchlist off, and report "no data" separately | A1 (part) |
| Require a full bot disclaimer instead of the bare words "i am a bot" | B6 |
| Fix install, JSON output, `list-bots`, `add-phrase`, `monitor` | C1 to C5 |
| Fix the three badge faults | C6 to C8 |

**Needs thought: a design or research decision comes first**

| Question | Findings |
|---|---|
| What counts as a "bot"? | All |
| Where do reliable labels come from? | A1 |
| Which data source can the study depend on? | A2, B8 |
| What replaces the human shield, and how are weights chosen? | B2 |
| Which phrases are evidence of a bot? | B7 |
| Can coordination be measured with the data available? | B9 |

---

## 6. Open questions at that point

1. **Definition.** My V1 notes wanted humans who spam from many accounts to count as bots. That's a different target from "automated or not", and one label can't measure both.
2. **Ground truth.** Bots that say they are bots are easy to label and easy to detect. Accuracy on them says little about bots that hide.
3. **Metric.** If most accounts are human, plain accuracy misleads. Precision, recall and false positive rate should be reported for each bot type, with the number of accounts that couldn't be judged.
4. **Bias.** V1 treats concentration in political subreddits as suspicious. Many humans post that way, so this needs evidence before it stays.

---

## 7. The diary

New entries go at the bottom. Each says what the goal was, what was done, what came out, what it can't show, and what I decided.

### Entry 1: 2026-12-23, does V1 even work?

- **Goal:** find out whether V1 works and does what it claims.
- **Done:** sections 3 and 4.
- **Result:** the V1 accuracy claim is invalid, and there are faults in both directions. Not what I wanted to hear, but good to know.
- **Limits:** no live account data.
- **Decision:** V1 is closed, V2 begins. From now on this is a research study, and all work is recorded in `docs/`. No code changed in this entry.

### Entry 2: 2026-12-23, fixing the code, finding data, building a benchmark

- **Goal:** fix everything with a clear right answer, find a working source of history, and build a benchmark with real labels.
- **Definition for now:** bot or human. Spammers are still human, remember that. This settles open question 1 for the moment.

**Status of each finding**

| ID | Status |
|---|---|
| A1 | Fixed. Watchlist off by default, UNKNOWN counted separately, new 305-account benchmark |
| A2 | Partly. Failures are detected and reported, and an offline source works. Live sources are still down |
| B1 | Fixed. IDs are normalised and the on-page comment is counted once |
| B2 | Partly. The cap no longer applies when timing or subreddit hopping looks automated. Karma farming and single-topic accounts can still be capped |
| B3 | Fixed. Under 5 items gives UNKNOWN |
| B4 | Fixed. Errors are shown as errors and not cached |
| B5 | Fixed. The real reasons are stored and shown |
| B6 | Fixed. A full disclaimer or repeated self-description is needed. Quoted text is ignored |
| B7 | Open. Phrases now match whole words only, but the list itself is unchanged |
| B8 | Fixed. Unknown age, karma and email stay unknown |
| B9 | Open. Storing fetched histories could make busy threads look coordinated |
| C1 to C8 | Fixed |

**Also changed**

- The local server now accepts browser requests only from reddit.com and browser extensions. Before, any website could query it.
- A short burst of activity is no longer described as a sleep pattern. At least 72 hours of history is needed.
- `scan --no-watchlist`, `benchmark --split`, `benchmark --blind` and `build-archive` were added.

**Checks**

- 77 tests pass, including tests that run the full scoring pipeline.
- Clean install, CLI and local server were run. The extension was tested on a simulated page (jsdom), not in a real browser.

- **Result:** see [docs/09](09_Data_Sources_and_Benchmark_V2.md). 87.5% of bots found and 1.0% of humans called BOT, or 61.7% and 0.0% in blind mode. One simple rule does as well as the full detector.
- **Limits:** openly automated bots from 2014 only. Live scanning was not tested on real data, because no live source works.
- **Decision:** scoring weights and phrase lists stay as they are until it's clear what counts as bot behaviour.
- **Next questions:** whether to rebuild the scoring around repetition and timing, where to get hidden or language-model bots, and which live source to use.

### Entry 3: 2026-12-23, what is a bot, and the dead internet question

- **Goal:** write down my definition of a bot, add the dead internet question, and check a few ideas for getting data.
- **Done:** checked Rosint and Google search. Added Reddit's 2018 influence accounts. Measured known bots in the 2014 window. Reviewed 60 random accounts flagged by the simple rule.
- **Result:** see [docs/10](10_Definition_and_Dead_Internet_Plan.md). Known bots wrote at least 0.85% of comments in June 2014. The simple rule is right only about 7% of the time on the whole population. The detector flags 6 of 225 influence accounts.
- **Limits:** the 0.85% is a minimum. The 60 accounts were judged by one reviewer from 3 comments each. The 2014 population figures came from one-off queries, scripted in Entry 4.
- **Decision:** live collection is paused. Scoring gets rebuilt once the definition is settled. This replaces the Entry 2 idea of building it mainly on repetition.

### Entry 4: 2026-12-23, first tricky case, and records good enough for a paper

- **Goal:** settle question 1 and keep records that could carry a research paper. Who knows, I may end up writing one.
- **Decision:** people directed to type by hand under fake identities are BOT, because they don't express their own will as individuals.
- **Done:** created [docs/11](11_Research_Evidence.md) with datasets, experiments, earlier studies and news. Added `scripts/population_2014.py` and the 60 review labels.
- **Result:** the script reproduces the Entry 3 figures. Under the new definition, the detector finds only 6 of 225 influence accounts.
- **Fault found and corrected:** the 12.2 million comments leave out 1,772,302 with a deleted author. Entry 3 didn't say so.
- **Limits:** most earlier studies were checked by abstract only. The full script build was tested on 2 of 28 files, which matched the original exactly.

### Entry 5: 2026-12-23, one person with one account

- **Decision:** bot is always bot. A person typing by hand is HUMAN, unless many accounts express one shared will to change a narrative.
- **Decision:** each BOT also gets a reason, *automated* or *directed*, so other studies can be compared.
- **Done:** updated [docs/10](10_Definition_and_Dead_Internet_Plan.md) and added `bot_type` to the benchmark's 96 bots. No label or score changed.
- **What it means for the design:** *automated* can be judged from one account. *Directed* can't, so it needs a method that compares accounts with each other. The detector only has a weak version of this (finding B9).

### Entry 6: 2026-12-23, fans are human, and a test of variety

- **Decision:** fans are definitely human, even organised ones. Shared opinion is never enough, and signs of coordination must repeat over time. The label is for the account, based on long history.
- **Done:** compared subreddit variety of bots, humans and influence accounts (`scripts/variety.py`).
- **Result:** automated bots are far less varied than humans (median 1 subreddit against 6). Influence accounts are as varied as humans (median 6). See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.
- **What it means for the design:** variety can lower the automated score, but must never lower the directed score.
- **Limits:** groups come from different years, and 11 days is too short to count as long history.

### Entry 7: 2026-12-23, humans who let an AI fix their English

- **Decision:** a person whose own opinion is only rewritten by a language model is HUMAN. Bot-like writing adds to the score, but the other factors should win.
- **Done:** forced AI-like writing signals on 209 real people (`scripts/ai_writing_stress.py`).
- **Result:** people called BOT rose from 2 to 9. 190 stayed HUMAN in the worst case. See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.
- **What it means for the design:** writing needs at least one independent sign before an account can be BOT.
- **Careful with two factors:** the username is weak evidence, since 2 of 9 people with bot-like names were called BOT. And a subreddit's bot rate shouldn't decide a person's label, or people in political subreddits would be flagged for where they post.

### Entry 8: 2026-12-23, the sold account

- **Decision:** if it behaves like a bot now, it's a bot now. Its earlier human years were human and stay human.
- **What it means for the design:** the detector must score recent behaviour separately from old history and find when it changed. The dead internet measure needs a label per period, not one per account.
- **Left for later:** how to detect the change. Definition first, logistics later.

### Entry 9: 2026-12-23, definition done!

- **Decision:** several accounts run by one person are BOT when they interact to support each other, and HUMAN when they never interact.
- **Milestone:** the definition of a bot is complete for now ([docs/10](10_Definition_and_Dead_Internet_Plan.md), section 2).
- **Done:** measured each signal alone on the `dev` half (`scripts/signal_strength.py`).
- **Result:** repeated templates and missing rest gaps separate bots well. Short generic comments point the wrong way, and several signals never fire. See [docs/12](12_Signals_and_Weights.md).
- **Limits:** 49 easy bots from 2014. Age, karma and most network signals couldn't be tested.

### Entry 10: 2026-12-23, attack or defend?

- **Decision:** I really wanted to go aggressive and catch every smart bot. Then I changed my mind in the middle of the same thought: defensive for now. Plenty of human behaviour looks like a bot's, and those people are still human. To be reviewed once signals and weights are decided.
- **Status:** a pause before starting on signals and weights.

### Entry 11: 2026-12-23, end of day one

- **Decision:** build for automated single accounts first. Use every useful data source and year.
- **Correction:** comments after August 2022 do exist. Arctic Shift publishes monthly downloads up to November 2026. Only the Hugging Face copy stops in 2022.
- **Status:** the planning questions are answered. Signals and weights start next time. [STATUS.md](STATUS.md) says where to begin.

### Entry 12: 2026-12-24, the same comment again and again

- **Decision:** an account posting the identical comment everywhere for a long time is BOT, as a hard rule. No "suspect" cop-out.
- **Done:** tested the rule on every account in the June 2014 window (`scripts/identical_comments.py`).
- **Result:** with 20+ comments, 90% identical, on 7+ days, it catches 23 accounts: 17 bots, 5 people who had erased their comments, 1 unclear. See [docs/12](12_Signals_and_Weights.md), section 3.
- **What it means for the design:** the time limit is needed, and erased comments must not count as repetition.
- **Limits:** one reviewer, limits chosen on the same data, 11 days only. No scoring code changed.

### Entry 13: 2026-12-24, erased comments, sleep, and four hidden bots

- **Decision:** erased comments are ignored. If many are erased, the conversation around them is used to judge the account. Why and when people erase is a strange and interesting thing, so it becomes a topic to study.
- **Decision:** larger data comes in a few weeks, when there's more storage. Then all tests get repeated. Until then work continues on June 2014.
- **Done:** tested judging accounts from replies alone, read what is known about erasing, measured the longest time without sleep, and checked four suspicious accounts.
- **Result:** replies separate open bots from people, but not hidden ones. No benchmark human in the dev half went 24 hours without a 5-hour pause, while 33 of 49 bots did. Four hidden bots found, all only SUSPECT at 0.41. See [docs/12](12_Signals_and_Weights.md), sections 4 to 6.
- **Limits:** one reviewer, limits chosen on the same data. No scoring code changed.

### Entry 14: 2026-12-24, how long can a human stay awake?

- **Decision:** 72 hours without a 5-hour pause is BOT, as a hard rule. 24 hours is not.
- **Done:** reviewed all 102 accounts that reach 48 hours, compared shorter pauses, and measured the hard rules together (`scripts/hard_rules.py`).
- **Result:** 48 hours with a 5-hour pause flags 15 accounts that look like people. 48 hours with a 3-hour pause flags none. Together the hard rules find 45 of 96 benchmark bots and flag 0 of 209 humans, so they aren't enough alone.
- **Limits:** one reviewer, limits chosen on the same data. No scoring code changed.

### Entry 15: 2026-12-24, best fit for the sleep rule

- **Decision:** 48 hours without a 3-hour break is BOT if it flags no people. But I want the best fit, so search for the best combination and use that.
- **Done:** tried 11 break lengths on 138,553 accounts, labelled 154 more accounts with names and hours hidden, and tested the limits on unused halves (`scripts/fit_sleep_rule.py`).
- **Result:** 48 hours / 3-hour break, or 96 hours / 5-hour break. Finds 68 of 141 known bots and no likely person. The 72-hour rule from Entry 14 is replaced, because it flagged two likely people.
- **Code:** the first scoring change of V2! The rule was added to the detector, with 6 new tests (83 pass).
- **Problem found:** the detector reads 100 comments per account, too few for this rule. It finds 4 bots with 100 comments and 65 with 1,000.
- **Limits:** thin margins, one reviewer, 11 days of 2014.

### Entry 16: 2026-12-24, read everything, and who decides who is a bot

- **Decision:** templates are a signal, not a hard rule. Moderators are HUMAN, recognised by their comments elsewhere. No limit on comments, read as many as there are.
- **Done:** removed the 100-comment limit with page-by-page reading, rebuilt the local archive with full histories (116,443 comments, was 18,009), tested the moderator idea, and wrote down how accounts are labelled ([docs/12](12_Signals_and_Weights.md), sections 5, 7 and 8).
- **Result:** benchmark 87 of 96 bots, or 70 of 94 with names hidden (58 before). People wrongly called BOT unchanged: 2 and 0 of 209. Of 80 removal-pasting accounts not known to be bots, 77 also write ordinary comments.
- **Problem avoided:** the old round-the-clock signal fires on most busy people when given a full history, so older signals still see the newest 100.
- **Not tested:** page-by-page reading against the live sources. All three failed today (HTTP 403, HTTP 500, timeout). It was tested against a simulated source only.
- **Tests:** 88 pass.

### Entry 17: 2026-12-24, bursts

- **Decision:** many comments over a long time are fine, over a short time they're not. Measure comments per time over the whole history, with a gradient. Old signals can be changed along the way. Claude's labels are accepted for now.
- **Done:** measured posting speed for 138,553 accounts in eight windows, labelled 78 fast accounts with names hidden, added the burst gradient, and replaced the old round-the-clock signal with a sleep gradient.
- **Result:** most of the fastest accounts are people (70 of 78), so a burst no longer decides alone. With names hidden, the same bots are found and no benchmark person is even SUSPECT (6 before).
- **Cost:** with names visible, bots found fell from 87 to 75 of 96, and people wrongly called BOT from 2 to 0. The name alone had been deciding. See [docs/12](12_Signals_and_Weights.md), section 5.
- **Still missing in the code:** the hard rule for identical comments, and the rebuilt template signal.
- **Tests:** 94 pass. Two older tests were changed, because they expected 22 waking hours and 20 comments in 3 minutes to look like a bot.

### Entry 18: 2026-12-24, names, a softer burst, and labels made by others

- **Decisions:** a name is never enough and counts little. 1,000 comments in a week is not a big deal. And use known lists of bots and people, instead of relying only on Claude's labels.
- **Done:** all of June 2014 was read (84 files, 3.8 GB) for listed bots and approved experts. A public dataset from 2020 with comments of 366 bots and 114 people was added.
- **Result:** 0 of 120 experts and 0 of 109 Palmer people were called BOT or SUSPECT. Of bots not in the benchmark, 57% (June) and 60% (Palmer) are found with names visible, 39% and 49% with names hidden.
- **Lesson:** the benchmark (77%) was too kind. The public lists also hold a few ordinary people.
- **Best behaviour found:** how much comments resemble each other, measured by compression. AUC 0.985 and 0.938. Not in the code yet.
- **Code:** burst formula relaxed, the rule "bot-like name plus odd timing or text" removed. Benchmark: 74 of 96 and 0 of 209, names hidden 70 of 94 and 0 of 209. 96 tests pass.
- **Mistake found and fixed:** the first run of `known_behaviour.py` gave sleep and burst the same value for everyone, because the times were in the wrong order. The detector was not affected.

### Entry 19: 2026-12-24, meeting modern bots for the first time. Zero.

- **Decisions:** resemblance is a strong signal but needs a second sign. Use every dataset there is. Reference all sources, and prepare the label check.
- **New data:** BotBouncer 2026 (September 2025 to August 2026) and BotSim-24, the first accounts from after ChatGPT. See [docs/13](13_Datasets_and_References.md).
- **Code:** resemblance replaces the old template check. The sleep rule went from 48 and 96 hours to 66 and 192, because the full month showed one likely person above the old limits.
- **Result:** more simple bots found (80 of 96 in the benchmark, from 74), and 0 of 209 people wrong.
- **Main finding: the detector finds 0 of 202 banned accounts from 2025 and 2026, and 0 of 426 simulated ones.** Not one! Every earlier result was about simple bots. This is the moment the real work began.
- **First lead:** modern bots write comments of very even length (AUC 0.782 and 0.808).
- **Mistake corrected:** fast posting was first allowed as a second sign, which made four likely people BOT. It was removed before the final run.
- **Tests:** 99 pass. The fake people in the tests repeated a few fixed sentences, so they now write varied text. Three tests were changed to the new sleep limits.
- **Label check:** 50 accounts are ready for a person to label ([docs/14](14_Label_Check.md)).

### Entry 20: 2026-12-24, first modern bots found!

- **Decision:** I don't care if it flags a few humans, if that catches a whole lot more bots.
- **Sleep rule back to 48 and 96 hours.** Raising it in entry 19 skipped 19 bots to spare one person.
- **Even comment length added** as a medium signal that can decide alone.
- **Result:** 123 of 429 accounts banned in 2025 and 2026 are found (0 of 202 before, for those with 20+ comments), with 0 of 458 verified people wrong. Benchmark: 84 of 96 bots and 0 of 209 people wrong.
- **Cost:** about 1.4 in 1,000 ordinary accounts, from reading 95 flagged ones.
- **Still not found:** GPT-4o-mini bots in BotSim-24, 0 of 563.
- **Tests:** 103 pass.

### Entry 21: 2026-12-24, bots always agree

- **Decisions:** test writing style now, as a weak signal, starting from my hunch that bots nearly always agree. Keep behaviour in conversations for later. Record every change of a rule, also when an old version comes back.
- **Result:** bots do agree more and disagree less. Rarely saying "I" is even stronger. Together they support comments of fairly even length.
- **Modern bots found: 413 of 992, from 123.** People wrong: 29 of 1,355, from 18.
- **Cost:** 0.8 in 1,000 random accounts. The 11 newly flagged people in the modern sets were read and are real mistakes.
- **Caution:** most of the gain is on simulated bots, which share one style.
- **Docs:** [docs/12](12_Signals_and_Weights.md), section 10, now lists every version of every rule, and the benchmark after each change.
- **Mistake corrected:** three new tests failed at first, because the made-up comments were too even in length. The texts were changed, not the detector.
- **Tests:** 107 pass.

### Entry 22: 2026-12-24 to 25, the same comment everywhere

- **Decision:** BOT only when the repeated text is an actual comment, not what is left after erasing.
- **Done:** the rule is in the code. Erase texts are left out of every text signal. The collectors keep Reddit's "edited" mark.
- **Result:** all 17 known bots are still caught, and people who erased fell from 5 to 1. The last one wrote "I like turtles." everywhere.
- **Other sets:** the benchmark is unchanged. One more Palmer bot is found with names hidden, and one more BotSim person is called BOT, which makes 30 of 1,355 people in the modern sets.
- **Tests:** 123 pass.

### Entry 23: 2026-12-25, end of the day

- **Decision:** I'll do the label check myself, but later, and the weights after that.
- **Setup made permanent:** the Python environment and the June 2014 data were in a temporary folder that a restart deletes. They are now in the project folder, outside git. The tests and the results on Claude's labels are the same there.

### Entry 24: 2026-12-26, human words

- **Decision:** swearing and numbers only protect people. And look at all words and symbols, not just those.
- **Result:** 230 signs point to people and 5 to bots! A score of seven word groups separates people from bots well, also in Palmer's set, which was not used to choose the words (0.92 and 0.90).
- **In the detector:** it protects people in the agreeing rule only. The limits of that rule could then be made looser.
- **Modern bots found: 521 of 992, from 413.** People wrong: 29 of 1,355, from 30. Random accounts wrongly called BOT by the rule: 0.30 in 1,000, from 0.84.
- **Caution:** 107 of the 108 new bots are simulated.
- **Tried first and dropped:** swearing and numbers alone as support for looser limits. They found 93 more bots for 3 more people, 87 of them simulated.
- **Trap avoided:** counting words per comment favours long comments, so they are counted per 100 words.
- **Data:** the comments of 1 to 11 June 2014 were lost in a restart. They were downloaded again (12,227,698 comments, the same number) and are now in `data/external/june_11days`.
- **Problem met:** `all_sets.py` was cut off by a time limit before its last group. That group was run alone with the new option `--only`.
- **Tests:** 126 pass.

### Entry 25: 2026-12-26, conversations, and a way to read whole months

- **Decision:** measure behaviour in conversations now. Download, analyse, delete, and take the next piece. No limit on data.
- **New source:** a copy of the monthly Arctic Shift files up to December 2025, on Hugging Face (docs/13). 37 to 38 GB a month, sorted by time.
- **New program:** `scripts/stream_month.py` reads a month without storing it. It keeps the comments of labelled accounts and of a random 1 in 300, what they answered, and who answered them.
- **First result, 2014:** people answer about a third of the replies they get, simple bots none (docs/12, section 9).
- **Problem met:** the first run would have needed about 1.7 GB for temporary files, with 2.2 GB free. It was stopped, the files made smaller, and a guard added that stops the program when 0.8 GB is left.
- **The live Arctic Shift search is still down.**
- **Night runs:** downloads run at night, and signals are discussed during the day. The first run was stopped after 8 hours of Reddit, with too few labelled accounts to say anything.
- **`scripts/night.sh`** reads one month after another. `scripts/month_signals.py` then computes the verdict, all measurements and the conversation habits of each account, and deletes the comments of most random accounts. Both were tested on January 2006. The random sample is now 1 in 100.
- **A first look at random accounts of 1 October 2025:** 8 of 148 with 10 or more comments were called BOT or SUSPECT. Read by Claude Opus 5.6: one is an open scoreboard bot, one announces games, two repeat the same advertisement, and four look like people who write short similar comments. The sample is too small for a rate.

### Entry 26: 2026-12-26, never answers anyone

- **Decision:** forget the separate night runs. The download just goes on while the work continues. A long run on much more data comes later. `night.sh` was renamed `read_months.sh`.
- **New signal:** accounts that only start threads and never answer a person. With fairly even length and few human words it gives BOT.
- **Modern bots found: 605 of 992, from 521.** Real banned accounts: 168 of 429, from 149, with no person of that set called BOT. People wrong in both sets: 38 of 1,355, from 29, all in BotSim-24.
- **First look at October 2025:** modern banned bots answer people nearly as often as people do. The strong signs of 2014 may not carry over, so they were not added.
- **Unexpected:** a game on Reddit posts comments from its players' own accounts. 15 of 28 random accounts found by the new rule are such players.
- **The internet connection failed** during the run. The program waited and went on without losing data. Good program.
- **Tests:** 132 pass.

### Entry 27: 2026-12-26, replies, game messages, and 163,992 banned accounts

- **Decisions:** replies never decide alone. Game and app messages are treated like erased comments, with a dataset and a dynamic check.
- **Replies:** 103 of 117 old bots found, from 97, with no more people flagged.
- **Game messages:** 11 texts in use, from about five games. Too few yet. The rest of October and December will add more.
- **New labels:** 180,842 accounts reported to BotBouncer from October to December 2025, 163,992 banned. A treasure.
- **Cold shower:** on 2,392 of them the detector says BOT for 8.9%, and for 1.8% of random accounts. All signals together could reach 21% at 2%.
- **October was started again twice,** to keep all these accounts.
- **Speed:** the benchmark had grown to more than 9 minutes and takes 28 seconds now. Causes: the check for game messages read the whole history again for each repeated text, one text pattern was very slow on long texts with many brackets, and the V1 phrase search compared everything with everything. On 6,973 comments the new phrase search gives the same results as the old one.
- **New package:** `rapidfuzz`, for that search.
- **Wrong turn:** the benchmark was run several times while it was cut off by a time limit, before the cause was looked for.
- **Research on the web:** no ready list of game messages or of erase texts was found. The list of BotDefense, 144,926 accounts until 2023, is not published as a file, but its posts can be read in the same way.
- **Tests:** 136 pass. Benchmark: 84 of 96 bots, 0 of 209 people. BotSim-24 and BotBouncer 2026: the same as in entry 26.

### Entry 28: 2026-12-26, banned means bot

- **Decision:** every account banned by BotBouncer is a BOT in this study (question 25). Without a fixed set of modern bots there's nothing to compare with. Reasons and limits are in docs/12, section 9.
- **No code changed.** The scripts already use exactly the outcome "banned" as the bot group. The results of entry 27 stay valid.

### Entry 29: 2026-12-26, can a human be recognised for sure?

- **Decision:** humans for the comparison are picked by the detector's own signals, not by "nobody reported them" (question 26).
- **Test:** the detector calls 85.4% of banned accounts HUMAN, so that label is no proof today. Of the 25% of random accounts that look most human, the same limit lets in 5.9% of banned accounts.
- **Next:** pick humans with some groups of signals and test the others, to avoid a circle. Then repeat on the whole of October.
- **Mistake corrected:** Claude first said that the 458 people of BotBouncer 2026 were checked by BotBouncer, and that BotBouncer may ban for reasons outside my definition. The first is wrong: they are verified authors. The second was too strong: its stated scope is close to mine.

### Entry 30: 2026-12-26, "not sure" is an answer too

- **Decision:** three answers, BOT, HUMAN and not sure (question 27). Start with a big unsure space and shrink it.
- **Tested:** different messages in different subreddits. I was sure this means human. 53.4% of banned accounts pass, so it's no proof at all.
- **Better:** comments that don't resemble each other, together with answering people: 4.3% of banned, 15.9% of random accounts.
- **The first look was repeated** with the days until 7 October: BOT for 10.4% of 2,626 banned accounts and 1.6% of 3,981 random ones (8.9% and 1.8% before).

### Entry 31: 2026-12-26, the detector gives three answers

- **Decision:** the middle rule (question 28), built in and checked for loopholes.
- **Before:** HUMAN meant "no sign of a bot", and 85% of banned accounts got it. **Now:** 3.7% do. 13.7% of random accounts and 151 of 531 people of 2014 are called HUMAN, and none of 117 old bots.
- **Four loopholes closed,** listed in docs/12, section 9.
- **BOT side:** 11.4% of 2,727 banned accounts, 1.5% of 4,000 random ones.
- **Benchmark:** 84 of 96 bots, 0 of 209 people called BOT, the same as before. Nobody is called HUMAN there, because it has no whole threads.
- **Tests:** 146 pass. Seven checks that expected HUMAN without threads now expect UNSURE. Ten test cases are new.
- **Corrected:** entry 30 gave 15.9% and 4.3% for the rule on half B. In the detector, with one more condition and more days, it is 12.6% and 3.8%.

### Entry 32: 2026-12-26, what if the AI plays the bot?

- **My idea:** let a language model play Reddit bots locally and study them. It runs next to the normal work. Claude declined to post on Reddit, and that's fine, local is all that's needed.
- **First try:** three levels, 360 comments. The detector calls 8, 4 and 0 of 8 accounts BOT. Too even comment length betrays all levels, resemblance none.
- **Surprise:** real banned accounts are different. Half of their comments have 36 characters or less, against 78 for random accounts.
- **Mistake corrected:** Claude first said that the bots knew nothing of the project. They had short project notes in their context.
- **No change in the detector.**

### Entry 33: 2026-12-26, bot lab: two AIs play 104 Reddit accounts

- **Idea:** go all in. All kinds of bots, motives and levels, long histories, two different models, starting with short comments. Nothing was posted. Full report: docs/15, prompts: docs/16.
- **Data:** 64 accounts by Claude Opus 5.6 (5,393 comments), 40 by Gemini Helium (High) (3,072 comments), on the places of 40 real accounts.
- **Detector:** 38 of 40 Gemini bots BOT, 8 of 8 plain Claude bots, 3 of 56 other Claude bots.
- **All habits together** find 64 of 64 Claude bots never seen in training, at about 1% of random accounts. From one model to the other only 15 of 40 and 13 of 64. On banned accounts 3%. Not adopted.
- **Changed in the detector:** even length also for short comments that differ, and a new rule for plain style.
- **Result on 2,843 banned accounts:** 17.8% BOT. Random: 1.9% of 4,000. Before, with fewer days: 11.4% and 1.5%.
- **Negative:** closeness to the answered comment does not separate banned accounts (AUC 0.51 and 0.50).
- **Mistake found by the retest:** two rules shared one limit, and two verified people became BOT. Repaired, with a test.
- **Tests:** 153 pass. The benchmark is unchanged: 84 of 96, and 0 of 209 people.

### Entry 34: 2026-12-26, short comments, and the first learned weights

- **Goal:** study banned accounts with short comments, find out how homemade bots can help, and improve the system. Full report: docs/17.
- **Size:** 54% of 10,699 banned accounts write mostly under 40 characters, against 22% of 25,349 random ones.
- **A bot factory!** 301 banned accounts invent names in r/BossFights, 89 of them with the same fault of missing first letters.
- **New in the detector:** a model of 300 small trees over 46 habits, trained on half of the accounts and the bot lab.
- **Result on accounts never seen:** banned 32.1% BOT (16.9% before), random 2.9% (1.9% before). Verified people: none of 587 flagged by the model.
- **More data helps** (23.5% to 39.9% from 159 to 5,332 banned accounts). **Homemade bots help** (Claude kinds never seen: 31 of 64 instead of 4).
- **Unfairness repaired:** two rules judged people who write other languages by English words.
- **Mistake repaired:** busy people were flagged too often, so they have a stricter limit.
- **Tests:** 160 pass. The benchmark is unchanged.

### Entry 35: 2026-12-26, October complete, and a pause

- **October 2025 is read and analysed:** 41,060 accounts. Tables in docs/12, section 9, "All of October 2025". Raw output in `docs/results/2025-10`.
- **Accounts the learned model never had:** 30.6% of 8,786 banned ones are called BOT, and 2.4% of 6,642 random ones.
- **Conversations are the best group of signals** (AUC 0.81 alone), and the learned model doesn't use them yet.
- **Fault found and repaired:** a finished month kept too little to train the model again. `month_signals.py` now saves the habits first. Checked on 567 accounts: every score is the same as before the change.
- **Fault found and repaired:** `human_rules.py` could not read a finished month.
- **No change in the detector.** 160 tests pass, benchmark 84 of 96 and 0 of 209.
- **Download paused** after 5 pieces of December. That month starts again from its beginning.
- **Question 30 is postponed.** Too late in the night for that one. Ask it again at the next start.

### Entry 36: 2026-12-26, conversations in the learned model: no real gain

- **Restarted:** download of December from its beginning. 160 tests pass, benchmark 84 of 96 and 0 of 209.
- **Tested:** the learned model with conversation signals added. AUC 0.862 instead of 0.857, and at the 1% limit fewer banned accounts (28.4% instead of 30.3%). Not adopted. Details in docs/17, "Added later".
- **Expectation corrected:** entry 35 and docs/12 called this the most promising step. It wasn't.
- **No change in the detector.** The December test stays fair.
- **Next:** groups of accounts that work together.

### Entry 37: 2026-12-26, the place as support

- **Decision:** where an account writes may support other signs, never decide alone. That would flag many humans (question 30).
- **Tested:** 69 places from half A, together with a looser limit of the model: 37.5% of banned accounts instead of 34.5%, random 2.60% instead of 2.47%. Details in docs/17.
- **No change in the detector** until the December test is done.
- **New habit:** after every result or discussion, it should be said where it is saved in the report.

### Entry 38: 2026-12-26, looser limits for the learned model

- **What I asked for:** test every option, choose the best, keep one limit for BOT and one for SUSPECT (question 31).
- **Chosen:** 3% of random accounts for BOT, 5% for SUSPECT (1% and 2% before). The trees are unchanged.
- **Whole detector, half B of October:** banned 35.2% to 42.7%, random 2.4% to 3.3%.
- **Price:** 8 more labelled people called BOT over three datasets. Benchmark, June 2014 and 2014 threads unchanged, with no person called BOT.
- **Rejected:** one common score for all. It finds more, but flags 11.1% of random people who write short comments.
- **Changed plan:** the detector was to stay untouched until the December test. The limits were changed before any December result was seen, and the old answer is saved next to the new one, so the test stays fair.
- **Tests:** 161 pass, one is new.

### Entry 39: 2026-12-26, how far have I come?

- **Overview** of the progress on both goals added to docs/STATUS.md.
- **Wish:** keep looking for new signals and weights, and give my bots new behaviours. Plan in docs/15, section 12. No bots made yet.

### Entry 40: 2026-12-26, wording

- **Wording:** the notes were changed to say "we" everywhere. Only wording, no result or decision. (Undone in entry 49, it read like a committee.)

### Entry 41: 2026-12-26, December complete: the fair test

- **December read and analysed:** 38.2 GB, 216 minutes, then 15 minutes for 47,159 accounts.
- **Result, frozen detector, unseen accounts:** 49.4% of 19,601 banned accounts called BOT, 4.2% of 9,066 random ones (docs/17, "the big test on December 2025"). It works on a month it has never seen!
- **Problem found:** random accounts in other languages are called BOT in 9.4% of cases (10 of 106), against 3.3% for English. Mostly the text rules. To be repaired next, and tested on November.
- **Place as support** holds, with a smaller gain (+1.4 points banned, +0.16 random). Not in the detector yet.
- **Repair of a script:** the first run of `later_month_test.py` stopped at the place part, because it read the limits in the wrong form. The main numbers were not affected.

### Entry 42: 2026-12-26, two months together: new signals, new model, fairer rules

- **Decision:** no waiting for November, let's move forward. The model is trained on October and December, and November stays the unseen test.
- **Result, half B of both months:** banned 42.5% → 51.7%, random 2.8% → 3.3%. Random accounts of other languages 4.7% → 1.4% (docs/18).
- **18 new signals,** the model works from 10 comments, text rules need the model outside English, places are now support in the detector (question 30).
- **Mistake found and repaired:** a field that only the lab bots lacked made the first model call 137 of 209 people BOT. The older test sets showed it, half B did not (docs/18, section 6).
- **Frozen before November:** the last change of the detector was at 20:51, the analysis of November began at 20:52. This entry was written and pushed before any November result was read. November stopped after 11.6 days, because the disk was nearly full.
- **Tests:** 167 pass, 6 are new.

### Entry 43: 2026-12-26, the November test, a cat name factory, and a second disk

- **Fair test on 11.6 days of November,** accounts never seen before: banned accounts found 56.4% → 47.8%, so the new detector is **worse** there. Without one factory (561 accounts in r/Catnames, bots that name cats, I can't believe it) it is 47.7% → 57.4%. Random accounts 6.0% → 6.3% (docs/18, section 9).
- **Decision:** the rule is not tuned on this. Next come signals for groups of accounts, and training with November. September, August and the rest of November stay unseen until then.
- **Data:** months are now kept whole on a second disk, with a plan for a private Kaggle copy (docs/13, last section). November is read again from the start, then September and August.
- **Round 2 of the bot lab** is designed, with a prompt for Gemini (docs/15, section 12, and docs/16, section 7).
- **Small repairs:** `month_signals.py` saves its tables in seconds instead of minutes. pytest now looks only in `tests`.

### Entry 44: 2026-12-26, account age, batches, round 2 of the bot lab, and a pile of mistakes

- **Account age:** the account number gives the creation date. Alone it separates well (AUC about 0.74), but a good part of the gain comes from flagging newcomers: random young accounts called BOT rise from 5% to 11%. The next model needs its own limit for them (docs/18, sections 11 and 13).
- **The crowd in a place** adds almost nothing on top of the other signals (docs/18, section 12).
- **Batches:** accounts created in the same hour that write in the same place. I really like this one. Decided: definitely using it. Ten days of November show whole factories, some with most accounts on no ban list (docs/18, sections 14 and 16).
- **Model variants:** 16 were tried and all find 53% to 56% at the same limit. More tuning is not worth it.
- **Round 2 of the bot lab:** 97 of 120 bots called BOT. Weak: bought accounts, 3 of 12 (docs/15, section 13).
- **Mistakes found and repaired:**
  - The text "None" was read as a valid account number, so accounts with a missing age looked very old.
  - A missing age became 0 in DuckDB, so unknown looked like brand new.
  - The share of batch accounts on the ban list counted an account once per batch: 33% and 61% became 23% and 58%.
  - The gain from account age was first called +7.8 points. With equal limits for young and old accounts it is +1.6 (3% limit) or +5.6 (5% limit).
  - Rounding when the model is saved changed the score of 26% of accounts. Repaired in the script, active from the next training.
- **Tests:** 168 pass.

### Entry 45: 2026-12-27, alike batches, and a download that survives a switch-off

- **Plan:** for some days the same loop, just keep going: data, signals, bots, training, tests. The dead internet question later.
- **Alike batches** separate factories from waves of new people (docs/18, section 17). On all of November they add 0.7 points of banned accounts to the detector, and 0.02 of random ones (section 18). Less than hoped.
- **Reading a month can now be interrupted.** I don't keep my laptop always on, so this was needed. The file is one long compressed stream, and nobody can start in its middle. `scripts/resumable_zstd.c` saves everything the decoder remembers (about 136 MB) every 25 pieces. Tests: continued from three states, the text was the same to the byte. A small read of September, killed and continued, gave the same comments, replies, parents and crowd rows as one without a break. Neat.

### Entry 46: 2026-12-27, the model learned the month, and what being fair costs

- **Mistake found before it reached the detector:** the first model of three months told the months apart (docs/18, section 19). Repaired.
- **Find:** treating every group equally costs 21 points of banned accounts at the same share of random accounts flagged. Allowing a group twice the usual rate gets back 16 of them (section 20). Question 32 asks how far I want to go.
- Account age helps for new accounts, more months help little.

### Entry 47: 2026-12-27, the new detector

- **Built in:** model of three months with account age, groups flagged at most 2 times as often, own limit for accounts with few words, alike batches (docs/18, section 21).
- **Result, half B, before the last two changes:** banned accounts found 46 to 57% before, 60 to 69% now. Random accounts flagged 2.7 to 3.8% before, 2.9 to 5.8% now. To be repeated with everything in it, then the test on September.
- **Taken back:** text rules only together with the model. It lost nearly all simulated bots of BotSim-24.
- **Repaired:** the scripts that judge a month did not pass on the account number, so the detector could not know the age.
- **Tests:** 169 pass.

### Entry 48: 2026-12-27, open archives

- **New report:** docs/19, why finding bots needs open history, how access is closing, how the number of bots can be measured, and what I want to leave behind.
- **News that matters here:** Arctic Shift has received no new data since 2026-12-17. The files up to November 2026 are published.
- **Checked before use:** "24% AI text on Reddit" from a search summary was wrong. That study measures accusations.
- **The long story added** (docs/19, section 2): how bots came, how they became hard to recognise, how the public record was closed, with sources and how far each was checked. Many are search summaries and must be opened before the paper cites them.
- **Thanks to the archives added** (docs/19, section 5), with the history of those who saved the web, from 1996 to 2025.
- **The story of the open record** (docs/20): the same history told in full, 1980 to 2026, to be read from beginning to end. 23 original pages were opened for it, and 4 of them could not be read.

### Entry 49: 2026-12-27, my own voice

- **I read my own repo and it sounded odd.** "Ours" and "we" everywhere, like several people working together, and the tone was robotic. That's not how this project feels to me.
- **Changed:** README and docs now say "I", or simply that something was done, in the way I actually talk. That I work along with Claude Code is said openly. The rewriting was done by Claude Code, from the messages I wrote during the project.
- **Not changed:** results, tables, decisions, and the exact prompts of the bot lab (docs/16). For every rewritten page a script compared the numbers and links with the old version.
- **All of it is on the `main` branch now.** No way I'm going back to what it was before.

### Entry 50: 2026-12-27, another AI reads the accounts

- **Tested:** Gemini Helium (High) judged 304 accounts of December only by reading, 144 banned and 160 random (docs/21).
- **Result:** almost a tie. AUC 0.849 for Gemini, 0.877 for the learned model, 0.886 for both. The differences are too small to be sure with so few accounts.
- **The surprise:** they catch the same bots. 57 of the 144 banned accounts are found by neither, and Gemini is sure that most of those are people.
- **Decision:** Gemini stays out of the detector, but it's a good second opinion. Next: who are the 57?

### Entry 51: 2026-12-27, frozen!

- **Repeated with everything in it:** banned accounts found 46 to 57% before, 59 to 68% now. Random accounts flagged 2.7 to 3.8% before, 3.4 to 5.4% now (docs/18, section 22).
- **Mistake found and repaired:** the first comparison used saved results of the wrong old version, which made the gain look bigger.
- **Known price:** people who write very short comments are flagged 2.4 times as often as everybody. It's mostly the learned model, not the rules.
- **Decision:** the detector is frozen until September is tested. No more changes, no matter how tempting.
- **Round 3 of the bot lab is running:** 40 accounts each for two Gemini models and Claude (docs/15, section 14).

### Entry 52: 2026-12-27, the bots nobody recognises may not be bots

- **Looked at:** the 57 banned accounts that both Gemini and the learned model take for people (docs/21, section 7).
- **Result:** they're old, 1,908 days in the median, against 92 days for the ones that are found. Around 10 swap referral links or do something similar. The rest read like ordinary people.
- **Interpretation:** some "banned" labels are probably wrong, or the bot part happened outside the comments. The real hit rate may be better than the measured one. That's not proven yet.
- **Limits:** 57 accounts, five comments each, one reader (Claude Code). Age is known for two thirds of them.
- **The label rule stays** (question 25: banned means BOT) until the posts were looked at.
- **New freedom for the next days:** any model, library, signal or weight may be tried, as long as the test stays fair (docs/STATUS.md).

### Entry 53: 2026-12-27, suddenly somebody else

- **New signal:** does an account suddenly write like another person (docs/15, section 15)?
- **Lab:** 11 of 12 bought accounts of round 2 at 3% of random accounts, where the detector found 3. It still works without the pauses.
- **Real accounts:** nothing in one month. Over three months, 8.9% of the old banned accounts that the detector misses change strongly, against 4.1% of random old accounts.
- **Not in the detector yet,** it's frozen until September is tested.

### Entry 54: 2026-12-27, round 3 of the bot lab

- **120 new bots** by Claude and two Gemini models, only the hard kinds (docs/15, section 14). The frozen detector calls 57% of them BOT, after 81% of the easier round 2.
- **Two holes, the same for all three AIs:** bought accounts (6 of 36 found) and very short comments (1 of 12). All other Gemini bots are found, 48 of 48, also the ones that knew what to avoid.
- **Claude is the harder opponent:** 14 of 40 found.
- **The change signal closes much of the first hole:** 22 of the 36 bought accounts, 25 together with the detector.
- **Next:** the second hole, very short comments. And a small neural network that reads the comments.

### Entry 55: 2026-12-27, a neural network that reads

- **New study:** a small PyTorch network reads the comments letter by letter (docs/22). It's beside the detector, which stays frozen.
- **Alone it loses** to the learned model in every month (48 to 61% of banned accounts found at 3%, against 56 to 67%).
- **Together they find a little more:** +1.5% on average over three months (95% interval +0.3% to +3.0%). No single month is clear alone.
- **It doesn't solve short comments,** where it's weakest.
- **Next:** a second training with another random start, to see if the gain stays.

### Entry 56: 2026-12-27, the simple phrase book wins

- **The network again,** with another random start: +1.9% (+0.4% to +3.3%). The gain stays, and it stays small.
- **A phrase book of words and word pairs** is simpler and better: +3.2% (+1.5% to +4.7%), and 45.8% to 51.8% for short comments (docs/22, section 4).
- **It holds in a month it never saw:** trained without December, still +3.9% there.
- **5,000 pieces are nearly enough,** so it fits into the extension.
- **Not in the detector yet.** It's first in line after the September test.
- **All three together** find 66.0%, just as many as trees and phrase book without the network (docs/22, section 6). So the network stays out.

### Entry 57: 2026-12-27, the phrase book and my own bots

- **No gain on lab bots:** 72 of 120 in round 3 with the phrase book, 71 without (docs/22, section 7). It's good at bots that really get banned.
- **It didn't know a single Claude bot** until it learned from round 1. Lab bots belong in its training, and that costs nothing on real accounts.
- **Blind in other languages,** so there the trees decide alone.
- **It sees bought accounts and very short writers better than the trees,** but a simple sum loses that again.

### Entry 58: 2026-12-27, the phrase book moves into the trees

- **The book's score as one more habit** instead of a sum: 66.9% of banned accounts found at 3%, the trees alone 62.8% (+4.1%, 95% interval +1.7% to +5.6%; docs/22, section 8).
- **Hard lab bots:** 89 of 120, before 71. Bought accounts 22 of 36, before 9.
- **Outside of English** the plain trees still decide alone.
- **Still open:** Claude's bots (18 of 40) and very short comments (4 of 12).
- **Not in the detector yet,** frozen until September is tested.

### Entry 59: 2026-12-27, no rule for sudden changes

- **"Model or sudden change"** finds 83% of the bought lab accounts instead of 61%, but flags 5.3% instead of 3.4% of random people (docs/22, section 9). Not worth it as a rule, maybe as a hint.
- **Round 4 of the bot lab** got fresh accounts and its own days, after I noticed that my first choice had been used in round 2.

### Entry 60: 2026-12-27, round 4: a setback and a lesson

- **120 new bots** (docs/15, section 16). The frozen detector finds 80. Bought accounts are the hole: 6 of 36.
- **Bots that know the giveaway words don't get through:** 12 of 12 found. I had expected the opposite.
- **The phrase book inside the trees wasn't better on them** (70 of 120, trees alone 73), with Claude much worse (8 against 18). Entry 58 was too happy.
- **After learning from 192 bots of rounds 2 and 3:** 93 of 120, trees alone 86 (docs/22, section 10). My own bots help more than any single signal.
- **Next:** does that also work for an AI it has never met?

### Entry 61: 2026-12-27, an AI it has never met

- **Without any Claude bot in the training,** the version with the phrase book finds 5 of 40 Claude bots, the habits alone 17 (docs/22, section 11). Without Gemini it hardly matters: 67 of 80, with them 70.
- **Habits carry over to a new AI, words don't.**
- **Two judges:** habits alone, or habits with the book, one is enough, at stricter limits. As good on real accounts (58.4% against 58.5%), and 12 instead of 5 of the unknown Claude bots. That's the plan for the next detector.

### Entry 62: 2026-12-27, a new license

- **Code: AGPL-3.0 or later, docs and results: CC BY 4.0,** before it was MIT for everything (README, "License").
- **Why:** this project lives from people who shared their data openly. With MIT, somebody could take it, close it and sell it. With the AGPL everybody can still use it, but has to share what they make of it.
- **What it can't do:** it doesn't stop anybody from copying, and older versions stay MIT.

### Entry 63: 2026-12-27, real AI accounts made by strangers

- **I searched for published data** instead of making everything myself (docs/23, sources in docs/13).
- **The best result so far:** of 23 AI accounts that the University of Zurich secretly ran on r/changemyview, the habits catch 20, without knowing their times. Of 134 real people who debate in the same kind of places, 1 is flagged.
- **The phrase book finds only 2 of them.** Habits carry over to unknown bots, words don't.
- **Published lists of AI words are useless here** (AUC 0.48), and a model trained on 53,949 AI Reddit texts by others drops from 0.975 at home to 0.606 on my accounts.
- **The CMV accounts stay a test forever,** never training.

### Entry 64: 2026-12-27, two honest noes

- **3,000 AI agents from Moltbook in the training don't help** against an AI the trees have never met (docs/23, section 6). Tried with three weights, once without Claude and once without Gemini.
- **The average of 8 models isn't surely better than one** (docs/23, section 7).
- **But I learned how big luck is:** the same training with another random number moves the result by up to 2 points. Small gains need several runs from now on.

### Entry 65: 2026-12-27, too steady or too sudden

- **An idea from a new paper:** bots stay too much the same. True on Reddit too: 42% of neighbouring parts are nearly the same for banned accounts, 20% for random ones (docs/23, section 8).
- **No gain over six runs** (55.7% without, 55.5% with it). The habits already know it, so it stays out.
- **The direction from here:** not more counting on single accounts, but new kinds of information, like words, groups of accounts and new bots.

### Entry 66: 2026-12-27, September, the honest test

- **The frozen detector on a month nobody had looked at** (docs/18, section 23): 45.1% of 2,476 unseen banned accounts found, the old version 35.2%. Random accounts flagged: 6.9% with both.
- **Half B:** 43.4% of the banned, 4.4% of the random ones. In December it was 68.4% and 4.1%. That's a big step down, and I'm glad I tested it before celebrating.
- **Partly the bots are harder** (the old version drops too), partly the new version knows its training months.
- **The freeze is over for September.** August stays untouched until the same frozen version has been tested on it.

### Entry 67: 2026-12-27, my mistake in the September test

- **The ban list had no reports from September,** only from October to December. So the test held only bots that got through September unnoticed (docs/18, section 24).
- **A hint of the fair number:** of 33 random accounts that turned out to be banned in August or September, the frozen detector had called 18 BOT (55%).
- **Repaired for August:** its reports and those of September are in the list now (229,599 banned accounts), and August is read again from the start. No August result has been looked at.
- **The phrase book holds on the unseen month,** but brings about 2 points instead of 3 (docs/23, section 9).

### Entry 68: 2026-12-27, the company an account keeps

- **Banned accounts meet known bots about twice as often** in their threads, but that's because they like the same communities (docs/18, section 25).
- **2 to 4 points more in the known months, nothing sure in September.** Not taken in. A second chance on August, after the frozen test.
- **Caught a leak in my own measure** before any test: accounts were meeting themselves.

### Entry 69: 2026-12-27, a real work plan

- **docs/24 is new:** how one round of work goes, the rules of a fair test, what helped and what didn't, and 16 open ideas, best first. Claude Code follows it alone for the next days and only reports major news.
- **STATUS is cleaned up.** Finished steps are gone, and September's honest number stands where December's was.
- **Round 5 of the bot lab is designed** (docs/15, section 17), with two ideas from published papers.

### Entry 70: 2026-12-28, a detector made by others

- **Tested a published AI detector on my accounts** (docs/23, section 10). Alone it finds 26% of the banned accounts and 21 of the 23 CMV accounts, and flags 6 of 134 real debaters.
- **Inside my trees it adds nothing.** The habits find the same accounts.
- **Round 5 of the bot lab:** all 40 Claude accounts are written, 25 of the 80 by Gemini. Then the usage limit of the Gemini account was reached, so the rest follows after it resets.

### Entry 71: 2026-12-28, listening more to my own bots

- **Each lab bot counted three times in the training. With six,** the trees find 20 instead of 13 of the 36 bought accounts of round 4, and 30 instead of 24 of the 40 Claude bots (docs/22, section 12). Real accounts lose almost nothing.
- **6 is chosen before round 5 is looked at.** Round 5 will confirm it, or not.

### Entry 72: 2026-12-28, an account against its own past

- **No gain** from comparing an account's habits with its earlier months (docs/18, section 26): 50.9% without, 51.2% with it.
- **But old accounts are the blind spot:** only 23% of the bots over a year old are found, against 51% of all.
- **A great find for the next test:** LUAR, a published model that recognises people by their writing style. In my own check it picked the right one out of 60 real people in 72% of the cases.

### Entry 73: 2026-12-28, written by the same hand

- **The best idea in a long time:** a published model that recognises people by their writing style (LUAR) tells how close an account is to known bots (docs/23, section 12).
- **On unseen September the trees find 41.9% instead of 35.7%** of the banned accounts, equally strict. It survives without the ten biggest bot places (35.8 against 29.1%), and forward in time (57.2 against 54.4% in December).
- **A mistake of mine, found the same hour:** the higher weight of my own bots (entry 71) also flags real people whose history was cut like my lab bots. The gain was partly false. Corrected in docs/22, section 12, and I'm testing a fix.

### Entry 74: 2026-12-28, real people cut like my bots

- **1,732 real histories cut exactly like my lab bots** (docs/22, section 13). As counterexamples in the training they bring the wrongly flagged ones from 20.9 to 6.6%.
- **The gain of the higher weight (entry 71) mostly disappears with them.** It was false.
- **The frozen detector flags 10.0% of them,** because it has a stricter limit for busy accounts. Too many, and a clear job for the next version.

### Entry 75: 2026-12-28, the candidate

- **All blocks that held up, together, on all accounts** (docs/22, section 14): on unseen September 40.6% instead of 35.7%, equally strict. Bought accounts of round 4: 25 instead of 13 of 36. Busy real people flagged: 5.0% instead of 20.5%.
- **Chosen before round 5 is looked at:** the version with two judges, because it has a net for unknown AIs.
- The detector itself stays frozen until August is tested.

### Entry 76: 2026-12-28, round 5, and a first number for the big question

- **Round 5 of the bot lab** (docs/15, section 17): the frozen detector finds 82 of 120, and 9 of 36 bought accounts. Bots that copy one real person get caught, 11 of 12.
- **A first estimate of the share of bots** (docs/10, section 7): about 0.5% of the accounts with 10 or more comments a month are known and banned, and at most about 0.8% more could be hidden ones of the same kind. Bots that look like nobody known aren't in there.

### Entry 77: 2026-12-28, the candidate passes its exam

- **Round 5, never learned from:** the candidate finds 104 of 120 bots, the trees as they are now 92 (docs/22, section 15). Bought accounts: 23 instead of 13 of 36. Real people flagged: 0 instead of 1 of 20.
- **Stopped for the night** in the middle of August, at the 19th. It goes on from its last saved state.

### Entry 78: 2026-12-28, own limits by account age

- **A new session, and everything goes on:** the August download continues from its saved state, all 169 tests pass, and the fingerprints of the frozen detector are unchanged.
- **Own limits by account age don't find more bots** (docs/18, section 27): 39.8% instead of 41.3% on unseen September. Bots in old accounts aren't hidden by the limit, the trees see nothing in them.
- **Question 32 has a price now:** flagging new accounts at most about twice as often costs 1.5 points of bots.
- **A mistake caught in time:** the first run used an incomplete table of ages and showed a gain that wasn't there.

### Entry 79: 2026-12-28, it really is the same hand

- **Banned accounts that write nearly alike were made in the same hour about 100 times as often as chance says,** even when they share no subreddit (docs/23, section 13). The style model knows no creation times, so this comes from outside.
- **A new signal without labels:** a partner that writes alike and was made in the same hour. On unseen September it finds 1.7 points more than the candidate, for 0.17 points more random accounts flagged. The rule is fixed before August.
- **Round 6 of the bot lab:** the 40 accounts by Claude are written, Gemini is at work.

### Entry 80: 2026-12-28, round 6, as far as Gemini got

- **Gemini is out until about 2027-01-01** (usage limit), with 16 of its 80 bots written. Claude's 40 are complete.
- **Bought accounts:** the frozen detector finds 2 of 36, the trees alone 6, the candidate 23. Not one of the 20 real people is flagged (docs/15, section 18; docs/22, section 16).
- **What still gets through:** Claude copying the owner, and Claude writing very little. 0 of 8.

### Entry 81: 2026-12-28, August, the second honest test

- **The frozen detector finds 46.1% of the banned accounts** seen in no other month, and flags 5.9% of the random ones (docs/18, section 28). September had 45.1 and 6.9%, so that wasn't luck.
- **Of the bots reported in August itself it finds 56 to 57%.** The later an account was reported, the less there is to see in August.
- **My expectation for half B was wrong:** 40% instead of 47%, because it has many accounts that were reported only months later.
- **The candidate is next,** together with the partner rule and a free local model (Qwen) as an AI nobody has met.

### Entry 82: 2026-12-28, every detail in the record

- **A gap found and closed:** the exact settings of the learned model, the phrase book, the same hand and the candidate stood only in the code, and so did the versions of the libraries. Now they're all in docs/26, read from the code and the saved work sessions. What can't be recovered is listed there too.
- **New rule for myself:** details go into the docs together with the result, not later.
- **More local bots:** after Qwen 2.5 1.5B come larger models, quantised to 4 bits so that they fit on a 4 GB card.

### Entry 83: 2026-12-28, the candidate meets August

- **The version with the phrase book finds 44.2% instead of 39.1%** of the banned accounts of August, equally strict (docs/22, section 17). In September it was 5 points too.
- **The version I had chosen before (two judges) gains only 2 points.** So I change my plan, and July has to confirm it.
- **The partner rule passed** its exam as it was fixed before: 1.4 points more for 0.17 points more random accounts flagged (docs/23, section 13).
- **The first AI that no version ever met,** a free model on my own card: the frozen detector finds 24 of 40, the candidate 34 to 36 (docs/15, section 19).

### Entry 84: 2026-12-28, building the next detector

- **`scripts/build_next.py` is written** (docs/22, section 18): one part learns and freezes, the other only examines. The training months are now named one by one, so that July can't slip in by itself.
- **August and September have their training tables:** 11,370 banned and 14,945 random accounts with 10 or more usable comments in September alone.
- **A small mishap:** the server of the local model kept old prompts in memory, 5.6 GB and growing, while the rehearsal was running. I turned that cache off (`--cache-ram 0`) and started Ministral again. No finished account was lost.

### Entry 85: 2026-12-28, the next detector is frozen

- **`next_1`** (since entry 86: Deckard) learned from five months, 47,919 banned and 25,771 random accounts (docs/22, section 18). Its fingerprint is written down before July is read.
- **Lab round 6, which it never saw: 83 of 96 bots,** and 0 of 20 real random accounts. In bought accounts 45 of 56, where the trees now find 15.
- **A correction:** in the first rehearsal it gained 8 points on August. With more random accounts for the limits it's 4.6. I keep the smaller number.
- **Real banned accounts stay harder than my own bots:** 7 of 20 in the same round.

### Entry 86: 2026-12-28, it has a name

- **`next_1` is called Deckard now,** after the hunter in *Blade Runner*. The old name was just sad. The frozen file keeps its name and its fingerprint.
- **My newest pages had become dry,** so sections 17 and 18 of docs/22 got some life back. Only the wording changed, no number.
- After all those small steps this is the first time I see a real jump, and I'm really happy about it. July can still ruin the mood, but that's what an exam is for.

### Entry 87: 2026-12-28, who still gets away

- I looked at the banned accounts of August that the new detector misses (docs/22, section 19). **It's the quiet ones:** under one comment a day only 23% are found. Two fifths look human to my old rules as well.
- Next idea: their posts, and what they did in earlier months.

### Entry 88: 2026-12-28, posts, and a mistake on the boring page

- **New idea: an account's posts,** not only its comments (docs/22, section 20). Expectation written first. From a paper about Russian trolls comes the idea to look for the same post titles as known bots.
- **docs/26 named the wrong source for the comments.** Fixed there, and it says so.
- A download of the next local model broke off. The checksum caught it, and it goes on where it stopped.

### Entry 89: 2026-12-28, the posts work

- **Posts give bots away:** 46.8% instead of 43.1% found on August, with fair limits (docs/22, section 20). Without fair limits it looked like 6 points, but then a third of all heavy posters would have been called bots.
- **The detector had that problem before the posts too:** the rehearsal version flags 17% of the random accounts with 20 or more posts. So the next version needs a limit for them.
- The judge of the posts is frozen, with its fingerprint, before July.

### Entry 90: 2026-12-28, Argus

- **The version with comments and posts is called Argus,** after the giant with a hundred eyes. All names and their meanings are in docs/STATUS.md now, and the story is in docs/22, section 20.

### Entry 91: 2026-12-28, Argus fails on September

- **No gain on September:** 45.3% with the posts, 46.5% without (docs/22, section 21). In August the posts were great, in September they bring nearly nothing, even when they learn from September itself.
- **Bots come in waves.** New rule: a new kind of clue has to help in at least two months before it gets frozen.
- The three runs inside the frozen judge of the posts are three times the same model. No result changes.

### Entry 92: 2026-12-28, months from other years

- **My idea:** don't only test on months right next to each other, take random ones from other years too, like one from 2022. It's in the plan for later (docs/24, section 5, point 17). What runs now goes on.

### Entry 93: 2026-12-28, old accounts are the hole

- **Deckard finds 70 to 77% of the banned accounts under a month old, but only 15 to 21% of those over two years old,** and these are 39% of all (docs/18, section 29).
- New bots are made in batches, old banned accounts weren't. They look like accounts that once belonged to normal people.
- My guess of a "wave" in August was too simple, corrected in docs/22, section 21.

### Entry 94: 2026-12-28, the old bots, and a month from 2022

- **The present stays the main focus,** but every new version also gets tested on the old sets. Deckard is taking that test now (docs/23, section 14).
- **The month from 2022 is drawn: 2022-07.** By lot, from January to October 2022, before ChatGPT. It's read after July.

### Entry 95: 2026-12-28, 40 of 40

- **Deckard catches all 40 bots of Ministral 3 3B,** an AI it has never met. The detector as it is now gets 24 (docs/15, section 20). It isn't the made-up pauses: without time and place it's still 39.
- Qwen 3.5 needed another version of the runner, it was crawling at one word per second.

### Entry 96: 2026-12-28, Deckard forgot the old bots

- **Bots from before ChatGPT: Deckard finds 14 to 18%, the detector with my hand rules 75 to 86%** (docs/23, section 14). So Deckard goes beside the hand rules, not in their place.
- On real accounts of BotBouncer 2026 it's the other way round: 58.9 against 40.6%.
- Of 1,496 random people of 2014, Deckard flags only 0.9%.

### Entry 97: 2026-12-28, Argus gets up again

- **A judge of the posts that learns from several months helps in 5 of 5 months,** 5 points in the mean (docs/22, section 22). In three months the interval still touches zero. Frozen before July was complete.
- **The laptop went off in the middle of everything** (about 18:10). July 2025 went on from its last saved state (July 17, about 20 pieces read again), one half-written piece was damaged and gets written again. Qwen 3.5 goes on after its first 2 accounts. The test of the hand rules was cut off and starts again. Both frozen files still have the right checksums.

### Entry 98: 2026-12-28, the old rules and the other side of the conversation

- **The hand rules alone** catch 86% of the bots of 2014, but only 17% of the banned accounts of 2025 (docs/23, section 15). Beside Deckard they bring 2 points in 2025, for 1.0 to 1.4 points more random accounts. Next: which rules are worth it.
- **New idea in the test:** the replies an account gets and the comments it answers (docs/22, section 23).

### Entry 99: 2026-12-28, an idea that failed, and a rule with a calendar

- **What others answer to an account:** bots get fewer and shorter answers, but it adds 1 point to Deckard and nothing (0.1) once the posts are there (docs/22, section 23). Out.
- **"Even length" is a coin toss in 2025:** alone it brings 12 bots and 14 random accounts (docs/23, section 15). New plan: rules about the text only for accounts from before ChatGPT, rules about facts always. Fixed before July.
- **My mistake:** a results file with error messages went to GitHub although the check had found my folder path in it. No names, no address. It's removed, and the new push script stops when the check finds something.

### Entry 100: 2026-12-28, the hundredth entry, and the comments are squeezed dry

- **The same eight words in different accounts:** 4.7% of the banned accounts share them with a partner in two or more comments, 0.7% of the random ones. Adds nothing on top of the posts, because Deckard finds 91% of them already (docs/22, section 24).
- Next: the posts and the earlier life of an account, not more of the comments.

### Entry 101: 2026-12-28, the posts reach the old accounts

- **Argus finds 6 points more of the banned accounts over two years old,** without flagging more old random ones (docs/22, section 25). In September it's still only 12 of 100.
- Random accounts under one month get flagged 5 to 8% of the time. Known before, still unsolved.

### Entry 102: 2026-12-28, a free model as good as Claude

- **Qwen 3.5 4B, on my own laptop, hides as well as Claude:** Deckard finds 32 of 40 of both, the detector as it is now 13 of 40 of both (docs/15, section 20). Hardest kind: a bought account that writes little, 0 of 4.

### Entry 103: 2026-12-28, how sure is sure?

- **At the top of Deckard's score banned accounts are 50 times more common than random ones, just above the BOT limit only 4 times** (docs/22, section 26). The order holds in all five months. BOT should become more than one word.

### Entry 104: 2026-12-28, JULY

- **Deckard passed July: 40.3 instead of 35.5%, equally strict** (goal 3 points, it's 4.8). **Argus passed too: 59.8 instead of 46.9%** on the accounts that taught nobody (goal 2 points, it's 13, at least 7 without the clue of the known titles). docs/22, section 28.
- Of the banned accounts over two years old Argus finds 39%, Deckard 27%.
- `table.parquet` of July was missing and would have stopped the exam of Argus. Built in time, before any result was there.

### Entry 105: 2026-12-28, good eyes, wrong glasses

- **Argus with limits fixed beforehand: 43.7% found, 1.8% flagged in July** (Deckard 42.9% and 3.7%). The 59.8% of entry 104 need limits that fit the month (docs/22, section 29). At equal strictness Argus is ahead everywhere, by 10 to 16 points.
- **The next exam month is June 2025,** untouched, with goals fixed now.
- **The hand rules with the calendar passed July:** 1.0 point more bots for 0.1 points more random accounts (docs/23, section 15).

### Entry 106: 2026-12-28, the bug was in my ruler

- **Argus's 59.8% of entry 104 are too high.** I had thrown out all accounts that turn up in several months, and what's left are easier bots and more suspicious people. That also made the fixed limits too strict (entry 105). First I had called that luck, which was wrong too (docs/22, sections 30 and 31).
- **Measured cleanly, July:** at equal strictness Argus 42.8%, Deckard 37.1%. With fair limits fixed beforehand 35.1% / 2.5% against 33.7% / 2.7%, and real people who post a lot get flagged 5 instead of 14 times in 100.
- **Deckard's own exam is untouched by this** and holds on 15,000 accounts: 37.1 instead of 32.4%.
- The new goals for June 2025 are fixed.

### Entry 107: 2026-12-28, Deckard is built in, but not switched on

- **Deckard is in `src/models/deckard.py`** and says exactly the same as in his exam (300 of 300 verdicts). His file stays private.
- **In the complete detector he alone brings hardly anything:** 34.5% / 3.1% instead of 33.5% / 3.3%, with fair limits 28.7% / 2.7% (docs/22, section 32).
- **Found on the way:** the old detector calls 14 of 55 real heavy posters BOT. That's bad, and it's the best reason for Argus.

### Entry 108: 2026-12-28, Argus learns to read

- **Phrase books of the titles and subreddits bring 4.4 points on top of Argus, in 6 of 6 months** (docs/22, section 33). Frozen before June was downloaded, so June tests Argus with and without reading.

### Entry 109: 2026-12-28, an old riddle, half solved

- **Banned accounts reported in the same month are found 58.9% of the time, those reported three months later 30.0%.** For accounts over two years old it's 41.5 against 9.9% (docs/22, section 34).
- **But they mostly weren't different people before.** The same accounts go only from 16 to 22%. They get reported late because they look human. My first idea, that they weren't bots yet, is only true for a small part.
- September is harder because the reports of September itself are missing in its list.

### Entry 110: 2026-12-28, one month is enough

- **The mean of several months instead of one brings 0 to 2 points, not certain** (docs/22, section 35). Not used. Deckard is steady from month to month.

### Entry 111: 2026-12-28, two months are enough for Argus

- **Learned from 2 months 56.3%, from 5 months 56.7%** (docs/22, section 36). New clues help, more of the same data doesn't.

### Entry 112: 2026-12-28, where they comment says little

- **A book of the subreddits an account comments in brings 0.2 points on top of the Argus that reads,** and September loses 2 (docs/22, section 37). Out.

### Entry 113: 2026-12-28, the old accounts were never sold

- **The old banned accounts that Deckard misses write like the same person as three years ago:** 2.4% strangers to themselves, random people 3.0% (docs/22, section 38). Those that Deckard finds: 17.8%. The test notices another writer in about 7 of 10 cases.
- So many of my "misses" may be real people who got banned for something else. That has to be checked by hand.
- **Random people of July 2022 get flagged 1.7% of the time, those of 2025 2.7 to 3.2%.** The text rules flag 1.0% in 2022 and pass.

### Entry 114: 2026-12-28, I want to see it with my own eyes

- **A page with 32 old accounts is ready to be read by hand** (docs/14, second check): 14 missed, 8 found, 10 random people, mixed.
- The group in question is 4% of all banned accounts and 10% of the missed ones, so no reason to throw everything away.
- BotBouncer's list gives no reasons for its bans.

### Entry 115: 2026-12-28, doubtful labels don't spoil Argus

- **Taught only with the sure bots, Argus finds just as many** (0.0 points, docs/22, section 39). So wrong names on the ban list hurt my numbers, but not the detector.
- **Of the bots reported in the same month Argus finds 68 to 78%.**

### Entry 116: 2026-12-29, 32 accounts and not one bot

- **I read 32 old accounts and called none of them a bot,** not the 14 that Deckard misses, and not the 8 that he finds either (docs/14).
- Either the ban list is wrong about old accounts, or I can't see modern bots by reading. **There was no sure bot in the pile, that was a mistake in the check.** A control page with 10 sure bots is ready.

### Entry 117: 2026-12-29, I see half of the bots

- **Control with sure bots: 5 of 10 spotted.** All 5 of the weak AIs, none of the 5 by Claude and Qwen 3.5 (docs/14). Reading isn't enough for good modern bots.
- **With the same eyes 5 of 10 young banned accounts look like bots, and 0 of 22 old ones.** The old ones are another kind, most of them probably people. They're "doubtful" now, and each result gets a second number without them, 2 to 4 points higher.

### Entry 118: 2026-12-29, the scary part

- **I knew there were bots in the pile, had nine comments of each, and still caught none of the five by Claude and Qwen 3.5.** Which ones exactly: docs/14. People can't measure how many good bots there are, and neither can lists made from reports.

### Entry 119: 2026-12-29, good night

- **The direction is clear:** the best detector I can get, a survey with my friends, and then I count the bots. Measure instead of accuse (docs/24, section 5, points 18 to 21).
- June 2025 is stopped in the middle and goes on tomorrow. Nobody has looked at it.

### Entry 120: 2026-12-29, the survey is ready, and an archive came back

- **Three survey lists are ready and sealed:** 30 sure bots of six AIs, 30 people, 10 comments each, only made-up IDs (docs/14, last section).
- Gemini was free again earlier than expected and wrote its missing bots of kinds 20 to 39 of round 6.
- PullPush answers again, slowly. It has the Markov and GPT-2 bots of 2015 to 2022 (docs/23, section 16).
- Bots of all times: 10 old kinds are designed (docs/15, section 21).
- June 2025 goes on, unseen.
- **All 80 Gemini bots of round 6 are there: Deckard finds 74, the detector now 41** (docs/15, section 20).
- The laptop ran at 97 to 99 °C. Now a small guard pauses heavy jobs (`scripts/keep_cool.py`, docs/26, last section).
- New idea in test: is an account one person at all? (docs/23, section 17)

### Entry 121: 2026-12-29, I can measure the crowd

- **Counting without accusing works:** crowds mixed by hand with 5% bots come out as 4.81%, 10% as 10.07% (docs/10, section 8). With other bots than in the ruler it's up to twice too high.
- **First answer: roughly 1 to 5% hidden bots** among accounts with 10 or more comments in July to December 2025. Old accounts from before ChatGPT come out at zero, as they should.
- **Deckard finds 0 of 108 real GPT-2 bots** (docs/23, section 16).
- New clues from the comments: zipper +0.1, chameleon +0.2 (about as much as shuffled numbers), surprise so far 0.0 and +0.8. The comments are nearly squeezed out.

### Entry 122: 2026-12-29, June and the old bots

- **June exam:** Argus without books failed. Argus who reads titles passed all his goals: 24.4% found, 2.9% flagged, Deckard 23.1% / 2.7% (docs/22, section 40). Nothing switched on yet.
- **A judge for GPT-2 bots:** 98% of real ones it never saw, about 1% of people (docs/23, section 19). Deckard had 0.
- My 200 old-school bots: 191 found by the detector of now (docs/15, section 21).

### Entry 123: 2026-12-29, Argus and the hand rules

- Argus who reads beside the hand rules: +0.9 points in June, not surely above zero, so not switched on (docs/22, section 41).
- Argus listening to the hand rules: +0.0. Argus *alone*, with fair limits and equally strict: +1.7, +10.5 and +7.8 points in June, July and November. Needs a frozen exam (docs/22, section 42).
- Surprise clue for bots of 2025: -0.16, not used (docs/23, section 19).

### Entry 124: 2026-12-29, the team is frozen

- **The memory test:** Markov bots have no memory, and GPT-2 can measure it. 28 of 28 real ones found, never seen before, at 1% of people (docs/27).
- **Fair to newcomers:** 2 to 6% of real accounts under 30 days flagged instead of 8 to 14%.
- **The team:** two answers instead of one, "almost surely" (1.0% of people) and "maybe".
- Not used: remembering earlier months (-1.8). June as a teacher: +0.4. With that my stopping rule was reached, and the team is frozen.

### Entry 125: 2026-12-31, Basanos passes January, and the final version stands

- **January 2026, never seen, all five goals passed:** "almost surely" finds 54.1% of the banned accounts and hits 1.2% of random ones, with "maybe" 72.9% / 5.8% (docs/27, section 4).
- Quiet accounts over five months: safe for people, but too few found, no verdicts there. The new Markov judge failed his second exam, the old one stays (docs/27, section 13).
- **A language network that reads whole accounts** finds 43.6 to 59.4% alone, but the same bots as Argus. Also not in: flairs, cleaner teaching, behaviour as words, all together (docs/27, section 14).
- **Mistakes:** my first test tool was broken and made even true clues look bad; now test tools are tested with made-up clues first. I called an old idea new. And the laptop switched itself off at 98 °C, the brake is lower now.
- Final version: Basanos, unchanged (docs/27, section 15).

### Entry 126: 2026-12-31, the last round of ideas, and a surprise

- **Every concept on one page, with its source and why it's in or out:** the new docs/28.
- **Comments can be counted:** the true share was inside the interval in 100 of 100 mixed crowds (docs/10, section 9).
- **The clean exam:** 126 bots banned by Reddit too: 28.6% "almost surely". 286 checked people: 0.7%. I had guessed that the ban list is full of people, and this test gives no sign of it. The confirmed bots are mostly old accounts (docs/27, section 16).
- **Seven last ideas, straight on Basanos:** -0.14 to +0.34 points, all out.
- **The surprise:** Argus alone with stricter limits finds 5.9 points more than the team, in 6 of 6 months, without flagging more people. Frozen as a candidate, not proven. The exam would be February 2026.
- **Mistakes:** a tool check that asked for the impossible, two scripts that broke off on small errors, and the first +10 points were partly an illusion, because the limits came from the tested month.
- **Correction:** two blogs said Arctic Shift stopped collecting in December 2026. Its own page shows every month from February to November 2026 and no such notice.

### Entry 127: 2026-12-31, 23:54, THE COUNT

- **Hidden bots write about 2.75% of the comments (0.06 to 5.43%)**, mean of June 2025 to January 2026, beyond July 2022. Of the accounts 2.3% (1.1 to 3.6%). The known, banned ones come on top with 0.3 to 1.2% of the comments (docs/10, section 10).
- No trend over the months. All controls near 0. With the harder ruler (bots confirmed twice) 5.5%, up to 12%.
- Bots that look like nobody I know stay invisible.

### Entry 128: 2027-01-01, both ends of a conversation, posts and communities

- Counting **hidden** bots among answered comments, posts and communities failed its test on made-up crowds twice, six of six. No numbers from it (docs/10, section 11).
- Counted directly, **known** bots only, January 2026: 1.15% of the comments, 0.79% of the replies answer one, about 10% of the posts, and they answer each other 7 times as often as others answer them. Middle community 0.37%, highest 41%.
- Calculated, with an unproven assumption: both ends human in about 93 to 97 of 100 replies (88 to 99).
- Two mistakes with the posts found and fixed before writing them down (28.6%, then 12.5% and 20.7% in single months).
- New papers: docs/28, section 6.

### Entry 129: 2027-01-01, the last open ideas

- **A sharper count, passed:** hidden bots write 1.7% of the comments (0.9 to 2.6) instead of 2.75% (0.06 to 5.43). My own version of the Precise Quantifier with groups and weights, chosen on practice crowds, one exam on new crowds (docs/10, section 12).
- **All comments of an account as one text, failed** at its first step: it recognises relatives of the reading model and weak writers, not AI (docs/27, section 17).
- **The archive on Hugging Face that gave me posts and ban lists is closed** (asks for a login). I have the lists up to the end of February 2026. Comments and posts of 2026 still come from the server named in the torrents of Arctic Shift.

### Entry 130: 2027-01-01, a new best detector

- **The stricter Argus replaces Basanos.** January 2026, same accounts: "almost surely" 59.9% of the banned and 1.19% of the random ones (before 54.1 / 1.16), with "maybe" 76.6 / 6.17%. All four rules passed (docs/27, section 17).
- The exam moved from February to January, because February means 60 GB. Written down and pushed before the number was seen.
- Joined texts on real accounts: nothing that Argus doesn't know.

### Entry 131: 2027-01-01, Rhadamanthys, and tidying up

- **He has a name,** and his exam was checked again with separate code: the same numbers. New and important: random accounts that weren't in my data before get an "almost surely" in 2.3% of the cases and not 1.2% (docs/27, section 18).
- **Tidied up:** status page rewritten (its old text is in section 8 below), numbers counted again (2.8 billion comments), sources and settings of the last days added, eight scripts and one result named that no page knew. The four pages from the very beginning live in `docs/early` now.
- **Backup:** everything that existed only on the laptop has a tested copy on New Volume.

### Entry 132: 2027-01-01, no colours, and the data moves out

- **The look.** First there were banners, then coloured text, and I liked neither. Now it's only typography: a typewriter line under every title, large serif numerals, quiet abstracts, contents to fold out, and links to the page before and after. The numbers in 289 tables are centred. docs/21 was rewritten completely, and docs/09, 10, 14, 17, 19 and 25 in their important passages. A script compared all digits before and after, so that no result could change.
- **The data.** The upload to Kaggle began, private and encrypted (docs/13, "The move to Kaggle"). Measured speed of my connection: about 2.5 MB per second.
- **A find on the way:** about 32 of the 42 GB of months are `crowd_*` files, of which question 2 needs one number per community. `scripts/month_places.py` keeps exactly that, and `scripts/both_ends.py` reads it.

### Entry 133: 2027-01-01, every page like page 21

- **The language.** I liked docs/21 the most, so the other long pages follow it now: docs/10, 12, 15, 18, 22, 23, 26, 27 and 28, about 400 passages. Casual where I tell something, the language of a paper where something is measured or concluded. What was written before a test (expectations, rules, goals) stays word for word, and so do this diary, the prompts in docs/16 and the pages in `docs/early`. The same script as in entry 132 refused every passage in which a digit, a link or a file name had changed.
- **Deleting, with a second lock.** The upload check only proved that Kaggle has the same package as I have. It didn't prove that the package holds the same files as the originals. So now every package is opened again and compared byte by byte, before one original may go (docs/13, "The move to Kaggle").
- **A mistake:** my script was too impatient and began to send 3 GB twice. Found after a few minutes, fixed, nothing lost.

## 8. Old notes from the status page (moved here on 2027-01-01)

The status page had grown into a pile of plans from ten days, most of them done long ago. It's rewritten now. What stood there is kept here word for word, so **nothing below is a current plan.**

### How far it has come (2026-12-27)

This is the table I like to look at when things feel slow. The first three rows compare exactly the same accounts.

All the big numbers of the project, from gigabytes to bots, are in [docs/25](25_The_Project_in_Numbers.md).

| Test | Early version | Now |
|---|:---:|---|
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

### Start here next time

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

### What still bugs me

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

---

<sub>← [Where It Stands](STATUS.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Data Sources and Benchmark V2](09_Data_Sources_and_Benchmark_V2.md) →</sub>
