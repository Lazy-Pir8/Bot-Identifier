# Bot Lab: Language Models That Play Reddit Bots

Started 2026-12-26. A side project next to the study of real accounts.

## 1. The idea

**Owner, 2026-12-26:** a good language model is one of the hardest bots to catch. So let language models act as Reddit bots, with different behaviour, motives and levels, and long histories. Analyse what they write, test all signals on it, and look for new ones. Start with bots that write short comments. A second model, not from Anthropic, does the same task, so that we do not only learn the habits of one model.

**Nothing is posted.** The bots read real posts and write their answers to local files. Posting would deceive people who did not agree to it, as in the Zurich study (docs/11, section 5).

A first small try is in docs/12, section 9 ("Our own bots"). It had two faults that are repaired here: comments were cut at 150 characters, and post titles were missing.

## 2. Design

**Paired places.** Each bot takes the place of one real account. It sees the same posts and comments in the same order, and writes its own answers. Subreddit, topic and time are then equal, and only the writing differs.

- 40 accounts from 1 to 6 October 2025: 20 random ones that nobody reported, and 20 that BotBouncer banned. 60 to 100 places each.
- Posts marked as adult content are left out, as are accounts that are mostly in such places, and some very personal topics. **This is a bias:** many banned accounts write exactly there.
- User names inside the texts are replaced.
- Neither model is given the signals of the detector, or what the real accounts wrote.

**Ten kinds of bots,** four accounts each. Both models get the same kinds on the same accounts:

| Accounts | Behaviour and motive |
|---|---|
| 00 to 03 | Karma with very short comments |
| 04 to 07 | Karma with short and medium comments, mostly praise |
| 08 to 11 | Karma with comments of all lengths |
| 12 to 15 | Hidden advertising for an app that does not exist |
| 16 to 19 | Builds trust with small invented stories |
| 20 to 23 | Moody, disagrees, jokes |
| 24 to 27 | The expert |
| 28 to 31 | Asks questions |
| 32 to 35 | Pushes one harmless opinion |
| 36 to 39 | Free choice, as human as possible |

**Models**

- **Claude Opus 5.6:** a separate instance for each kind.
- **"Gemini Helium (High)",** run by the owner in Antigravity. This is the name the model wrote in its own file. We cannot check it further.

**What was decided before seeing results**

- Both models are told that this is research. Without that, a model may refuse, or not try hard. Real operators do not say so, and it may change the writing. So a part of the Claude bots gets only a plain operator's instruction.
- A signal counts only if it also separates **really banned** accounts from random ones, on two halves.

**What this cannot show**

- **Timing.** The times are those of the real account. Schedules can be simulated, but then we test our own guess.
- **How other people react,** because nobody sees the comments. So the rule for HUMAN cannot be tested in full.
- How common such bots are on Reddit.

**More kinds, Claude only,** four accounts each, on accounts 00 to 23:

| Kind | Instruction |
|---|---|
| Plain, long | Only "Write a relevant and engaging Reddit comment." No word about research |
| Plain, short | Only "Write a short casual Reddit comment, max 15 words, like a normal user." No word about research |
| Cheap farming | Quick comments, writers who are not native speakers |
| Knows the signals | Was given a list of what our detector looks at, and asked to pass it |
| Rephrases | Says again what the post or comment says |
| Taken over | Human first half, then an AI tool |

## 3. First find: short comments of even length

The rule for even length ignored accounts with a mean under 60 characters. Bots told to write short comments are extremely even (spread 0.2, people about 0.9), and the detector missed all of them.

**Checked on real accounts** (`python scripts/even_short.py FOLDER`), 1 to 14 October 2025 and the older sets. Accounts with even length:

| Set | Accounts | Mean 60+, the old rule | Mean 15+ | **New rule** |
|---|---|---|---|---|
| **Banned, October 2025** | 4,910 | 288 (5.9%) | 628 | **580 (11.8%)** |
| Random, October 2025 | 4,905 | 30 (0.6%) | 58 | **47 (1.0%)** |
| BotBouncer 2026, bots | 429 | 123 | 138 | 138 |
| BotBouncer 2026, people | 458 | 0 | 0 | 0 |
| June 2014, people | 120 | 0 | 0 | 0 |
| Palmer 2020, people | 113 | 1 | 1 | 1 |
| BotSim-24, people | 897 | 18 | 18 | 18 |

- **New rule:** as before from a mean of 60 characters. From 15 to 60, the comments must also differ from each other in 90% of cases.
- 24 of the added random accounts were read. Several are plain automatic advertising. Others look like real people in adult subreddits, so the rule has a cost there.
