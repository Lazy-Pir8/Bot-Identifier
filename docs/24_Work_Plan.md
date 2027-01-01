# The Work Plan: How This Gets Better

<samp>how one round of work goes</samp>

> **Done on 2027-01-01.** The detector part of this plan is finished: Rhadamanthys is my best one, and sixteen ideas in a row brought nothing new (docs/27, sections 16 to 18). The crowd is measured (docs/10, sections 10 to 12). Still to come from this page: the survey (point 19), the extension that only gives hints (point 21), and the big run over all months (point 15). Nothing starts by itself any more, the last log entry is at the end.

Written on 2026-12-27, from everything tried so far. This is the page to follow while Claude Code works alone for a few days. [STATUS](STATUS.md) says where things stand right now, this page says **how to work, what helped, what didn't, and what to try next.** It gets updated after every round.

**The goal:** find as many bots as possible on months nobody has looked at, flag few real people, and in the end give an open, honest number of how many bots are on Reddit.

**Research comes first, the extension second.** I decided this on 2026-12-28. The best detector may be as large and slow as it needs to be, as long as it runs on my laptop over data I already have. The browser extension is still the nicest way to look at an account live, and it will come, maybe with a smaller version. But no idea gets dropped or made smaller just because the extension has to be light. It's fine if the extension is a bit less accurate than the best model.

**Every way stays open.** Maybe the best one in the end needs no neural network, or no learned model at all, but a simple rule or a completely different way of looking at it. So simple ideas get the same fair test as large models, and what works best wins.

**The next detector becomes the main one** as soon as it has passed the test on August (docs/22, sections 14 and 15).

**What I want to hear about:** only major news. A clear gain on an unseen month, a new kind of bot nobody has described, a serious mistake, or a decision only I can make. Then I get a notification on the desktop. The rest goes into the docs.

> **Abstract.** This document specifies the experimental protocol: the stages of one development cycle, the conditions of a fair test, and a register of successful, unsuccessful and open ideas. The part concerning the detector was completed on 2027-01-01.

<details>
<summary><b>Contents</b></summary>

