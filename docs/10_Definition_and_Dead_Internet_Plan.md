# What Is a Bot, Really? Definition and Dead Internet Plan

<samp>is it even humans talking to humans</samp>

What is a bot? I thought that's easy, a bot is a bot and a human is a human. But what about a person who runs ten accounts, or an account that was human and then got sold, or somebody who lets ChatGPT fix their English? So first I had to decide what counts, question by question, and only then the real thing could start: how much of Reddit is written by bots, so the dead internet theory on Reddit.

Started 2026-12-23. The definition is in section 2, the count is in sections 10 to 12. Signals and weights are discussed in [docs/12](12_Signals_and_Weights.md). Claude Code asked me one tricky case at a time, I decided, and it got written down.

| $`\Huge\mathbf{1.7\%}`$ | $`\Huge\mathbf{0.9\ to\ 2.6}`$ | $`\Huge\mathbf{10\%}`$ |
|:---:|:---:|:---:|
| of comments by hidden bots | the honest range | of posts by known bots |

> **Abstract.** An operational definition of a bot is established, covering automated accounts and groups of accounts operated under a single will. On this basis the prevalence of bots is estimated by quantification, that is, without classifying individual accounts. Hidden bots are estimated to author 1.7% of comments (95% interval 0.9 to 2.6) between June 2025 and January 2026, in addition to roughly 0.6% by accounts already known and banned. If hidden bots resemble predominantly old accounts, the estimate rises to 5.7% (2.6 to 10.0). Language-model accounts that no list or laboratory sample represents are not covered by this estimate.

<details>
<summary><b>Contents</b></summary>

