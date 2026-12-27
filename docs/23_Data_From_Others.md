# What Others Already Published, and What It's Worth Here

2026-12-27. Scripts: `scripts/outside_words.py`, `scripts/outside_bots.py`, `scripts/many_ais.py`, `scripts/many_trees.py`, `scripts/steady_or_sudden.py`, `scripts/unseen_month.py`, `scripts/ready_detector.py`, `scripts/ready_habit.py`. Raw output: [outside_words.txt](results/text_net/outside_words.txt). Sources and licenses: [docs/13](13_Datasets_and_References.md), section 2.

Every AI has its own way of talking, and my bot lab only knows Claude and Gemini (docs/22, section 11). So why not take what others have already collected, instead of making everything myself? I searched for lists of typical AI words, for AI-written Reddit texts, and for real AI accounts. **Everything gets tested before I trust it.**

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
|---|---|---|---|
| slop-score | 0.477 | 2.7% | 2 |
| antislop | 0.479 | 5.1% | 13 |

0.5 would be pure guessing. The reason is easy to see once you open the lists: "Elara", "gaze", "whispered", "voice barely whisper". They were made from AI **stories and essays**. On Reddit nobody writes like that, not even a bot.

## 3. AI Reddit texts by five models: great at home, bad here

The same kind of model as my phrase book, but trained on 53,949 Reddit texts of AIGTBench, all cut to 300 characters so that the length can't give the answer.

| | AUC |
|---|---|
| Other texts of AIGTBench | **0.975** |
| My accounts of December, half B | **0.606** |

At 3% of random accounts it finds 7.6% of the banned ones, and 1 of the 120 lab bots of round 4. My own phrase book finds 66.4% in December (docs/22, section 4, all accounts of half B).

**That's a lesson about other people's numbers too:** 97.5% sounds like the problem is solved. But the model mostly learned what these five AIs do with that one prompt. A different AI with a different job, and nearly everything is gone.