- [1. One round of the loop](#1-one-round-of-the-loop)
- [2. The rules of a fair test](#2-the-rules-of-a-fair-test)
- [3. What helped, by size](#3-what-helped-by-size)
- [4. What didn't help, so nobody tries it twice](#4-what-didnt-help-so-nobody-tries-it-twice)
- [5. Ideas still open, best first](#5-ideas-still-open-best-first)
- [6. Limits that stay](#6-limits-that-stay)
- [7. Log of the rounds](#7-log-of-the-rounds)

</details>

---

## 1. One round of the loop

The sequence is mandatory, no step gets skipped. If one isn't possible (no internet, no battery), that gets written down and made up for later.

| Step | What to do | Done when |
|---|---|---|
| **1. Data** | Look at the download, both disks and the battery. New month: first `scripts/bouncer_list.py MONTH`, then `scripts/read_months.sh` | The log moves on, or the month is complete |
| **2. Search first** | Has somebody already published data, a list, a model or a paper on this idea? Several searches, not one. Check license, size and how the labels were made | Source in docs/13, or a note that nothing was found |
| **3. Think** | Pick at least one idea from section 5, or a new one. Write down what I expect **before** the test | The idea and the expectation are in a doc |
| **4. Look at the misses** | Which bots got through, which people were flagged? Read them, group them, look for what they share | The next idea comes from there |
| **5. New bots** | A round with Claude **and** Gemini (Hydrogen and Helium), aimed at what gets through. Two kinds stay out of training forever | Design in docs/15 before the first bot exists, result after |
| **6. Train** | Half A of the months, plus all lab bots that are allowed | - |
| **7. Test** | The rules of section 2 | A table with banned found **and** random flagged |
| **8. Upgrade** | Only what holds on an unseen month goes into the detector. Then it's frozen, with its fingerprints written down | Tests pass, old and new version compared on the same accounts |
| **9. Record** | The doc of the topic, the diary (docs/08), raw output in `docs/results/`, sources in docs/13, STATUS, and this page. Failures too. **Every new experiment gets a table with its exact settings,** in the same commit as its result; shared settings go to docs/26 | Every report can name file and section, and somebody else could repeat it |
| **10. Push** | `pytest -q`, `check_before_push.py`, no names, no private texts, no paths of my laptop. Then `main` | GitHub is up to date |

---

## 2. The rules of a fair test

Most of these I learned the hard way, each one corresponds to a mistake that is documented somewhere in these pages.

1. **Half A teaches, half B tests.** An account always belongs to the same half, in every month.
2. **One month stays untouched** until a frozen version has been tested on it. That number is the honest one. Known months look 10 to 25 points better (docs/18, section 23).
3. **First the ban list of the month, then its comments.** Otherwise the test has only bots that nobody noticed (docs/18, section 24).
4. **At least three runs** with other random numbers. Luck alone is up to 2 points (docs/23, section 7).
5. **Always both numbers:** banned accounts found and random accounts flagged. Compare two versions only when they are equally strict.
6. **Short writers, other languages, new accounts and busy people are looked at separately.** They get flagged more easily, and that's unfair to them.
7. **Compare half A and half B before training.** If a signal looks much stronger in half A, something is leaking (docs/18, section 25: accounts were meeting themselves).
8. **Take out the largest bot factory once** and look again. A single place can make the whole result.
9. **The test sets that never train:** the 33 CMV accounts, "entertainer", "knows its enemy", "careful, one hobby", "knows the judge", "avoids the words", "messy person", "copies a person", "told what gave it away", "bought, slowly somebody else", "grumpy expert".
10. **Don't choose with the exam.** Settings are chosen on half A or older rounds, and the last month or round only confirms them.
11. **Banned doesn't always mean bot, and random doesn't always mean human.** Both groups hold some of the other. So 100% isn't possible, and isn't the goal.
12. **Test lab bots only next to real people cut the same way** (docs/22, section 13). A lab history looks special by itself.

---

## 3. What helped, by size

| What | Gain | Where |
|---|---|---|
| **Written by the same hand:** how close the style of an account is to known bots | **6 points on an unseen month** (35.7 to 41.9%), 3 in known ones. Not in the detector yet | docs/23, section 12 |
| **A partner:** another account that writes alike and was made in the same hour | 1.7 points more on unseen September and 1.4 on August, for 0.17 more random accounts flagged, no labels needed. Confirmed | docs/23, section 13 |
| **Everything that held up, together** (twins, same hand, phrase book, two judges) | unseen September 35.7 to about 40%, bought accounts 13 to 25 of 36, busy real people flagged 20.5 to about 6%. The candidate for the next detector | docs/22, section 14 |
| Learned model instead of hand rules only | the biggest step: from 8.9% to about half of the banned accounts | docs/17 |
| More months in the training | old version 35%, new version 45% on unseen September (batches, account age and new limits are in that too) | docs/18, sections 21 to 23 |
| **My own bots of several rounds in the training** | round 4 of the lab: 70 to 93 of 120 | docs/22, section 10 |
| **Phrase book inside the trees** | about 3 points in known months, 2 in an unseen one | docs/22, section 8; docs/23, section 9 |
| **Real people cut like my lab bots, as counterexamples** | busy real people flagged three times less (20.9 to 6.6%), nearly no bots lost | docs/22, section 13 |
| Two judges: habits alone, or habits with the phrase book | a safety net against an AI it never met | docs/22, section 11 |
| Batches: accounts made in the same hour that behave alike | finds accounts with hardly any text | docs/18, sections 14 to 18 |
| Sudden change of style | a good hint for bought accounts, too many mistakes alone | docs/15, section 15 |
| **Habits carry over to strangers** | 20 of 23 AI accounts of the CMV experiment, 1 of 134 real debaters | docs/23, section 4 |

**What they have in common:** each contributed a new *kind* of information, or new examples. None was only a cleverer way to count the same thing.

---

## 4. What didn't help, so nobody tries it twice

| What | Why not | Where |
|---|---|---|
| Published lists of AI words | made from AI stories, nobody writes like that on Reddit | docs/23, section 2 |
| A model trained on published AI texts | 0.975 at home, 0.606 on my accounts | docs/23, section 3 |
| 3,000 AI agents of Moltbook in the training | they talk about being agents, a different job | docs/23, section 6 |
| Average of many models | only steadier, not better | docs/23, section 7 |
| More counted habits of one account | the 65 habits already know it | docs/23, section 8 |
| Conversations inside the trees | same reason | docs/17, "Added later" |
| Small neural network from zero | adds nothing once the phrase book is there | docs/22 |
| Meeting known bots in threads | only in known months. **One more try on August** | docs/18, section 25 |
| The ready-made detector of Trokhymovych et al. inside the trees | strong alone (21 of 23 CMV accounts), but my habits find the same accounts | docs/23, section 10 |
| An account's habits against its own earlier months | the habits of this month already tell it | docs/18, section 26 |
| My own bots counting much more in the training | finds more of them, but partly because it learns what my lab looks like: real people cut the same way get flagged too | docs/22, section 12 |
| Sudden change as a rule of its own | flags too many real people | docs/15, section 15 |
| Own limits by account age | one limit finds the most: 41.3%, the best shares 39.8%, the same share for every age 31.5%. Only a question of fairness | docs/18, section 27 |
| An AI as judge that reads the accounts | finds the same bots as the model | docs/21 |

---

## 5. Ideas still open, best first

**New information**
1. ~~What others answer.~~ Tested on 2026-12-28: one point beside Deckard, nothing on top of the posts (docs/22, section 23).
2. **Something new about old accounts. The biggest hole there is:** accounts over two years old are 39% of all banned ones, and Deckard finds only 15 to 21% of them (docs/18, section 29). Their life in 2022 could show it (point 17). **It did (docs/22, section 38): the ones I miss write like the same person as in 2022. Next: read about 30 of them by hand, are they bots at all?** Bots over a year old are rarely found, and own limits don't help (docs/18, section 27): the trees see nothing in them. That's where bought accounts hide.
3. **Posts,** not only comments. Many bots mainly post. Learned from several months it helps in 5 of 5, 5 points in the mean (docs/22, section 22). July decides.
4. ~~The same text in different accounts.~~ Tested on 2026-12-28: nothing on top of the posts, Deckard finds 91% of those accounts already (docs/22, section 24). Left over: 92 random accounts with a partner, to be checked by hand.
5. **Accounts as groups:** same hour of creation, same order of subreddits, active at the same times.

**New models**

6. **Own bots against what is missed:** which banned accounts look like none of my lab bots? Those are the kinds I haven't built yet.
7. **Go on with the writing style of LUAR** (docs/23, sections 11 and 12): find **groups of accounts by one operator** among accounts nobody has reported, and use more known accounts than 5,000 of each kind.
8. **Learning from accounts without a label:** there are far more of them than labelled ones.
9. **An own model for hard groups:** very short writers, other languages, new accounts.

**New examples**

10. **Free local models as more bot families,** so that Claude and Gemini aren't the only ones. Begun on 2026-12-28 with Qwen 2.5 1.5B (docs/15, section 19). Next: Ministral 3 3B and Qwen 3.5 4B, quantised to 4 bits.
11. **Every round of the lab learns from the last one:** what got through becomes the next kind.

**New ways to think**

12. **How sure is a verdict?** "70 of 100 such accounts are bots" says more than BOT. Measured on 2026-12-28 (docs/22, section 26): 50 times, 11 times and 4 times more common in the three top steps. Goes into the finished detector as three words instead of one.
13. **Kinds of bots,** and not only "bot": karma farm, advertising, contact seeker, bought account, AI debater. Each may need its own judge.
14. **Ask it the other way round:** what can only a person do?
15. **Goal 2, the share of bots on Reddit:** the detector doesn't have to be perfect for it, I need to know how often it's wrong. The plan is in docs/10.
    - **The big run (my plan of 2026-12-28): once I'm happy with the detector, it goes over all the months I have,** and that answers the dead internet question. Not now, first the detector has to be good enough.
    - **What gets counted:** the random accounts of every month, about 15,000 each. The banned ones are in my data on purpose, so they can't tell how common bots are.
    - **Two shares, not one:** how many of the *accounts* are bots, and how many of the *comments and posts* come from them. A few busy bots can fill a whole page.
    - **The raw number isn't the answer.** The detector misses bots and blames real people, and both have to be calculated out, with an honest range around the result. For that I need its error rates on accounts checked by hand, because some of the "random" ones are bots nobody has caught.
    - **Before and after ChatGPT:** July 2022 beside the months of 2025, the same detector on both.
16. **Months of 2026,** before the archives close (docs/19). **January 2026 is the best next exam (found on 2026-12-29):** no model of mine has seen it, and the ban list for January and February 2026 is in the same open archive as the one for 2025, so this time there are also accounts reported in the same month. The comments come as a torrent from [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift/releases) (`2026_01`), probably about 40 GB like December (38 GB). New Volume has 16 GB free, so space is needed first. Before it's read: freeze "Argus alone", "both agree" and the goals.
17. **Random months from completely different years, like one from 2022.** My idea of 2026-12-28, after the posts worked in August and died in September. So far everything comes from August to December 2025, five months in a row. That's a bit like testing an umbrella only in one autumn. **Not now, the running work goes first (July, Argus, the local bots).** What it can bring:
    - **A cleaner check for false alarms.** ChatGPT came out in November 2022. Whoever gets flagged for "writing like an AI" in the spring of 2022 almost certainly wasn't ChatGPT. Old school bots existed, of course.
    - **Before and after,** for the dead internet question: the same detector on 2022 and on 2025. How much did the share of flagged accounts really change?
    - **Bought and sleeping accounts:** some accounts banned in 2025 were already around in 2022. Did a different person write there?
    - **Are the old bots easier?** I'd bet yes, but it isn't measured. The bots in my tests from before ChatGPT are mostly *declared* ones from public lists. The ones that copied real people's old comments wrote like real people, because it *was* real people's text. A month from 2022 gets both. **Decided on 2026-12-28: the present stays the main focus,** no separate detector for old bots, but every new version also gets checked on the old benchmark sets, so it doesn't forget them.
    - **Other waves,** so a clue has to survive more than one season.
    - **The hard part is the labels.** The ban list I use is from 2025. For an old month I'd have random accounts, but no fresh list of banned ones, so I can measure false alarms and changes there, not how many bots are found. How far back the list goes still has to be checked. And people wrote differently in 2022, so the limits may not fit.
    - **The lot has decided: 2022-07** (2026-12-28, drawn by the computer from January to October 2022, once, before looking at anything). It gets read as soon as July and the posts are done.
    - **The files are there** (checked today): comments from all of 2022 (23 to 33 GB a month) in the same archive that I already read. A good plan: draw the months by chance, for example one from 2022, one from early 2024 and one from 2026, and fix them before looking at anything.

**Decided on 2026-12-29, after I couldn't see the good bots myself (docs/14)**

18. **Measure instead of accuse. This gets serious focus now.** The goal stays the same as always: a really good detector, and an honest number for how much of Reddit is bots. A perfect detector can't exist, I know that. But for a big crowd I don't need to be right about everybody, only to know how often I'm wrong. The way there:
    1. The June exam, then the final detector gets frozen.
    2. Its false alarms on people who are surely people: July 2022 and older months, plus random accounts checked by hand.
    3. How many bots it finds, for each kind apart: noticed ones (ban list), old school ones, and my own good AI bots.
    4. The big run over the random accounts of all months (point 15), with both errors calculated out.
    5. The answer is a range and not one number, for accounts and for comments apart. Bots that no list and no lab knows can't be counted, so it's also said what is missing.
19. **The survey: can other people see the bots? REALLY IMPORTANT, not to be forgotten.** I read more lists myself, and later other people do the same: sure bots of my lab and people, mixed, "bot or not?". It has to be ready before I ask anybody:
    - Only sure bots from the lab count as bots. Several AIs, weak and good ones.
    - The detector judges exactly the same accounts and sees exactly the same comments, otherwise "better than a human" isn't fair.
    - At least 20 readers, and the rules for reading the result fixed before.
    - Every account gets only an ID that I make up. No name, no date, no time.
    - **Decided on 2026-12-29:** I give the survey to my friends myself, in person. It doesn't go on a website or on GitHub.
    - **Done on 2026-12-29: three lists are ready and sealed** (docs/14, last section). Next: I read one myself as a test run, then my friends get them.
20. **Better bots of my own, built from what real bots do:** first how they act before ChatGPT, after it, and in different corners of Reddit, then bots made after those patterns, and the detector against them. First kind: the bought account that writes little, 0 of 4 caught with Qwen 3.5 (docs/15, section 20). Everything stays local, as always.
    - **Bots of all times, not only better ones (my addition of 2026-12-29).** The lab only has modern AI bots so far. But Reddit had bots long before ChatGPT, and Deckard forgot exactly those (docs/23, section 14). So the lab gets every era:
        - **Before AI:** the same sentence everywhere, fill-in templates, answers to a keyword, copied old comments and reposted titles of other people, link spam, open helper bots.
        - **The years in between, about 2019 to 2022:** Markov chains and small early language models like GPT-2, that sound nearly right and then lose the thread.
        - **Since ChatGPT:** the kinds I have, weak and good AIs, lazy and careful operators, bought accounts.
        - **Mixed ones:** half copied and half AI, or a person who lets an AI write now and then.
    - **Different in behaviour too, not only in the text:** when they sleep, how fast they answer, where they write, posts or comments, alone or as a group.
    - The old kinds need no AI, a small program makes them. Every era gets its own number, and two kinds per round are never used for training, as always.
    - The bots of all eras also show how many of each kind I find, and I need exactly that for counting (point 18).

21. **The extension never says "this is a bot".** It gives a careful hint like "similar to known bots".

22. **When the improving stops (decided on 2026-12-29).** New clues from the comments of modern bots hardly bring anything any more. But the whole model still gets better: Argus, the old bots, the weak spots. So it goes on the same way **until nothing brings a significant gain any more.** Only then this process stops, and I think about what to change.
    - Still open: Argus in June, the old bots (0 of 108 GPT-2 bots), bought accounts that write little, newcomers under one month (5 to 8% flagged), other languages.
23. **DONE on 2026-12-31, the result is in docs/10, section 10.** Measuring the crowd: on 2026-12-30, not before. The method is built and tested (docs/10, section 8), and the first look says 1 to 5% hidden bots. **Remind me of it at the start of that day.** Main number: the share of the *comments*. Blind spots get an extra line of "what if" (docs/27, section 7). What's to do then: the share of the comments and not only of the accounts, the kinds of bots that are invisible now, new people of 2025 who write differently, and later all of it again with the final frozen detector.

    **How to count on 2026-12-30, my draft of the evening before** (**decided for good in the evening of 2026-12-29:** I definitely count comments, accounts only stand beside it):
    1. **What gets counted:** the share of all comments of a month written by bots. Accounts with fewer than 10 comments aren't judged, but they write only 11.8% of the comments (docs/27, section 7).
    2. **How:** nobody gets a verdict. Every account counts with its number of comments, and the mixture of people and bots that explains the scores best wins (docs/10, section 8). To be tested first on mixed crowds where I know the truth, this time measured in comments.
    3. **The trap:** a few accounts write thousands of comments and can move the whole number. So the intervals come from redrawing accounts and not comments, and I also give the result without the busiest 1% of accounts.
    4. **Three rulers for bots,** because the kind of bot decides the result (docs/10, section 8): banned accounts of the same month, of other months, and only those reported in the same month.
    5. **Before and after ChatGPT:** July 2022 with the old-times team against 2025 and January 2026.
    6. **What if:** a separate line for accounts under 10 comments, for old accounts that write normally (only 24.8% of the banned ones found, docs/27, section 8), and for unknown AI bots.
    7. **Accounts under 10 comments** (11.8% of the comments): judge 6.2 points of them with several months together, if a test shows that it works. The last 5.6% stay openly unknown. Not the weaker old trees (docs/27, section 12).
24. **For later: does a comment fit what it answers?** My idea of 2026-12-29 against copied and stitched comments: how much does it help GPT-2 to know the answered comment? The simple version with shared words found nothing (docs/27, section 5). **Now planned for the evening of 2026-12-29, for old accounts (docs/27, section 10).**
25. **The final run, starts only when I say so** (nothing starts by itself; then `START=now sh data/external/work/tonight.sh`; paused at 17:22, January saved up to piece 650). The script does steps 1 to 3 one after the other, waits for the plug and New Volume, tries January again if the connection breaks, and skips what is finished. After a restart: the same command again.
    1. **January, the rest:** about 830 pieces, a bit over 1.5 hours. Watch the heat: if the reader alone goes over 95 C, stop it after a restart point and give it fewer cores (`taskset`).
    2. **The big proof of Basanos** (rules: docs/27, section 4). Record it completely, passed or failed, with all statistics. Never tune anything on January.
    3. **Markov:** more text + lost brackets, then the fresh exam, 4 per group first. Rule: docs/27, section 8. If it passes, the new judge replaces the old one in the old-times team, with a new fingerprint and a backup.
    3b. **Second exam for the new Markov judge** (he failed the first by one person, docs/27, section 13): 2,000 new people, new chains with other seeds and subreddits, same frozen files. He goes in if he finds at least 10 points more chains of three words, isn't worse on the others, and hits at most 0.3 points more people than the old judge. After January and the count.

    **Beside it, by hand, light work only while January is read:**

    4. **Who woke up,** the new clue for old accounts that write normally. First search what others published about accounts that sleep and wake up (into docs/13), then the test with the rule in docs/27, section 11.
    5. **Does a comment fit what it answers?** Rule: docs/27, section 10. Needs the graphics card, so only after step 3.
    6. **Accounts that write little:** does Basanos work on accounts put together from several months? Rule and numbers: docs/27, section 12. Write the exact limit down before looking.
    7. **What passes goes into the final version** with its own fingerprint. January's result belongs to the frozen Basanos and never gets moved to a changed version. A changed version is called "tested on 2025, not proven on January".
    8. **Wrap up:** every number, mistake and failed idea into docs/27, docs/26 and docs/08, STATUS, memory, push. Then one clear answer: what's my best detector, how good is it, what can't it see.
    9. **Survey files:** if they come, into `data/external/survey/answers`, then `scripts/survey.py read`. Under 20 readers no conclusion.
    10. **2026-12-30, first thing:** remind of the count, then point 23.

---

## 6. Limits that stay

- Nothing is ever posted on Reddit, and the bots live only in local files.
- Names and comments of real people never go to GitHub or to any website.
- Nothing gets deleted before a tested copy exists.
- Money, accounts, Kaggle uploads and new publications need my OK.
- Only programs that Claude Code started itself get stopped, and the laptop stays usable.

---

## 7. Log of the rounds

| When | New idea | New bots | Result | Next |
|---|---|---|---|---|
| 2026-12-29 to 2027-01-01 | The team, the reader, behaviour words, seven last clues, joined texts, a sharper count | Old school and bought bots | Basanos passed January, then Rhadamanthys passed it with 5.8 points more. Hidden bots: 1.7% of the comments | Question 2 |
| 2026-12-28, evening | Posts of several months; Deckard on old bots; hand rules beside it; what others answer | Ministral 3 3B and Qwen 3.5 4B, 40 accounts each | Posts: +5 points, 5 of 5 months, most for old accounts. Ministral 40 of 40 caught, Qwen 3.5 32 of 40, as hard as Claude. Deckard forgot the bots of 2014 (18%), the hand rules get 86%. Answers of others: nothing on top of the posts | The July exams; hand rules with a calendar; July 2022 |
| 2026-12-28, afternoon | August: the frozen detector, the candidate, the partner rule | Qwen 2.5 1.5B on my own card, 40 accounts | Frozen 46.1%. Phrase book version 5 points better than the trees now, equally strict; two judges only 2. Partner rule passed | Build the next detector, freeze it, July. Ministral and Qwen 3.5 as bots |
| 2026-12-28, midday | Own limits by account age (no gain), partners with the same style and hour of creation | Round 6: 40 by Claude, 16 of 80 by Gemini (usage limit) | Partner: 1.7 points more on unseen September. Bought accounts of round 6: candidate 23 of 36, trees now 6 | August, then the rest of Gemini. A free local model as a new bot family |
| 2026-12-28, night | A detector by others, own past, writing style, same hand, twins | Round 5: the frozen detector finds 82, the candidate 104 of 120 | **Same hand: 35.7 to 41.9% on unseen September.** Twins: fewer busy people flagged. The higher weight of my bots was mostly false | August: first the frozen detector, then the candidate. Round 6 |
| 2026-12-27, evening | Published data, Moltbook, average of models, steady or sudden, company | Round 5 designed | CMV: 20 of 23. September: 45%. The other ideas: no gain | Write round 5, test the ready-made detector, then August |

---

<sub>← [What Others Already Published, and What It's Worth Here](23_Data_From_Others.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [The Project in Numbers](25_The_Project_in_Numbers.md) →</sub>
