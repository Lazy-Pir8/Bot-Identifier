# What Others Already Published, and What It's Worth Here

<samp>why make everything myself</samp>

Why should I make everything myself if others already collected so much? So I searched for lists of typical AI words, AI-written Reddit texts, real AI accounts and ready-made detectors, and tried all of it on my own accounts. A lot of it works great at home and is useless here. But one thing was really good: a model that knows how a person writes, like handwriting.

Started 2026-12-27. Scripts: `scripts/outside_words.py`, `scripts/outside_bots.py`, `scripts/many_ais.py`, `scripts/many_trees.py`, `scripts/steady_or_sudden.py`, `scripts/unseen_month.py`, `scripts/ready_detector.py`, `scripts/ready_habit.py`, `scripts/writing_style.py`, `scripts/same_hand.py`, `scripts/same_hand_check.py`. Raw output: [outside_words.txt](results/text_net/outside_words.txt). Sources and licenses: [docs/13](13_Datasets_and_References.md), section 2.

> **Abstract.** Published resources are assessed for their transfer to the present data. Lexical lists of AI-typical words carry no usable signal, and a classifier trained on published AI-generated text falls from an AUC of 0.975 on its own data to 0.606 here. In contrast, behavioural features generalise: 20 of 23 accounts of an independent AI experiment are detected, against 1 of 134 genuine participants. Stylometric similarity to known bots (LUAR) raises recall on an unseen month from 35.7% to 41.9%.

<details>
<summary><b>Contents</b></summary>

