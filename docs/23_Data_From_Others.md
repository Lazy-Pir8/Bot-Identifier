# What Others Already Published, and What It's Worth Here

2026-12-27. Scripts: `scripts/outside_words.py`, `scripts/outside_bots.py`. Raw output: [outside_words.txt](results/text_net/outside_words.txt). Sources and licenses: [docs/13](13_Datasets_and_References.md), section 2.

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
2. **Moltbook could go into the training,** as examples of many different AIs. Whether that helps against an AI it has never met can be tested the same way as in docs/22, section 11.
3. **The word lists and AIGTBench stay out.**