- [1. Research questions](#1-research-questions)
- [2. What counts as a bot](#2-what-counts-as-a-bot)
- [3. Data decisions](#3-data-decisions)
- [4. First measurements](#4-first-measurements)
- [5. Plan for the dead internet question](#5-plan-for-the-dead-internet-question)
- [6. The questions, and what I decided](#6-the-questions-and-what-i-decided)
- [7. A first, careful number: how many accounts are bots? (2026-12-28)](#7-a-first-careful-number-how-many-accounts-are-bots-2026-12-28)
- [8. Measuring the crowd instead of accusing accounts (2026-12-29)](#8-measuring-the-crowd-instead-of-accusing-accounts-2026-12-29)
- [9. Counting comments instead of accounts (plan written on 2026-12-31, 13:50, before any number)](#9-counting-comments-instead-of-accounts-plan-written-on-2026-12-31-1350-before-any-number)
- [10. THE COUNT: how much of Reddit is written by bots? (plan written on 2026-12-31, 23:55, before any number)](#10-the-count-how-much-of-reddit-is-written-by-bots-plan-written-on-2026-12-31-2355-before-any-number)
- [11. Who talks to whom, where, and who posts? (plan written on 2027-01-01, before any number)](#11-who-talks-to-whom-where-and-who-posts-plan-written-on-2027-01-01-before-any-number)
- [12. A sharper way to count (plan written on 2027-01-01, about 12:10, before any number)](#12-a-sharper-way-to-count-plan-written-on-2027-01-01-about-1210-before-any-number)

</details>

---

## 1. Research questions

1. Can a bot be told from a human on Reddit, and how accurately?
2. **New, and the one that really fascinates me:** how much of Reddit is humans talking to humans, and how much involves bots? Does the dead internet theory hold there?

---

## 2. What counts as a bot

### The rule

1. **Automated accounts are always BOT**, one account or a whole swarm. A bot is always a bot.
2. **People typing by hand are HUMAN by default**, even if they promote one thing or get paid for it.
3. **People typing by hand become BOT when many accounts speak with one shared will** instead of their own, to change a narrative.

That includes one person running several accounts that back each other up as if they were different people. Having several accounts that never interact is fine: HUMAN.

Rule 3 has two limits, because I don't want it to swallow real people:

- **Sharing an opinion is never enough.** Real fans and activists are HUMAN, even when they organise and post the same message.
- **The signs must repeat over time.** For example the same accounts showing up together in many unrelated threads, with nearly the same text and close timing.

**Writing style is evidence, not proof.** Writing like a bot or like an AI should definitely raise the score. But it can't make an account BOT alone, and strong human signs elsewhere (history, timing, subreddits) should win over it.

**The label is for the account, not for one comment.** What counts is long history and behaviour across subreddits.

**The label is about now.** If a human account turns into a bot, it's BOT today, but its earlier years stay human. For the dead internet question, each comment counts as what the account was when it was posted.

By "free will" I mean the account: every account should speak for one independent person. One will should not speak through many accounts.

### Case by case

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

> **The line, in one sentence:** a bot creates the false impression that an independent human is there, speaking for themselves.

**This is wider than the usual meaning.** Normally "bot" just means software. The present definition additionally covers people who aren't expressing their own will. To preserve comparability with other studies, the reason gets noted too:

- **Automated:** software writes or posts.
- **Directed:** people post for somebody else, under false identities.

Both are BOT. The split is only for reporting (2026-12-23).

The 96 benchmark bots are all *automated*. The 2018 influence accounts are treated as *directed*, though some may have been automated. The data doesn't say.

### Known limit

- **You can't see a motive in the data.** Only text, timing and coordination are observable, so any rule about motive requires some visible proxy that stands in for it.

---

## 3. Data decisions

- **Live collection is paused.** For research it isn't needed right now.
- **The official Reddit API is not planned.** Reddit keeps closing access to history, so I expect a no.

| Route | Finding | Use |
|---|---|---|
| [Rosint](https://github.com/zuxu4n/Rosint) | Active, but it searches Arctic Shift and PullPush, the same two archives used here. It fails when they fail | Not a new source |
| Google search by username | Google's search API is [closed to new customers and ends on 2027-01-01](https://blog.apify.com/google-custom-search-api-alternative/), with at most 100 results per query. Results are also a partial, ranked sample, which would distort timing | Checking one account by hand only |
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic) | Comments to August 2022. Posts to August 2022, then December 2023 to February 2026 | **Main source so far** |
| Arctic Shift monthly downloads (torrents) | Comments and posts, 2005 to November 2026 | **Next source.** Large files |
| [Reddit's 2018 list](https://github.com/ALCC01/reddit-suspicious-accounts) | 944 accounts linked to a Russian influence operation, with comments and posts. CC0 | **New.** Stored locally in `data/external/` |

**Correction, same day:** at first it was written here that no comments exist after August 2022. That's only true for the Hugging Face copy. [Arctic Shift's own monthly downloads](https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md) go up to November 2026. That was great news, because it means **the ChatGPT era can be studied after all**.

**The catch is size.** November 2026 alone is 54.9 GB of comments and 17.2 GB of posts, compressed.

---

## 4. First measurements

### Known bots in June 2014

12,227,698 comments, 1 to 11 June 2014. Another 1,772,302 comments with a deleted author are left out. "Known bots" are the 96 confirmed ones.

| Measure | Share |
|---|---|
| Comments written by known bots | 0.85% (0.74% if deleted authors are included) |
| Replies to a comment where at least one side is a known bot | 0.41% |

These are **lower bounds**. The list is incomplete (`BuildAPC4MeBot`, for example, is missing), and hidden bots aren't counted. So the rest can't simply be called human.

The reply figure covers the 6.66 million replies whose parent comment is also in those days.

### The simple rule falls apart on the whole population

[docs/09](09_Data_Sources_and_Benchmark_V2.md) found that one silly rule, "30% of comments start with the same 3 tokens", did as well as the entire detector. So its external validity was tested by letting it loose on every account with 20 or more comments. It flags 2,470.

From 60 random flagged accounts, 3 comments each were read. **Only 4 of the 60 were clear bots (7%, 95% CI 3 to 16), 54 were human and 2 were unclear.** Most of the humans quote before they reply, use tip commands, or write "added" in trading subreddits. Totally normal people.

This is the base rate problem: bots are rare, so even a 1% error rate on humans produces more false alarms than real bots. Two things follow:

- **The benchmark alone can't judge a detector.** Precision must be checked on random real accounts too.
- **Repetition alone** can't be the basis of the new scoring.

The full detector hasn't been checked this way yet.

### Influence accounts slip right through

Run with `python scripts/influence_accounts.py`. The data has 940 distinct accounts, and 608 of them have no comments or posts.

| Result | Accounts |
|---|:---:|
| BOT | 2 |
| SUSPECT | 4 |
| HUMAN | 219 |
| UNKNOWN (under 5 items) | 715 |

Of 225 accounts with enough data, 6 were flagged. The detector is sensitive to automation, and these accounts behave like people, because well, behind them there were people.

**By my answer to question 1 they count as BOT.** So the detector finds 2.7% of them (95% CI 1.2 to 5.7), counting SUSPECT. Reddit only *suspected* these accounts, so the labels are strong but not certain. This is the biggest gap in the detector.

### Variety gives away automated bots, but not influence accounts

I expected real people to be active in all kinds of places, different subs, different topics. So it was tested on each account's newest 20 comments or posts (`python scripts/variety.py`).

| Group | Accounts | Median subreddits | Only 1 subreddit | Median share in top subreddit | Median days covered |
|---|:---:|:---:|:---:|:---:|:---:|
| Automated bots, 2014 | 96 | 1 | 52% | 100% | 0.9 |
| Humans, 2014 | 209 | 6 | 12% | 55% | 4.2 |
| Influence accounts, to 2018 | 113 | 6 | 2% | 45% | 32.2 |

- **It helps against automated bots,** but not alone: 28% of them used 5 or more subreddits, and 12% of humans used only one.
- **It must not clear an account of being directed.** The influence accounts look as varied as real people. A bit scary, honestly.
- **Limitations.** The groups are from different years. Influence accounts include posts, the others only comments. Variety means subreddits here, not topics or wording.
- **11 days is too short for a "long history".** The next benchmark needs months per account.

### Writing like an AI rarely makes a person a BOT

What about a real person who just writes like ChatGPT? In a stress test the 209 benchmark humans had their writing signals forced to look like AI text, while timing, name and subreddits stayed real (`python scripts/ai_writing_stress.py`).

| Writing signals | BOT | SUSPECT | HUMAN |
|---|:---:|:---:|:---:|
| Real | 2 | 6 | 201 |
| AI tone and even readability forced | 9 | 6 | 194 |
| Same, plus AI-style phrases | 9 | 10 | 190 |

- **The principle mostly holds:** 190 of 209 stay HUMAN even in the worst case.
- **It still tips some over:** 7 more people become BOT. The rebuilt score shouldn't allow that without a second, independent sign.
- **Limit:** the scores were overridden by hand. This isn't real AI-written text.
- The phrase list gives a full match to "it's important to note that" and "hope this helps". People say both all the time, so they should count for less.

---

## 5. Plan for the dead internet question

1. Settle the definition (section 2). Done.
2. Rebuild the scoring on it, tuned on the `dev` split.
3. Measure precision on random real accounts, not only on the benchmark.
4. Take the same days across years, for example 2010 to 2026, before and after ChatGPT.
5. For each year report bot accounts, bot comments, and replies split into human-human, human-bot and bot-bot. Correct for the detector's known mistakes and give a range.
6. Check whether the archive's coverage changed after Reddit's 2023 restrictions, before comparing years.

**Somebody was here before:** [La Cava, Aiello and Tagarelli (2025)](https://arxiv.org/abs/2510.07226) looked at 51 subreddits from 2022 to 2024. The monthly average peaked at about 2%, with up to 9% in some communities and months. About 2% of active users produced all of it. They call this a careful, low estimate. It measures AI text, not bots. Details in [docs/11](11_Research_Evidence.md), section 4.

**What public data can't show:** votes, views and silent readers. Only visible posts and replies can be measured.

---

## 6. The questions, and what I decided

One at a time, each with the reason.

| No. | Question | Answer |
|---|---|---|
| 1 | Are people paid to type by hand under fake identities, to shift opinion, bots? | **Yes, BOT.** They are not independent. They do not express their own will or opinion as individuals (2026-12-23) |
| 2 | One person, one account, paid to promote a product by hand. Bot or human? | **HUMAN.** One account pushing one thing is still one person. It becomes BOT when many accounts express the same will to change a narrative. Automated accounts are always BOT, alone or in a swarm (2026-12-23) |
| 3 | Real fans organise on Discord and all post the same message in a thread. Each one believes it. Bots or human? | **HUMAN.** Real fans also behave differently elsewhere: other subreddits, other topics, varied wording. Judge long history, not one comment. Both limits accepted (2026-12-23) |
| 4 | Someone with weak English writes their own opinion, and a language model rewrites it. They post it by hand. Bot or human? | **HUMAN.** From the text alone it would look like a bot, and bot-like writing should add to the score. Other factors, such as history, name, time and subreddit, should outweigh it (2026-12-23) |
| 5 | A real person uses an account for five years, then sells it, and software now posts from it. What label does it get? | **BOT now, because its current behaviour is a bot's.** The five earlier years stay human and are counted as human for the dead internet question. How to detect the change is left for the design stage (2026-12-23) |
| 6 | One person runs several accounts by hand. When are they BOT? | **When the accounts interact and support each other with one motive.** Separate accounts that never interact are HUMAN, and linking them would be nearly impossible anyway. Accounts are checked one by one and also together. Either can show a bot (2026-12-23) |

## 7. A first, careful number: how many accounts are bots? (2026-12-28)

So this is the question I really want to answer one day, and here is the first piece of it. (The later and better answer is in sections 10 and 12.)

**Who is counted:** accounts that wrote 10 or more comments in the month. My sample is 1 in 100 of all accounts, chosen by a fixed rule, so about 45,000 of these per month (`scripts/share_of_bots.py`, [output](results/goal2/share_of_bots.txt)).

**1. The known ones.** How many of them are on the ban list of BotBouncer?

| Month | Banned accounts in the sample | Share of accounts | Share of these accounts' comments |
|---|:---:|:---:|:---:|
| September 2025 | 206 | 0.45% (±0.06) | 0.58% |
| October | 202 | 0.44% (±0.06) | 0.54% |
| November | 237 | 0.53% (±0.07) | 0.65% |
| December | 255 | 0.55% (±0.07) | 0.69% |

So about **1 in 200** of these accounts was reported and banned between August and December 2025. That constitutes the lower bound, at least that many.

**2. The hidden ones, as far as they look like the known ones.** Researchers have a way to estimate this when only some of the bots are labelled (learning from positive and unlabelled examples; for instance PULSNAR, <https://arxiv.org/abs/2303.08269>). The idea is simple, like if a very strict line catches 33% of the known bots, it should also catch about 33% of the hidden ones. In November it catches only 0.24% of the ordinary accounts. So at most about 0.8% of them can be hidden bots of that kind.

| Month | At most, of the other accounts | 95% of the draws |
|---|:---:|:---:|
| October | 0.7% | 0.0 to 2.4% |
| November | 0.8% | 0.3 to 1.3% |
| December | 0.9% | 0.0 to 2.3% |
| September | 2.6% | 0.0 to 6.7% (my model is weak there, so this says little) |

**Together: roughly 0.5% to 1.5% of the accounts with 10 or more comments are bots of the kind that BotBouncer finds.** That's far away from a dead internet.

**Why this is not the answer yet**

- **Bots that look like nobody on the list are invisible here.** A careful bought account, for example. My lab shows that these get through, so the real number is higher, and I can't say how much.
- **Reporting bias.** BotBouncer only sees what people report, and only in communities that use it.
- **Groups left out.** Open, declared bots like AutoModerator aren't counted here, and neither are accounts with fewer than 10 comments. Many spam accounts are banned before they get that far.
- **Censoring.** The list covers reports from August to December. Accounts reported later are missing.
- **Unit.** It counts accounts and comments, not posts, votes or views.

**Next:** the same with declared bots, with all accounts and not only the active ones, and by community, because some places could be much worse than others.

---

## 8. Measuring the crowd instead of accusing accounts (2026-12-29)

Like an election forecast: I don't need to know who voted what, only the shares. So no account gets a verdict here. Only the question: **which mixture of people and bots gives exactly the spread of scores that I see?**

**Published first.** [Liang et al. (2024)](https://arxiv.org/abs/2403.07183) did it for AI text in scientific reviews: the scores are a mixture, (1 - share) times "people" plus share times "bots", and the share that fits best wins. No single text gets judged. And [Rauchfleisch and Kaiser (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7580919/) show for Twitter how wrong it goes if one simply counts what a detector flags. My first try (section 7) had no surely human accounts. Now I have some.

**How** (`scripts/measure_crowd.py`), with the scores of frozen Deckard, half B, accounts with 10 or more comments a month:

- **The crowd:** random accounts of a month of 2025. They aren't on the ban list, the known 0.5% come on top.
- **People, two different ways,** because each has its own weakness: (1) random accounts of July 2022, before ChatGPT. Weakness: other times, other topics. (2) random accounts of the *same month* that were already there in July 2022. Weakness: old accounts write differently from new ones, and a few may be sold.
- **Bots:** the banned accounts of the same month.
- The scores go into 12 steps, separately for ordinary, short and foreign language accounts, because these look different by nature. The best share is found for each of the three groups and then added up by their size. 95% interval: 300 redraws of all three samples.

**The test comes before the answer.** I mix crowds myself, where I know the truth: people of July 2022 with 0, 1, 2, 5 and 10% banned accounts, always with other accounts than the ones the ruler is made of. The method may only be used if the mean of 20 mixtures is at most 1 point beside the truth, and the interval holds the truth in at least 80% of them. And one nasty test: 5% real GPT-2 bots, a kind the ruler doesn't know.

**What I expect:** the test passes. With GPT-2 bots it says about 0%, and that's its blind spot. For 2025: 1 to 4% hidden bots with the people of 2022, and less with the old accounts.

June 2025 isn't touched.

### The test: it can count!

First round ([output](results/goal2/measure_crowd_test_first.txt)): the means were great, but at 0% true bots the interval held the truth in only 13 of 20 mixtures. Its coverage was insufficient, it liked to claim "a little above zero", and by my rule that fails. So the interval now also uses the mirrored redraws (basic bootstrap) and takes the wider side of both. New draws, and a harder case with it ([output](results/goal2/measure_crowd_test.txt)):

| True share of bots | Same bots in ruler and crowd (November) | Interval holds the truth | Ruler with bots of July, crowd with bots of December | Holds the truth |
|---|:---:|:---:|:---:|:---:|
| 0% | 0.13% | 18 of 20 | 0.28% | 19 of 20 |
| 1% | 1.01% | 20 of 20 | 2.12% | 16 of 20 |
| 2% | 1.92% | 19 of 20 | 4.04% | 5 of 20 |
| 5% | **4.81%** | 20 of 20 | **9.00%** | 0 of 20 |
| 10% | **10.07%** | 20 of 20 | **17.16%** | 0 of 20 |

Woah. No verdict on anybody, a detector that misses half of the bots, and it still says 4.81% when 5% are true. **The condition is that the kind of bots is known.** If the bots in the crowd are easier to see than the ones of my ruler, the answer gets nearly twice too high. The other way round it would be too low. So the systematic uncertainty is much bigger than the statistical one.

**So for the real months (changed before I looked at them):** the banned accounts of all six months take turns as the ruler, and I report the lowest and the highest answer. In the second way the old accounts are the ruler, so only the newer accounts get measured with them. And a control: the old accounts alone, measured with the people of July 2022, should come out near 0%. If they don't, the difference between 2022 and 2025 fakes bots.

### The first answer: between about 1 and 5 of 100

Hidden bots among the accounts with 10 or more comments a month, that is, bots nobody has reported yet ([output](results/goal2/measure_crowd.txt)). From the lowest to the highest ruler:

| Month | Accounts | People = July 2022 | People = old accounts of the same month | Control: only the old accounts |
|---|:---:|:---:|:---:|:---:|
| July 2025 | 7,340 | 0.6 to 2.1% | 1.4 to 4.2% | 0.0% |
| August | 3,992 | 0.8 to 2.9% | 3.0 to 6.1% | 0.0 to 0.6% |
| September | 3,988 | 1.6 to 4.6% | 3.4 to 6.7% | 0.0 to 0.2% |
| October | 1,436 | 1.2 to 2.7% | 4.4 to 7.0% | 0.0% |
| November | 3,998 | 1.2 to 3.5% | 2.5 to 5.6% | 0.0 to 0.5% |
| December | 1,496 | 1.0 to 2.8% | 0.0 to 4.1% | 0.0 to 0.7% |

**What convinces me is the last column.** Accounts that were there before ChatGPT come out at practically zero, in all six months, measured with the very same ruler. This negative control rules out that people simply write differently in 2025. **The extra bot-like accounts are all among the newer ones.**

**Interpretation:** the first way is the better one. Its people of July 2022 were old and new accounts mixed, just like in 2025. In the second way new accounts are compared with old people only, and newcomers always look a bit more like bots, so the estimate is biased upwards. So: **roughly 1 to 5% hidden bots, plus the known 0.5%.** The outermost ends of all intervals go from 0 to about 7% in the first way, and to 10.5% in the second.

**Limitations of this number**

- **It only counts bots that resemble the banned ones.** Bots without an example are invisible: 0 of 108 GPT-2 bots, for instance. So the true number can be higher.
- **Unit.** It's accounts, not comments. A few busy bots could write much more than their share.
- **Population.** Only accounts with 10 or more comments in the month.
- **New people.** New *people* of 2025 may write differently from new people of 2022 (more help by AI, for example). The control can't see that, because it only has old accounts.
- **Provisional.** It's Deckard alone. Argus and the final frozen detector come later, and then this is measured again. This is a rehearsal with real data, not the final answer.

Section 7 said at most about 0.8% for November. It's more now, because back then every random account counted as a person, and that hides exactly what I'm looking for.

## 9. Counting comments instead of accounts (plan written on 2026-12-31, 13:50, before any number)

The main number is the share of the **comments** written by bots (docs/24, point 23). One busy bot counts more than fifty quiet people, so section 8 isn't enough. And Basanos does the scoring now, not Deckard alone.

**How** (`scripts/count_comments.py`):
- Every account gets Argus's score from the frozen Basanos and the verdict of the detector before. Together they put it into one of up to 16 boxes (8 steps of the score, BOT or not). Accounts from months that Argus knows are judged by the trees that didn't learn from them, as always.
- The crowd is cut by how much an account wrote in the month: 10 to 19, 20 to 49, 50 to 199, 200 or more comments, and apart from that whether it writes English. In each group the best mixture of people and bots is found, like in section 8. The share of each group counts as much as its share of all comments. So a few very busy accounts can't push the number around alone, and I don't have to pretend that every comment is a new witness.
- Groups with fewer than 30 accounts in one of the rulers borrow the ruler of all groups.
- People: random accounts of July 2022. Their posts were still missing, they get read now, only for these accounts. Bots: banned accounts of half B.
- Interval: accounts are redrawn, never comments, 200 times, with the mirrored version like in section 8.

**The test on mixed crowds, where I know the truth:** people of July 2022 with 0, 1, 2, 5 and 10% bots among the accounts, 20 mixtures each, ruler and crowd always from different accounts. The truth is the share of the *comments* that really come from the bots I mixed in. Three cases: bots of January in ruler and crowd; ruler of November, bots of January; and the first case without the busiest 1% of the accounts.

**It may be used if,** in the first case, the mean of 20 mixtures is at most 1 point beside the true mean (1.5 points at 10%), and the interval holds the truth in at least 16 of 20 mixtures at every step. The second case only shows how wrong the wrong ruler makes it.

**I expect** that it passes up to 5% and that the intervals get much wider than for accounts, about 3 to 4 points, because so much hangs on few busy accounts.

### The test: PASSED, comments can be counted (2026-12-31, 18:27, [output](results/goal2/count_comments_test.txt), [accounts](results/goal2/count_scores.txt))

People: 4,000 random accounts of July 2022 (of 7,524; only those were asked by the detector before). 2,000 in the ruler, 2,000 in the crowd. Bots: up to 19,980 banned accounts of January 2026.

| Bots among the accounts | True share of the comments | Measured, mean of 20 | Lowest to highest | Interval holds the truth | Width of the interval |
|---|:---:|:---:|:---:|:---:|:---:|
| 0% | 0.00% | 0.86% | 0.02 to 2.17% | 20 of 20 | 3.7 |
| 1% | 1.23% | 1.25% | 0.28 to 2.31% | 20 of 20 | 4.3 |
| 2% | 2.42% | 2.68% | 0.75 to 5.95% | 20 of 20 | 6.3 |
| 5% | 5.63% | 5.09% | 2.51 to 10.28% | 20 of 20 | 9.1 |
| 10% | 12.25% | 11.41% | 9.17 to 13.16% | 20 of 20 | 10.4 |

- **Ruler of November, bots of January:** 0.43, 1.50, 3.09, 6.05 and 10.22% for a truth of 0.00, 1.07, 2.76, 6.22 and 12.10%. In December's test with Deckard alone the wrong month made it nearly twice too high. With Basanos it's nearly right. But November and January are close to each other, June or a new kind of bot could still be off.
- **Without the busiest 1%** it's steadier: width 2.1 to 7.4 instead of 3.7 to 10.4 points.
- **Weak spots:** a crowd without any bot gives 0.86% on average, and up to 2.17%. So everything below about 2% is "could be zero". And a single crowd can be far off (2 to 10% for a true 5.6%). The intervals say so honestly, they even held the truth in 100 of 100 mixtures, so they're rather too wide than too narrow.
- The mixtures have 2,000 people. The real months have up to 7,341 random accounts and all 4,000 people as a ruler, so the real intervals should be narrower.
- My expectation (good up to 5%, intervals of 3 to 4 points) was right about the first and too hopeful about the second.

## 10. THE COUNT: how much of Reddit is written by bots? (plan written on 2026-12-31, 23:55, before any number)

Everything before this was only there to make this possible. `python scripts/count_comments.py count FOLDER`, with the frozen Basanos.

- **The crowd:** random accounts of a month, half B, 10 or more comments. Nobody on the ban list is among them, so this counts the *hidden* bots. The known ones come on top.
- **Months:** June 2025 to January 2026, each alone.
- **People as ruler:** July 2022. **This is important:** old hidden bots sit in that ruler as "people". So the result really means *how much more bot-like writing there is than in July 2022*, before ChatGPT.
- **July 2022 itself** can't be measured with itself. It gets one rough look with the 286 checked people as ruler, and no more than that.
- **Bots as ruler, because the kind of bot decides the answer:** (1) banned accounts of the same month, (2) those of every other month in turn, (3) the 126 bots that Reddit banned too, which are older and harder to see.
- **The main number:** share of the **comments**, ruler (1), with its 95% interval. Beside it always the lowest and highest answer of all rulers, the same without the busiest 1% of the accounts, and the share of the *accounts*.
- **Controls, which have to be near 0:** accounts of the crowd that were already there in July 2022 (at most 2.2%, the most that a crowd without bots gave in the test). If that fails, the month's number doesn't count as an answer, and I say so.
- **How to read it, fixed now:** if an interval reaches below 0.1%, it's "maybe none at all", however large the middle looks. A trend over the months only counts if January's interval and that of June don't overlap.
- **What stays invisible:** accounts with fewer than 10 comments (11.8% of all comments), kinds of bots nobody taught, and AI that writes for a person. For the first there's a "what if" table: they're as full of bots as the others, or twice, or five times.
- **I expect** 1 to 5% of the comments, with wide intervals, and no clear trend.

### THE ANSWER: about 3 of 100 comments, and surely not half of Reddit (2026-12-31, 23:54, [output](results/goal2/THE_COUNT.txt))

I've been working towards this number the whole time. **Hidden bots beyond July 2022**, that is, bots nobody reported, in accounts with 10 or more comments a month:

| Month | Random accounts | **Share of the comments** (95%) | Lowest to highest ruler | Without the busiest 1% | Share of the accounts (95%) | Control, about 0 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| June 2025 | 4,000 | 5.1% (1.8 to 8.5) | 0.8 to 5.1% | 5.2% | 6.3% (2.8 to 9.8) | 0.7% |
| July | 4,000 | 2.0% (0.0 to 5.2) | 0.5 to 4.4% | 2.2% | 1.5% (0.0 to 3.4) | 0.3% |
| August | 3,992 | 2.8% (0.0 to 8.4) | 0.5 to 6.3% | 3.0% | 2.1% (0.0 to 4.1) | 0.1% |
| September | 3,988 | 5.8% (0.0 to 11.7) | 0.7 to 7.0% | 4.8% | 3.5% (1.1 to 5.9) | 0.1% |
| October | 1,436 | 1.0% (0.0 to 6.5) | 0.4 to 6.7% | 1.8% | 1.6% (0.0 to 3.6) | 0.0% |
| November | 3,998 | 0.9% (0.0 to 2.6) | 0.8 to 5.4% | 1.1% | 0.9% (0.0 to 2.0) | 0.0% |
| December | 1,496 | 2.8% (0.0 to 8.0) | 1.3 to 7.9% | 1.8% | 1.5% (0.5 to 2.5) | 1.3% |
| January 2026 | 7,341 | 1.6% (0.0 to 3.9) | 1.1 to 6.1% | 2.2% | 1.4% (0.4 to 2.4) | 0.0% |

**All months together** (`scripts/count_together.py`, [output](results/goal2/THE_COUNT_together.txt); added after I had seen the single months, an account is always redrawn with all its months):

| | Banned accounts of the same month as ruler | Confirmed bots as ruler (older, harder to see) |
|---|:---:|:---:|
| **Share of the comments** | **2.75% (0.06 to 5.43)** | 5.5% (0.0 to 11.9) |
| Share of the accounts | **2.3% (1.1 to 3.6)** | 5.2% (0.9 to 9.5) |

**The known ones on top** ([output](results/goal2/known_bots_all_months.txt)): accounts on the ban list write 0.3% (June) to 0.7% (December) of the comments, and 1.2% in January. January's list is newer and longer, so that's no jump.

**So, in one sentence: in 2025 roughly 3 of 100 comments came from bots of the kind I can recognise, known and hidden ones together, and anything from about 0.5 to 6 fits my data.** With the harder ruler it could be up to about 12.

**What my rules from before the numbers say:**
- Taken alone, only June is surely above zero. For each of the other seven months the rule says "maybe none at all". Only all months together are above zero, and for the comments just barely (0.06%). For the accounts it's clear.
- **No trend.** June (1.8 to 8.5) and January (0.0 to 3.9) overlap. I can't say that it gets better or worse.
- **All eight controls passed.** Accounts that were already there in 2022 come out at 0.0 to 1.3%. So it isn't simply that people write differently now. The extra bot-like writing comes from the newer accounts, as in section 8.
- The 286 checked people of today came out at 0.00% (docs/27, section 16).
- I had expected 1 to 5% with wide intervals and no trend. That's what came out.

**July 2022 itself,** a rough estimate with only 286 people as ruler: 0.5% (0.0 to 3.1). So the starting point was probably low, but I can't prove it.

**If the quiet accounts are different** (fewer than 10 comments, 11.8% of all comments): with the mean of 2.75% the hidden share of *all* comments is 2.4% if they hold no bots, 2.75% if as many, 3.1% if twice, 4.0% if five times as many.

**What this number is NOT:**
- **Not all bots.** An AI that writes like a person and that nobody taught Basanos is invisible here. So this isn't "97% of Reddit is human". It's "about 3% looks like the bots we know".
- Not the open helper bots like AutoModerator. A company counted 4.5% of the comments for known bots, mostly AutoModerator (docs/13, section 3, not checked by me).
- Only comments, no posts and no votes. A bot farm that only votes never shows up.
- On made-up months with the real group sizes the truth was inside the interval 12 of 12 times, but where bots were mixed in, 7 of 8 answers were a little too low, about a tenth on average. My first made-up data was much too low (13.2 instead of 16.2%), because it had hardly any people who write a lot. I changed the made-up data, not the method.

**And the dead internet?** On Reddit, in the comments, by the bots that can be recognised: **no.** The large majority of what I can judge doesn't look like a bot. But the part I can't see stays open, and I won't pretend otherwise.

## 11. Who talks to whom, where, and who posts? (plan written on 2027-01-01, before any number)

Section 10 counted comments. But "humans talking to humans" needs two people. So now I ask about both ends (`scripts/both_ends.py`).

**Published first:** I found no study that measures the share of human-to-human replies on Reddit. The nearest is [Xu et al. 2025](https://link.springer.com/article/10.1140/epjds/s13688-025-00528-y) (only found, not read): human answers to bot comments divided by all human answers, for one war topic.

**The trick:** I hardly ever know both ends of one reply, because only 1 in 100 normal accounts is in my data. But I don't need to. The same mixture as in section 10 works with *another weight*:

| Question | Weight of an account | Known bots, counted directly |
|---|---|---|
| **B. How many replies answer a comment by a bot?** | the replies its comments received | is the author of the answered comment on the ban list? (random accounts' replies, about 92% of the answered authors are known) |
| **P. How many posts are by bots?** | its posts in that month | posts of banned accounts in the 1 in 100 sample |
| **C. How many comments stand under a post by a bot?** | comments under its posts | does a random account's comment stand under a post of a banned account? |

- Accounts are now grouped by that weight (replies 1 to 4, 5 to 19, 20 to 99, 100 and more; posts 1, 2 to 4, 5 to 19, 20 and more; comments under posts 1 to 19, 20 to 199, 200 to 1,999, 2,000 and more), in the rulers as well. Everything else stays as in section 10: frozen Basanos, people of July 2022, bots of the same month, months June 2025 to January 2026, mean of all months, accounts redrawn with all their months.
- **First the test on mixed crowds, for each weight by itself,** with the rule of section 9 (mean at most 1 point off, 1.5 at 10%, interval holds the truth in at least 16 of 20). **What fails gets no number.** I'm least sure about C, because one viral post can outweigh thousands.
- **Then, for replies to comments:** both ends human = neither the writer nor the answered one is a bot. If bots choose their partners like everybody else, that's (1 - writers) x (1 - answered ones). I can't check that well, so I also give the lowest and highest possible value.

**Where? By community:**
- **Known bots, exactly:** the comments of all banned accounts divided by *all* comments of the community. My crowd files have everybody, without names, in January 2026 and November 2025. Communities with 10,000 or more comments a month. How different are they, and do the same ones stand out in both months (rank correlation)?
- **Hidden bots** only for groups of communities, because single ones have too few judged accounts: large (100,000 or more comments), medium (10,000 to 99,999), small. The weight is what an account wrote there. Same test first.
- **Careful:** BotBouncer is a program that moderators install. A community without it may look clean only because nobody reports there.

**I expect:** B a bit lower than the share of comments, because bots get fewer answers. P clearly higher than comments, maybe 5 to 10%. C fails its test. Communities differ a lot, by more than ten times.

### First try: all six failed. One repair allowed (written 2027-01-01, before any real number of hidden bots)

[Output](results/goal2/both_ends_test.txt). Replies only just (4.71% true, 3.44% measured, allowed is 1 point off), "large communities" completely (0% true, 10.7% measured). **The reason I see:** a group with fewer than 30 people in the ruler borrows the ruler of *all* accounts. But the busiest people look a bit more like bots than others, so they get measured with a wrong ruler, and they weigh the most. And each empty box gets half an account as a cushion, which pushes small groups towards "no bots".

**The repair:** (1) a group that's too small (under 60) first drops the split by language, then takes the next lower weight groups with it, and never all accounts at once. (2) The cushion is 4 accounts, spread like all accounts of that ruler, not evenly. **Then the same test on new crowds** (seeds 200 to 219), same rule. There's no third try: what fails now stays without a number.

### The repaired test: failed again, so no numbers for the hidden bots here

[Output](results/goal2/both_ends_test_repaired.txt). The repair helped medium and small communities and hurt replies (0% true, 2.3% measured, before it was 0.2%). None of the six keeps the rule. **Consequently no estimate is given for how many replies answer a hidden bot, how many posts they write, or where they sit.** Section 10 isn't touched: it uses the method that passed its own test in section 9, not this "repair". The repaired version failed for plain comments too.

### What I can count directly: the known, banned bots

No mixture here, only counting ([whole output](results/goal2/both_ends_known.txt), [partners and posts](results/goal2/both_ends_partners.txt), [size of communities](results/goal2/known_by_size.txt)). Everything is a **lower limit**, because only banned bots are in it.

| Month | Comments by known bots | Replies by others that answer one | Posts by known bots | Known bots' own replies that answer a known bot |
|---|:---:|:---:|:---:|:---:|
| June 2025 | 0.30% | 0.24% | 1.3% (0.7 to 2.2) | 0.25% |
| July | 0.38% | 0.30% | 2.8% (1.8 to 4.0) | 0.97% |
| August | 0.51% | 0.39% | 3.6% (2.4 to 4.8) | 1.94% |
| September | 0.60% | 0.41% | 4.0% (2.5 to 5.9) | 1.50% |
| October | 0.52% | 0.49% | 3.3% (2.1 to 4.7) | 2.40% |
| November | 0.64% | 0.53% | 5.0% (3.6 to 6.8) | 2.06% |
| December | 0.65% | 0.54% | 7.0% (5.2 to 10.2) | 2.74% |
| January 2026 | 1.15% | 0.79% | **10.1% (8.0 to 12.4)** | **5.82% (3.4 to 9.4)** |

- **Bots post much more than they comment:** in January 9 times the share. Posts only of accounts with 10 or more comments in the month, so bots that only post aren't in it.
- **They get fewer answers:** 0.37 per comment in January, others 0.47. In June there was no difference.
- **They answer each other more often than chance:** in January 7 times as often as others answer them (5.82% against 0.80%), in June not at all. One possible reason: whole networks get banned together.
- **At least 2.2% of the comments in January stand under a post of a known bot** (June 0.7%). Posts were only looked up for bots with 10 or more comments, so it's more in truth.
- **This is not proof of growth.** January uses a newer ban list, and it depends on how eagerly people report.

**By community** (January, 6,427 communities with 10,000 or more comments): the middle one has 0.37% known bots, one in ten has 2% or more, 3% have 5% or more, 0.6% have 10% or more, the highest 41%. **Smaller places have more:** 0.75% in the largest, 0.83%, 1.33%, and 1.82% in those under 1,000 comments. In November and January mostly the same ones stand out (rank correlation 0.74, partly because the same bots are still there). In August, September and November the communities' numbers are too low, because bots banned later were kept only 1 in 100 there; June and January are complete.

### So how much is humans talking to humans?

**A calculation, not a measurement:** section 10 says 2.75% hidden (0.06 to 5.43) plus on average 0.59% known, together about 3.3% of the comments. *If* bots get answered as often as others (known ones a bit less), about 3.3% of the answered comments are theirs too. Then **in about 93 to 97 of 100 replies both ends are human**, depending on how much bots talk among themselves. With the ends of the interval: 88 to 99. Only for bots I can recognise. What looks exactly like a person is not in it, and the assumption is unproven, since the test for replies failed.

### Expected, and what came

B a bit lower than the comments: right, for known bots. P 5 to 10%: known ones alone 1.3 to 10.1%. C fails: right, but so did all the others, and I didn't expect that. Communities differ by more than ten times: right.

### Mistakes on the way

1. The first number for posts was 28.6% in January. Wrong! Posts were looked up for only a third of the ordinary accounts, but for nearly all bots. Now each side is scaled by its own part.
2. After that October and December showed 12.5% and 20.7%, because in those months only a fifth of the ordinary accounts is stored. Fixed too, 3.3% and 7.0%.
3. The first run of the repaired test stopped at once (a missing argument). Nothing was measured in it.

The names of single communities are left out of the public output on purpose: I don't want to put anyone on display.

**Settings:** test seeds 0 to 19, repaired 200 to 219, 60 redraws per interval; direct counts 300 redraws of accounts, seed 1; ordinary accounts by the hash of the name, 1 in 100, of those a fifth, times five. AutoModerator and deleted authors are left out.

## 12. A sharper way to count (plan written on 2027-01-01, about 12:10, before any number)

"0.06 to 5.43%" is honest, but wide. In the test of section 9 the intervals held the truth in 100 of 100 mixtures. 95 would be enough, so they're wider than they have to be.

**Published first:** the Precise Quantifier ([Igiraneza, Fraser, Hinch 2026](https://arxiv.org/abs/2507.06061), sections 1 to 4.1 read). Instead of redrawing accounts it asks: which shares of bots fit the boxes, if the rulers themselves are only known roughly? Their program needs R and Stan, which I don't have, and it knows no groups and no weights. So I wrote the same model myself (`scripts/count_bayes.py`):

- **The same boxes, groups and rulers** as in section 9. Nothing about Basanos changes, no account gets a verdict.
- **In each group:** rulers of people and bots are unknown shares over the boxes (Dirichlet), pulled a little towards the ruler of all groups, so a small group doesn't go crazy. The share of bots in a group is pulled towards a common one, which itself can be anything from 0 to 100%.
- **Solved by Gibbs sampling:** guess which accounts in each box are bots, then the shares, then again. 300 chains, 300 steps, the last one counts. Every guess gives a share of the comments.
- **Interval:** the shortest one that holds 95% of the guesses. If it begins below 0.1%, it begins at 0 (that's my old rule "maybe none at all").
- **How hard it pulls** may be tuned, but only on practice crowds (seeds 300 to 319).

**The exam, once, on new crowds** (seeds 1000 to 1039, 40 for each step instead of 20, old and new method on the same crowds). It may replace the old one if:
1. The mean is at most 1 point beside the truth (1.5 at 10%), as in section 9.
2. The interval holds the truth in at least 36 of 40 at every step.
3. It's at least a quarter narrower than the old one, on average over the five steps.
4. With the ruler of November and bots of January it still holds the truth in at least 34 of 40 at every step.

**For the real months** there's one more problem: the same accounts show up in several months, so the months aren't independent. There the accounts get redrawn first, with all their months, and then the model runs (known as "BayesBag", [Huggins and Miller 2019](https://arxiv.org/abs/1912.07104), only from memory, not read). That makes it a bit wider, on purpose.

**The old answer stays in section 10 whatever happens.** If this passes, the new one stands beside it, and I say that it came later.

**I expect** it a third narrower, and passed up to 5%. The hard one is rule 4.

**Practice (12:28, [all settings](results/goal2/count_bayes_practice.txt)):** the first version was up to 4 points too high. My first guess (pull the rulers of small groups less) made it worse. The real reason was empty boxes: if nobody in the ruler ever landed in a box, the model believes that no person can, and calls everybody there a bot. The paper puts one account into every box first, I had left that out. Half an account, like in my old method, was best. **Fixed for the exam:** cushion 0.5, no pull on the rulers, common share 30, 200 chains, 200 steps (not 300 as planned, for speed).

### The exam: PASSED, all four rules (2027-01-01, 12:32, [output](results/goal2/count_bayes_exam.txt))

40 new crowds for each step, run once, both methods on the same crowds:

| Bots among the accounts | True share of the comments | New method | Holds the truth | Width | Old method | Holds the truth | Width |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0% | 0.00% | 0.12% | 40 of 40 | 1.5 | 0.88% | 40 of 40 | 3.5 |
| 1% | 1.16% | 1.08% | 40 of 40 | 3.5 | 1.52% | 40 of 40 | 5.3 |
| 2% | 2.39% | 2.69% | 39 of 40 | 4.8 | 2.82% | 40 of 40 | 6.2 |
| 5% | 6.35% | 6.56% | 37 of 40 | 6.5 | 6.25% | 38 of 40 | 9.2 |
| 10% | 11.91% | 11.95% | 37 of 40 | 7.3 | 11.03% | 39 of 40 | 10.4 |

The intervals are 32% narrower, and still hold the truth 193 times of 200 (96.5%). With the ruler of the wrong month 187 of 200, and a bit too low on average (10.25 instead of 11.26%). The biggest win is at zero: a crowd without bots now gives 0.12 instead of 0.88%. My expectation (a third narrower, passes up to 5%, rule 4 is the hard one) was about right, only it also passes at 10%.

**Limitation:** the crowds are mixed from the same pool of accounts as the practice crowds, so "new" means new mixtures, not new people.

### The sharper answer (2027-01-01, 12:37, [output](results/goal2/THE_COUNT_bayes.txt))

Hidden bots beyond July 2022, mean of June 2025 to January 2026, accounts with 10 or more comments a month:

| | Sharper method (this section) | Old method (section 10) |
|---|:---:|:---:|
| **Share of the comments** | **1.7% (0.9 to 2.6)** | 2.75% (0.06 to 5.43) |
| Share of the accounts | **1.6% (1.1 to 2.3)** | 2.3% (1.1 to 3.6) |
| Comments, without June | 1.5% (0.7 to 2.4) | 2.4% (0.0 to 5.4) |
| Comments, with the older confirmed bots as ruler | 5.7% (2.6 to 10.0) | 5.5% (0.0 to 11.9) |

By month, comments: June 3.5% (0.9 to 6.3), July 1.2 (0.0 to 2.5), August 1.5 (0.0 to 4.1), September 2.9 (0.6 to 5.9), October 0.9 (0.0 to 3.6), November 0.6 (0.0 to 1.6), December 1.3 (0.0 to 4.2), January 0.8% (0.0 to 1.9).

- **Now it's clearly more than zero.** The old interval only just left it. 200 redraws of the accounts with all their months, 10 chains each, 200 steps, seeds [7, 0 to 199].
- **Lower than before,** and that fits the exam: on crowds with few or no bots the old method was about 0.4 to 0.9 points too high.
- **The bigger doubt is not the statistics, it's the ruler.** If the hidden ones look like today's banned accounts, it's about 1.7%. If they look like the 126 older ones that Reddit banned too, it's about 5.7%. Nobody can tell me which, and no better formula will. So, in honest words: **1 to 3% of the kind BotBouncer finds, and up to 10% if the hidden ones are mostly old accounts.** The ruler of the confirmed bots wasn't part of the exam.
- **Still no trend:** June and January overlap.
- With the known ones on top (0.6% on average) it's about **2.3% of the comments.** The calculation of section 11 then gives: in about 95 to 98 of 100 replies both ends are human, under the same unproven assumption.
- Section 10 stays as it was. This came later, and I had seen its answer before I built it. But the method was chosen only on made-up crowds, and the real months ran once.

---

<sub>← [Data Sources and Benchmark V2](09_Data_Sources_and_Benchmark_V2.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Research Evidence](11_Research_Evidence.md) →</sub>
