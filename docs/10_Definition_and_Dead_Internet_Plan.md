# Bot Definition and Dead Internet Plan

Started 2026-12-23. This file holds what we agree on about bots, and the plan for the dead internet question. The discussion is ongoing, but the definition in section 2 was completed on 2026-12-23 after six questions. The next discussion, on signals and weights, is in [docs/12](12_Signals_and_Weights.md).

---

## 1. Research questions

1. Can a bot be told from a human on Reddit, and how accurately?
2. **New:** how much of the interaction on Reddit is human with human, and how much involves bots? Does the dead internet theory hold there?

---

## 2. What counts as a bot

### The rule

1. **Automated accounts are always BOT**, whether one account or a swarm.
2. **People typing by hand are HUMAN by default**, even if they promote one thing or are paid.
3. **People typing by hand become BOT when many accounts express one shared will** instead of their own, in order to change a narrative.

This includes one person running several accounts that support each other as if they were different people. Having several accounts that never interact is HUMAN.

Two limits on rule 3:

- **Sharing an opinion is never enough.** Real fans and activists are HUMAN, even when they organise and post the same message.
- **Signs must repeat over time.** For example, the same accounts appear together across many unrelated threads, with near-identical text and close timing.

**Writing style is evidence, not proof.** Bot-like or AI-like writing raises the bot score. It cannot make an account BOT alone, and strong human signs elsewhere (history, timing, subreddits) should outweigh it.

**The label is for the account, not for one comment.** We judge long-term history and behaviour across subreddits. A single comment is evidence, not a verdict.

**The label describes the account now.** If a human account becomes automated, it is BOT today, but its earlier activity stays human. For the dead internet question, each comment counts by what the account was when it was posted.

"Free will" here is about the account: each account should speak for one independent person. One will should not speak through many accounts.

### Stated by the project owner

| Case | Label |
|---|---|
| Software writes and posts by itself, or by a fixed mechanism | BOT |
| Honest helper bots, such as RemindMeBot (follows from "automated is always BOT") | BOT |
| A swarm of accounts used to shift a narrative, create false opinion or inflate a post | BOT |
| Repetitive automated behaviour that draws in real people, wastes their time or misleads them | BOT |
| A person uses a language model to push something or change a narrative | BOT |
| People paid or directed to type by hand under fake identities, to shift opinion | BOT |
| One person, one account, promoting something by hand, paid or not | HUMAN |
| Real fans who organise and post the same message | HUMAN |
| A person writes their own opinion and a language model only rewrites it | HUMAN |
| An account that was human and is now automated | BOT now, HUMAN for the earlier period |
| One person whose several accounts agree with each other to fake support | BOT, all of them |
| One person with separate accounts that never interact | HUMAN |
| A person types their own thoughts | HUMAN |
| A person spams by hand | HUMAN |

**The line:** a bot creates a false impression that an independent human is there, speaking for themselves.

**This is wider than the usual meaning.** "Bot" normally means software. Here it also covers people who do not express their own will. To keep results comparable with other studies, we will record *why* an account is a BOT:

- **Automated:** software writes or posts.
- **Directed:** people post on someone else's behalf, under false identities.

The label stays BOT in both cases. The owner approved this split for reporting (2026-12-23). For the final human or bot decision, the rule above applies.

The 96 benchmark bots are all *automated*. The 2018 influence accounts are treated as *directed*, but some may have been automated. The data does not say.

### Known limit

- **Motive cannot be seen in the data.** We can see text, timing and coordination. Any rule about motive needs a visible sign that stands in for it.

---

## 3. Data decisions

- **Live collection is paused.** This is a research project and does not need it now.
- **The official Reddit API is not planned.** The owner expects access to be refused.

