# V1 Audit and V2 Research Log

This file closes V1 and opens V2. Everything up to commit `1c59998` is V1. From here on, each experiment, decision and result is recorded in `docs/`, including the ones that fail.

---

## 1. Research aim

**Question:** Is it possible to tell a Reddit bot from a human using publicly visible data, and if so, how accurately?

The project is a study. The tool is how we test the question. "No" or "only for some kinds of bots" are valid results.

---

## 2. Status of V1

V1 is a four-layer weighted scorer (metadata, temporal, linguistic, network) with a watchlist, a local API server, a CLI and a browser extension. Docs 00 to 07 describe its intended design.

**Conclusion of the audit:** the structure is sound, but V1 does not answer the research question. Its reported 100% accuracy did not measure the detector, and the scoring pipeline has faults in both directions: humans flagged as bots, and bots passed as humans.

**V1's real accuracy is unknown.** The performance figures in the README and doc 06 should not be cited.

---

## 3. How the audit was done

- Date: 2026-12-23. Commit: `1c59998`. Python 3.14.7, Linux.
- Read all source, tests and extension code.
- Ran the test suite: 31 passed. No test calls `analyze_user`, the function that produces the final score.
- Ran made-up accounts through the full `analyze_user` pipeline, with the profile fetch replaced by fixed data.
- Re-ran the benchmark accounts with `bypass_watchlist=True`.
- Requested each public data source directly, twice, with a control site.
- Ran `content.js` against a simulated old Reddit page (jsdom).

**Limits**

- Synthetic accounts show that a fault exists. They do not show how often it happens on Reddit.
- No real account history was scored, because no data source returned data.
- Official Reddit API access was not tested (no keys).
- The extension was not tested in a real browser or on new Reddit.
- The test scripts were temporary and are not in the repo. The inputs are described below so they can be rebuilt as tests.

---

## 4. Findings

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

- Clean separation between collection, features, scoring, storage and interface.
- Scores can be broken down by layer, which helps error analysis.
- The extension escapes the text it displays.
- `Changes and Improvements.md` already suspected the overrides, the network maths and human false positives.

---

## 5. Triage

Proposed at the end of the audit. See Entry 2 in section 7 for what has been done since.

**Easy: the correct behaviour is clear**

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
| Can coordination be measured with the data we can get? | B9 |

---

## 6. Open research questions

1. **Definition.** The V1 notes ask for humans who spam from many accounts to count as bots. That is a different target from "automated or not". One label cannot measure both.
2. **Ground truth.** Self-declared bots are easy to label and easy to detect. Accuracy on them says little about bots that hide.
3. **Metric.** If most accounts are human, plain accuracy misleads. Precision, recall and false positive rate should be reported for each bot type, with the number of accounts we could not judge.
4. **Bias.** V1 treats concentration in political subreddits as suspicious. Many humans post that way, so this needs evidence before it stays.

---

## 7. Research log

Add new entries at the bottom. Each entry gives the aim, what was done, the result, the limits and the decision.

### Entry 1: 2026-12-23, V1 audit

- **Aim:** find out whether V1 works and does what it claims.
- **Done:** sections 3 and 4.
- **Result:** the V1 accuracy claim is invalid, and faults were found in both directions.
- **Limits:** no live account data.
- **Decision:** V1 is closed and V2 begins. The project is treated as a research study, and all work is recorded in `docs/`. No code changed in this entry.

### Entry 2: 2026-12-23, code fixes, data sources and benchmark

- **Aim:** fix the faults with a clear right answer, find a working history source, and build a benchmark with real labels.
- **Definition decided:** bot or human. Humans who spam are HUMAN. This settles open question 1 for now.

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
- **Decision:** scoring weights and phrase lists stay as they are until we agree what counts as bot behaviour.
- **Next questions:** whether to rebuild the scoring around repetition and timing, where to get hidden or language-model bots, and which live source to use.

### Entry 3: 2026-12-23, definition, dead internet aim and first measurements

- **Aim:** record the owner's definition of a bot, add the dead internet question, and check the suggested data routes.
- **Done:** checked Rosint and Google search. Added Reddit's 2018 influence accounts. Measured known bots in the 2014 window. Reviewed 60 random accounts flagged by the simple rule.
- **Result:** see [docs/10](10_Definition_and_Dead_Internet_Plan.md). Known bots wrote at least 0.85% of comments in June 2014. The simple rule is right only about 7% of the time on the whole population. The detector flags 6 of 225 influence accounts.
- **Limits:** the 0.85% is a minimum. The 60 accounts were judged by one reviewer from 3 comments each. The 2014 population figures came from one-off queries, scripted in Entry 4.
- **Decision:** live collection is paused. Scoring will be rebuilt after the definition is agreed. This replaces the Entry 2 idea of building it mainly on repetition.