- [1. What I found](#1-what-i-found)
- [2. Lists of AI words: useless here](#2-lists-of-ai-words-useless-here)
- [3. AI Reddit texts by five models: great at home, bad here](#3-ai-reddit-texts-by-five-models-great-at-home-bad-here)
- [4. Real AI accounts, made by others](#4-real-ai-accounts-made-by-others)
- [5. What happens with it](#5-what-happens-with-it)
- [6. Do thousands of AI agents help against an unknown AI? No](#6-do-thousands-of-ai-agents-help-against-an-unknown-ai-no)
- [7. How much of a result is luck?](#7-how-much-of-a-result-is-luck)
- [8. Too steady or too sudden: a real signal that my trees already know](#8-too-steady-or-too-sudden-a-real-signal-that-my-trees-already-know)
- [9. Do the ideas for the next detector hold on an unseen month?](#9-do-the-ideas-for-the-next-detector-hold-on-an-unseen-month)
- [10. A ready-made detector by other researchers](#10-a-ready-made-detector-by-other-researchers)
- [11. How an account writes, seen by a model that knows a million Reddit users](#11-how-an-account-writes-seen-by-a-model-that-knows-a-million-reddit-users)
- [12. Written by the same hand: the first idea that holds on an unseen month](#12-written-by-the-same-hand-the-first-idea-that-holds-on-an-unseen-month)
- [13. Is it really the same hand? (2026-12-28)](#13-is-it-really-the-same-hand-2026-12-28)
- [14. Does Deckard still know the old bots? (2026-12-28)](#14-does-deckard-still-know-the-old-bots-2026-12-28)
- [15. Only the hand rules, beside Deckard (2026-12-28)](#15-only-the-hand-rules-beside-deckard-2026-12-28)
- [16. Real bots from the years between: Markov and GPT-2 (2026-12-29)](#16-real-bots-from-the-years-between-markov-and-gpt-2-2026-12-29)
- [17. Is it one person at all? The zipper test (2026-12-29)](#17-is-it-one-person-at-all-the-zipper-test-2026-12-29)
- [18. The chameleon test: does the tone change with the place? (2026-12-29)](#18-the-chameleon-test-does-the-tone-change-with-the-place-2026-12-29)
- [19. How surprised is GPT-2? (2026-12-29)](#19-how-surprised-is-gpt-2-2026-12-29)

</details>

## 1. What I found

| What | Content | Use |
|---|---|---|
| slop-score, antislop | Lists of words that AIs use too often, 1,632 and 2,000 words | tested, section 2 |
| AIGTBench | Reddit texts: 255,725 by five AIs (GPT-3.5, GPT-4o-mini, three Llama models), 265,091 by people | tested, section 3 |
| CMV experiment | 1,532 comments by 33 AI accounts that the University of Zurich let loose on r/changemyview, November 2024 to March 2025 | section 4 |
| Moltbook (MoltNet) | 3,161,324 comments by 22,915 AI agents on their own social network, January and February 2026. 5,592 agents wrote 20 or more | section 4 |
| Dawkins et al. 2025 | 505,159 AI-written tweets | The paper says they're available, but I found no link |
| RAID | 6 million texts by 11 AIs, also Reddit | 11.8 GB, and its AIs are from 2023. Left out for now |

## 2. Lists of AI words: useless here

One number per account: how many of its words are on the list. December, half B, 1,500 banned and 1,500 random accounts.

| | AUC | Banned found at 3% of random ones | Round 4 lab bots found, of 120 |
|---|:---:|:---:|:---:|
| slop-score | 0.477 | 2.7% | 2 |
| antislop | 0.479 | 5.1% | 13 |

0.5 would be pure guessing. The cause is apparent once you open the lists: "Elara", "gaze", "whispered", "voice barely whisper". They were derived from AI **stories and essays**. On Reddit nobody writes like that, not even a bot.

## 3. AI Reddit texts by five models: great at home, bad here

The same kind of model as my phrase book, but trained on 53,949 Reddit texts of AIGTBench, all truncated to 300 characters so that the length can't give the answer.

| | AUC |
|---|:---:|
| Other texts of AIGTBench | **0.975** |
| My accounts of December, half B | **0.606** |

At 3% of random accounts it finds 7.6% of the banned ones, and 1 of the 120 lab bots of round 4. My own phrase book finds 66.4% in December (docs/22, section 4, all accounts of half B).

> **Lesson about other people's numbers too:** performance within a dataset says little about transfer.

97.5% sounds like the problem is solved. But the model mostly learned what these five AIs do with that one prompt. Change the AI and its job, and nearly everything is gone.

A new paper says the same about the whole field (Li, Kang and De Bie 2026, <https://arxiv.org/html/2612.16595>): in many bot datasets, people and bots were collected in different ways, and a detector then learns the way of collecting. In my months, banned and random accounts come out of the same stream of Reddit.

## 4. Real AI accounts, made by others

This is the test I'm most curious about, because I had nothing to do with these bots, and the 33 of the CMV experiment really fooled people on Reddit. Both sets lack exact times or places, so everything about time, place and age is treated as unknown, for the real people in the comparison too.

**Judged by** the trees with all habits that work without time and place, trained on half A and round 1 of my bot lab, and by the phrase book, trained on half A and rounds 1 to 3 ([output](results/text_net/outside_bots.txt)). The limit is 3% of random accounts of half B whose comments are about as long.

| Flagged | Accounts | Habits (trees) | Phrase book |
|---|:---:|:---:|:---:|
| **CMV experiment, AI accounts on the real Reddit** | 23 | **20 (87%)** | 2 (9%) |
| **Real people who debate in the same kind of places** | 134 | **1 (0.7%)** | 2 (1.5%) |
| Moltbook, AI agents | 1,000 | 65% | 54% |

**Wow.** These 23 accounts wrote on r/changemyview for four months, and its people argued with them without knowing. My trees never saw them, don't know what AI wrote them, and don't even get their times. And still they catch 20 of 23.

**Is it just the place, or the long arguments?** Topic is the obvious confounder here, and that was my first worry, because I've been happy too early before. So I took 134 real people as a control group (random accounts of half B, and the people of BotSim-24 and BotBouncer 2026) and looked only at their comments on r/changemyview, r/AskHistorians, r/PoliticalDiscussion and 12 similar places. One of them is flagged. So no.

**Habits against words, once more:** the phrase book finds only 2 of these 23. This replicates the result with the unknown Claude bots (docs/22, section 11), but this time with bots made by strangers. Lexical features are specific to one AI and one job. Habits carry over.

**Moltbook** is harder to interpret. Its agents talk about being agents, which nobody does on Reddit, and people may steer some of them. By length of the comments, the trees find 12% (under 40 characters), 58%, 81% and 57% (over 400).

**Limitations**

- **Sample size.** 23 accounts are few. The 95% interval for 87% goes from 68% to 95%. Ten more of the 33 had too few comments to judge.
- **The limit is imprecise.** Only 180 random accounts write comments this long, so the 3% limit there rests on about five people. The 134 debaters are the better check.
- **Not the frozen detector.** It's the trees without time and place, not the version that runs in the extension.
- **One lab, one kind of bot:** long, polite, persuasive arguments. It says nothing about "lol same".

## 5. What happens with it

1. **Never train on the CMV accounts.** They stay a test for every later version.
2. **Moltbook stays out of the training.** I tried it, and it doesn't help (section 6).
3. **The word lists and AIGTBench stay out.**

## 6. Do thousands of AI agents help against an unknown AI? No

My hypothesis: with 3,000 agents from Moltbook in the training, the trees would learn what AIs have in common, and an AI they never met would be easier to catch. Agents that mostly repeat themselves are left out (Moltbook has real spam too). What Moltbook can't tell (time, place, age) is imputed from random accounts of half A.

One family is completely missing from the training and plays the unknown AI. Rounds 2 and 3 choose the weight, round 4 confirms it ([output](results/text_net/many_ais.txt)).

| Weight of an agent | Claude never met: rounds 2+3 (80) | round 4 (40) | Gemini never met: rounds 2+3 (160) | round 4 (80) | Banned found in December, nobody left out |
|---|:---:|:---:|:---:|:---:|:---:|
| **0 (without Moltbook)** | 47 | 13 | 127 | 57 | 58.0% |
| 0.3 | 43 | 15 | 131 | 59 | 58.4% |
| 1 | 47 | 16 | 129 | 60 | 59.0% |
| 3 | 45 | 14 | 128 | 60 | 58.1% |

A few more here, a few fewer there. That's within random variation. **A possible explanation:** the agents talk about being agents, in long and enthusiastic comments. A bot on Reddit is told to look like a person, and that's a different job.

This is only about the trees. I didn't try Moltbook in the phrase book, which learns words, and these are the wrong words.

## 7. How much of a result is luck?

The table above jumps around by a point, so I wanted to quantify how much of that means nothing. The same trees were trained 8 times. Same data, same settings, only the random number at the start is different ([output](results/text_net/many_trees.txt)).

| | Banned found, mean of three months | Round 4, of 120 |
|---|:---:|:---:|
| Single models | **54.4% to 56.3%**, mean 55.5% | 84 to 89 |
| Average of all 8 | 55.6% | 87 |

- **The average isn't demonstrably better** (95% interval of the difference: -0.4 to +1.0 points). It only reduces the variance.
- **The lesson for me:** nearly 2 points between two runs can be pure luck. A gain of one point from a single run proves nothing. The gains in docs/22 stand better than that: the text network was trained twice (+1.5 and +1.9%), each time with an interval above zero, and the phrase book brings +3.2%. But all of them were measured against the same single set of trees, so the luck of the trees isn't included in those intervals.
- **From now on** I compare versions over several runs before I believe a small gain.

## 8. Too steady or too sudden: a real signal that my trees already know

My sudden change test (docs/15, section 15) asks whether somebody suddenly writes like another person. A paper from March 2026 (arXiv 2603.03128) goes further: **people change a little all the time, bots change almost never or a lot.** On Twitter it reached F1 0.86 with only that.

So I built it for Reddit (`scripts/steady_or_sudden.py`, [output](results/text_net/steady_or_sudden.txt)). Every comment becomes a few signs (post or reply, pause, length, emoji, small start and so on). The history is cut into sets of 4, and each set is compared with the one before and with everything before.

**The hypothesis holds on Reddit.** Neighbouring sets that are nearly the same (lowest of 10 steps), half B:

| | Banned | Random |
|---|:---:|:---:|
| What is done | **42%** | 20% |
| How it looks | **28%** | 10% |

(The other half of the idea, "a lot of change", doesn't show in these averages.)

**But the trees gain nothing.** Six runs each, because of section 7:

| | Banned found, mean of three months | Round 4, of 120 | Bought in round 4, of 36 |
|---|:---:|:---:|:---:|
| 65 habits | 55.7% | 86.8 | 11.0 |
| **65 habits and the 40 new ones** | 55.5% | 87.0 | 11.8 |
| Only the 40 new ones (one run) | 21.8% | 64 | 10 |

The habits I have already measure how much an account varies, in length, hours, gaps and so on. So this is the same information in other clothes, and it stays out.

**Interpretation of sections 6 to 8:** three different ideas, and none moves the trees. Apparently they've extracted nearly everything that the counted habits of one single account can tell. What did help was information of a new kind: words (docs/22), accounts together (batches, docs/18) and new bots in the training. That's where I should dig.

## 9. Do the ideas for the next detector hold on an unseen month?

The phrase book and the two judges (docs/22) were only tested on half B of the months they learned from. September is a month they've never seen. Everything learned from October to December and rounds 1 to 3 of the bot lab, and the limits come from there too (`scripts/unseen_month.py`, [output](results/2025-09/unseen_month.txt)). Three runs each, without account age. Banned found, and random flagged after the slash:

| | October | November | December | **September, unseen** | Runs, September |
|---|:---:|:---:|:---:|:---:|:---:|
| Habits alone | 50.8 / 3.5% | 54.7 / 2.9% | 59.5 / 3.2% | **39.5 / 3.4%** | 39.4 to 39.6% |
| Phrase book inside | 54.1 / 3.2% | 57.8 / 3.0% | 62.8 / 3.0% | **41.4 / 3.6%** | 40.9 to 42.3% |
| Two judges | 53.0 / 3.3% | 57.1 / 2.9% | 62.5 / 2.9% | **40.4 / 3.3%** | 40.0 to 41.0% |

- **The limits generalise.** 3% were planned, 3.3 to 3.6% came out. Good, because that's what decides how many real people get flagged.
- **The phrase book still helps, but less:** about 2 points instead of 3. With limits from September itself it's 2.4.
- **The two judges cost a point here** against the phrase book alone. Their strength is the unknown AI (docs/22, section 11), and banned accounts can't show that.
- **September is harder than it should be** (docs/18, section 24), for all three alike. August will be the fair comparison.

## 10. A ready-made detector by other researchers

Trokhymovych et al. (2026) published their trained model: a multilingual BERT that has read Reddit and Telegram texts by real people, and copies of those people written by two AIs (Gemma 3n and Qwen3). The license allows me to use it (Apache 2.0). So why not ask it about my accounts?

**Alone** (`scripts/ready_detector.py`, [output](results/text_net/ready_detector.txt)): mean of the newest 30 comments, 600 banned and 600 random accounts of December, half B. It has never seen any of my data.

| Over the limit of 3% of random accounts | |
|---|:---:|
| Banned accounts | 26% (AUC 0.755) |
| **AI accounts of the CMV experiment** | **21 of 23** |
| Real people who debate (section 4) | 6 of 134 |
| Gemini Helium, rounds 3 and 4 | 96% and 89% |
| Gemini 4 Hydrogen, rounds 3 and 4 | 75% and 79% |
| Claude, rounds 3 and 4 | 11% and 36% |

That's impressive for a stranger! Two independently developed detectors now agree on the CMV accounts. It's weak where the text is short (AUC 0.68 under 40 characters, 0.85 over 150), and Claude mostly gets past it.

**Inside my trees** (`scripts/ready_habit.py`, [output](results/text_net/ready_habit.txt)): four new habits from its scores, three runs each, 14,537 accounts to learn from.

| | Known months | September, unseen, equally strict | Round 4: Claude | Gemini |
|---|:---:|:---:|:---:|:---:|
| Habits | 51.6% | 35.7% (34.7 to 36.3) | 33.0 of 40 | 68.7 of 80 |
| **With the ready detector** | 51.6% | 35.7% (33.2 to 37.5) | 32.0 of 40 | 68.7 of 80 |

**No gain.** Without Claude in the training it looks a little better in September (33.9 to 35.9%), but the runs overlap. My habits find the same accounts. A small letdown, but also good news: the 65 simple habits are competitive with a large language model that had far more to learn from.

**It stays useful as a second opinion,** because it was developed without my data and can't share my mistakes.

## 11. How an account writes, seen by a model that knows a million Reddit users

LUAR (Rivera-Soto et al. 2021) is a ready language model, trained on the comments of a million Reddit users for one job: recognise the same author again. My own check with 60 real people, first against last 24 comments: **it picks the right person out of 60 in 72% of the cases,** and one person's two halves are more alike than two strangers in 99.4% of the comparisons.

It brings its own program code. I read it, it's harmless, but I wrote those few lines again myself and load only the weights.

Every account gives its newest 48 comments in parts of 8, and each part becomes 512 numbers (`scripts/writing_style.py`). A logistic regression turns the mean of them into one new habit, and three more say how far the parts lie from each other.

**Three runs each,** 14,537 accounts to learn from, lab bots with weight 6 ([output](results/text_net/writing_style.txt)):

| | Known months | September, equally strict | Bought, round 4 (36) | Real people from the places of my lab (60) |
|---|:---:|:---:|:---:|:---:|
| Habits | 51.4% (51.0 to 52.0) | 35.7% (34.0 to 36.9) | 22.3 | **15.0 flagged** |
| **And the writing style** | 53.3% (53.1 to 53.6) | 35.1% (34.6 to 35.4) | **29.0** | **7.7 flagged** |

- **Effect:** about 2 points more in known months, nothing in September.
- **More bought accounts found and fewer real people flagged.** But 15 of 60 real people flagged by the habits alone is a bad sign for the high weight of my lab bots (docs/22, section 12).
- **An AI it never met gets worse,** like with the phrase book: without any Claude in the training, 18 instead of 28 of the 40 Claude bots.
- **Contrary to my expectation,** a jump in style does not give away bought accounts. It's the other way round: banned accounts are **more** alike in themselves than people (AUC 0.39 to 0.47).

## 12. Written by the same hand: the first idea that holds on an unseen month

If LUAR recognises a person again, it should also recognise a **bot operator** again. So two distances are compared: how close is the style of an account to its nearest known banned accounts, and how close to the nearest random ones? (`scripts/same_hand.py`, [output](results/text_net/same_hand.txt)) Known are only accounts of half A, up to 5,000 of each kind. The account itself never counts, not in another month either.

**Alone,** the difference between both has an AUC of 0.85 to 0.88 in the known months, and 0.79 in September.

**In the trees,** six new habits, three runs each, 3% of random accounts flagged in every row:

| | Known months | **September, unseen** | Bought, round 4 (36) | Gemini (80) | Claude (40) |
|---|:---:|:---:|:---:|:---:|:---:|
| Habits | 51.4% (51.0 to 52.0) | 35.7% (34.0 to 36.9) | 22.3 | 71.3 | 33.3 |
| **And closeness to known accounts** | **54.6% (54.4 to 54.9)** | **41.9% (41.5 to 42.1)** | 29.7 | 78.0 | 31.7 |
| Closeness and style (section 11) | 55.7% (55.6 to 55.9) | 40.8% (40.0 to 41.3) | 32.3 | 80.0 | 33.0 |

**Six points more on a month it has never seen,** and the ranges of the runs don't even touch. Nothing before did that: the phrase book brought about 2 there.

**It looked too good, so I tried to break it** (`scripts/same_hand_check.py`, [output](results/text_net/same_hand_check.txt)):

| | Habits, September | And closeness, September |
|---|:---:|:---:|
| Everything, trained without lab bots | 33.9% (31.7 to 35.2) | **40.6% (39.8 to 41.3)** |
| **Without the 10 places with most banned accounts** (12% of them), neither known nor asked | 29.1% (28.6 to 29.6) | **35.8% (35.3 to 36.2)** |
| Only 1,000 known bots | | 38.3% |
| Only 200 known bots | | 37.6% |

| Only the past is known: learns from October and November, judges December | Habits | And closeness |
|---|:---:|:---:|
| December | 54.4% (52.6 to 56.2) | **57.2% (56.3 to 57.8)** |

- **It isn't one factory.** The gain stays the same without the biggest places.
- **It works forward in time too,** as in real life, but there it's only about 3 points, and the runs nearly touch.
- **200 known bots already bring half of it.** More are better.

**Limitations**

- **Time order.** For September, the known bots come from the months after it. In real life I only know the past. The December row is the fair one for that.
- **Interpretation.** "The same hand" is my explanation. It could also be the same AI with the same kind of instruction, and the model can't tell me which.
- **Claude never met:** 16 instead of 28 of 40. An unknown AI is close to nobody known. So the habits alone have to stay as a second judge (docs/22, section 11).
- **Status.** It was trained on a sample of the accounts, not on all of them, and it isn't in the detector. That's frozen until August is tested. Then August can confirm this too.

## 13. Is it really the same hand? (2026-12-28)

Section 12 left a question open: "the same hand" is only my explanation. It could also be the same AI with the same kind of instruction. Here is a way to find out: **accounts of one operator are often made together** (docs/18, section 14), and the writing style model knows nothing about when an account was made. So if pairs that write alike were also made within a day of each other, far more often than other pairs, somebody made them together (`scripts/style_pairs.py`).

**Published work first:** Khan et al. 2021 ([arXiv 2105.07263](https://arxiv.org/abs/2105.07263)) name finding several accounts of one person as a use for such style models, and another study looked for pairs of accounts with very similar style on r/wallstreetbets ([NSF archive 10377975](https://par.nsf.gov/servlets/purl/10377975)). In what I found, nobody checked style against the time of creation. Both warn about the subject: people with the same hobby write alike. So I also count only pairs that share **no** subreddit.

**What I expect, written before the test:** among banned accounts, very similar pairs are made on the same day at least 5 times as often as all pairs, also without a shared subreddit. Among random accounts there is little or nothing. If banned pairs show nothing either, "same hand" is the wrong name, and it's the same AI.

**The result** ([output](results/text_net/style_pairs.txt)). Only pairs without a shared subreddit. "Times" is against all pairs of the same kind:

| Likeness of the style | September: same hour | same day | November: same hour | same day | Random accounts, same day (September / November) |
|---|:---:|:---:|:---:|:---:|:---:|
| over 0.8 | 3.2 times | 1.7 | 1.4 times | 1.1 | 1.2 / 1.1 times |
| over 0.9 | **12 times** | 3.3 | **9.8 times** | 2.1 | 1.9 / 1.2 times |
| **over 0.95** | **165 times** | **25** | **93 times** | **12** | 4 pairs / 1 pair |

- **Yes, a good part of it really is the same hand.** Two banned accounts that write nearly alike and never meet in a subreddit were made in the same hour about 100 times as often as chance says. The style model has never seen a creation time, so the two pieces of evidence are independent.
- **My expectation was only half right.** Over 0.95 it's far more than 5 times, but over 0.9 only 2 to 3 times for the same day. So below about 0.9 it's mostly something else, such as the same AI or the same subject.
- **It doesn't mean every close pair is one operator.** Even over 0.95, about 9 in 10 pairs without a shared subreddit were not made on the same day.

**A partner as a signal** (`scripts/style_partner.py`, [output](results/text_net/style_partner.txt)): another account that writes alike and was made in the same hour. No label is needed to find one.

| Same hour, likeness over | September: banned / random with a partner | Groups behind it | More banned found than the candidate alone | More random flagged |
|---|:---:|:---:|:---:|:---:|
| 0.85 | 21.8% / 1.24% | 601 | 5.3 points | 0.97 points |
| **0.9** | **13.0% / 0.13%** | **354** | **1.7 points** | **0.17 points** |
| 0.95 | 6.7% / 0.02% | 195 | 0.5 points | 0.00 points |

November shows nearly the same (0.9: 21.3% / 0.22%, 1.6 points more found). There are hundreds of small groups, so it isn't one factory.

**Limitations**

- **My accounts aren't all of Reddit.** I have nearly all banned accounts, but only a sample of the random ones. A real person has fewer possible partners here than in real life, so the false positive rate is underestimated. With everybody in it, more chance partners appear. The same hour keeps them rare, the same day wouldn't.
- **Applicability.** An account needs a partner among the accounts I look at. It can't be used for one account alone, just like the batches.
- **Size.** The candidate already finds most of these accounts. The gain is small, but it's of a new kind.

**Fixed now, before August is looked at:** the rule is "a partner made within one hour, likeness over 0.9". Its test on August comes after the frozen detector and the candidate. If it brings at least 1 point there for at most 0.3 points more random accounts flagged, it goes in as a rule beside the two judges.

**August, the exam for the partner rule (2026-12-28).** 15,125 banned and 11,997 random accounts ([output](results/2025-08/style_partner.txt)). The rule was fixed before: same hour, likeness over 0.9.

| | September | **August** | Needed |
|---|:---:|:---:|---|
| Banned / random accounts with a partner | 13.0% / 0.13% | 14.4% / 0.21% | |
| Groups behind it | 354 | 508 | |
| More banned found than the phrase book version alone | 1.7 points | **1.4 points** | at least 1 |
| More random accounts flagged | 0.17 points | **0.17 points** | at most 0.3 |

**Passed.** It goes into the next detector. The warning from above stays: with all of Reddit in it, there would be more partners by chance.

## 14. Does Deckard still know the old bots? (2026-12-28)

I was wondering: bots from before November 2022 had no ChatGPT, so they should be much easier to catch, right? And are they already covered, or is that extra work? Deckard learned only from 2025, so maybe it has completely forgotten what an old school bot looks like. Time to find out, with everything I already have on my disk.

**The accounts** (`scripts/old_bots.py`), all with 20 or more comments:

| Set | Bots | People |
|---|:---:|:---:|
| June 2014, public bot lists and experts of two science subreddits | 106 | 120 |
| Palmer 2020, a public bot list and people read by the author | 315 | 110 |
| BotSim-24, bots simulated with GPT-4o-mini | 426 | 600 |
| BotBouncer 2026, really banned accounts and people | 202 | 290 |
| **1,500 random accounts of June 2014**, a small taste of my idea with the old months | - | nearly all |

**How:** Deckard's frozen file and frozen limits, nothing is set again. Accounts that may have taught it are left out. Writing styles are computed on the processor this time, because the graphics card is busy with Ministral. Argus stays out: the 2014 and Palmer sets have no posts.

**What I expect, written before:** the old bots repeat themselves so much that Deckard finds 70 to 85% of them, a bit less than the older detector with its hand rules (88% on the 2014 benchmark). BotSim stays bad, under 30%, because nothing has ever caught those. BotBouncer 2026 around 50%. And of the random people of 2014, 3 to 6% get flagged: people wrote differently back then, so the limits may not fit.

### Oh no, Deckard has forgotten the old bots

[Deckard](results/old_bots_deckard.txt) and [the detector as it is now](results/old_sets_frozen_detector.txt), which still has all its hand rules (names visible). BOT, frozen limits. Deckard's sets are a little smaller, because accounts that may have taught it are left out:

| | The detector as it is now | **Deckard** |
|---|:---:|:---:|
| Bots of June 2014, before ChatGPT | **85.8%** of 106 | 17.8% of 101 |
| Bots of Palmer 2020, before ChatGPT | **74.6%** of 315 | 14.4% of 306 |
| BotSim-24, simulated with AI | 86.2% of 426 | 78.7% of 423 |
| BotBouncer 2026, really banned | 40.6% of 202 | **58.9%** of 185 |
| People: experts of 2014 | 0 of 120 | 0 of 119 |
| People: Palmer | 3 of 109 | 1 of 94 |
| People: BotSim-24 | 4.2% of 600 | 0.7% of 402 |
| People: BotBouncer 2026 | 0 of 290 | 1 of 229 |
| **Random accounts of June 2014** | not run | **0.9%** of 1,496 |

- **18 of 101. Ouch!** So my question was a really good one. Old bots *are* easy, my simple hand rules catch most of them. But Deckard learned only from 2025, where hardly anybody runs a bot that says the same sentence all day, so this behaviour is absent from the training data. If I had just swapped the old detector for Deckard, I'd have lost them all without noticing.
- **On real modern accounts Deckard is far ahead:** 58.9 against 40.6%. That's the best number I've ever seen on BotBouncer 2026. (These accounts are from the same ban list that Deckard learned from, only different accounts.)
- **And it's really gentle with people from before ChatGPT.** Of 1,496 random accounts of 2014 it flags 13, that's 0.9%. I had expected 3 to 6%. That's the first taste of the 2022 idea, and it tastes good.
- **The other predictions:** old bots 70 to 85%, totally wrong. BotSim under 30%, wrong too, both detectors catch those now. BotBouncer around 50%, close.

### So let them work together

One remembers the past, the other one knows the present. If either of them says BOT (`scripts/together.py`, [output](results/2025-08/together.txt)), half B, banned found / random flagged:

| | August | September |
|---|:---:|:---:|
| The detector as it is now | 40.0% / 3.4% | 43.5% / 3.9% |
| Deckard | 43.6% / 2.7% | 45.8% / 3.2% |
| **One of them is enough** | **50.3% / 4.7%** | **52.1% / 5.8%** |
| Both have to agree | 33.4% / 1.4% | 37.1% / 1.3% |

(Both months taught Deckard with half A, so this is no exam. And the pair flags more people, so it isn't a fair win over Deckard alone yet.)

**What follows:** Deckard goes in *beside* the hand rules, not instead of them. The learned trees of the old detector can go, Deckard has better ones. What the hand rules alone add in old bots, and what they cost in people, is the next thing to measure. And from now on every new version has to pass the old sets as well.

## 15. Only the hand rules, beside Deckard (2026-12-28)

The old detector is two things in one: my hand rules and its learned trees. I switch off the trees (they may not say BOT) and let the rules stand beside Deckard: `scripts/hand_rules.py`, the old sets, the random people of 2014, and per month 1,500 banned and 1,500 random accounts of half B.

**What I expect, written before:** the rules alone still find about 80% of the 2014 bots and 65% of Palmer's. In 2025 they bring 2 to 4 points on top of Deckard, for less than 1 point more random accounts.

**The result** ([output](results/hand_rules.txt)), share that gets BOT:

| | Accounts | Hand rules alone | Deckard alone | **One of them** |
|---|:---:|:---:|:---:|:---:|
| Bots of June 2014 | 101 | 86.1% | 17.8% | **87.1%** |
| Bots of Palmer 2020 | 306 | 71.6% | 14.4% | **72.9%** |
| BotSim-24 bots | 423 | 85.8% | 78.7% | **96.2%** |
| BotBouncer 2026, banned | 185 | 41.6% | 58.9% | 59.5% |
| Banned, August 2025 | 1,500 | 17.0% | 44.3% | 46.3% |
| Banned, September 2025 | 1,500 | 17.1% | 44.1% | 46.0% |
| *Random people, June 2014* | 1,496 | 0.8% | 0.9% | 1.6% |
| *Random accounts, August 2025* | 1,500 | 1.4% | 2.7% | 3.7% |
| *Random accounts, September 2025* | 1,500 | 2.1% | 3.7% | 5.1% |
| *People: experts 2014, Palmer, BotBouncer 2026* | 441 | 0.5% | 0.5% | 0.9% |
| *People: BotSim-24* | 402 | 4.2% | 0.7% | 5.0% |

That's the picture I was hoping for. **My simple old rules, no learning at all, still catch 86% of the bots of 2014, and only 0.8% of the random people of that time.** And you can watch the world change in one column: 86% in 2014, 72% up to 2020, 17% in 2025. That's the whole story of the bots in three numbers. (The samples are not strictly comparable: the old bots come from public lists, mostly declared ones, and the ones from 2025 are banned ones.)

- **My guess was close:** 80 and 65% expected, 86 and 72% it was. On 2025 I expected 2 to 4 points more, it's 2. The price is 1.0 point more random accounts in August and 1.4 in September, a bit more than I wanted.
- **For 2025 alone the trade-off is unfavourable.** 2 points more bots for 1 to 1.4 points more people. Before that goes in, I'll check which of the rules bring the bots and which only bring the people. A rule like "posts the same comment for a week" is probably worth keeping, others maybe not.
- **For old bots there's no way around them.** So the plan stays: Deckard and the hand rules, side by side.

### Which of my old rules still earn their place?

I let the test note the reason behind every verdict ([output](results/hand_rules_why.txt)). August and September 2025 together, 3,000 banned and 3,000 random accounts. Counted is only what a rule brings **all alone**: no other rule fired, and Deckard says no.

| Rule | New bots | New random accounts |
|---|:---:|:---:|
| **Bot place** (writes mostly where many banned accounts write) | **20** | 3 |
| Even length | 12 | 14 |
| Plain and even | 10 | 8 |
| The sum of weaker signs | 8 | 4 |
| Never answers anyone | 4 | 2 |
| Same comment everywhere | 2 | 1 |
| Says it is a bot, never sleeps, batch, agreeable and even | 0 | 0 |

"Even length" was my star once! Alone it finds 71 of Palmer's 306 bots that Deckard misses. In 2025 it no longer discriminates, a coin toss: 12 bots, 14 random accounts. **The world has moved on, and the rule hasn't.**

**So here's my idea, simple as can be: look at the calendar.** The rules about the text (even length, plain and even, agreeable and even, never answers anyone, sum of weaker signs) were made for the time before ChatGPT. So they only count for accounts whose newest comment is older than 30 November 2022, the day ChatGPT came out. The rules about facts (says it is a bot, never sleeps, same comment everywhere, batch, bot place) always count.

**This is fixed now, before July 2025 is complete,** because I chose it after seeing August and September, so those two can't be its exam. In July I want to see: at least 0.5 points more banned accounts than Deckard alone, for at most 0.3 points more random ones. And in July 2022 the text rules may flag at most 2% of the random accounts. One thing it can't do: a bot that runs today and writes like in 2014 gets past the text rules. For that one there's still "same comment everywhere".

**July has spoken: the calendar passed** ([output](results/2025-07/hand_rules.txt)). 1,500 banned and 1,500 random accounts of July 2025, beside Deckard:

| | Banned accounts found | Random accounts flagged |
|---|:---:|:---:|
| Deckard alone | 34.7% | 2.0% |
| With all the hand rules | 36.8% | 2.9% |
| **With the hand rules and the calendar** | **35.7%** | **2.1%** |

One point more bots for 0.1 points more random accounts. My goal was at least 0.5 for at most 0.3, so the criterion is met. The full set of rules finds one more point, but pays 0.9 for it, that's the bad bargain from before. Nearly all of the gain is attributable to "bot place". The second half of the exam, at most 2% of the random accounts of July 2022, comes when that month is read.

---

## 16. Real bots from the years between: Markov and GPT-2 (2026-12-29)

Until now I had old bots from 2014 and new ones from 2025, and nothing in between. And then PullPush, an open archive that was dead every time I tried it, was alive this morning. Woah. Inside: two places on Reddit where **every single account is a bot and says so.**

| | r/SubredditSimulator | r/SubSimulatorGPT2 |
|---|---|---|
| Years I look at | September 2015 to 2020 | June 2019 to June 2022 |
| How it writes | a Markov chain: it glues together pieces of sentences that people wrote in one subreddit | GPT-2, a language model from before ChatGPT, taught with the comments of one subreddit |
| How I know the bots | the name ends in `SS` | the name ends in `GPT2Bot` |

**Markov** (`scripts/simulator_bots.py fetch`): one look into the place every two months, 2015 to 2020, gave 268 bots. PullPush soon answered "too many requests" (429), so a fixed random order (SHA-256 of the name) picks 60 of them, up to 100 comments each, one request a minute. Three more had been loaded before that.

**GPT-2:** [Diwan et al. (2021), Fingerprinting Fine-tuned Language Models in the Wild](https://aclanthology.org/2021.findings-acl.409/) had already collected them all ([code](https://github.com/LCS2-IIITD/ACL-FFLM), MIT license, data on their Google Drive). `dataset.json`, 274,001,243 bytes, SHA-256 `ccadcd98…`, holds 400,283 comments of 108 bots with their exact times, June 2019 to January 2020. The second file, `dataset.pkl`, stays out, because opening such a file can run foreign code. I take the last 30 days of each bot (246 to 868 comments). Which comment they answer isn't recorded.

A bot needs 20 readable comments to be tested. The detector doesn't get to see the names, because they say "bot".

**Not a perfect test, and I know why:** they only write in one place, to each other, by a timetable. That's easy to notice without reading a word. So the meaningful number is the one without times and places. And nobody here wanted to fool anybody.

**What I expect, written before the first look:** without times and places Deckard finds about 40% of the GPT-2 bots and 50% of the Markov bots. The detector as it is now finds under 30% of both, because they never repeat themselves.

### GPT-2: zero. More human than the humans

| | Accounts | Detector now, BOT | also SUSPECT | **Deckard, BOT** | Deckard without times and places |
|---|:---:|:---:|:---:|:---:|:---:|
| Real GPT-2 bots, 2019/2020 | 108 | 5 (4.6%) | 10 (9.3%) | **0** | **0** |

I expected 40%. It's **zero of 108**. ([output](results/simulator_bots.txt). The Markov bots in it are only the first 8, their exam comes when all 60 are there.)

A round zero smells like a mistake, so I validated the ruler first: 50 accounts of the August exam, measured again in the same way, come out nearly the same (median difference 0.08, largest 0.33, on a scale from about -2 to 5). So it's true. And it's even crazier than zero: the typical GPT-2 bot gets -1.14, the typical random person of August 2025 gets -0.47. **For Deckard, 91% of the random real people look more like a bot than the typical GPT-2 bot does.**

Why? Every GPT-2 bot was fine-tuned with up to 500,000 real comments of one subreddit. It's rude, messy, short, off topic. Deckard learned that a bot is smooth and friendly and always in form, because that's what bots of 2025 are. GPT-2 is the exact opposite. Its output just makes no sense, and semantic coherence is something Deckard doesn't measure at all!

**Consequence for counting bots (docs/24, point 18):** Deckard's numbers are only valid for the kinds of bots it knows. For the years before ChatGPT a small number would say nothing at all.

---

## 17. Is it one person at all? The zipper test (2026-12-29)

A bot that copies other people's comments has the perfect disguise: every single comment *was* written by a human. But not by the *same* human! So my idea is a split-half test, like a zipper: first, third, fifth ... comment of an account into one half, second, fourth, sixth ... into the other. Then the writing style model (LUAR, section 11) looks at both halves.

- **A real person** is special in some way, and special in the *same* way in both halves.
- **A copy bot** is a crowd. Both halves look like the average of everybody.

**How it's measured** (`scripts/one_person.py`): newest 48 comments, at least 20, 300 characters of each at most. The style of the average random account of that month gets subtracted from both halves first, because otherwise everybody looks alike. Then the cosine between the two halves ("same person"), and how far the whole account is from the average ("special"). Time plays no role, because both halves run through the same days.

**The test, fixed before looking:** August to December 2025, half B, the accounts of Deckard's exams. Small trees get Deckard's score, the number of comments and their median length, five parts by name so that nobody is judged by a tree that knows him. Then the same with the two new numbers. The clue counts if it adds banned accounts at 3% flagged random ones in at least two months, with the interval of the mean above zero. June isn't touched.

**What I expect:** on my own copy bots it's great (AUC over 0.9). On the real banned accounts under 1 point more, because most bots of 2025 write with an AI and an AI is always the same "person".

### On the bots of 2025: nothing gained, but a funny surprise

| | Same person, AUC alone | Found with Deckard's score alone | With the zipper |
|---|:---:|:---:|:---:|
| August | 0.434 | 46.6% | 47.1% |
| September | 0.425 | 45.9% | 45.5% |
| October | 0.401 | 60.5% | 60.5% |
| November | 0.396 | 67.8% | 68.0% |
| December | 0.362 | 65.9% | 66.1% |

**Mean gain +0.09 points (95% interval -0.21 to +0.39). That's not distinguishable from zero, so it doesn't go into Deckard** ([output](results/one_person.txt), all at 3% of the random accounts). As expected.

But look at the first column. Under 0.5 means that banned accounts are **more** one person than real people are! And the effect grows from month to month. Real people are messy: they joke here, rant there and answer with one word somewhere else. A bot stays in its role. Deckard knows that already from its other clues, that's why nothing is added. (These found rates aren't comparable with the ones of the exams: only accounts with 20 or more comments, and small trees on top that learned from other accounts of the same month.)

---

## 18. The chameleon test: does the tone change with the place? (2026-12-29)

The zipper test mixed all places, so it couldn't see one thing. A real person is a chameleon: polite in one subreddit, rude in the next, all jokes in the third. Do bots do that too, or do they talk the same way everywhere?

**Published first:** people who write in several communities really move toward the style of the place ([EMNLP 2024, the Manosphere study](https://aclanthology.org/2024.emnlp-main.1226.pdf), [a 2026 preprint on r/ADHD and r/autism](https://arxiv.org/pdf/2604.10063), [style matching in 2.3 million Reddit conversations](https://arxiv.org/pdf/2307.02758)). I found nobody who used it to find bots (short search, 2026-12-29).

**How it's measured** (`scripts/chameleon.py`): newest 48 comments of an account, sorted by subreddit, places with at least 4 of them. LUAR gives the style of the account in each place. The style of a *place* is the mean of the random accounts there (5,000 random ones of the month and the random ones of the exam, at least 5 in that place, the account itself left out). Then:

1. **fits in:** does the account differ from the average of all Reddit in the same direction as the place does?
2. **moves along:** from one place to the other, does its style move the way the places differ? (needs two places)
3. **changes:** how far apart is its own style in two places?
4. how many such places it has.

**Fixed before looking:** the same exam as for the zipper: small trees with Deckard's score, number of comments and median length, five parts by name, three seeds, 3% of the random accounts flagged, August to December 2025, half B. It counts if at least two months gain and the interval of the mean is above zero. June isn't touched.

**What I expect:** bots fit in less and change less, AUC about 0.55 to 0.60 alone. Beside Deckard maybe 1 point. The new part is that Deckard knows nothing at all about how a place talks.

### It passes on paper, and I don't believe it yet

| | fits in | moves along | changes | Found before | Found with it |
|---|:---:|:---:|:---:|:---:|:---:|
| August | 0.438 | 0.510 | 0.444 | 49.3% | 49.7% |
| September | 0.491 | 0.502 | 0.423 | 48.7% | 49.0% |
| October | 0.384 | 0.471 | 0.457 | 61.5% | 62.2% |
| November | 0.406 | 0.524 | 0.435 | 66.5% | 66.2% |
| December | 0.362 | 0.562 | 0.412 | 70.0% | 69.8% |

(AUC alone, under 0.5 means that banned accounts do it less. [Output](results/chameleon.txt).)

**Mean gain +0.19 points (95% interval +0.02 to +0.36).** By my own rules that counts: three months gain, and the interval is above zero. But an effect of 0.19 is tiny, and a dry run with pure random numbers in August had already "gained" 0.10. So a permutation test runs as a control: the same numbers, shuffled between the accounts, three times. If nonsense gains as much, the clue is worth nothing.

The direction is what I guessed: bots **fit in less** (0.36 to 0.49) and **change less** from place to place (0.41 to 0.46). They really are less of a chameleon! But coverage is low: only 14 to 34% of the accounts write enough in a place where I know the tone, and only 2 to 10% in two of them. There's too little to see it in.

**The first shuffle is back, and wow, that's a lesson.** Pure nonsense "changed" the result by **-0.19 points, 95% interval -0.35 to -0.03.** So nonsense was "significant" too! The interval accounts only for the sampling of banned accounts. It doesn't include that the trees and the 3% line wobble as well. For gains of 4 or 5 points that is negligible, but for 0.2 it's everything.

> **New rule from today on:** a gain under one point only counts if it also beats the same numbers shuffled between the accounts.

---

## 19. How surprised is GPT-2? (2026-12-29)

Deckard gets 0 of 108 GPT-2 bots. So why not ask GPT-2 itself? It reads every comment word by word and says before each word how likely it is. Its own children shouldn't surprise it much, and a real person should, all the time. "How predictable is the next word" stands in one of my oldest documents as an idea, and nobody ever measured it.

**Published first:** [GLTR, Gehrmann et al. 2019](https://arxiv.org/abs/1906.04043) counts how high each word was on the model's own list. With that help, people recognised 72% instead of 54% of generated texts. Fast-DetectGPT (Bao et al. 2024) compares how likely a text is with how likely the model's own choice would have been on average. I found nothing about short Reddit comments or whole accounts, and short texts are known to be the weak spot. But I have up to 48 comments of each account. Together they aren't short any more.

**How it's measured** (`scripts/surprise.py`): gpt2-medium (revision `6dcaa7a9`), the newest 48 comments, 300 characters of each at most, links cut out, at most 80 tokens, each comment read on its own. For every account, over all its words:

1. how likely the words are on average, and how much that differs between its comments,
2. how often the word was the model's first choice, in its top 10, in its top 100, and outside of the top 1,000,
3. how unsure the model itself was,
4. the comparison of Fast-DetectGPT: likelier than the model's own choice would be?

**Two questions, both fixed before looking:**

- **A, the bots of 2025:** the same exam as for the zipper and the chameleon, August to December 2025, half B, beside Deckard's score. It counts if at least two months gain and the interval of the mean is above zero.
- **B, the old ones:** small trees learn from 54 of the 108 GPT-2 bots (drawn by name) and half A of the random accounts of July 2022. The limit is set so that 1% of the random accounts of half B are flagged. Exam: the other 54 bots, my own 20 GPT-2 bots, and the Markov bots, none of which taught anything. Text only, no times, no places. To see what the surprise is worth, the same trees also run without it, only with the ordinary habits.

June isn't touched.

**What I expect:** B works well, over 70% of the other 54. My own GPT-2 bots less, about half, because they come from another version of the model. In A 1 point, maybe 2: ChatGPT and its friends write very predictable text, but Deckard notices that in other ways already.

### The small trial: wow

40 real GPT-2 bots against 125 random accounts of July 2022, only to see whether the program works (medians):

| | GPT-2 bots | People |
|---|:---:|:---:|
| the word was the model's first choice | 38% | 26% |
| in its top 10 | 76% | 56% |
| outside of its top 1,000 | 1.7% | 7.6% |
| likelier than its own choice would be | +0.31 | -0.14 |

That's a big gap for something Deckard is completely blind to. A plausibility check agrees: "The quick brown fox" surprises the model little (-1.94 per word), and word salad a lot (-7.54), as it should be. The real tests of questions A and B come next.

### Question B: the old bots are caught!

Limit: 1% of the random accounts of July 2022 ([output](results/surprise_old.txt)).

| | Accounts | Surprise only |
|---|:---:|:---:|
| Real GPT-2 bots that taught nothing | 51 | **98.0%** |
| My own GPT-2 bots | 20 | **100%** |
| Half copied, half AI | 20 | 40% |
| Same sentence | 20 | 25% |
| Real Markov bots, and all other old kinds | 62 and 120 | 0% |

Deckard: 0 of 108. One number alone, "likelier than its own choice", separates the GPT-2 bots of the exam from people with an AUC of 0.999. I expected over 70% and about half of my own ones.

**The other two columns of the output are not to be trusted.** "Habits only" gets 100% of the real GPT-2 bots, but 0% of mine. All real ones write in one single subreddit, and that's most likely what the trees learned. This is shortcut learning! With "both" they take it too. So only the text alone counts.

**Does it leave people of 2025 alone?** ([output](results/old_judge_2025.txt)) It flags 0.94% of the random accounts in August and 1.25% in September, as strict as in 2022. But only 0.90 and 0.57% of the banned ones, so for modern bots it has no sensitivity. **A judge for the years of GPT-2, not for today.** And the test is a friendly one: I ask GPT-2 about texts of GPT-2. Generalisation to other models of that time is not tested.

The last line of the output says `nan`, because 19 accounts have too little text for a number. Without them the AUCs are fine.

**Question A so far:** August 0.0, September +0.8 points. October to December are running.

**All 62 Markov bots** (section 16, [output](results/simulator_bots.txt)): detector now 64.5% (17.7% more are SUSPECT), Deckard 0%. With only 8 of them it was 50%.

**The other two shuffles of the chameleon test** (section 18): +0.08 (-0.09 to +0.23) and +0.10 (-0.06 to +0.27). So nonsense gives between -0.19 and +0.10, and the real clue +0.19. The effect is hardly above the noise, so it's not used.

### Question A: nothing for the bots of 2025

[Output](results/surprise_2025.txt), found beside Deckard at 3% of the random accounts: August +0.0, September +0.8, October -0.4, November -0.8, December -0.3. **Mean -0.16 points (-0.49 to +0.17).** I expected 1 to 2. Only one month gains, so the criterion is not met and the clue is not used for modern bots. It stays what it is: a very good judge for GPT-2 bots.

### The detector of now and the GPT-2 judge as a team

What if both look at an account from the old times, and one BOT is enough? 970 random accounts of July 2022 that both judged and that taught nothing ([output](results/old_team.txt)): the detector of now flags 2.7%, the GPT-2 judge 0.8%, **at least one of them 3.4%.** Of the old bots, that team gets 86% of the ones of 2014 (hand rules alone, section 14), at least 64.5% of the 62 Markov bots, and 98% of the 51 GPT-2 bots of the exam. So the hole of the old times is mostly closed. The Markov bots are the weakest spot left.

---

<sub>← [Reading Instead of Counting](22_Text_Network.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [The Work Plan](24_Work_Plan.md) →</sub>