| Route | Finding | Use |
|---|---|---|
| [Rosint](https://github.com/zuxu4n/Rosint) | Active, but it searches Arctic Shift and PullPush, the same two archives we use. It fails when they fail | Not a new source |
| Google search by username | Google's search API is [closed to new customers and ends on 2027-01-01](https://blog.apify.com/google-custom-search-api-alternative/), with at most 100 results per query. Results are also a partial, ranked sample, which would distort timing | Checking one account by hand only |
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic) | Comments to August 2022. Posts to August 2022, then December 2023 to February 2026 | **Main source so far** |
| Arctic Shift monthly downloads (torrents) | Comments and posts, 2005 to November 2026 | **Next source.** Large files |
| [Reddit's 2018 list](https://github.com/ALCC01/reddit-suspicious-accounts) | 944 accounts linked to a Russian influence operation, with comments and posts. CC0 | **New.** Stored locally in `data/external/` |

**Correction, same day:** we first wrote that no comments were available after August 2022. That is true only of the Hugging Face copy. [Arctic Shift's own monthly downloads](https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md) contain comments and posts up to November 2026, so **the ChatGPT era can be studied**.

**The cost is size.** November 2026 is 54.9 GB of comments and 17.2 GB of posts, compressed.

---

## 4. First measurements

### Known bots in June 2014

12,227,698 comments, 1 to 11 June 2014. Another 1,772,302 comments with a deleted author are left out. "Known bots" are the 96 confirmed ones.

| Measure | Share |
|---|---|
| Comments written by known bots | 0.85% (0.74% if deleted authors are included) |
| Replies to a comment where at least one side is a known bot | 0.41% |

These are **minimums**. Our list misses other bots (`BuildAPC4MeBot`, for example), and hidden bots are not counted. The rest cannot be called human.

The reply figure covers the 6.66 million replies whose parent comment is also in the window.

### The simple rule fails on the whole population

[docs/09](09_Data_Sources_and_Benchmark_V2.md) found that "30% of comments start with the same 3 tokens" matched the full detector. On every account with 20 or more comments, it flags 2,470.

We read 3 comments from each of 60 random flagged accounts. **4 of 60 were clear bots (7%, 95% CI 3 to 16), 54 were human and 2 were unclear.** Most of the humans were people who quote before replying, use tip commands, or write "added" in trading subreddits.

Bots are rare, so even a 1% error rate on humans produces more false alarms than real bots. This has two consequences:

- The benchmark is not enough to judge a detector. Precision must also be checked on random real accounts.
- Repetition alone cannot be the basis of the new scoring.

The full detector has not been checked this way yet.

### Influence accounts are not detected

Run with `python scripts/influence_accounts.py`. The data has 940 distinct accounts, and 608 of them have no comments or posts.

| Result | Accounts |
|---|---|
| BOT | 2 |
| SUSPECT | 4 |
| HUMAN | 219 |
| UNKNOWN (under 5 items) | 715 |

Of 225 accounts with enough data, 6 were flagged. The detector looks for automation, and these accounts behave like people. 

**After question 1, these accounts count as BOT.** On that basis the detector finds 2.7% of them (95% CI 1.2 to 5.7), counting SUSPECT. Reddit only *suspected* these accounts, so the labels are strong but not certain. This is the biggest gap in the detector.

### Variety separates automated bots, but not influence accounts

The owner expects real people to be active in varied places. We tested this on each account's newest 20 comments or posts (`python scripts/variety.py`).

| Group | Accounts | Median subreddits | Only 1 subreddit | Median share in top subreddit | Median days covered |
|---|---|---|---|---|---|
| Automated bots, 2014 | 96 | 1 | 52% | 100% | 0.9 |
| Humans, 2014 | 209 | 6 | 12% | 55% | 4.2 |
| Influence accounts, to 2018 | 113 | 6 | 2% | 45% | 32.2 |

- **Variety is useful against automated bots,** but not alone: 28% of them used 5 or more subreddits, and 12% of humans used only one.
- **Variety must not clear an account of being directed.** The influence accounts look as varied as people.
- **Limits:** the groups come from different years. Influence accounts include posts, the others only comments. The variety is measured by subreddit, not by topic or wording.
- **Our window is too short for "long history".** It covers 11 days. The next benchmark needs months per account.

### AI-like writing alone rarely makes a person a BOT

We took the 209 benchmark humans and forced their writing signals to look like AI text. Timing, name and subreddits stayed real (`python scripts/ai_writing_stress.py`).

| Writing signals | BOT | SUSPECT | HUMAN |
|---|---|---|---|
| Real | 2 | 6 | 201 |
| AI tone and even readability forced | 9 | 6 | 194 |
| Same, plus AI-style phrases | 9 | 10 | 190 |

- **The principle mostly holds:** 190 of 209 stay HUMAN in the worst case.
- **It still tips some over:** 7 more people become BOT. The rebuild should not allow that without another independent sign.
- **Limit:** scores were overridden by hand. This is not real AI-written text.
- The phrase list gives a full match to "it's important to note that" and "hope this helps". People use both, so they should count for less.

---

## 5. Plan for the dead internet question

1. Agree on the definition (section 2).
2. Rebuild the scoring on it, tuned on the `dev` split.
3. Measure precision on random real accounts, not only on the benchmark.
4. Sample the same days across years, for example 2010 to 2026, including before and after ChatGPT.
5. For each year report bot accounts, bot comments, and replies split into human-human, human-bot and bot-bot. Correct for the detector's known error rates and give a range.
6. Check whether coverage changed after Reddit's 2023 restrictions, before comparing years.

**Earlier work:** [La Cava, Aiello and Tagarelli (2025)](https://arxiv.org/abs/2510.07226) studied 51 subreddits from 2022 to 2024. The monthly average peaked at about 2%, with up to 9% in some communities and months. Details are in [docs/11](11_Research_Evidence.md), section 4. About 2% of active users produced all of it. They call this a conservative estimate. It measures AI text, not bots.

**What public data cannot show:** votes, views and readers. We can only measure visible posts and replies.

---

## 6. Discussion log

One question at a time. Each answer is recorded here with its reason.

| No. | Question | Answer |
|---|---|---|
| 1 | Are people paid to type by hand under fake identities, to shift opinion, bots? | **Yes, BOT.** They are not independent. They do not express their own will or opinion as individuals (owner, 2026-12-23) |
| 2 | One person, one account, paid to promote a product by hand. Bot or human? | **HUMAN.** One account pushing one thing is still one person. It becomes BOT when many accounts express the same will to change a narrative. Automated accounts are always BOT, alone or in a swarm (owner, 2026-12-23) |
| 3 | Real fans organise on Discord and all post the same message in a thread. Each one believes it. Bots or human? | **HUMAN.** Real fans also behave differently elsewhere: other subreddits, other topics, varied wording. Judge long history, not one comment. Both limits accepted (owner, 2026-12-23) |
| 4 | Someone with weak English writes their own opinion, and a language model rewrites it. They post it by hand. Bot or human? | **HUMAN.** From the text alone it would look like a bot, and bot-like writing should add to the score. Other factors, such as history, name, time and subreddit, should outweigh it (owner, 2026-12-23) |
| 5 | A real person uses an account for five years, then sells it, and software now posts from it. How do we label it? | **BOT now, because its current behaviour is a bot's.** The five earlier years stay human and are counted as human for the dead internet question. How to detect the change is left for the design stage (owner, 2026-12-23) |
| 6 | One person runs several accounts by hand. When are they BOT? | **When the accounts interact and support each other with one motive.** Separate accounts that never interact are HUMAN, and linking them would be nearly impossible anyway. Accounts are checked one by one and also together. Either can show a bot (owner, 2026-12-23) |