A new paper says the same about the whole field (Li, Kang and De Bie 2026, <https://arxiv.org/html/2612.16595>): in many bot datasets, people and bots were collected in different ways, and a detector then learns the way of collecting. In my months, banned and random accounts come out of the same stream of Reddit. That was a good decision.

## 4. Real AI accounts, made by others

This is the test I'm most curious about, because I had nothing to do with these bots, and the 33 of the CMV experiment really fooled people on Reddit. Both sets lack exact times or places, so everything about time, place and age counts as unknown, for the real people in the comparison too.

**Judged by** the trees with all habits that work without time and place, trained on half A and round 1 of my bot lab, and by the phrase book, trained on half A and rounds 1 to 3 ([output](results/text_net/outside_bots.txt)). The limit is 3% of random accounts of half B whose comments are about as long.

| Flagged | Accounts | Habits (trees) | Phrase book |
|---|---|---|---|
| **CMV experiment, AI accounts on the real Reddit** | 23 | **20 (87%)** | 2 (9%) |
| **Real people who debate in the same kind of places** | 134 | **1 (0.7%)** | 2 (1.5%) |
| Moltbook, AI agents | 1,000 | 65% | 54% |

**Wow.** These 23 accounts wrote on r/changemyview for four months, and its people argued with them without knowing. My trees never saw them, don't know what AI wrote them, and don't even get their times. And still they catch 20 of 23.

**Is it just the place, or the long arguments?** That was my first worry, because I've been happy too early before. So I took 134 real people (random accounts of half B, and the people of BotSim-24 and BotBouncer 2026) and looked only at their comments on r/changemyview, r/AskHistorians, r/PoliticalDiscussion and 12 similar places. One of them is flagged. So no.

**Habits against words, once more:** the phrase book finds only 2 of these 23. It's the same picture as with the unknown Claude bots (docs/22, section 11), but this time with bots made by strangers. Words belong to one AI and one job. Habits carry over.

**Moltbook** is harder to read. Its agents talk about being agents, which nobody does on Reddit, and people may steer some of them. By length of the comments, the trees find 12% (under 40 characters), 58%, 81% and 57% (over 400).

**What to be careful about**

- 23 accounts are few. The 95% interval for 87% goes from 68% to 95%. Ten more of the 33 had too few comments to judge.
- Only 180 random accounts write comments this long, so the 3% limit there rests on about five people. The 134 debaters are the better check.
- It's the trees without time and place, not the frozen detector as it runs in the extension.
- One lab, one kind of bot: long, polite, persuasive arguments. It says nothing about "lol same".

## 5. What happens with it

1. **Never train on the CMV accounts.** They stay a test for every later version.
2. **Moltbook stays out of the training.** I tried it, and it doesn't help (section 6).
3. **The word lists and AIGTBench stay out.**

## 6. Do thousands of AI agents help against an unknown AI? No

My hope: with 3,000 agents from Moltbook in the training, the trees would learn what AIs have in common, and an AI they never met would be easier to catch. Agents that mostly repeat themselves are left out (Moltbook has real spam too). What Moltbook can't tell (time, place, age) is borrowed from random accounts of half A.

One family is completely missing from the training and plays the unknown AI. Rounds 2 and 3 choose the weight, round 4 confirms it ([output](results/text_net/many_ais.txt)).

| Weight of an agent | Claude never met: rounds 2+3 (80) | round 4 (40) | Gemini never met: rounds 2+3 (160) | round 4 (80) | Banned found in December, nobody left out |
|---|---|---|---|---|---|
| **0 (without Moltbook)** | 47 | 13 | 127 | 57 | 58.0% |
| 0.3 | 43 | 15 | 131 | 59 | 58.4% |
| 1 | 47 | 16 | 129 | 60 | 59.0% |
| 3 | 45 | 14 | 128 | 60 | 58.1% |

A few more here, a few fewer there. That's chance. **A guess why:** the agents talk about being agents, in long and enthusiastic comments. A bot on Reddit is told to look like a person, and that's a different job.

This is only about the trees. I didn't try Moltbook in the phrase book, which learns words, and these are the wrong words.

## 7. How much of a result is luck?

The table above jumps around by a point, so I wanted to know how much of that means nothing. I trained the same trees 8 times. Same data, same settings, only the random number at the start is different ([output](results/text_net/many_trees.txt)).

| | Banned found, mean of three months | Round 4, of 120 |
|---|---|---|
| Single models | **54.4% to 56.3%**, mean 55.5% | 84 to 89 |
| Average of all 8 | 55.6% | 87 |

- **The average isn't surely better** (95% interval of the difference: -0.4 to +1.0 points). It only makes the result steadier.
- **The lesson for me:** nearly 2 points between two runs can be pure luck. A gain of one point from a single run proves nothing. The gains in docs/22 stand better than that: the text network was trained twice (+1.5 and +1.9%), each time with an interval above zero, and the phrase book brings +3.2%. But all of them were measured against the same single set of trees, so the luck of the trees isn't in those intervals.
- **From now on** I compare versions over several runs before I believe a small gain.

## 8. Too steady or too sudden: a real signal that my trees already know

My sudden change test (docs/15, section 15) asks whether somebody suddenly writes like another person. A paper from March 2026 (arXiv 2603.03128) goes further: **people change a little all the time, bots change almost never or a lot.** On Twitter it reached F1 0.86 with only that.

So I built it for Reddit (`scripts/steady_or_sudden.py`, [output](results/text_net/steady_or_sudden.txt)). Every comment becomes a few signs (post or reply, pause, length, emoji, small start and so on). The history is cut into sets of 4, and each set is compared with the one before and with everything before.

**The idea holds on Reddit.** Neighbouring sets that are nearly the same (lowest of 10 steps), half B:

| | Banned | Random |
|---|---|---|
| What is done | **42%** | 20% |
| How it looks | **28%** | 10% |

(The other half of the idea, "a lot of change", doesn't show in these averages.)

**But the trees gain nothing.** Six runs each, because of section 7:

| | Banned found, mean of three months | Round 4, of 120 | Bought in round 4, of 36 |
|---|---|---|---|
| 65 habits | 55.7% | 86.8 | 11.0 |
| **65 habits and the 40 new ones** | 55.5% | 87.0 | 11.8 |
| Only the 40 new ones (one run) | 21.8% | 64 | 10 |

The habits I have already measure how much an account varies, in length, hours, gaps and so on. This is the same thing in other clothes, so it stays out.

**What I take from sections 6 to 8:** three different ideas, and none moves the trees. It looks like they've squeezed out nearly everything that the counted habits of one single account can tell. What did help was information of a new kind: words (docs/22), accounts together (batches, docs/18) and new bots in the training. That's where I should dig.

## 9. Do the ideas for the next detector hold on an unseen month?

The phrase book and the two judges (docs/22) were only tested on half B of the months they learned from. September is a month they've never seen. Everything learned from October to December and rounds 1 to 3 of the bot lab, and the limits come from there too (`scripts/unseen_month.py`, [output](results/2025-09/unseen_month.txt)). Three runs each, without account age. Banned found, and random flagged after the slash:

| | October | November | December | **September, unseen** | Runs, September |
|---|---|---|---|---|---|
| Habits alone | 50.8 / 3.5% | 54.7 / 2.9% | 59.5 / 3.2% | **39.5 / 3.4%** | 39.4 to 39.6% |
| Phrase book inside | 54.1 / 3.2% | 57.8 / 3.0% | 62.8 / 3.0% | **41.4 / 3.6%** | 40.9 to 42.3% |
| Two judges | 53.0 / 3.3% | 57.1 / 2.9% | 62.5 / 2.9% | **40.4 / 3.3%** | 40.0 to 41.0% |

- **The limits carry over.** 3% were planned, 3.3 to 3.6% came out. Good, because that's what decides how many real people get flagged.
- **The phrase book still helps, but less:** about 2 points instead of 3. With limits from September itself it's 2.4.
- **The two judges cost a point here** against the phrase book alone. Their strength is the unknown AI (docs/22, section 11), and banned accounts can't show that.
- **September is harder than it should be** (docs/18, section 24), for all three alike. August will be the fair comparison.

## 10. A ready-made detector by other researchers

Trokhymovych et al. (2026) published their trained model: a multilingual BERT that has read Reddit and Telegram texts by real people, and copies of those people written by two AIs (Gemma 3n and Qwen3). The license allows me to use it (Apache 2.0). So why not ask it about my accounts?

**Alone** (`scripts/ready_detector.py`, [output](results/text_net/ready_detector.txt)): mean of the newest 30 comments, 600 banned and 600 random accounts of December, half B. It has never seen any of my data.

| Over the limit of 3% of random accounts | |
|---|---|
| Banned accounts | 26% (AUC 0.755) |
| **AI accounts of the CMV experiment** | **21 of 23** |
| Real people who debate (section 4) | 6 of 134 |
| Gemini Helium, rounds 3 and 4 | 96% and 89% |
| Gemini 4 Hydrogen, rounds 3 and 4 | 75% and 79% |
| Claude, rounds 3 and 4 | 11% and 36% |

That's impressive for a stranger! Two completely different detectors now agree on the CMV accounts. It's weak where the text is short (AUC 0.68 under 40 characters, 0.85 over 150), and Claude mostly gets past it.

**Inside my trees** (`scripts/ready_habit.py`, [output](results/text_net/ready_habit.txt)): four new habits from its scores, three runs each, 14,537 accounts to learn from.

| | Known months | September, unseen, equally strict | Round 4: Claude | Gemini |
|---|---|---|---|---|
| Habits | 51.6% | 35.7% (34.7 to 36.3) | 33.0 of 40 | 68.7 of 80 |
| **With the ready detector** | 51.6% | 35.7% (33.2 to 37.5) | 32.0 of 40 | 68.7 of 80 |

**No gain.** Without Claude in the training it looks a little better in September (33.9 to 35.9%), but the runs overlap. My habits find the same accounts. A small letdown, but also good news: the 65 simple habits hold up next to a large language model that had far more to learn from.

**It stays useful as a second opinion,** because it knows nothing about my data and can't share my mistakes.
