# Methods in Detail

<samp>every exact setting, so you can do it again</samp>

This is the boring page, and it has to be. The other pages tell what I tried and what came out, this one has **the exact settings**, so that somebody else (or I, in a year) can do the same thing again.

Started on 2026-12-28. Everything was read from the code, the files and the saved work sessions, not from memory. **What can't be recovered is listed in section 9.**

> **Abstract.** Hardware, software versions, hyperparameters, random seeds and procedures are specified in full to permit replication. Information that could not be reconstructed is stated explicitly in section 9.

<details>
<summary><b>Contents</b></summary>

- [1. The computer and the programs](#1-the-computer-and-the-programs)
- [2. The data](#2-the-data)
- [3. The learned model inside the frozen detector](#3-the-learned-model-inside-the-frozen-detector)
- [4. The phrase book](#4-the-phrase-book)
- [5. The same hand](#5-the-same-hand)
- [6. The candidate for the next detector](#6-the-candidate-for-the-next-detector)
- [7. How a result is measured](#7-how-a-result-is-measured)
- [8. The bot lab: who wrote what, and how](#8-the-bot-lab-who-wrote-what-and-how)
- [9. What I can't recover](#9-what-i-cant-recover)
- [Keeping the laptop cool (2026-12-29)](#keeping-the-laptop-cool-2026-12-29)
- [An index of what no document pointed to (2026-12-29)](#an-index-of-what-no-document-pointed-to-2026-12-29)
- [The reader and the clue tests (2026-12-31)](#the-reader-and-the-clue-tests-2026-12-31)
- [The last day on the detector, and the sharper count (2027-01-01)](#the-last-day-on-the-detector-and-the-sharper-count-2027-01-01)

</details>

---

## 1. The computer and the programs

| | |
|---|---|
| Laptop | Intel Core i5-12450H, 15 GB of memory, NVIDIA RTX 3050 A Laptop with 4 GB (driver 580.178.04), Fedora 43 |
| Python | 3.14.7 |
| Trees, phrase book, data | scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1, DuckDB 2.0.1 |
| Neural networks (studies only) | PyTorch 2.11.0 (CUDA 12.8), transformers 5.27.1 |
| Who did the work | Claude Opus 5.6 in Claude Code, version 2.1.357 (December 23 and 24) and 2.1.358 (since December 25) |

These are the versions of 2026-12-28.

## 2. The data

- **Comments:** the monthly files of Arctic Shift, from a copy on Hugging Face, `Binxk/pushshift-reddit`, version `11a8bff9` as seen on 2026-12-26. The program always takes the newest version and doesn't write down which one, so for months read after that day I can't prove it was the same. A month is about 38 GB, and it's read in pieces over the web (`scripts/stream_month.py`).
- **Posts,** also those of r/BotBouncer: `open-index/arctic` on Hugging Face, version `da567f94`.
- **A mistake of mine:** until the afternoon of 2026-12-28 this page said that the comments come from `open-index/arctic` too. Only docs/13 had it right. On a page about exact details, of all places!
- **Labels:** the outcome that BotBouncer gave a reported account, from the posts of r/BotBouncer (`scripts/bouncer_list.py`). Only "banned" counts as banned. Accounts that are pending, organic or declined are in neither group.
- **Random accounts:** `hash(author) % 100 = 0`, so one in a hundred of everybody who commented in the month, picked by a hash of the name and not by hand. At most 15,000 of them per month are studied. For a fair share, `hash(author || 'y') % 5 = 0`.
- **Least number of comments:** 10 in the month.
- **Halves:** MD5 of the name, even is half A (teaches), odd is half B (tests). So an account is in the same half in every month and every study.

## 3. The learned model inside the frozen detector

`scripts/train_months.py`, saved in `data/learned_model.json` (sha256 starts with `06ecd028d154`).

| | |
|---|---|
| Kind | gradient boosted trees (`HistGradientBoostingClassifier`) |
| Settings | 300 trees, at most 16 leaves, learning rate 0.05, at least 60 accounts per leaf, L2 10, half of the habits per split, no early stopping, random state 1 |
| Input | 65 habits of the newest comments of an account (`src/features/habits.py`). The full list is in the model file |
| Learns from | half A of October, November and December 2025, and the lab bots of round 1 |
| Weights | in every month 2.7 banned to 1 random account by weight, a lab bot counts 3 |
| Missing values | "in its own thread", "edited" and "account age" are hidden for 30% of the accounts, so that "missing" doesn't mean "bot" |
| Limits | a base limit, one for short writers (median under 40 characters) and one for all others. On top come extras that are added up: busy (12 or more comments a day), young (under 180 days), other language (under 15% common English words), few words (under 60 in all). All chosen on random accounts, saved in the model file |
| Verdict | over the 3% limit: BOT. Over the 5% limit: SUSPECT. Over the 8% limit, a text rule or a place with many bots is enough for BOT. No group may be flagged more than 2 times as often as everybody |

Batches: `data/batches.json` (`cc92b3528426`), 979 places, from one month. The hand rules around the model are in docs/12 and docs/17.

## 4. The phrase book

`scripts/phrase_book.py`, and `one_book` in `scripts/stack_book.py`.

| | |
|---|---|
| Reads | the newest 48 comments, the first 128 bytes of each, in small letters. Links and user names become one sign each |
| Pieces | single words, punctuation marks, and pairs of neighbours (with start and end of a comment). Each counts once per account |
| Kept | pieces that at least 5 accounts of the training wrote |
| Numbers | hashed into 2^21 columns, TF-IDF with the logarithm of the count |
| Model | logistic regression, `alpha=0.5`, at most 200 steps |
| Inside the trees | an account of the training gets its score from a book that didn't learn from it (5 folds, by SHA-1 of the name). Outside of English the score is missing |

## 5. The same hand

`scripts/writing_style.py` and `near` in `scripts/same_hand.py`.

| | |
|---|---|
| Model | LUAR-MUD, version `a811e5b7bc`, only its weights |
| Reads | the newest 48 comments in parts of 8, 300 characters of each comment, at most 64 tokens |
| Result | 512 numbers per account, the mean of the parts, brought to length 1 |
| Known accounts | up to 5,000 banned and as many random ones of half A, random start 4. The account itself never counts, not in another month either |
| Six habits | likeness to the nearest banned account, to the 10 nearest, the same two for random ones, and the two differences |

## 6. The candidate for the next detector

`scripts/next_detector.py`. Sections 3 to 5 together, with these differences:

- **It learns from** 33,785 banned and 10,661 random accounts, 296 lab bots of rounds 1 to 3 (without the kinds that never teach: entertainer; knows its enemy; careful, one hobby; knows the judge; avoids the words; messy person; copies a person; told what gave it away; bought, slowly somebody else; grumpy expert), and 859 twins (docs/22, section 13).
- **A lab bot counts 12 times.** All twins together weigh as much as the lab bots, divided by 2.7.
- **Account age is left out,** for all versions alike.
- **Two judges:** the trees without and with the same hand and the phrase book. Either one can say BOT. Both get the same stricter limit, found by halving 20 times, until together they flag 3% of the random accounts.
- **Runs:** random states 1, 2 and 3. The tables give the mean, and the lowest and highest run.

**Deckard,** the detector that came out of it, has its own table in docs/22, section 18.

## 7. How a result is measured

- **Banned found / random flagged:** the share of each group that gets the verdict BOT.
- **"Equally strict":** the limits are set again on the random accounts of the asked month, until 3% of them are flagged, separately for four groups (short or not, English or not).
- **Intervals** in the comparison of two versions: 95%, by drawing the accounts again (`scripts/compare_versions.py`).
- **At most 4,000 banned accounts** per month and test, picked by a hash.

## 8. The bot lab: who wrote what, and how

The prompts of round 1 are in docs/16. Those of rounds 2 to 6 are in `scripts/lab_round2.py`: `LAB_ROUND=5 python scripts/lab_round2.py prompt 7` shows the exact prompt of an account, with the private data of the lab at hand.

| Round | Written on | Claude Opus 5.6 | Gemini | Accounts at once (Gemini) |
|---|---|---|---|:---:|
| 1 | December 25 and 26 | one instance per kind of 4 accounts | "Gemini Helium (High)", one long conversation in Antigravity | - |
| 2 | December 26 | 10 instances, 4 accounts each | `gemini-helium-high`, `gemini-4-hydrogen-high` | 4 |
| 3 and 4 | December 27 | 10 instances, 4 accounts each | the same two | 4 |
| 5 | December 27 and 28 | 10 instances, accounts n, n+10, n+20, n+30 | the same two | 3, later 2 |
| 6 | December 28 | as in round 5 | the same two, 16 of 80 so far | 3 |

- **Gemini's command:** `agy --model MODEL --mode plan --sandbox --output-format json --print-timeout 20m -p PROMPT`, in an empty folder, a fresh start for every account, up to 3 tries. Version of `agy` on 2026-12-28: 1.6.4.
- **"High"** is the reasoning effort of the model. Temperature and similar settings can't be seen or chosen there, and not with Claude either.
- **Claude's instances** ran inside Claude Code as separate helpers. Each saw only its own prompt files, wrote one account completely before opening the next, and checked that no place was missing.
- **The local model** has its own table in docs/15, section 19.

## 9. What I can't recover

- **The exact version of Antigravity** for rounds 1 to 5. Only the one of 2026-12-28 is known.
- **What stands behind "Gemini Helium (High)" in round 1.** It's the name the model gave itself.
- **The versions of the Python libraries on earlier days.** They weren't written down. The environment was made on December 25, and I know of no change to scikit-learn since, but I can't prove it.
- **A third Gemini in round 2:** `gemini-helium-low` was in the queue too, and the run was stopped before it. No answers of it exist, and no result used it.
- **The hidden settings of Claude and Gemini** (temperature, system prompts). The companies don't disclose them. So the bots are reproducible in procedure, but not word for word. The answers themselves are kept on my disk.

## Keeping the laptop cool (2026-12-29)

My fans never stopped, so I had it checked: 97 to 99 °C, and the limit is 100. The heat came from reading June, already alone. Since then every heavy job runs through `scripts/keep_cool.py`:

- on the four economical cores (8 to 11), with low priority and two threads,
- all heavy jobs pause when the mean of the last 5 seconds reaches 87 °C (or the graphics card 80 °C), and go on at 80 °C, or after 15 seconds at the latest,
- big jobs run one after the other. Only the reading of a month goes on beside them.

- Only one heavy job runs at a time, the next one waits in line (a file lock). The first version only looked whether a job was still running, and two jobs once slipped through and filled the graphics card. A job's helper programs are paused with it.

The results are unaffected, it only takes longer. **Learned on the way:** a program that starts with 12 threads must not be squeezed onto 4 cores afterwards. The zipper test crawled for ten minutes that way, and with two threads the same step took 9 seconds.

**Full speed since 2026-12-29, 13:00.** I want to get this done today, so the pauses are off: as long as the file `data/external/FULL_SPEED` exists, `keep_cool.py` doesn't pause anything, gives a job all cores and 8 threads instead of 2, and still lets only one heavy job run at a time (15 GB of memory, 4 GB on the graphics card). Without the file everything is calm again.

**Two mistakes found while switching:** a job that was stopped by hand reported "success" (code 0), and so an empty file replaced the results of `simulator_bots.py`. Nothing was lost, the old version came back from Git. Now a stopped job reports 143, tested with four cases (stopped, good, bad, no job left behind), and a new result only replaces an old one if the job succeeded and wrote something.

**Shuffled numbers for the chameleon test** (`MIXED=1` and `2`): -0.19 points (-0.35 to -0.03) and +0.08 (-0.09 to +0.23). The third one runs again.

**Back to calm in the evening of 2026-12-29:** all jobs of the day are done, `FULL_SPEED` is removed. The card reached 89 °C during the memory test and slowed itself down.

**The team, exact settings** (docs/27): protected crowds at most 5% (20 or more posts, mostly over 18, under 90 days), 3% of all random accounts; trees with 150 rounds, 8 leaves, learning rate 0.05, at least 40 accounts per leaf, L2 10, seeds 0 to 2, each on 80% of the accounts, five parts by name; learned from 32,554 banned and 29,642 random accounts of June to December 2025. Old text bots: 3 judges (depth 3, learning rate 0.05, 150 rounds, at least 10 per leaf, seeds 0 to 2), 91 real bots and 1,000 random accounts.

## An index of what no document pointed to (2026-12-29)

I went through all 184 scripts and 209 result files of the project. The work itself was written down, but 22 result files and 5 scripts weren't named anywhere, so nobody would have found them. Here they are:

| Result file (`docs/results/`) | What it is |
|---|---|
| `argus_frozen.txt` | Fingerprint of the second Argus, frozen before July: 19,976 banned and 14,910 random (account and month) |
| `2025-07/argus_exam.txt` | His July exam, the one with the too easy accounts (docs/22, sections 28 to 31) |
| `2025-07/why_too_strict_all_random.txt` | Search for the bug in my ruler, with every random account (docs/22, sections 30 and 31) |
| `2025-09/month_log.txt`, `2025-10/…`, `2025-11/…`, `2025-12/…` | Logs of reading these months: pieces, comments, time |
| `2025-11/batches_reach.txt` | How many accounts the batch clue can reach (docs/18) |
| `2025-11/train_three_months.txt` | Training of the detector on three months, 104 lab bots, 65 habits (docs/18) |
| `2025-12/later_month_test.txt`, `later_month_more.txt` | First test ever on an unseen month (docs/17) |
| `2025-12/next_1_round6_ministral.txt`, `next_1_round6_qwen35.txt` | Deckard on the bots by Ministral 3 and Qwen 3.5 (docs/15) |
| `text_net/seed_1.txt`, `seed_2.txt`, `both_seeds.txt` | The small neural network, two seeds (docs/22) |
| `text_net/phrase_book.txt` and `_whole_comments`, `_unseen_december`, `_5000`, `_20000`, `_lab` | The phrase book and its versions (docs/22) |

| Script | What it does |
|---|---|
| `account_age_test.py` | What the age of an account adds to the learned model (docs/18) |
| `check_deckard.py` | Does Deckard in `src` say the same as in his exam? (docs/22, section 32) |
| `habits_language.py` | Helper for the habits in other languages |
| `points_study.py` | Questions about the points model (docs/17) |
| `style_features.py` | Many small writing habits as numbers (docs/15) |

## The reader and the clue tests (2026-12-31)

- **Reader** (`scripts/reader.py`): LUAR-MUD weights (`other_sets/luar_mud`), distilled RoBERTa with 6 layers, mean over tokens, dropout 0.1, one output. torch 2.11.0+cu128, transformers 5.27.1, 16 bit floats on an RTX 3050 A laptop card with 4 GB. 29,834 accounts of half A (June 9,834 of them 4,834 banned, July and August 10,000 each, half banned), newest 60 comments of at most 800 characters and 200 tokens, 512 tokens per piece. AdamW, 3e-5, weight decay 0.01, gradient clipped at 1, 3 rounds of 3,729 steps with 8 accounts, seeds 1 (torch) and round number (order). Broken off twice (switch-off at 15:28, restart at 16:38), continued from saved steps.
- **Clue tests** (`scripts/new_clue.py`): logistic regression on Argus's score, group of the account, clue and its square, cut at 5 standard deviations; five parts by name; limits as in the frozen team; 5 shuffles (seeds 10 to 14); 2,000 redraws (seed 1).
- **Behaviour words** (`scripts/behaviour_words.py`): 2^18 hashed words, pairs and triples, logistic regression by SGD (alpha 1e-5, seed 0).
- **The last round** (`scripts/last_clues.py`): scikit-learn 1.10.0. Common score: logistic regression (max_iter 3,000) on Argus's score, BOT, SUSPECT, the four numbers of the detector before, the group, the clue, and all their squares; everything cut at 5 standard deviations. People only: isolation forest, 300 trees, 2,048 accounts each, seed 0. Specialists: k-means with 6 kinds (n_init 5, seed 0), one group of trees each, both sides weighted alike, the maximum counts. Rhythm: 12 steps of log10 gaps from 0 to 6, share of gaps from 23 to 25 hours, correlation of neighbouring gaps, evenness of the hours, share at second 0. Doubtful teachers: the 5% lowest banned and 5% highest random ones. 3 shuffles (generator seed 3), 1,000 redraws of banned and random accounts (seed 1), 99% intervals.
- **Tool check** (`scripts/test_last_clues.py`): 8 seeds, distances 0, 0.5, 1 and 1.5; best possible use from the known distance and an isotonic fit on the tested accounts, so slightly too good.
- **Common score** (`scripts/common_score.py`): 12 crowds (six groups, younger or older than 90 days), a crowd with fewer than 30 people gets no flags in N3; 500 redraws (seed 1). Its July has only the accounts that the detector before was asked about.
- **Candidate** (`scripts/strict_argus.py`): limits from June to December 2025, trees that don't know the account.
- **Clean exam:** `scripts/clean_month.py 2026-01`, `UNSEEN=clean`, `BOUNCER_LIST=bouncer_list_2026`; accounts of both halves, none of the 412 among the teachers of Argus or the known accounts of Deckard.
- **The count** (`scripts/count_comments.py count`): frozen Basanos, seed per month is its number (202506 and so on), 200 redraws, 95%, wider side of plain and mirrored; at least 30 accounts in a ruler group, 100 for the control. All months together: `scripts/count_together.py`, seeds 0 to 200. Up to 4,000 random accounts per month (January all 7,341). Whole run about 90 seconds on the economical cores.

## The last day on the detector, and the sharper count (2027-01-01)

- **Rhadamanthys** (`scripts/strict_argus.py`, exam `scripts/february_exam.py`, check `scripts/check_strict.py`): judges and books of `best_team.joblib`, mean of three trees per fifth of the names. 12 crowds: six kinds of account (short writer or not, English or not, 20 or more posts, mostly over 18), each under 90 days or not. A crowd's limit is the quantile of its random accounts of June to December 2025 that Basanos hit there; under 30 people no flags. Exam: 2,000 redraws of accounts, seed 1, 95%. His numbers and limits are in [results/strict_argus_frozen.txt](results/strict_argus_frozen.txt).
- **The sharper count** (`scripts/count_bayes.py`): 0.5 accounts of cushion in every box (`CUSHION`), no pull towards the common ruler (`PULL` 0), 30 accounts of weight for the common share (`COMMON`), 200 chains with 200 rounds. Chosen on practice crowds, tested once on new ones (docs/10, section 12).
- **Joined texts** (`scripts/joined.py`): all settings in docs/27, section 17.
- **Both ends of a conversation** (`scripts/both_ends.py`): docs/10, section 11.
- **Reading February** (`scripts/stream_month.py`, `CONNECTIONS=2`): two parts of 16 MB at the same time, put back in order. **Posts** (`scripts/stream_posts.py`): pieces of 128 MB unpacked text, 1 GB of memory for DuckDB, known accounts and 1 in 100 others.
- **Heat, as it is now:** pause at 88 °C of the processor (mean of 5 seconds) or 84 °C of the card, go on at 80 and 78.
- **A copy of what existed only on the laptop** (bot lab, work scripts, ban lists, frozen files; 180 MB) lies on New Volume since today, compared file by file.

**Scripts and results that no page had named,** found in the check of 2027-01-01:

| File | What it is |
|---|---|
| `evaluate.py` | Helper: asks the detector about many accounts at once |
| `new_signals.py`, `support_study.py`, `account_extra.py` | New signals, text rules as support, age and crowd of accounts (docs/18) |
| `post_habits.py` | The habits of the posts, the base of Argus (docs/22, section 20) |
| `argus_curve.py` | Deckard and Argus at several levels of strictness (docs/22, section 29) |
| `then_and_now.py`, `then_check.py` | The same account in 2022 and 2025 (docs/22, sections 27 and 38) |
| `results/goal2/count_scores_all.txt` | How many accounts of each month went into the count (docs/10, section 10) |

---

<sub>← [The Project in Numbers](25_The_Project_in_Numbers.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [From Argus to Rhadamanthys](27_The_Team.md) →</sub>
