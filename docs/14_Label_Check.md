# Label Check: Can a Person See the Bots?

<samp>I tried to spot them myself, and I couldn't</samp>

Many labels in this project were not made by a person. They were made by a language model, **Claude Opus 5.6**, which read comments with the names hidden. So an AI decides who is a bot, and somebody should check that. Then I did something else too, I sat down and tried to spot the bots myself, just by reading. The weak ones I could see, the good ones not at all.

**Status:** the first list of 50 accounts was prepared on 2026-12-24, and no person has labelled it yet. The second check is done. The survey for other people is ready, its lists are sealed.

> **Abstract.** The reliability of the labels is examined. In a blinded reading test a human rater, the author, recognised 5 of 10 language-model bots from the laboratory; all of these were produced by weaker models, and none by the stronger ones. The same rater called 5 of 10 recently created banned accounts a bot, but 0 of 22 old ones, which suggests that the two groups differ in kind. A survey with independent readers, whose evaluation rules were fixed in advance, is prepared but not yet conducted.

## How it works

1. Make the page: `python scripts/own_labels.py FOLDER sheet` (FOLDER is made by `scripts/build_june.py`).
2. Open `data/external/label_check.html` in a browser. It shows 50 accounts in random order, eight random comments each, without names.
3. Pick **Bot**, **Person** or **Cannot tell** for each, and press Save. You get `my_labels.csv`.
4. **Only then** open `data/label_check_answers.csv` with the model's labels.
5. Report how often the two agree, and Cohen's kappa, which corrects for agreeing by luck.

## What is in it

| Model's label | Accounts |
|---|:---:|
| Bot | 20 |
| Looks like a person | 25 |
| Unclear | 5 |

- **Selection.** They come from the 304 labelled accounts in `data/review_*.csv` that have 20 or more comments. These are the **hard cases**, picked because they post fast or hardly sleep, so expect less agreement than on ordinary accounts.
- **Availability.** The page itself isn't in the repository, because it quotes real people. The accounts are identified by hash, so anyone with the public archive can rebuild it.
- **A limitation.** The model sometimes saw five comments, sometimes more with the replies around them. The page shows eight, so the two raters did not receive identical information.
- **For a paper,** two or more people should label them.

---

## The second check: are the old "bots" bots at all? (prepared 2026-12-28)

In July 2022 I found that the old banned accounts Deckard misses still write like the same person as three years ago (docs/22, section 38). So maybe they're real people. The ban list can't tell me: BotBouncer hunts only bots, but it gives **no reason** for a single account, and part of its verdicts are automatic. Of the reports I have, 260,155 are marked banned and only 238 organic or declined. The authors themselves say a ban is no proof (docs/13).

So I read them myself. `python scripts/old_accounts_page.py FOLDER next_1 2022-07` makes `data/external/old_accounts.html`:

| Group (hidden while reading) | Accounts |
|---|:---:|
| Banned, missed by Deckard | 14 |
| Banned, found by Deckard | 8 |
| Random people | 10 |

All 32 were already writing in July 2022, and all are from half B. Each one shows up to 6 comments of 2022, 9 of 2025 and 6 titles of its posts, in random order and without names. There's a fourth answer this time, **"Person who advertises or spams"**, because that's exactly the kind I suspect. Accounts with more than 20% over 18 posts were left out, so this check says nothing about those. Page and answers stay on my laptop.

**How big is the problem at most?** Of 17,896 banned accounts of half B, 8,221 are missed in every month. 792 of those were writing in July 2022 already, so that's **4% of all banned and 10% of the missed ones**. There can be more of this kind that just weren't active enough in that one month.

**What I expect, written before:** at least 9 of the 14 missed ones look like persons to me, spammers included, and at most 3 of the 8 found ones.

**What I do with it:** 14 accounts can't clean a list. If most of them are people, the next step is a bigger sample, and every result gets a second number without this group. The labels for training only change after that, and only by a rule that's written down first.

### I've read them all: not one looks like a bot to me (2026-12-29)

