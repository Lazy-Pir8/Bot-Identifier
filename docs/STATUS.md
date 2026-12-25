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

## Decisions in force

| Topic | Decision |
|---|---|
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | A few people wrongly flagged are acceptable if many more bots are caught. Always report both |
| Very even comment length | Medium signal, in the code. Can decide alone |
| Agreeing, rarely saying "I" | Weak signal, in the code. Only supports fairly even length |
| Human words (I, was, would, you, numbers, swearing ...) | In the code. Only protect people, in the agreeing rule. Never label a bot |
| Plain style: never does what people do now and then | Medium signal, in the code. Can decide alone (docs/15, section 8) |
| Learned model | In the code, decides alone. Trained on half A of October 2025 and the bot lab (docs/17) |
| Build order | Automated single accounts first, groups working together later |
| Data | Use every useful source and year. The owner will free up storage |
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

**State on 2026-12-26:** questions 1 to 29 are answered, and everything decided so far for single accounts is in the code, except judging erased accounts by the replies they received. Nothing is half done.

**First thing to do:** when October 2025 is complete, run `scripts/banned_signals.py` on its `signals.parquet`, and update `data/platform_messages.csv`. Every account banned by BotBouncer counts as a BOT (question 25). The people are random accounts that our own signals recognise as human (question 26), picked with some groups of signals while another group is tested. Run `scripts/sure_humans.py` on the whole month. The detector now says BOT, SUSPECT, UNSURE or HUMAN (questions 27 and 28). HUMAN needs whole threads. The bot lab is done in its first form ([docs/15](15_Bot_Lab.md)): 104 accounts written by Claude and Gemini. Question 29 is answered: banned accounts with short comments were studied, and a learned model is in the detector ([docs/17](17_Learned_Model.md)). **Next:** test it unchanged on another month, then train again on all months. Question 30 is open: may the detector count *where* an account writes, such as the naming subreddits?

**Running:** `sh scripts/read_months.sh` reads October 2025 in pieces, then December, November and September. See `logs/read_months.log`. If it stopped, start it again in the background: it skips finished months, and starts an unfinished one from its beginning. Results: `scripts/conversations.py stream FOLDER`, and `signals.parquet` in the folder of each finished month.

**Reminder, for later (owner):** a long run over much more data, either on bigger storage or with download, analyse, delete. Then fix the signals and the weights with it.

**Setup, already on the owner's computer:** Python is in `.venv`, the June 2014 data in `data/external/june_2014`, and all comments of 1 to 11 June in `data/external/june_11days`. Check that all is well with:

```
.venv/bin/python -m pytest -q
.venv/bin/python scripts/all_sets.py --june data/external/june_2014
.venv/bin/python scripts/all_sets.py --few
.venv/bin/python scripts/own_labels.py data/external/june_2014
.venv/bin/botid benchmark
```

1. **Agree on signals**, one question at a time: which to keep, rebuild or drop. Repeated and erased comments are decided (docs/12, sections 3 and 4). The sleep rule is decided and in the code (section 5). Templates are a signal only (section 7). Bursts and sleep are gradients in the code (section 5). Names count little (question 15). Accounts labelled by others are the new test (section 9): no expert or verified person is called BOT. Resemblance is in the code (question 16). Even comment length counts on its own (question 17). Agreeing and rarely saying "I" support fairly even length (question 18).
   - The same-comment rule is in the code and skips erased comments (question 19).
   - **Label check (question 20):** the owner will do it later, before the weights are final (docs/14).
   - **Being tested:** behaviour in conversations (docs/12, section 9). "Never answers anyone" is in the code. Replies only add to other signals. As a group, conversations are the best signals on modern bots.
   - Every version of every rule is in docs/12, section 10.
2. **Agree on weights**, later, using the `dev` half only.
3. **Get newer data** in a few weeks, when the owner has more storage. Then repeat every test, and study why and when people erase comments. Arctic Shift has monthly downloads up to November 2026 (docs/11, section 2). Choose months and check free space first.
4. Rebuild the automated score, then test it on new accounts.

## Known open problems

- **The detector misses most modern bots.** On banned accounts it never saw it finds 32.1%, while it flags 2.9% of random accounts (first look: 8.9% and 1.8%). On older test sets it looks better: It finds 39% of accounts banned in 2025 and 2026, and 78% of simulated GPT-4o-mini bots (docs/12, section 9). This is the main problem.
- **Language models that play a person well are not caught:** the rules find 3 of 56 such Claude bots. The learned model finds about half of the kinds it never saw (docs/17, section 5), but none of 4 with very short comments.
- No person has done the label check yet (docs/14).
- Reading full histories page by page is untested on live sources, because all were down on 2026-12-24.
- Accounts that erased most comments cannot be judged by the replies they received yet. That needs whole threads.
- Hidden bots exist. Four were found that people believed, and the detector gives them only SUSPECT (docs/12, section 6).
- The detector finds only 6 of 225 influence accounts.
- Benchmark labels come from one reviewer. A second person should check them.
- The benchmark is old, short, and has only easy bots.
- Live sources were down when last checked on 2026-12-23.

## What is not in the repository

These stay on the owner's computer, because they contain real people's names and comments:

| File | How to get it back |
|---|---|
| `data/archive.sqlite` | `botid build-archive` |
| `data/external/june_2014/` (325 MB) | `python scripts/build_june.py`, see the top of the script |
| `data/external/june_11days/` (1.1 GB) | `python scripts/identical_comments.py build FOLDER`. Run it again if the download breaks off |
| `data/external/reddit_ira_2018/` | [Download link](https://github.com/ALCC01/reddit-suspicious-accounts) |
| Full June 2014 window | `python scripts/population_2014.py build FILE` |