### Entry 4: 2026-12-23, first definition answer and paper-ready records

- **Aim:** settle question 1 and keep records good enough for a research paper.
- **Decision (owner):** people directed to type by hand under fake identities are BOT, because they do not express their own will as individuals.
- **Done:** created [docs/11](11_Research_Evidence.md) with datasets, experiments, earlier studies and news. Added `scripts/population_2014.py` and the 60 review labels.
- **Result:** the script reproduces the Entry 3 figures. Under the new definition, the detector finds only 6 of 225 influence accounts.
- **Fault found and corrected:** the 12.2 million comments leave out 1,772,302 with a deleted author. Entry 3 did not say so.
- **Limits:** most earlier studies were checked by abstract only. The full script build was tested on 2 of 28 files, which matched the original exactly.

### Entry 5: 2026-12-23, answer to question 2

- **Decision (owner):** automation is always BOT. A person typing by hand is HUMAN, unless many accounts express one shared will to change a narrative.
- **Decision (owner):** each BOT also gets a reason, *automated* or *directed*, for comparison with other studies.
- **Done:** updated [docs/10](10_Definition_and_Dead_Internet_Plan.md) and added `bot_type` to the benchmark's 96 bots. No label or score changed.
- **Effect on the design:** *automated* can be judged from one account. *Directed* cannot, so it needs a method that compares accounts with each other. The current detector has only a weak version of this (finding B9).

### Entry 6: 2026-12-23, answer to question 3 and a test of variety

- **Decision (owner):** organised real fans are HUMAN. Shared opinion is never enough, and signs of coordination must repeat over time. The label is for the account, based on long history.
- **Done:** compared subreddit variety of bots, humans and influence accounts (`scripts/variety.py`).
- **Result:** automated bots are far less varied than humans (median 1 subreddit against 6). Influence accounts are as varied as humans (median 6). See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.
- **Effect on the design:** variety can lower the automated score, but must never lower the directed score.
- **Limits:** groups come from different years, and 11 days is too short to count as long history.

### Entry 7: 2026-12-23, answer to question 4 and a writing test

- **Decision (owner):** a person whose own opinion is only rewritten by a language model is HUMAN. Bot-like writing adds to the score, but other factors should outweigh it.
- **Done:** forced AI-like writing signals on 209 real people (`scripts/ai_writing_stress.py`).
- **Result:** people called BOT rose from 2 to 9. 190 stayed HUMAN in the worst case. See [docs/10](10_Definition_and_Dead_Internet_Plan.md), section 4.
- **Effect on the design:** writing needs at least one independent sign before an account can be BOT.
- **Caution on two factors:** the username is weak evidence, since 2 of 9 people with bot-like names were called BOT. A subreddit's bot rate should not decide a person's label, or people in political subreddits would be flagged for where they post.

### Entry 8: 2026-12-23, answer to question 5

- **Decision (owner):** the label describes the account's current state. An account that turned automated is BOT now, and its earlier human activity stays human.
- **Effect on the design:** the detector must score recent behaviour separately from old history and find when it changed. The dead internet measure needs a label per period, not one per account.
- **Left for later:** how to detect the change. The owner wants to finish the definition first.

### Entry 9: 2026-12-23, definition completed and signal strength measured

- **Decision (owner):** several accounts run by one person are BOT when they interact to support each other, and HUMAN when they never interact.
- **Milestone:** the definition of a bot is complete for now ([docs/10](10_Definition_and_Dead_Internet_Plan.md), section 2).
- **Done:** measured each signal alone on the `dev` half (`scripts/signal_strength.py`).
- **Result:** repeated templates and missing rest gaps separate bots well. Short generic comments point the wrong way, and several signals never fire. See [docs/12](12_Signals_and_Weights.md).
- **Limits:** 49 easy bots from 2014. Age, karma and most network signals could not be tested.

### Entry 10: 2026-12-23, answer to question 7

- **Decision (owner):** defensive approach for now. Avoiding false accusations of people comes before finding every bot. To be reviewed after signals and weights are decided.
- **Status:** the owner asked to pause before starting on signals and weights.

### Entry 11: 2026-12-23, end of day

- **Decision (owner):** build for automated single accounts first. Use every useful data source and year.
- **Correction:** comments after August 2022 do exist. Arctic Shift publishes monthly downloads up to November 2026. Only the Hugging Face copy stops in 2022.
- **Status:** the planning questions are answered. Signals and weights start next time. [STATUS.md](STATUS.md) says where to begin.