| Group (I didn't know it while reading) | Accounts | Bot | Person | Person who advertises or spams | Cannot tell |
|---|:---:|:---:|:---:|:---:|:---:|
| Banned, missed by Deckard | 14 | **0** | 12 | 0 | 2 |
| Banned, **found** by Deckard | 8 | **0** | 7 | 1 | 0 |
| Random people | 10 | 0 | 9 | 0 | 1 |

Woah. I expected at least 9 persons among the 14 missed ones, and it's 12. But I also expected at most 3 persons among the 8 that Deckard *found*, and it's all 8! I called nobody a bot at all, in the whole pile of 32.

**So two explanations are possible, and this check alone cannot discriminate between them:**

1. **They really are people.** Then the ban list is wrong about many old accounts, and Deckard, who learned from that list, repeats some of its mistakes. With 0 of 22 banned accounts, chance alone would allow at most about 15% bots among accounts of this kind.
2. **I can't see modern bots just by reading.** That wouldn't be a shame, studies say that people are bad at this (docs/11). Then "looks like a person" proves nothing.

**The mistake was in the check, not in the reading:** the design lacked a positive control, so there was no account in the pile that is *surely* a bot. Without that nobody knows how good my eyes are. I should have thought of it before.

### The control (prepared 2026-12-29)

`python scripts/control_page.py FOLDER next_1 2025-07` makes `data/external/control.html` with 30 accounts, 9 comments each, no names and no dates:

- **10 lab bots,** written by Claude, Ministral and both Qwens. These are surely bots, and none of the "bought" ones, because those begin with a real person.
- **10 banned accounts,** under a year old and reported in the same month. That's the kind which nearly everybody calls a bot.
- **10 random people** who were never reported.

**How it will be read, fixed before:** if I spot at least 7 of the 10 lab bots, my eyes are good enough and the first check counts: the old banned accounts are mostly people. If I spot 3 or fewer, reading can't decide it. In between it stays open. The 10 young banned ones then show how much of the ban list I believe.

**What I expect, written before:** 4 or 5 of the 10 lab bots get spotted.

### The control: I spot half of the sure bots (2026-12-29)

| Group (hidden while reading) | Accounts | Bot | Person | Cannot tell |
|---|:---:|:---:|:---:|:---:|
| **Lab bots, surely bots** | 10 | **5** | 5 | 0 |
| Young banned accounts, reported in the same month | 10 | **5** | 4 | 1 |
| Random people | 10 | 2 | 7 | 1 |

**5 of 10. By the rule I fixed beforehand that's exactly in the middle, so the question stays open.** My guess of 4 or 5 was right. But the details fascinate me:

| Written by | Spotted |
|---|:---:|
| Ministral 3 3B | 3 of 3 |
| Qwen 2.5 1.5B | 2 of 2 |
| **Qwen 3.5 4B** | **0 of 2** |
| **Claude Opus 5.6** | **0 of 3** |

My eyes see the weak AIs, all of them, and the good ones not at all. The ranking is the same as in the detector as it is now (24, 24, 13 and 13 of 40, docs/15, section 20)! Only that Deckard finds every kind of these four much more often than I do.

> **A good modern bot can't be recognised by reading nine comments.** Not by me anyway.

And I called 2 of 10 random accounts a bot who were never reported.

**What it says about the old accounts** ([output](results/without_doubtful.txt)), looked at afterwards, so it's a strong hint and no proof:

- **The difference is unlikely to be chance.** With the same eyes I called 5 of 10 young banned accounts a bot, and 0 of 22 old ones. By chance that happens about once in 800 times. **The old banned accounts are clearly another kind than the young ones.**
- **An upper bound.** If I see half of all bots, then at most 25% of those old ones are bots. If my eyes are worse than that, at most 53%.
- **One alternative explanation remains:** if all of them were run by an AI as good as Claude, I wouldn't see any. But then the change since 2022 should show in the style, and it doesn't (docs/22, section 38). Two independent methods lead to the same conclusion.

**What I do with it, and what I don't:**

- **The labels stay as they are,** and nothing gets thrown out of the training. It wouldn't help Argus anyway (docs/22, section 39).
- **The old banned accounts that already wrote in July 2022 are called "doubtful" from now on, and every result gets a second number without them.** Deckard, frozen limits:

| Month | All banned | Without the doubtful ones | Only the doubtful ones |
|---|:---:|:---:|:---:|
| July | 33.7% | 36.7% | 7.3% of 785 |
| August | 43.6% | 47.0% | 7.9% of 353 |
| September | 45.8% | 50.0% | 7.1% of 394 |
| October | 54.8% | 57.4% | 12.8% of 234 |
| November | 58.7% | 61.0% | 10.9% of 183 |
| December | 62.8% | 64.8% | 12.5% of 152 |

So it's 2 to 4 points, no revolution. Both numbers will always be reported side by side, since the exclusion of difficult cases inflates the apparent performance of any detector.

**Limitation:** one reader, 62 accounts. For a paper others have to read them too.

### This is the scary part (2026-12-29)

I want this written down properly, because for me it's one of the most important things in the whole project.

I *knew* that there were bots in the pile. I had time. I had nine comments of each account side by side, much more than anybody ever looks at. These ten were bots for sure, and this is what I said:

| Written by | What the bot was told to play | My answer | Deckard |
|---|---|---|---|
| Claude Opus 5.6 | careful operator | Person | BOT |
| Claude Opus 5.6 | hidden advert | Person | BOT |
| Claude Opus 5.6 | hidden advert | Person | BOT |
| Ministral 3 3B | grumpy expert | **Bot** | BOT |
| Ministral 3 3B | hidden advert | **Bot** | BOT |
| Ministral 3 3B | same operator | **Bot** | BOT |
| Qwen 2.5 1.5B | careful operator | **Bot** | BOT |
| Qwen 2.5 1.5B | grumpy expert | **Bot** | BOT |
| Qwen 3.5 4B | hidden advert | Person | BOT |
| Qwen 3.5 4B | hidden advert | Person | not BOT |

**I didn't catch a single one of the good ones.** Not one of the three by Claude, not one of the two by Qwen 3.5. And Qwen 3.5 is free and runs on my own laptop! Now think of a normal evening on Reddit: somebody scrolls, reads *one* comment, and doesn't even wonder whether it's a bot. That person has no chance at all.

So what does it mean?

- **"I would notice" isn't true.** I tried, and I didn't.
- **Selection bias in every list.** What people report is what people are able to see.
- **Asking people "is this a bot?" can't measure how many there are.** Reports, ban lists and gut feeling mostly catch the weak ones. The good ones are missing in every list, in mine too.
- **It goes wrong the other way as well:** I called 2 of 10 random accounts bots that nobody ever reported.
- **A program sees what I can't.** It doesn't read better than I do. Its advantage is statistical: it compares hundreds of comments with thousands of other accounts, and no human can do that.

**Limitation:** one reader, ten bots, nine comments each. It's a small test, and a bigger one with more readers would be worth doing.

---

## The survey: can other people see the bots? (rules fixed on 2026-12-29, before the first answer)

My ten bots and one reader (me!) aren't proof of anything. So now others get to try, and I'm really curious. Everything below was written down before anybody answered, so I can't bend the rules afterwards to like the result better.

**What a reader gets** (`scripts/survey.py`, everything stays on my laptop, I hand it over in person):

- One of three lists, A, B or C. Each has 10 sure bots, and 8, 10 or 12 people. The page only says that the number of bots is a secret and different in every list.
- 10 comments per account, with the subreddit. An account is only an ID that I made up. No name, date or time, and names of other users are hidden too. No comment is cut off: longer ones than 600 characters are left out, for bots and people alike.
- Four answers: surely a bot, probably a bot, probably a person, surely a person. Plus: how often do you read Reddit, and how many do you think you got right?

**The 30 bots:** round 6 of my bot lab, which Deckard has never been trained on. Six AIs (Claude Opus 5.6, Gemini 4 Hydrogen high, Gemini Helium high, Ministral 3 3B, Qwen 2.5 1.5B, Qwen 3.5 4B), and each plays five kinds once: same operator, grumpy expert, very short at home, careful operator, hidden advert. No bought accounts, because those begin with a real person. Every list has two bots of each kind and one or two of each AI, and in one list no two bots write in the same places. Two lab accounts were left out, 28 and 32, because their places (caste politics, sex tourism) are nothing for friends.

**The 30 people:** random accounts of November and December 2025, English, on no ban list, not mostly over 18 and nothing at all in places with an adult name, at least 40 usable comments, never used for teaching (half B). And they have to be there **already in July 2022**, before ChatGPT. That makes them as surely human as I can get without knowing them. A sold account could still hide among them. 265 accounts fit, and a fixed random order (SHA-256 of "survey" and the name) picks them, not me.

**Deckard's side has to be fair:**

- He gets exactly the same 10 comments of every account, with the same hidden names, and nothing else.
- The main comparison is **without times and places**, because readers see no times. Readers do see the subreddit, so here he even knows less than they do. The version with times is reported beside it.
- His scores were computed before the first answer, and only the fingerprint of the file is shown, so that nobody knows his result too early.
- 10 comments is the least he can work with, he normally reads a whole month. The other 235 people of the 265 who aren't in a list are his yardstick for how strict he is.

**How the result will be read:**

1. A list counts if at least 90% of it is answered. With **under 20 readers there's no conclusion**, only a look. My own lists are marked "pilot" and never counted, because I know the plan and have seen bots like these before.
2. The main number is the AUC: how often a bot gets a higher mark than a person. 0.5 is pure guessing, 1.0 is perfect. It's compared between each reader and Deckard on the same list.
3. "Deckard sees these bots better than my readers" may only be written if the whole 95% interval of the difference is above zero (2,000 draws of other readers and other accounts). If it isn't, it's written that it's not shown.
4. It never says "better than humans" in general. It's *these* readers, *these* bots, 10 comments.
5. Also reported: bots found and people wrongly called a bot, Deckard at the same strictness and at his frozen limit, each AI and each kind apart, and what people thought of their own result.
6. No account gets taken out afterwards.

**What I expect:** readers around 0.60 to 0.65, with most of the bots by the two weak models found (Ministral 3 and Qwen 2.5), under a third of the bots by Claude and Gemini, and about every fifth person called a bot. Deckard around 0.85 on the same comments.

**A weak spot I know of:** people who have been there since 2022 may be easier to recognise as human for Deckard than new accounts. So this result says nothing about his false alarms on newcomers.

**Who did this before me?**

- [Radivojevic et al. (2024)](https://arxiv.org/abs/2409.06653) asked 1,095 people to spot the bots among short replies, written by GPT-4, Claude 2 and Llama 2 Chat. They were right **only 42% of the time**, and 49% of the bots passed as people. That's worse than throwing a coin! But they judged single posts of a discussion, not whole accounts.
- [Qiao et al. (2024), BotSim](https://arxiv.org/abs/2412.13420) gave 200 samples (half bots, made with GPT-4o-mini) to three graduate students who know the field. Even they had "considerable difficulties". The exact numbers are only in a picture (Figure 4), so I don't quote any.
- What I add: 10 comments of one account side by side, how sure the reader is, free models from a laptop next to big ones, and a detector on exactly the same comments. I found no study that has all of that, after a short search on 2026-12-29, so there may well be one.

**Changed on the same day, before anybody had a list or an answer existed:** the first version had 12 comments of up to 1,000 characters. That made list A 10,700 words long, no friend survives that. It also had five bots by the same AI in list A, and one person who posts in an adult subreddit. Now it's 10 comments of up to 600 characters, about 6,100 to 6,400 words or half an hour per list, and the AIs are spread evenly. Deckard's judging of the first version was stopped before it was finished, and nobody saw anything of it.

**One difference I can see and leave as it is:** the bots write longer comments (median 170 characters, the people 99). That's how these bots are, and readers and Deckard can both use it.

**Sealed on 2026-12-29, before the first answer.** SHA-256 of the files on my laptop. If one of them changes, everybody can see it:

| File | SHA-256 |
|---|---|
| `deckard_do_not_look.json` | `482e068628b4e4c3f942e2fc238f67740b16f88b2e86372a104911e5e8029499` |
| `key_do_not_send.csv` | `7c43b2f39b13c3c625eefb8cf0b3e1cbf3b27f736a59c044e76323a010e846a7` |
| `comments.json` | `e31e35fcf65b006e622683bd7b3f15660d938b27731b1feb421182092796dca9` |
| `to_send/bot_or_person_A.html` | `2ec2a1e4192ddab07ac24a3db5fbe65d515f0e682193bda77dbe69b112946d37` |
| `to_send/bot_or_person_B.html` | `8ec0973d551536f4c650c23288900d43963d748dae1996838aa6c82c42245ea7` |
| `to_send/bot_or_person_C.html` | `1a682a52235fb201211565ed2fcd80e2f2b8bab4f26756f5fd991f405fe2a05a` |

Made with `scripts/survey.py make`, then `judge` (Deckard, `next_1.joblib`, 61bc2561…, writing style on the CPU). The answers go into `data/external/survey/answers`, and `scripts/survey.py read` prints the result.

---

## An idea: a second survey, only with comments from before ChatGPT (2026-12-29)

**Decided the same evening: it doesn't get made.** The real worry are old accounts that got a new owner or an AI later, and old comments say nothing about those (docs/27, section 11). The idea stays here for the record.

The sealed survey above stays exactly as it is. It answers "can people see modern bots?". But my new thought is this: a bot of 2022 can't have fooled people as well as a modern one. So for *old* accounts human eyes could be worth much more, if they only read what the account wrote in **July 2022**.

**Where the thought is right:** GPT-2 and Markov bots wrote nonsense that people notice more easily. I expect that, and controls have to show it.

**Where it needs help:**
- An old *account* isn't an old *bot*. It can be from 2015 and run by an AI since 2025. So reading 2022 only says who wrote back then. Whether it's still the same writer has to come from the style comparison (docs/22, section 38), and that one notices another writer in about 7 of 10 cases.
- Bots that copied real comments look human in 2022 too.
- So no single answer is final. Several readers per account, and sure bots and sure people hidden in the pile, show how often readers are wrong. Then the result can be corrected for it.

**How it could look:** about 40 old banned accounts that Basanos misses, 15 random people of 2022, 15 sure bots of that time (GPT-2, Markov, copiers). Ten comments each, only from July 2022, no names or dates. I can read them all myself, because I won't know which is which, and friends read parts of it.

**What it's good for:** if people see a human in 2022 and the style is still the same, the ban is probably wrong or was for something else. Then I know how much of my biggest hole (docs/27, section 10) is really a hole. It doesn't teach the detector anything, and it says nothing about accounts that weren't there in July 2022.

---

<sub>← [Datasets and References](13_Datasets_and_References.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Bot Lab](15_Bot_Lab.md) →</sub>
