# From Argus to Rhadamanthys: My Best Detector

<samp>one strict judge, and nobody beside him</samp>

So this page is the whole way to my best detector. First there were many judges who all know different things: the hand rules know the old school bots, Argus knows the bots of 2025, and another one knows the bots made with GPT-2. I put them together as a team, that was **Basanos** (sections 1 to 4). Then came a lot of ideas that failed, one after the other. And in the end it turned out that one judge alone is better than the team, if you just ask him *how* sure he is. That one is **Rhadamanthys** (sections 16 to 18).

Started 2026-12-29. In sections 16 and 17 Rhadamanthys is still called "the candidate" or "stricter Argus", because he had no name yet.

**The names:** the basanos was the Greek touchstone. Rub real gold on it and it leaves its own mark, so nobody can sell you a fake. For a few hours on 2026-12-29 that detector was called Gom Jabbar, after the test in *Dune* (section 9). In the older parts it's still called "the team", and its file is `best_team.joblib`. Rhadamanthys was one of the judges of the dead in the Greek myths, the strict one.

**Published first.** [Sayyadiharikandeh et al. (2020)](https://arxiv.org/abs/2006.06867), the people behind Botometer, did this for Twitter: one judge per kind of bot, and the most suspicious one decides. On accounts from unknown collections their F1 was 56% better on average. What they warn about, and I saw it myself in docs/22, section 41: the wrong alarms of all judges add up. The count of the crowd is planned in docs/24, point 23.

| $`\Huge\mathbf{59.9\%}`$ | $`\Huge\mathbf{1.19\%}`$ | $`\Huge\mathbf{76.6\%}`$ |
|:---:|:---:|:---:|
| banned accounts, almost surely | random accounts hit | banned accounts, with maybe |

> **Abstract.** An ensemble detector, Basanos, and its successor, Rhadamanthys, are developed and evaluated under criteria fixed in advance. On January 2026 (19,980 banned and 7,341 random accounts) Rhadamanthys identifies 59.9% of banned accounts at a false positive rate of 1.19%, and 76.6% at 6.17% when the weaker verdict is included; Basanos attains 54.1% at 1.16% and 72.9% at 5.82%. Among random accounts that do not occur in the 2025 data the false positive rate is 2.27%. Sixteen further ideas yielded no reliable improvement, which suggests that the information contained in the comments of a single account is largely exhausted.

<details>
<summary><b>Contents</b></summary>

- [1. The plan, fixed before any number (2026-12-29)](#1-the-plan-fixed-before-any-number-2026-12-29)
- [2. Results](#2-results)
- [3. The final version](#3-the-final-version)
- [4. The big proof: January 2026 (rules fixed on 2026-12-29, before one account of it was read)](#4-the-big-proof-january-2026-rules-fixed-on-2026-12-29-before-one-account-of-it-was-read)
- [5. What Basanos can't see (2026-12-29)](#5-what-basanos-cant-see-2026-12-29)
- [6. Where everything is](#6-where-everything-is)
- [7. Hunting the stitching Markov bots, and how many are there at all? (2026-12-29, evening)](#7-hunting-the-stitching-markov-bots-and-how-many-are-there-at-all-2026-12-29-evening)
- [8. One more try at the hard Markov bots, and who is really invisible (2026-12-29, evening)](#8-one-more-try-at-the-hard-markov-bots-and-who-is-really-invisible-2026-12-29-evening)
- [9. The name, once more (2026-12-29, evening)](#9-the-name-once-more-2026-12-29-evening)
- [10. The biggest hole: old accounts that write normally (2026-12-29)](#10-the-biggest-hole-old-accounts-that-write-normally-2026-12-29)
- [11. How many old accounts get bought or automated later? (2026-12-29, evening)](#11-how-many-old-accounts-get-bought-or-automated-later-2026-12-29-evening)
- [12. Accounts that write little: the conclusion (2026-12-29, evening)](#12-accounts-that-write-little-the-conclusion-2026-12-29-evening)
- [13. The final run (started 2026-12-29, about 20:40)](#13-the-final-run-started-2026-12-29-about-2040)
- [14. New clues before the count (plan written on 2026-12-31, 13:05, before any number)](#14-new-clues-before-the-count-plan-written-on-2026-12-31-1305-before-any-number)
- [15. The final version (2026-12-31)](#15-the-final-version-2026-12-31)
- [16. What did I miss? A search through everything (2026-12-31, 18:25)](#16-what-did-i-miss-a-search-through-everything-2026-12-31-1825)
- [17. February 2026, and the last idea (plan written on 2027-01-01, 12:15, before any number)](#17-february-2026-and-the-last-idea-plan-written-on-2027-01-01-1215-before-any-number)
- [18. Rhadamanthys, and a second look at his exam (2027-01-01, afternoon)](#18-rhadamanthys-and-a-second-look-at-his-exam-2027-01-01-afternoon)

</details>

## 1. The plan, fixed before any number (2026-12-29)

**A. Markov bots: the memory test** (`scripts/memory_test.py`). A Markov chain chooses the next word from the last two words and forgets everything before. A person remembers the whole sentence. So GPT-2 guesses the next word of a comment twice: once with everything before it, once with only the last four tokens. For people the long memory should help a lot, for Markov bots hardly. I found similar ideas (what shuffling does to a text, [Luminol-AIDetect](https://arxiv.org/abs/2604.25860)), but nobody who did it for Markov bots. *Added in the evening, after a deeper search:* the measure itself isn't mine alone. [Short-Context Dominance (2025)](https://arxiv.org/abs/2512.08082) uses the difference between long and short memory ("Long-Short Difference") to study how much context ordinary language needs. Using it to catch Markov bots is what I still haven't found anywhere.
- Newest 24 comments of each account, 300 characters and 80 tokens at most, only words with at least 8 tokens before them, at most 400 of those per account (seed 1). gpt2-medium as in docs/23, section 19.
- One judge for old text bots learns from half of the real GPT-2 and half of the real Markov bots (drawn by name) and random accounts of July 2022. Limit: 1% of the random accounts of the other half. Exam: the other halves, and my own old-school bots.
- **I expect:** 70% of the unseen real Markov bots, and still over 95% of the GPT-2 bots.

**B. Newcomers.** The detector of now flags 8 to 14 of 100 real accounts under 30 days, and 4 to 8 of those under 90 days, against 2 to 3 of the old ones. New rule for Argus's limits: heavy posters, over 18 posters and accounts under 90 days are flagged at most at 5%, everybody else so that 3% of all people get flagged.
- **I expect** 2 to 3 points fewer bots found. That's the price, and I pay it.

**C. The team for modern accounts** (`scripts/team.py`). Learned from five months, limits set on those same five (each account judged by trees that don't know it), tested on the sixth. Two answers instead of one: *both say BOT* and *one says BOT*. Counted for both: banned found, random flagged, heavy posters, newcomers.
- **I expect:** "both" hits under 1% of people in every month and finds about half of the banned accounts in November.

**When is it done?** When two new ideas in a row bring less than one point. June has been looked at, so it only counts as a look on the side. The final proof has to come from a month that nobody has seen.

**D. A detector that remembers** (idea of the same evening, fixed before the numbers). Until now every month is judged as if I had never seen the account. So: the mean of Argus's scores for this account in this month and in all earlier months of the exams, instead of this month alone. Only looking back, never into the future. Nobody's own label helps, because every score comes from trees that don't know the account.
- **A trap:** whether an account has earlier months at all depends on how my samples were drawn. So it's compared only among accounts that have at least one earlier month, at 3% of their random accounts.
- **I expect** +2 points there.

## 2. Results

### B and C: the team works

Up to 4,000 banned and 4,000 random accounts per month, limits always from the other months ([output](results/team.txt)). Mean of July to December:

| | Banned found | Random flagged |
|---|:---:|:---:|
| Detector of now | 50.5% | 3.8% |
| Argus, no rule for newcomers | 56.4% | 2.9% |
| **Argus, fair to newcomers too** | **52.9%** | **2.9%** |
| **Both say BOT** | **40.8%** | **1.0%** |
| At least one | 62.6% | 5.7% |

Real people wrongly flagged, four months where I know the age (July, August, September, November):

| | Heavy posters | Over 18 | Under 30 days | Under 90 days |
|---|:---:|:---:|:---:|:---:|
| Detector of now | 16 to 27% | 8 to 11% | 8 to 14% | 6 to 10% |
| Argus, fair to newcomers too | 2 to 7% | 3 to 5% | **2 to 6%** | **3 to 5%** |
| Both say BOT | 2 to 6% | 1 to 3% | 2 to 4% | 2 to 3% |

So Argus finds a bit more than everything I had, hits fewer people, and newcomers and busy people are finally treated like everybody else. The rule for newcomers costs 3.5 points (I expected 2 to 3). "Both" hits 0.8 to 1.3% of people, I wanted under 1% in every month, so that goal is narrowly missed. In November it finds 49%, just as I guessed.

**June, the month that is only a look on the side, is worse:** Argus with the newcomer rule 20.9% / 3.0% against 23.9% / 3.2% now, and still 6.9% of the newest accounts flagged. "Both": 15.3% / 0.8%. July to December contributed to the design of Argus, so the truth for an unknown month may lie between the two.

### D: remembering doesn't help

The mean over earlier months: **-1.8 points** (-2.3 to -1.4), worse in 6 of 6 ([output](results/remember.txt)). I had expected +2. In the same table the *highest* score looked good, but that was a post hoc idea, so I checked it strictly (`scripts/remember_highest.py`, [output](results/remember_highest.txt)): +2.7 points of the banned ones, but also +1.4 of the random ones. People seen in four or more months get flagged at 5 to 6% instead of 2 to 3%. This is a multiple testing effect: the longer I watch somebody, the more often they look strange once. Not used. For the big run over all months it may be worth another try, with own limits for every number of months.

### A: the memory test catches the Markov bots. All of them!

How much better GPT-2 guesses the next word when it knows everything before it, and not only the last four tokens (median per account, [output](results/memory_old.txt)):

| | Long memory helps |
|---|:---:|
| 1,000 random people of July 2022 | **+1.00** |
| Real GPT-2 bots | +1.00 |
| Real Markov bots | **+0.07** |
| My own Markov bots | +0.51 |

A Markov bot has no memory, and you can simply measure it. On its own this one number separates the 28 Markov bots of the exam from the people with an AUC of 0.999. The judge was trained on half of the real GPT-2 and Markov bots and 1,000 random accounts, limit 1% of the 1,000 others:

| Exam, never seen | Surprise only | Memory only | **Both** |
|---|:---:|:---:|:---:|
| Real GPT-2 bots (51) | 98.0% | 80.4% | **98.0%** |
| Real Markov bots (28) | 96.4% | 85.7% | **100%** |
| My own GPT-2 bots (20) | 100% | 100% | 100% |
| My own Markov bots (20) | 5% | 15% | 25% |

I expected 70 and 95%. Deckard had 0 of both this morning!

**Limitations:** only 28 and 51 accounts, and all real ones come from two subreddits (r/SubredditSimulator and r/SubSimulatorGPT2). My own Markov bots mostly get through: each learned from one small subreddit, so they often repeat long pieces of real sentences, and those do have a memory. The detector of now gets 18 of those 20 by other signs, mostly their times. And I didn't expect that surprise alone gets 96% of the Markov bots once it has seen some.

**The whole team for old times** (`scripts/old_team.py`, [output](results/old_team.txt)): one BOT is enough. Of the real people of July 2022, 2.6% get hit by at least one of the two.

### E: June may teach

June is used up as an exam, so why not let it teach? Equally strict, limits set on the tested month (`scripts/june_teaches.py`, [output](results/june_teaches.txt)): **+0.4 points** (+0.2 to +0.6), better in 4 of 6 months. Small, but it costs nothing, so the final version learns from all seven months.

**And with that the stopping rule from section 1 is reached:** remembering brought -1.8, June +0.4. Two ideas in a row under one point. The comments and posts of 2025 are squeezed out, for now.

## 3. The final version

| Time | Who judges | "Almost surely" | "Maybe" |
|---|---|---|---|
| Comments from 30 November 2022 on | Argus who reads, fair to newcomers, and the detector of now | both say BOT | only one of them |
| Before that | the judge for old text bots, and the detector of now | - | at least one |

"Almost surely" doesn't mean proven. It means: of 100 real people about one gets hit. In the old times both hardly ever agree, because they know completely different bots, so there I don't give the strong word yet.

**It's in one file with one fingerprint** (`python scripts/team.py freeze`, [output](results/best_team_frozen.txt)): Argus with three times five judges and his books, the fair limits, and the three judges for old text bots with their limit. The detector of now stays the frozen one of docs/18. The file never goes to GitHub, because it knows real accounts' writing.

**Known limitations:**
- **Short bought accounts** still mostly get through.
- **An unknown AI** that nobody taught it, and that behaves like a person, may be invisible.
- **"Maybe" is wrong for about 5 of 100 real people,** so it's never a verdict.
- **The evaluation is not independent yet.** The numbers of July to December come from months that helped to build it. June looked weaker. **The final proof is a month nobody has seen: January 2026** (docs/24, point 16).

## 4. The big proof: January 2026 (rules fixed on 2026-12-29, before one account of it was read)

A month that no part of the team has ever seen, later than anything it learned from. 42 GB of comments, everything people wrote on Reddit in 31 days.

**Where it comes from:** the comments from [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift/releases) (`2026_01`, `RC_2026-01.zst`, 42,027,209,694 bytes), read in pieces from the web server that its torrent names (`seed.pullpush.io`), one connection. The posts and the ban list from open-index/arctic, like in 2025. The ban list for this month: July 2025 to February 2026, in its own folder (`BOUNCER_LIST`), so nothing changes for the older months.

**Who gets judged:** all banned accounts and all random accounts (1 in 100) of half B with 10 or more comments. No sample of 4,000 this time. The team is the frozen file `00045a45ce1c545d…`, with its frozen limits. Nothing gets adjusted.

**It passes if all five hold:**
1. "Almost surely" hits at most 1.5% of the random accounts (upper end of the 95% interval).
2. An account that is "almost surely" a bot is at least 20 times as often on the ban list as a random one is flagged (share of banned found / share of random hit).
3. Argus alone flags 2 to 4% of all random accounts.
4. Of the heavy posters, the over 18 posters and the accounts under 90 days, Argus flags at most 7% each.
5. "Almost surely" or "maybe" together find more banned accounts than the detector before, with the 95% interval of the difference above zero.

**Also reported, without a goal:** everything apart for accounts reported in January itself, later, and earlier; and for banned accounts that were in none of the older months, because those are really new.

**What I expect:** "almost surely" 40 to 50% / 1.0%, Argus 55 to 65% / 3.3%, and newcomers will be the tightest one. If a goal fails, it stands here as failed.

### Result: BASANOS PASSED, all five goals (2026-12-31, 12:24)

I waited for this one! A month nobody had looked at, 19,980 banned and 7,341 random accounts of half B, the frozen file (fingerprint checked by the script itself), nothing adjusted. [Output](results/2026-01/basanos.txt), run by `data/external/work/january_exam.sh`, `scripts/proof.py` with seed 1 and 2,000 redraws.

| Goal, fixed before | Result | |
|---|:---:|---|
| 1. "Almost surely" hits at most 1.5% of random accounts, upper end | 1.40% | passed |
| 2. At least 20 times as often banned | 46.7 times | passed |
| 3. Argus flags 2 to 4% of random accounts | 3.31% | passed |
| 4. At most 7% of each protected crowd | worst: heavy posters, 6.2% | passed |
| 5. Finds more than the detector before, interval above zero | +10.7 points, lower end +10.3 | passed |

| Share flagged (95% interval) | Banned accounts | Random accounts |
|---|:---:|:---:|
| Almost surely | **54.1%** (53.4 to 54.8) | **1.2%** (0.9 to 1.4) |
| Maybe | 18.8% (18.3 to 19.4) | 4.7% (4.2 to 5.2) |
| Both together | **72.9%** (72.3 to 73.6) | 5.8% (5.3 to 6.3) |
| Argus alone | 64.8% | 3.3% |
| Detector before | 62.3% | 3.7% |

- **Really new accounts:** 15,686 banned ones were in none of my older months. "Almost surely" finds 58.2% of them, with "maybe" 77.4%. So it's not remembering names.
- **Fairer to people:** the detector before flags 19.6% of the random heavy posters, "almost surely" 5.2%. Over 18: 10.6 against 2.0%. Under 90 days: 8.7 against 3.6%.
- **My expectation was** 40 to 50% / 1.0% for "almost surely" and 55 to 65% / 3.3% for Argus, with newcomers as the tightest goal. "Almost surely" came out better, Argus as expected, and the tightest one was the heavy posters.

**Limitations and how to read this:**
- **No easier month than the last ones of 2025:** Deckard with the frozen limits finds 61.9% here, 62.8% in December and 58.7% in November. But all of these are much easier than June, where goal 2 was missed in the rehearsal (18.9 times). The number depends on the month.
- **Goal 5 isn't equally strict.** Both answers together find 10.7 points more, but also flag 5.8 instead of 3.7% of random accounts. The appropriate statement: Basanos sorts the findings into a very sure pile and an unsure one, and the sure pile alone finds 8.2 points less than the detector before with a third of its random hits.
- **Goal 4 counted the measured value, not the upper end.** Of the 306 heavy posters Argus flags 6.2%, the interval goes up to 9.2%. That's how I wrote the rule, but it's no proof that the true value is below 7%.
- **Random accounts are not all people.** Some of the 1.2% may be bots nobody reported. And "banned" is what BotBouncer says, not the truth itself.
- **Old accounts stay the big hole** ([by age](results/2026-01/basanos_by_age.txt), a post hoc analysis, `scripts/proof_by_age.py`): under 90 days 70.0% are found "almost surely", over two years only 25.0%. And 69.1% of the random accounts are over two years old. The old banned ones are also the ones where I doubt the ban list most (docs/14).

## 5. What Basanos can't see (2026-12-29)

I talked it through and decided what to leave open. It stands here so that nobody, me included, forgets it when the big numbers come.

| Blind spot | What I know | Decision |
|---|---|---|
| **Bought accounts that write little** | In my lab 5 of 8 that "stay short" were caught by Deckard, who knew that AI already (docs/15, section 20). On the real list the old accounts are the big hole: 9.9% found if they're reported three or more months later (docs/22, section 34) | Not solvable for now. There's just too little text |
| **New kinds of AI bots** | An AI nobody taught it can stay invisible. I built bots with Claude, Gemini, Qwen, Ministral and GPT-2 to learn about that (docs/15) | Enough for now, no new bots |
| **Markov bots that repeat long pieces** | The text judge gets 5 of my 20. They don't paste a whole comment. In a small subreddit two words often have only one possible follower, so the chain runs along a real sentence for a while and then jumps to another one. Inside such a piece the memory is real. The detector before gets 18 of the 20, mostly by their times | Left open |
| **Copied comments** | A real sentence by a real person. The text itself is innocent. 17 of 20 caught by the detector before, mostly by their times, 0 of 20 by the text judge | Left open |

**My idea for the last two: does the comment fit what it answers?** A copied or stitched comment should miss the topic. I tried the simple version on 2026-12-25 already: shared words with the answered comment. It finds nothing on real accounts (AUC 0.51 and 0.50, docs/15). A better version would be possible with the memory test: how much does it help GPT-2 to know the comment that's being answered? For a person it should help, for a copy it shouldn't. Not tested, on the list for later (docs/24).

> **So every number of Basanos about "how many bots" constitutes a lower bound:** it counts bots that look like the ones somebody noticed.

## 6. Where everything is

| What | Script | Output |
|---|---|---|
| Team, month by month | `scripts/team.py scores`, `test` | [team.txt](results/team.txt), with June as a teacher [team_with_june.txt](results/team_with_june.txt) |
| June as a teacher | `scripts/june_teaches.py` | [june_teaches.txt](results/june_teaches.txt) |
| Memory test | `scripts/memory_test.py` | [memory_old.txt](results/memory_old.txt) |
| Old times | `scripts/old_team.py` | [old_team.txt](results/old_team.txt) |
| Remembering (failed) | `scripts/remember.py`, `scripts/remember_highest.py` | [remember.txt](results/remember.txt), [remember_highest.txt](results/remember_highest.txt) |
| Freezing, and the file loaded again | `scripts/team.py freeze` | [best_team_frozen.txt](results/best_team_frozen.txt), [best_team_check.txt](results/best_team_check.txt) |
| GPT-2 judge on accounts of 2025 | `scripts/old_judge.py` | [old_judge_2025.txt](results/old_judge_2025.txt) |
| Argus listens (failed) | `scripts/argus_listens.py` | [argus_listens.txt](results/argus_listens.txt) |
| June exams | `scripts/june_look.py` and the frozen exams | [exam_argus.txt](results/2025-06/exam_argus.txt), [exam_argus_reads.txt](results/2025-06/exam_argus_reads.txt), [june_look.txt](results/2025-06/june_look.txt), [fingerprints.txt](results/2025-06/fingerprints.txt) |
| Deckard on any set of accounts (helper for the lab and the survey) | `scripts/deckard_on.py` | - |

## 7. Hunting the stitching Markov bots, and how many are there at all? (2026-12-29, evening)

Two questions of mine after section 5: can the stitching ones be caught after all, and are there so many of them that they would change the big number?

**Published first, properly this time.** I was wrong that nobody caught Markov text before:
- [Lavergne, Urvoy and Yvon (2008)](https://ceur-ws.org/Vol-377/paper4.pdf) catch generated text, also from second order Markov generators, by comparing it with language statistics. It gets weaker if the bot's memory is another one than the detector's.
- [Detecting Content Spam on the Web through Text Diversity Analysis](https://cyberleninka.ru/article/n/detecting-content-spam-on-the-web-through-text-diversity-analysis/pdf): 20,000 real pages against 20,000 Markov pages. They also saw that a longer memory makes the chain repeat larger pieces of the originals. That's my stitching problem!
- Pages stitched together from other pages are found by comparing with the sources ([DSpin](https://www.ndss-symposium.org/wp-content/uploads/2017/09/04_1_1.pdf) and others). For Reddit that would need all comments ever written.

What I still haven't found is the use of a language model's long memory against its short one for this.

**The jump test** (`scripts/memory_jumps.py`). Where a chain jumps from one sentence into another, the last words still fit, but the sentence before doesn't. There the long memory should *hurt* the guess. So besides the mean I look at the worst places: how often the long memory makes the real word much less likely (by 1, by 2), the mean of the worst tenth, and how much it varies.
- **New teachers:** 90 own Markov bots, 30 each with a memory of one, two and three words, from comments of July 2022 in one half of the subreddits. **New exam:** 90 more from the other half. Besides, the 28 real ones and my old 20. Limit 1% of 700 random people who taught nothing.
- **I expect:** memory of one word nearly 100%, two words 60%, three words 20%.

**How many are there?** The same judge looks at 500 random and 500 banned accounts of November 2025. It hits about 1% of people by design. **If clearly more than 1% of the random accounts look like Markov bots, they matter for the big number. If not, they don't.** I expect: not.

### How big can the blind spots be? (measured in November 2025)

**Copy bots: rare.** I looked for every long comment (80 characters or more) of the judged accounts in 9.9 million stored comments, about 3.3% of the month (`scripts/how_many_copy.py`, [output](results/how_many_copy.txt)). Two or more comments that somebody else had written first, word for word: **1 of 2,256 random accounts**, and 3.5% of the banned ones. An account that only copies would be caught that way with a chance of about 28%. So among ordinary accounts roughly 0.2% are copy bots, at most about 0.9% (95%). Copies from older months can't be seen this way. *By the way: one copied comment is 19 times as common among banned accounts (7.7 against 0.4%). That could be a clue of its own, but it needs all those stored comments.*

**Accounts that write little** (`scripts/how_much_short.py`, [output](results/how_much_short.txt)), 168,282 random accounts:

| | Accounts | Comments | Written characters |
|---|:---:|:---:|:---:|
| Fewer than 10 comments, never judged | **73.7%** | 11.8% | 11.5% |
| 10 or more, mostly under 40 characters | 6.2% | **19.5%** | 5.3% |
| 10 or more, longer ones | 20.1% | 68.8% | **83.2%** |

**Consequence for the big number:** counting *accounts* I'm blind for three of four. Counting *comments* I can judge 88%, and for 69% I can judge well. The proportion of bots in the rest is unknown, so only scenarios can be given. If 5% of what they write came from hidden bots, my result would be 1.6 points of all comments too low. With 10% it would be 3.1, with 20% it would be 6.3.

**So for the measuring (docs/24, point 23):** the main number is the share of *comments*, not of accounts. And the answer gets three parts: what I measured, what the blind spots could add (as a table like above, not as a guess), and what is simply unknown.

### The stitching ones: mostly caught now

2,750 accounts, limit 1% of 700 random people who taught nothing ([output](results/memory_jumps.txt)):

| Exam, never seen | Four numbers as in section 2, new teachers | With the jumps |
|---|:---:|:---:|
| Real Markov bots (28) | 100% | **100%** |
| My old 20, who stitch | 65% | **75%** (25% in section 2) |
| New chains, memory of 1 word (30) | 96.7% | 96.7% |
| New chains, memory of 2 words (30) | 83.3% | **93.3%** |
| New chains, memory of 3 words (30) | 0% | 23.3% |

Most of the gain is attributable to the better teachers, a good part to the jumps. I expected nearly 100, 60 and 20%, so two words went much better than I thought. With a memory of three words a chain in a small subreddit repeats real sentences nearly word for word. That's more a copy bot than a Markov bot. (My old 20 come from the same comments of July 2022 as the teachers, other chains though.)

**The Markov judge joins the team for old times** (`scripts/markov_judge.py`, `markov_judge.joblib`, sha256 `d03711e7f0f7…`, [output](results/markov_judge.txt)). On 383 random accounts of July 2022 that all three judged and that taught nothing: at least one says BOT for 3.1%, without him 2.3%. The frozen file of Basanos and the January exam stay untouched, he only works on the old times.

### How many Markov bots are there today? Practically none

November 2025, 500 random accounts: the judge flags 2.0% (0.8 to 3.2%), and 1% would be normal. I read a few comments of all ten: people with slang, short scraps, lists of football players. No Markov bot. With a stricter criterion (long memory helps by less than 0.4 and hurts at over 12% of the words), which catches 26 of the 28 real ones and 15 of my 30 with two words: **0 of 500.** So the prevalence is at most about 0.7% of ordinary accounts (95%), and probably far lower.

Of 500 banned accounts five have the strict sign: advertisers with garbled texts, at most one could be a real Markov bot. The detector before has four of the five already.

**So for the big number of 2025 neither Markov nor copy bots matter much.** They matter for the years before ChatGPT, and there I can find them now.

## 8. One more try at the hard Markov bots, and who is really invisible (2026-12-29, evening)

**Correction to sections 5 and 7: accounts with short comments are no blind spot** (`scripts/short_ones.py`, [output](results/short_ones.txt)). Mean over July to December 2025, banned accounts found / random accounts hit:

| | "Almost surely" | "Almost surely" or "maybe" |
|---|:---:|:---:|
| Short comments | 37.9% / 1.9% | **67.1%** / 9.2% |
| Longer comments | 44.4% / 0.7% | 57.5% / 4.5% |
| Short, over two years old | 20.0% / 0.9% | 46.1% / 6.3% |
| **Longer, over two years old** | **13.1%** / 0.4% | **24.8%** / 3.7% |

So short writers get found like the others, but the false positive rate among real people there is twice as high. **The real hole are old accounts that write normally.** That's where the bought accounts sit, and also some people whom the ban list calls bots by mistake (docs/14).

**The new try** (`scripts/markov_more.py`), fixed before the numbers. A chain with a memory of three words jumps only now and then, so I need more text and other signs:
- **More text:** 48 comments instead of 24, up to 1,600 words instead of 400.
- **Repeats itself:** the share of runs of five words that stand in two or more of its own comments. A chain draws again and again from the same comments.
- **Lost brackets and quotes:** a chain opens a bracket or a quote in one sentence and jumps away before it closes.
- Same teachers, same exam, limit 1% of the same 700 people.
- **I expect:** three words 23 to 50%, two words over 95%. The own repeats will help my chains more than real ones, because mine learn from small subreddits. So the judge is also tested without that clue.

**First result, the two cheap signs, without any AI** (medians and AUC against 700 people):

| | Real Markov bots | One word | Two words | Three words | My old 20 | People |
|---|---|:---:|:---:|:---:|:---:|---|
| Lost brackets or quotes, share of comments | 8.3% (0.974) | 10.4% (0.980) | 6.2% (0.879) | 2.1% (0.706) | 4.3% (0.897) | 0% |
| Repeats itself | AUC 0.398 | 0.374 | 0.632 | 0.526 | 0.436 | - |

**Wow, counting brackets nearly does it!** As a single feature it finds 64.3% of the real Markov bots with 1% of people hit. A bot that forgets can't close what it opened. Repeating itself has no discriminative value: people repeat themselves just as much. I had expected that one to help my own chains, and it didn't even do that.

**The rule for letting it in, fixed shortly after 17:08, before I saw any number with more text.** I've looked at the exam above several times now, so it isn't fresh any more. The final word gets a new one (`scripts/markov_fresh.py`):
- **One candidate only:** more text + lost brackets. Without the own repeats, they bring nothing. Teachers and limit come from the old data and don't get touched again.
- **New people:** 700 random accounts of July 2022 that no test has used, and 500 of November 2025 that this judge has never seen.
- **New chains:** 40 each with a memory of one, two and three words, from comments of November 2025. Another time, other subreddits, other people than the teachers.
- **It replaces the Markov judge of section 7 only if all of this is true:** three words at least 10 points better than him, two words at most 3 points worse, the 28 real Markov bots not worse, and at most 1.5% of the new people of July 2022 flagged.
- If one fails, the old Markov judge stays. He only works on the old times either way, and the January exam stays with the frozen team.

### A clue against bought old accounts: one copied comment

In section 7 one copied comment was 19 times as common among banned accounts. Does it find anybody the team misses? Fixed before the numbers (`scripts/copied_clue.py`):
- **The clue:** at least one long comment (80 characters or more) that somebody else had written before, word for word, in the stored comments of the same month. Texts by five or more accounts don't count, those are quotes and jokes everybody knows.
- **The trap:** banned accounts are over-represented in what I stored, so copying *each other* would look bigger than it is. So the main test only counts a copy if the earlier writer is *not* on the ban list and not one of the judged accounts.
- **How:** July to December 2025, the tested half only, nothing gets learned. If the clue fires, the account becomes at least "maybe".
- **It counts as a gain only if** it brings at least 1 point more banned accounts in the mean, more in at least two months, and at most 0.3 points more random ones.
- **I expect:** about +1 point for all, and +1 to +2 for old accounts that write normally. I only see about 3% of all comments, so most copies stay hidden.
- Basanos stays frozen for January whatever comes out.

**Result: failed, it doesn't go in** ([output](results/copied_clue.txt)). Mean over the months:

| | Clue fires, banned / random | Banned found | Random hit |
|---|:---:|:---:|:---:|
| All, copied from somebody unmarked (main test) | 0.92% / 0.22% | 62.6 -> 62.8% (**+0.18**) | +0.19 |
| All, copied from anybody | 2.93% / 0.29% | 62.6 -> 62.9% (+0.32) | +0.24 |
| Old accounts, longer comments, unmarked | 1.57% / 0.30% | 24.8 -> 25.3% (+0.49) | +0.30 |
| Old accounts, longer comments, anybody | 3.99% / 0.37% | 24.8 -> 25.3% (+0.56) | +0.33 |

I wanted +1 point and got +0.18, for just as many people hit. Two things learned:
- **The trap was real.** In all six months together the clue is 10 times as common among banned accounts, but only 4 times if they aren't allowed to copy each other. So the 19 times of section 7 (November, only accounts with 10 or more long comments) was an overestimate.
- **Redundancy.** Most accounts that copy get found by the team anyway. The old accounts that write normally stay the biggest hole. With all comments of a month in hand, instead of 3%, the clue could be worth another look in the big run.

## 9. The name, once more (2026-12-29, evening)

Gom Jabbar doesn't convince me any more: it doesn't sound good, and I want a name that says what the detector *is*. My favourite is now **Minos**. In [Plato's Gorgias (524a)](https://cts.perseids.org/read/greekLit/tlg0059/tlg023/perseus-eng2/524) three judges decide about the dead: Rhadamanthus judges those from Asia, Aeacus those from Europe, and Minos has the last word when the other two are in doubt. Not changed yet, I decide after thinking about it.

**A little later:** maybe not Minos either. The name should say what the detector does: test whether something is genuine, with several judges, and admit when it isn't sure. Looked up and on the list:
- **Dokimastes:** the public coin tester of Athens. By [Nikophon's law of 375/4 BC](https://atticinscriptions.com/inscription/RO/25) he sat among the bankers' tables, gave good coins back and cut the fakes through.
- **Basanos:** the [touchstone](https://en.wikipedia.org/wiki/Touchstone_(assaying_tool)). Real gold leaves its own mark on it. Later the word also meant any test for genuineness, and torture too.
- **Maat:** the Egyptian goddess of truth. The heart of the dead is [weighed against her feather](https://www.worldhistory.org/article/42/the-egyptian-afterlife--the-feather-of-truth/), in front of 42 judges.

**Decided on 2026-12-29 at about 17:15: it's Basanos.** Only the name changed. The file is still `best_team.joblib` with the same fingerprint `00045a45ce1c…`, and the rules for January are the same.

## 10. The biggest hole: old accounts that write normally (2026-12-29)

**How much is it?** Accounts over two years old, 10 or more comments, mostly 40 characters or longer: 14.9% of the random accounts of November 2025, but **49.2% of all comments**. So the hole is important for the big number. That does *not* mean half of it is bots, only that a small mistake here counts a lot.

**Is the hole as deep as it looks?** Maybe not. I find 24.8% of the banned ones, but the reliability of the ban list is lowest exactly here: none of the 22 old banned ones I checked by hand looked like a bot (docs/14; the pile had 32 accounts, 10 of them random people). And those that Deckard misses still write like in 2022: only 2.4% look like a stranger to themselves, against 3.0% of random people (docs/22, section 38). The reading alone is no proof, I only spot 5 of 10 sure bots.

**Tried already, no help:** the account against its own past (docs/18, section 26), copied comments (section 8), remembering earlier months (section 2). Posts helped, they are in.

**The new try for tonight: does a comment fit what it answers?** Fixed before any number:
- GPT-2 reads each comment twice, once after the comment it really answers and once after a random other one from the same subreddit. How much more likely does the right one make it? A bot that doesn't really read should gain less, and an AI that repeats the question should gain more.
- Only this group: September and November 2025, up to 400 banned and 400 random accounts each, up to 20 answers per account.
- **It counts only if** in both months it finds at least 2 points more of these banned accounts with the random ones flagged as often as before, and still does so without the doubtful accounts.
- **I expect:** a small gain at most. The version with shared words found nothing (section 5).
- **For the big number:** if nothing helps, these accounts get their own line. I measure how often Basanos finds banned ones there and correct for it, with a wide interval.

## 11. How many old accounts get bought or automated later? (2026-12-29, evening)

My worry: old accounts that were human once and got sold, or whose owners let an AI write now. Is that really such a big space?

**What others found:**
- **For Reddit: nobody has counted it,** at least I found nothing. Only sellers' own blogs, for example [prices of about 10 to 75 dollars](https://signals.sh/blog/how-much-do-reddit-accounts-cost-2026) for an aged account with karma. So a market exists, and sellers aren't a neutral source.
- **[YouTube, "Chameleon Channels"](https://arxiv.org/abs/2507.16045):** the best number there is. Of about 1.4 million channels, **about 0.25% were repurposed within three months**. That sample leans towards popular channels.
- **[Five other platforms](https://arxiv.org/abs/2412.14985)** (X, Instagram, Facebook, TikTok, YouTube, not Reddit): 38,253 accounts for sale on 11 marketplaces from February to June 2024, median price 157 dollars. Offers, not sales.

**What my own data says. First way: is it still the same writer?** (docs/22, section 38: 3,983 random and 2,044 banned accounts that wrote in July 2022 and in 2025.) A new owner or an AI should change the style, and the comparison notices another writer in 71.5% of the cases.
- **Random accounts: at most about 4 to 5%.** 3.0% look like strangers to themselves. Even if *all* of them had changed hands, that makes 3.0 / 0.715 = 4.2%, with the upper end of the interval 5.3%. In the hardest case, a new writer in the same main subreddit (noticed in 42.4%), it would be 7.1%. The real number is lower, because people change in three years too.
- **Banned accounts: about 4.7% more than normal** (3.1 to 6.7%). Among those that Deckard finds 21.6% (10.1 to 32.6%), among those he misses **about 0%, at most 1.0%**. Calculated as (share - 3.0) / (71.5 - 3.0).

**Second way: who wakes up?** A sold account often sleeps first. Over two years old, 10 or more comments this month, not a single one in three earlier months (`scripts/woke_up.py`, [output](results/woke_up.txt)):

| | Random accounts woke up | Banned accounts woke up |
|---|---|:---:|
| September 2025 | 4.1% (2.0% of these accounts' comments) | 7.6% |
| November 2025 | 5.9% (3.7% of these accounts' comments) | **25.6%** |

Normal people take breaks too, so waking up proves nothing. But it provides an upper bound: old accounts write 58.4% of all comments (49.2% with longer comments, 9.2% with short ones, section 7). **Even if every single one that woke up were a bought bot, that would be 1.2 to 2.2% of all comments.**

**Conclusion: no, it isn't a huge space.** A few percent of the old accounts at the very most, probably much less. It's big enough to matter for the count, not big enough to turn it around.

**Open questions and a mistake:**
- **Coverage.** The first way only covers accounts that wrote enough in both years. An AI that imitates the old style well slips through, and so does an account that never slept.
- **Unexplained.** Why is November so much higher than September? I don't know. A small check with only the accounts that every month keeps gives 24.5% of 53 for November, but 2.2% of 46 for September.
- **A mistake on the way:** my first run used October and December too. Their random sample is five times smaller and has no account numbers, so the numbers were wrong. Those months are out.

**Can a survey help here? No.** Whoever took over in 2025 can write with a modern AI, and that's what people can't see. The old comments say nothing about the new owner. So there's no second survey. The sealed one stays as it is, for its own question: can people recognise modern bots?

**But waking up is a new clue for the biggest hole!** Test for tonight, fixed before the numbers: old accounts that write normally get a lower limit if they woke up. Limits learned on one half, tested on the other, September and November 2025. It counts only if both months find at least 2 points more of these banned accounts, with the random ones flagged as often as before.

## 12. Accounts that write little: the conclusion (2026-12-29, evening)

74% of all accounts write fewer than 10 comments a month, too few to judge. Counting comments shrinks that to 11.8% of the comments (section 7). **And half of the rest can be judged as well, if I put several months together** (`scripts/few_comments.py`, [output](results/few_comments.txt)), random accounts of November 2025:

| | Accounts | Comments |
|---|:---:|:---:|
| 10 or more comments in November alone | 26.3% | 88.2% |
| Fewer, but 10 or more together with June to September | 27.0% | 6.2% |
| **Still fewer than 10** | 46.7% | **5.6%** |

**So for the count on 2026-12-30:**
1. The main number covers the 88.2%, judged as always.
2. The next 6.2% get judged with several months together. **Only if a test passes first:** Basanos never learned from such accounts. Known banned and random accounts with few comments a month have to come out about as well as normal ones. If not, they go to point 3.
3. The last 5.6% get no verdict, they're written down openly as unknown with a "what if". Even if every fifth of these comments came from a bot, that would be 1.1 points.

I don't judge them with the weaker old trees. A bad guess about them would be worse than an honest gap.

What stays open: many accounts with one or two comments each could be one operator's army. Individually they are undetectable, only as a group does something show (same creation hour, same place, docs/18, section 14).

## 13. The final run (started 2026-12-29, about 20:40)

**Who woke up? What others found first:**
- [Misleading Repurposing on Twitter](https://arxiv.org/html/2010.10600v2): about 106,000 of 1.57 million *popular* accounts changed their identity in a misleading way. Those from known campaigns had more often slept for a long time before. That's my clue, on another platform.
- [Black market retweet bots](https://arxiv.org/pdf/2112.02366): compromised accounts go from normal to bot and back or fall asleep. Judging them by their whole life mixes that up.
- For Reddit I only found blogs of sellers and marketing people, no study.

**The exact test, fixed before the numbers** (`scripts/woke_clue.py`): September and November 2025, accounts over two years old, 10 or more comments, mostly 40 characters or longer. "Woke up" is defined as in section 11. Only Argus's limit moves, the detector before stays beside him. On the learned half, those who woke up get a lower limit and the others a higher one, so that the same share of random accounts is flagged and most banned ones are found. The tested half counts. Goal: at least 2 points more in both months, random accounts at most 0.3 points more.

**Result: waking up FAILED, it doesn't go in** ([output](results/woke_clue.txt)). And it nearly fooled me:

| Banned found / random hit, change in points | September | November |
|---|:---:|:---:|
| With the clue, first look | **+2.02** / +0.10 | **+5.58** / +0.03 |
| Control: the mark "woke up" shuffled | +1.82 / +0.08 | +5.83 / +0.19 |
| Without the protected crowds, with the clue | +0.71 / +0.15 | -0.80 / +0.15 |
| Without the protected crowds, control | +0.33 / +0.23 | -0.66 / +0.21 |

- **The control decided it.** The first line passed my rule. The control, added afterwards because I didn't trust it, shows that a *shuffled* mark is just as good. So the gain has nothing to do with waking up.
- **Where it came from:** my test took away the own, stricter limit of the protected crowds (20 or more posts, mostly over 18). One limit for all would flag 16.9 and 21.2% of the real people there instead of 1.5 and 0.0%. The same mistake as in docs/22 with the "+17 points" of Argus. A shuffled control belongs in every test like this.
- **Why it doesn't help:** of the banned ones that woke up Argus already finds 70 to 83%, without the clue.
- **Changed after seeing the first numbers, for the record:** the limits were meant to come from the learned half. That can't work, those accounts were chosen because they wrote in other months, so nobody there ever wakes up. So the tested accounts were cut into two halves, 20 times, one half sets the limit and the other tests it.

**January got stuck once** (20:37 to 20:41): the download had shrunk to about 7 kB/s without breaking, while fresh connections made 2.5 MB/s. `scripts/stream_month.py` now connects again below 200 kB/s. Tested with a local server that trickles, the bytes are the same. The reader went on from piece 650, nothing lost.

**Quiet accounts, the exact test** (written at about 20:45, before any number; the idea is in section 12). Accounts with 1 to 9 comments in November 2025, but 10 or more together with June to September. `scripts/quiet_month.py` puts these five months into one pretend month (`stream_quiet`), and that goes through exactly the same chain as January, with the frozen Basanos. Only half B, which taught nothing: all banned ones and up to 4,000 random ones. Compared with the normal accounts of half B in November 2025, same file, same limits.
- **They get judged on 2026-12-30 only if** "almost surely" hits at most 1.5% of the random ones, "almost surely or maybe" at most 2 points more than for normal accounts, and at least two thirds as many banned ones are found as for normal accounts.
- **I expect** that it gets close but the times look odd to him: five months in one, with a hole in October. The hand rules about hours and pauses could suffer.
- October is missing on purpose, its random sample is smaller.

**Does a comment fit what it answers? The exact test** (written at about 20:50, before any number; idea and goal in section 10; `scripts/fits_parent.py`). The stored parent comments are cut at 150 characters, and only answers to comments count, not to posts. GPT-2 medium reads the answer (at most 200 characters) after the real parent and after a random other parent from the same subreddit. Numbers per account: how much the real one helps per token (mean, share above zero, spread), and how likely the answer is with it. At least 8 usable answers.
- A judge learns on one half from Argus's score plus these numbers, and gets tested on the other half, 20 cuts. **Compared with the same judge without the numbers and with shuffled numbers,** as learned from the clue that failed. Without the protected crowds, their limit doesn't move.
- Goal as fixed: 2 points more in both months, also without the doubtful accounts (those that already wrote in July 2022), and now also at least 1 point better than shuffled.

**Result: "does a comment fit what it answers" FAILED, it doesn't go in** ([output](results/fits_parent.txt)). 400 banned and 400 random old accounts per month. The real parent helps GPT-2 just as much for banned accounts as for people: AUC 0.503 in September, 0.527 in November, so practically chance level. Change in points of banned accounts found, with the numbers against shuffled numbers: +0.57 / +0.45 in September, -2.09 / -2.04 in November. Only half of the accounts had 8 or more usable answers, and the parents were cut at 150 characters. So whoever sits in these accounts answers what was said, like everybody else.
- **Label quality.** 222 of the 400 banned ones in September and 185 of 400 in November are "doubtful", they already wrote in July 2022. About half of the biggest hole may be people whom the ban list calls bots.

**More text and lost brackets, on the exam I already knew** ([output](results/markov_more.txt)), 1% of people hit: real Markov bots 100%, my old 20 90% (75% before), memory of one word 93.3% (96.7%), two words 93.3% (93.3%), **three words 26.7% (23.3%)**. More text alone gives only 10.0% for three words. The fresh exam decides (section 8).

**January is complete** (read by 22:49, signals by 23:18): 1,526 pieces, 8,597,227 kept comments, 43,791 banned and 15,000 random accounts. The last step of `scripts/month_signals.py`, merging the pieces, failed at 23:19 because the Linux disk had only 2.3 GB left for temporary files. All pieces were still there, so I did only that step again with the same rules and the temporary files on New Volume. Every count is the same before and after. The rules of the exam weren't touched, and nobody had seen a result.

**The fresh Markov exam: FAILED by one person, the old judge stays** (2026-12-30, 00:36, [output](results/markov_fresh.txt); `markov_judge_2.joblib`, sha256 `c01dd3086d6d…`, kept but not used):

| Never seen before | Judge of section 7 | New: more text + brackets |
|---|:---:|:---:|
| 40 chains, one word | 95.0% | 100% |
| 40 chains, two words | 85.0% | 92.5% |
| 40 chains, three words | 10.0% | **27.5%** |
| 700 new people of July 2022 | 1.6% | **1.6%** (11 of 700; 10 would have passed) |
| 500 new people of November 2025 | 1.8% | 1.4% |

Three of four goals passed. The new one finds more of every kind and hits exactly as many people of 2022 as the old one. But my rule said at most 1.5%, it was written before the numbers, and I don't bend it afterwards. The mistake was in the rule itself: with a limit made for 1%, 700 people exceed 1.5% now and then by pure sampling variation, and the old judge would have failed it too. If it gets another chance, then only in a new exam with new people, more of them, new chains, and a rule against the old judge.

**What I think about it:** to me the new Markov judge looks good, he does his work. The measure stays as it is, so he gets that second, fair exam (docs/24, point 25, step 3b).

**The second Markov exam, exact version** (written on 2026-12-31 before any number, `scripts/markov_fresh.py ... second`): up to 1,500 people of July 2022 and 500 of November 2025 that no Markov test has used, 100 chains for each memory length from subreddits that weren't in the first exam. The same two frozen judges, the rules of docs/24, point 25, step 3b.

**Result: quiet accounts, NOT passed for verdicts** (2026-12-31, 13:41; [quiet](results/quiet/basanos_quiet.txt), [normal accounts of November](results/quiet/basanos_2025-11.txt), same frozen file, same limits, half B):

| | Quiet accounts, five months in one | Normal accounts, November | Rule |
|---|:---:|:---:|---|
| Accounts | 3,292 banned, 3,994 random | 3,997 banned, 3,998 random | |
| Random, "almost surely" | 0.4% (0.2 to 0.6) | 1.0% | at most 1.5%: held |
| Random, "almost surely or maybe" | 3.3% (2.8 to 3.8) | 5.8% | at most 2 points more: held |
| Banned, "almost surely" | 20.8% (19.5 to 22.2) | 50.1% | two thirds of it: **41.5%, missed** |
| Banned, "almost surely or maybe" | 48.4% (46.7 to 50.1) | 72.4% | two thirds of it: 66.9%, held by a hair |

- **My rule had a hole:** it said "at least two thirds as many banned ones", but not with which of the two answers. With one it fails clearly, with the other it holds by 0.2 points. I don't pick the nicer reading afterwards, so it counts as not passed.
- **The good side:** the false positive rate is lower here than anywhere else, and the detector before finds only 25.6% of these banned accounts. So Basanos isn't blind for quiet accounts, it's conservative.
- **Scope.** The five goals that the script prints belong to January. Here only the rule above counts.
- **Consequence for the count:** a single quiet account gets no verdict. A crowd of them could still be measured, because that only needs the right ruler: quiet banned and quiet random accounts instead of the normal ones. That has to pass its own test on mixed crowds first (docs/24, point 23). Otherwise their 6.2% of the comments stay openly unknown.
- **A limitation of the comparison:** all of these banned accounts were reported before this pretend month ended, so it isn't perfectly even. In November, those reported in the month itself are the easy ones. Against November's accounts reported earlier (38.7 and 56.4%) quiet ones look less bad. Seen afterwards, changes nothing.

**Result: the second Markov exam FAILED too, the old judge stays for good** (2026-12-31, 14:37, [output](results/markov_second.txt)). Bigger and fairer than the first one, and clearer:

| Never seen before | Old judge | New: more text + brackets |
|---|:---:|:---:|
| 100 chains, one word | 92.0% | 98.0% |
| 100 chains, two words | 78.0% | 85.0% |
| 100 chains, three words | 8.0% | 17.0% |
| 28 real Markov bots (known already) | | 100% |
| 1,500 new people of July 2022 | 1.2% (0.7 to 1.8) | 2.0% (1.3 to 2.7) |
| 500 new people of November 2025 | 2.4% (1.2 to 3.8) | 2.0% (1.0 to 3.4) |
| All 2,000 people | 1.50% | 2.00% |

- **Two of four goals missed:** three words +9 points instead of 10, and 0.5 points more people hit instead of at most 0.3.
- **Interpretation.** The new judge does find more of every kind, but it is also less strict, and part of the gain may be just that. I liked it, and it had its fair second chance. No third exam, otherwise I'd be repeating it until luck says yes.
- **What stays open:** Markov bots with a memory of three words are nearly invisible to both (8 and 17%). They hardly matter for today's numbers: the strict sign fired for 0 of 500 random accounts (section 7).
- **For the count:** the old judge hits 1.5% of these 2,000 people, so the nominal 1% limit is slightly optimistic.

## 14. New clues before the count (plan written on 2026-12-31, 13:05, before any number)

Basanos passed January, and before I count I want to know if there's anything left to win. I went through docs/24, sections 4 and 5, and the raw data, so that nothing gets tried twice. Not possible: "accounts that keep meeting in the same threads". My data has *every* banned account but only 1 in 100 random ones, so banned ones would meet each other more often just because of how I sampled. January isn't touched by any of this.

**A. The reader: a pretrained language network that learns to read whole accounts** (`scripts/reader.py`). Until now I counted words, phrases and habits, compared styles, or asked GPT-2 how surprised it is. My own small network started from zero (docs/22). Never tried: a network that already knows Reddit, trained further on my question.
- Network: LUAR-MUD (docs/23, section 11), 6 layers, already on my disk. All its weights keep learning, with one new output: banned or not.
- It sees only the text of the comments. No name, no subreddit, no time. Erased comments ("[removed]", "[deleted]") are left out, because they could give the ban away.
- Learns from half A of June, July and August 2025: at most 5,000 banned and 5,000 random accounts per month with 10 or more comments. 512 tokens of neighbouring comments, another random piece in each of 3 rounds. AdamW, learning rate 3e-5, first 10% rising, then falling to zero, weight decay 0.01, 8 accounts at a time, both groups weigh the same, seed 1.
- Asked: half B of September to December, so neither the accounts nor the months are known to it. Its answer is the mean over up to two pieces, the newest 1,024 tokens.

**B. Two marks nobody uses:** the share of comments with a flair, and the share marked controversial. Only June to September and November have them.

**C. Cleaner teaching:** the "doubtful" accounts (banned, but already writing in July 2022) leave the group of teachers. Maybe Argus learns from people there.

**The test for A and B:** a small judge learns from Argus's score, the group of the account and the new clue, on the other months, and is tested on September and November (October and December are only shown beside, because of their small random sample). Everything else like in the frozen team: 3% of all random accounts, heavy posters, over 18 and newcomers at most 5%. **Compared with the same judge with the clue shuffled**, inside banned and random accounts together.

**It goes in only if** in September *and* November Argus's part finds more than with the shuffled clue, by at least 2 points in the mean, with the 95% interval of the mean above zero, and random accounts are flagged at most 0.3 points more. For C the same against the same trees with an equal number of random other banned accounts left out. The gain for accounts over two years old and without the doubtful ones is shown apart.

**I expect:** A alone about as good as Deckard, +1 to +3 points on top, and hardly anything for old accounts. B: +0.5 at most. C: around zero.

**A trial first (13:04):** 16 teachers per group and month, only to see that nothing breaks. AUC 0.70 to 0.79 on 64 accounts a month. Far too few to mean anything, but it points the right way. The trial files are deleted. Afterwards I only made the order of the teachers fixed, so that a second run gives the same result.

**Result B, flair and controversial: FAILED, doesn't go in** (13:05, [output](results/clue_marks.txt)). Against the shuffled marks: +0.32 points in the mean (+0.12 to +0.54), the goal was +2. September +0.8, November -0.2. A bit of truth is in it, but far too little.

**My mistake (13:04):** I ran the trial and this small test beside the big job, and the processor touched 100 °C for a moment. The rule "one heavy job at a time" also counts for small ones.

### Second round of clues (plan written on 2026-12-31, 13:11, before any number of these)

**What I searched** (three web searches, only the summaries read so far, not the whole papers): [Behavior Change as a Signal for Identifying Social Media Manipulation](https://arxiv.org/html/2603.03128) (2026): an account's life written as symbols and cut into stretches. Real accounts change by a fairly steady amount, bots either hardly or extremely. For readers like mine: [Veit and Lones (2025)](https://arxiv.org/abs/2509.14936) compare language networks for bot detection. I found no published one that reads whole Reddit accounts.

**Is +0.32 for the flairs a good gain?** I hoped so, and it's worth a second look. But +0.32 is the distance to the *shuffled* marks. Against Basanos itself, September got +0.3 and November -0.5 points, with slightly fewer random accounts hit. So the practical effect is about zero. Raw shares also have an obvious confounder: in some subreddits everybody wears a flair, in others nobody can.

**B2. Flair and controversial, compared with the place:** the share of an account minus the share that's normal in exactly the subreddits where it writes. What's normal comes from random accounts of half A, subreddits with under 20 of their comments get the overall mean.

**D. Behaviour as words:** every comment becomes one word made of four parts: answers a post or a comment, pause since the last one (6 steps), length (5 steps), and the same, an earlier or a new subreddit. Newest 200 comments. Two things come out:
- how a book of these words, pairs and triples judges the account (logistic regression, learned from half A of June to August, the same teachers as the reader),
- how much the words change between neighbouring stretches of 10 comments: mean, smallest, largest, spread.

**E. All together:** the reader, B2 and D in one judge. One single try.

**The rule stays the one from above,** also for E. I'm now trying six things on the same two months, so one of them could look good by luck. That's why the bar of 2 points stays where it is.

**I expect:** B2 under +0.5. D +0.5, because the trees already know many habits of time. E about as much as the reader alone.

**Correction (2026-12-31, 15:20, before any number of D): half of clue D is not new.** I had written that I never measured how much an account changes. Wrong! I tested exactly this study's idea in docs/23, section 8 (`scripts/steady_or_sudden.py`): it holds on Reddit (42% of the banned accounts have nearly identical neighbouring stretches, against 20% of the random ones), but the trees gained nothing (55.7 to 55.5%), because the 65 habits know it already. I had only searched docs/24 and the section titles, not the whole of docs/. From now on: search all of docs/ and scripts/ for the paper and the idea first.
- **What is new in D:** the book of behaviour words, pairs and triples, with the pause and the step to the same, an earlier or a new subreddit in it. So if D brings something, it has to come from there.
- The test runs as planned. The four numbers about change stay in, the trees may ignore them.
- **About the study itself** (partly read now, partly only as a summary): Twitter only. Its F1 of 0.86 is below Botometer's 0.92 on the same accounts. Another reason not to expect much.

**The laptop switched itself off (2026-12-31, 15:28), in the middle of the reader's second round.** The system log breaks off without a shutdown, the battery was full, and the processor had been at up to 98 °C since 13:41 at full power. So most likely the protection against heat, but the log can't prove it. Consequences:
- `scripts/keep_cool.py`: at full power it now pauses from 88 °C (card 84 °C) until 76 °C, for up to 30 seconds. It was 95 and 90 °C before. My brake was too kind.
- `scripts/reader.py` now saves every 500 steps instead of once per round. Lost: round 2 from step 1 to at least 2,600. It goes on from the end of round 1 (loss 0.577). After a restart the order of the accounts and the pieces is the same as without a break, only the random switching off inside the network (dropout) differs.
- `data/external/work/rest.sh` runs everything that's left, one after the other.

**Cooler and faster (16:40):** the new brake alone made the training stand still 78% of the time, and the processor still jumped to 97 to 100 °C within a second. The cause was one fast processor core that mostly waits for the graphics card at full speed. Now every heavy job stays on the four economical cores (8 to 11, 3.3 instead of 4.4 GHz), uses 4 threads, and goes on from 80 °C (card 78) instead of 76, because the laptop hardly gets below 76 even when my job rests. It still pauses from 88 °C. The training went on from step 2,000 of round 2.

**Result A, the reader, first test: FAILED** (2026-12-31, 18:04, [output](results/clue_reader.txt)). Trained in three rounds (loss 0.577, about 0.52, 0.463), done at 17:56. Alone, on accounts and months it never saw, by text only, at 3% of the random accounts:

| | September | October | November | December |
|---|:---:|:---:|:---:|:---:|
| AUC | 0.802 | 0.866 | 0.877 | 0.891 |
| Banned found | 43.6% | 54.4% | 58.5% | 59.4% |

Beside Argus: +0.06 points against the shuffled answers (-0.35 to +0.51). Goal missed.

**But the test itself is broken.** With *shuffled* answers the judge is worse than Argus alone: September -1.2, November -3.6, December -14.1 points. An uninformative column must not do any harm. Likely reason (not proven): the judge is made of small trees with at least 40 accounts per leaf. The limits sit at the top 3 to 5%, and up there such trees give many accounts the same value and throw away Argus's fine order. A tool like that also swallows a good clue.

**The second tool, fixed at 18:10 before any number with it:** a logistic regression. Argus's score keeps its order, the clue (and its square, for "very low or very high") only shifts it. First it's checked **blind, with shuffled answers only:** in September and November it may be at most 1 point away from Argus alone for banned accounts and 0.3 for random ones. If it isn't harmless, no test is done with it. The rest of the clues (B2, D, E) use it too.
- **The goal gets stricter, not softer:** at least 2 points more than the shuffled clue *and* 2 points more than Argus alone, both intervals above zero, at most 0.3 points more random accounts.
- The first result stays as failed. If the reader passes the second test, it says so openly: passed on the second try, after a broken tool, on the same two months.
- The first test of the flairs (section above) used the broken tool too. B2 covers them with the new one.

**The test tools, tested with made-up clues** (18:07, `scripts/test_new_clue.py`, seed 5, [output](results/clue_tool_made_up.txt)). November, change in banned accounts found against Argus alone, in points:

| Made-up clue | First tool (trees) | Second tool (logistic) |
|---|:---:|:---:|
| Useless | **-3.83** | -0.80 |
| Weak but true (half a standard deviation) | **-2.00** | +6.00 |
| Good (one standard deviation) | +6.43 | +10.16 |

Random accounts moved by at most 0.35 points. So it's certain now: the first tool made even a true clue look harmful. The second one recovers true clues and hardly rewards a useless one, it even costs it 0.8 points. **My mistake:** this validation should have been done before the first real test, not after it.

> **Lesson:** every new test tool first has to find a made-up clue and reject an empty one.

### What came out: nothing new goes in (2026-12-31, 18:10)

The second tool passed its blind check with real accounts: shuffled answers move Argus by +0.15 (September) and -0.44 points (November), random accounts by at most 0.08 ([output](results/clue_tool_check.txt)). Then the real clues, mean of September and November, in points of banned accounts found, with 95% interval:

| Clue | Against shuffled | Against Argus alone | |
|---|:---:|:---:|---|
| A. The reader ([output](results/clue_reader_2.txt)) | +0.17 (-0.11 to +0.47) | +0.03 (-0.30 to +0.35) | FAILED |
| B2. Flairs compared with the place ([output](results/clue_places_2.txt)) | -0.26 (-0.48 to -0.04) | -0.84 (-1.10 to -0.59) | FAILED |
| C. Cleaner teaching ([output](results/clue_teachers.txt)) | -0.40 (-0.65 to -0.14) | +0.19 (-0.13 to +0.51) | FAILED |
| D. Behaviour as words ([output](results/clue_words_2.txt), [alone](results/behaviour_words.txt)) | +1.06 (+0.71 to +1.43) | +0.90 (+0.50 to +1.33) | FAILED, but the best single one |
| E. All together ([output](results/clue_together_2.txt)) | +1.86 (+1.40 to +2.34) | +0.38 (-0.09 to +0.90) | FAILED |

- **Why the reader brings nothing though it's strong alone** (`scripts/why_reader.py`, [output](results/why_reader.txt), a post hoc analysis): all its answers arrive, no mistake there. But it sees the same bots as Argus. Among banned accounts their scores correlate at 0.82 (September) and 0.74 (November), and with one limit for everybody it finds only 4.1 and 2.7% of the banned accounts that Argus doesn't have. AUC of both together: 0.832 instead of 0.829, and 0.929 instead of 0.929.
- **That's a result in itself, and I like it:** a network that only reads, without names, times or places, and all my counted habits, styles and phrases converge on the same bots. Two completely different ways, the same answer. What both miss probably doesn't show in the text at all.
- **D is a small true gain,** +2.2 points in September but -0.4 in November. One month isn't enough, my rule wants both.
- **E shows why I added the second condition:** +1.86 against the shuffled clues looks great, but against Argus alone only +0.38 is left. The shuffled columns had made the control worse.
- **Prediction.** My expectation (+1 to +3 points for the reader) was too hopeful.
- **The file:** `reader.pt`, sha256 `f6895072854c7be710f11a1406bfc1c5c2e7f3cff92edbd838f28f586010bcf7`, on New Volume, never on GitHub, because it learned from real comments. Kept, but not used.

**With that my stopping rule is reached for good** (docs/24, point 22): seven ideas in a row (waking up, fitting answers, and the five here) and none brought 2 points. The information in one account's comments of a single month is practically exhausted. More could come from somewhere else: more months per account, whole networks of accounts with everybody in them, or better labels.

## 15. The final version (2026-12-31)

**Basanos stays exactly as he was frozen.** Nothing passed, so nothing changes, and that has a good side: **the proof of January 2026 belongs to exactly this detector.**

| Part | File | sha256 | State |
|---|---|---|---|
| Basanos (Argus who reads, limits, judge for GPT-2 bots) | `best_team.joblib` | `00045a45ce1c545d…` | final, copy checked |
| Deckard, whose score Argus uses | `next_1.joblib` | `61bc25618edc…` | final |
| Detector before (hand rules and learned model) | `data/learned_model.json`, `data/batches.json` | `06ecd028d154…`, `cc92b3528426…` | final |
| Markov judge, only for old times | `markov_judge.joblib` | `d03711e7f0f7…` | final |

**How good is he?**

| | Banned accounts found | Random accounts flagged |
|---|:---:|:---:|
| January 2026, never seen, "almost surely" | 54.1% (53.4 to 54.8) | 1.2% (0.9 to 1.4) |
| January 2026, with "maybe" | 72.9% (72.3 to 73.6) | 5.8% (5.3 to 6.3) |
| Accounts that write little, five months together, "almost surely" | 20.8% | 0.4% |
| Real GPT-2 bots of 2019 to 2021 | 98% | about 1% |
| Real Markov bots of 2015 to 2022 | 28 of 28 | 1.5% of 2,000 new people |

**What he can't see:** old accounts that write normally (January, over two years old: 25.0% "almost surely"), Markov bots with a memory of three words (8%), copied comments, AIs nobody taught him, and accounts with fewer than 10 comments.


**A fairer comparison of the reader and Argus** (18:20, corrects what I said in the evening before the test): I had put the reader's 43.6% beside Argus's 42.8%. But Argus had limits that protect people, the reader had none. Under identical conditions, one limit for all, 3% of random accounts: Argus 52.5% and 75.2% (September, November), the reader 43.6% and 58.5%. So the reader is clearly weaker, not equal. It sees a part of the same bots.

## 16. What did I miss? A search through everything (2026-12-31, 18:25)

I listed every topic of docs/15, 17, 18, 22, 23 and 27 and searched online for what's not in there (nine searches, three papers and one data set read, some of it only as summaries).

| Found | What it could bring | State |
|---|---|---|
| [TRACE-Bot](https://arxiv.org/html/2604.02147) (2026): a language network and behaviour in **one** judge, F1 0.985 on Twitter, 0.924 without the behaviour | Mixing the reader with the habits. I only added his score on top | **F, tested next** |
| The same paper: how well an account's actions can be compressed, and scores of AI text detectors per account (mean, spread, extremes) | Close to my behaviour words and to "how surprised is GPT-2" (docs/23, section 19), which brought nothing | Low hope |
| [LLM-Boost](https://arxiv.org/abs/2502.02672) (2025): trees that start from the language network's score and learn only its mistakes | Another way of mixing | Covered by F |
| [OMNI-A](https://arxiv.org/html/2612.35937) (December 2026): a detector for Reddit **without a ban list**. 670 of 703 public bots found, but 40 of 400 people wrongly called bots, and those people were chosen by the same rule | Labels that don't depend on BotBouncer. Too many wrong alarms, and its bots are open helper bots | Idea noted, not better than mine |
| [batrnak's data set](https://github.com/batrnak/Reddit-Bot-Detection-Dataset), which I have as "BotBouncer 2026": of 2,779 accounts on the ban list **only 1,240 were also banned by Reddit itself**, and 704 people have a checked author tag | **The clean exam (G):** surely bots against surely people of today. And the sure people are a ruler for the count | **Next after F** |
| [Mapping the Reddit Bot Ecosystem](https://arxiv.org/html/2607.23941) (2026): 3,389 public bots in 18 kinds, first one from 2005 | Only open bots, no hidden ones, no share | For the paper |
| Networks of accounts (many papers, nearly all Twitter) | Needs *everybody* in the data, not 1 in 100 people (section 14) | Only with a new kind of data |

**What I think is really missing:** not another clue, but better labels. If more than half of the ban list isn't confirmed by Reddit, then some of my "missed bots" may be no bots at all, and Basanos may be better than his numbers. G can show that.

**F, exact plan (before any number):** Argus's trees with all his 34 or so habits, plus the reader's score, the book of behaviour words and the four numbers about change, learned together. Teachers: September to December without the tested month. Compared with the same trees without the new columns, and with shuffled ones (3 shuffles). Same goals as before: 2 points against both, intervals above zero, at most 0.3 points more random accounts. First the tool check in the same run: a useless and a weak true made-up clue. **I expect** +0.5 to +1.5, so probably a miss. It's the eighth idea on these two months, so a pass would need a new month as proof.

**G, the clean exam, exact plan (18:30, before any number):** January 2026, frozen Basanos, nothing adjusted. 126 bots that stand on the ban list *and* carry a ban by Reddit on their profile, and 286 people with a checked author tag (r/science, r/AskDocs and so on). All with 10 or more comments, none of them ever taught anything. Same chain as the big exam (`scripts/clean_month.py`, `data/external/work/clean_exam.sh`). With so few accounts the 95% interval is about 9 points up and down for the bots.
- **What I want to know:** does he find clearly more than the 54.1 and 72.9% of January's whole ban list? And how many surely real people does he hit?
- **No pass or fail,** it's a measurement. These people write in science and news places, so they're not all of Reddit.
- **I expect** 60 to 75% "almost surely", 80% with "maybe", and at most 1 or 2 of the 286 people "almost surely".

### F, the result: failed, but the measuring was shaky (2026-12-31, 18:29, [output](results/clue_mixed.txt))

Against shuffled +0.50 (+0.07 to +0.96), against Argus alone +0.90 (+0.45 to +1.36). Goal was +2, so **FAILED**. But the tool check in the same run went wrong too: in November a *useless* made-up clue brought +2.25 points and a weak true one only +0.50. The reason: with every new column the limits move a little, and that alone makes 1 or 2 points. So F is inconclusive, in either direction. It gets repeated below with a steadier ruler.

### The last round, straight on Basanos (plan written 18:40, before any number)

Up to now every clue only had to help Argus. Now the ruler is **Basanos himself**, both of his judges together. Teachers: July to December without the tested month. Tested: half B of September and November, as before. `scripts/last_clues.py`.

**The ruler:** Basanos hits a certain share of random accounts, once with "almost surely" and once with "maybe" too. Every candidate may hit exactly as many, and then I count the banned ones he finds. So no limits that move. All candidates give one score per account, made by judges that never saw that account. A logistic regression puts it beside Argus's score and the answers of the detector before.

| | Idea | From |
|---|---|---|
| J | One common score of both judges, instead of "both / one of them", with their disagreement as a clue | CSC (Qian et al. 2026) |
| P | **A judge that only knows people.** He learns what's normal, from random accounts only, and everything strange stands out | One-class detection (isolation forest) |
| S | **Specialists.** One judge per kind of bot (6 kinds, found by the computer), and the loudest one counts | Sayyadiharikandeh et al. 2020, used in Botometer |
| R | **The rhythm.** Gaps between comments: two humps, a daily spike, and whether a long gap follows a long one | RSC (Ferraz Costa et al. 2015) |
| M | The reader and the behaviour words inside Argus's trees: F again | TRACE-Bot 2026 |
| L | **Doubt your teachers.** Accounts whose label looks wrong to the other judges don't teach (the 5% most doubtful of each side) | Confident learning (Northcutt et al. 2021) |
| Z | All of them together | |

**Goal, for each:** mean of both months and both strengths at least 2 points better than Basanos, than J without the idea, and than the idea shuffled (for L: as many random teachers left out). 99% intervals above zero, because it's seven tries at once, and better in both months. **Tool check first:** a useless made-up clue has to stay within 1 point, a weak true one has to bring at least 2. If not, nothing gets read.
**If one passes,** it isn't in yet: September and November have been looked at too often. It would need a new month as proof.
**I expect** +0 to +1.5 each, Z maybe +2.

### One more check for the count: do checked people come out as people? (plan written 18:42, before any number)

The people in my ruler are from July 2022. But people write differently today, and if that alone looked a bit like a bot, the count for 2026 would be too high. The 286 checked people of the clean exam can show it. Ruler: all people of July 2022 and the banned accounts of January 2026, exactly as in the count. Crowd: only the 286, so the truth is about 0%.
- **Good:** measured at most 2.2% of the comments (the highest that a crowd without any bot gave in the test of docs/10, section 9). Above that the count needs a second ruler with people of today, and I say so beside every number.
- **I expect** 0 to 2%.
- **Weak spot:** 286 people from serious places aren't all of Reddit.

### G, the result: I was wrong about the labels (2026-12-31, 18:49, [output](results/clean/basanos_clean.txt), [by age](results/clean/why.txt))

| | 126 confirmed bots found | 286 checked people flagged | January's whole ban list, for comparison |
|---|:---:|:---:|:---:|
| Almost surely | **28.6%** (20.6 to 36.5) | **0.7%** (2 people) | 54.1% / 1.2% |
| With "maybe" | **41.3%** (33.3 to 50.0) | 6.6% (19 people) | 72.9% / 5.8% |

I had expected 60 to 75%, and even wrote that Basanos might be better than the numbers, because the ban list could be full of people. **The data do not support that hypothesis at all.** I'm glad I tested it before believing it.

**Why so few?** (`scripts/clean_why.py`, a post hoc analysis.) These bots are *old*: 81 of 126 (64%) have an account over two years old, on the ban list it's 24%. And old accounts are where sensitivity is lowest:

| Age of the account | Confirmed bots, almost surely / with maybe | Ban list of January, the same |
|---|:---:|:---:|
| Under 90 days (18) | 50.0% / 77.8% | 70.0% / 85.6% |
| 90 days to one year (22) | 72.7% / 86.4% | 58.1% / 78.6% |
| 1 to 2 years (4) | 0 of 4 / 1 of 4 | 36.6% / 61.9% |
| 2 to 5 years (14) | 14.3% / 14.3% | 32.0% / 56.2% |
| Over 5 years (67) | **13.4% / 23.9%** | 17.8% / 36.2% |

If January's ban list had the same age distribution as these bots, Basanos would find 34.3% and 53.4% there. So "almost surely" fits (34.3 lies inside 20.6 to 36.5), and with "maybe" it's really a bit worse here (53.4 is above 50.0). They come from only 15 news and politics places, which may be the reason, but I didn't test that.

**Consequences:**
- **People: good.** 2 of 286 checked people "almost surely", as in January. But 19 get a "maybe", so "maybe" stays no verdict.
- **Old accounts are the real hole,** now also with bots confirmed twice. That some of them are people banned for other reasons is still possible, because a ban by Reddit isn't proof of a program either. This test just provides no evidence for it.
- **For the count:** if the real bots out there are older than the ban list, the count is biased **downwards**. So it needs a second ruler with the confirmed bots or with the same mix of ages, and both numbers side by side.
- **The five goals** of the big proof, which the script also prints ("did not pass"), don't count here: they're made for thousands of accounts, and I had written "no pass or fail" before.
- **My mistake on the way:** the last part of `scripts/proof.py` broke off, because no special crowd was large enough. Only that line was changed, no verdict.

### The checked people in the count: 0.00% ([output](results/clean/people_count.txt))

286 people of today with 46,979 comments, measured with the people of July 2022 as ruler: **0.00% bots** (95%: 0.00 to 0.00%). Allowed were 2.2%. So writing in 2026 doesn't make people look like bots by itself. The narrow interval isn't to be taken literally: 286 people from serious places are not a representative sample of Reddit.

### The last round: my tool check asked for the impossible (written 18:57, before any gain of the seven ideas was shown)

The first start broke off on a wrong call, the second one stopped itself at the tool check: a useless clue changed nothing (-0.02), but the weak true one brought only +0.69 instead of the 2 points I wanted. All I've seen of the ideas so far is how well each one does *alone* (AUC), not one gain.

So: is the ruler blind, or is such a clue worth so little? With made-up clues I know the best possible use exactly (`scripts/test_last_clues.py`, 8 seeds, [output](results/last_clues_tool.txt)). Points gained, mean of both strengths and both months:

| Made-up clue: distance between bots and people | My ruler | Best possible |
|---|:---:|:---:|
| 0 (useless) | -0.02 | 0.00 |
| 0.5 (weak) | +0.97 | **+1.68** |
| 1 | +4.14 | +4.81 |
| 1.5 | +9.72 | +10.49 |

**The ruler is fine, my requirement was wrong.** Even under optimal use, the weak clue can't reach 2 points beside a detector that's already this good. The new check: the useless clue within 1 point, and the clue with distance 1 at least 2 points. The goal for the ideas stays exactly as it was. For very weak clues the ruler gives away up to 0.7 points, so an idea that ends just under 2 would deserve a second look.

### The last round, the result: all seven failed, but something else turned up (2026-12-31, 19:05, [output](results/last_clues.txt))

The tool check passed this time: useless -0.02, true +3.96 points. Mean of September and November and of both strengths, 99% intervals:

| Idea | Against the common score without it | Against itself shuffled | |
|---|:---:|:---:|---|
| J. Disagreement as a clue | -0.14 (-0.92 to +0.37) | | FAILED |
| P. A judge that only knows people | +0.01 (-0.12 to +0.09) | +0.03 | FAILED |
| S. Specialists | +0.31 (-0.51 to +0.98) | +0.30 | FAILED |
| R. The rhythm | +0.30 (-0.73 to +0.91) | +0.31 | FAILED |
| M. The reader and the behaviour words among the habits | +0.34 (-1.00 to +1.09) | +0.24 | FAILED |
| L. Doubt your teachers | +0.24 (-0.48 to +0.34) | +0.15 | FAILED |
| Z. All together | +0.09 (-1.41 to +1.49) | +0.25 | FAILED |

None comes near 2 points, not even as a "second look". The judge that only knows people is interesting all the same: without having seen one single bot it reaches an AUC of 0.680 and 0.810. But that information is redundant, Argus has it all already.

**And now the strange part.** The common score *without* any new idea, just both judges added up instead of "both / one of them", finds **10.05 points more** than Basanos (7.12 to 11.79) at the same share of random accounts. That's too good. And I know this trap (docs/22, section 42): Basanos has limits that protect heavy posters, over 18 posters and newcomers, and the common score had one limit for all. So these 10 points may be paid by real people in exactly those crowds.

### N: the common score, the strict test (plan written 19:10, before any number of it)

`scripts/common_score.py`. July to December, each month judged by what the other five taught.
- **Strict comparison:** in *every* crowd (six kinds of account, each split into younger and older than 90 days) the common score may flag exactly as many random accounts as Basanos does there. Then nobody pays more than before.
- **Three versions:** Argus's score alone (N1), a simple sum by logistic regression of Argus and the answers of the detector before (N2), and N2 shuffled in its second part as the control.
- **In real life** the limits can't come from the tested month. So also: limits learned from the other five months, for 1.2 and 5.8% of random accounts, protected crowds at most 2 and 7%.
- **Goal:** in the strict comparison at least 2 points more at "almost surely", 99% interval above zero, better in at least 5 of 6 months, and not worse at "with maybe". In real life at most 1.5% of random accounts "almost surely" in the mean, and no protected crowd over 3%.
- **January isn't touched.** Its result belongs to the frozen Basanos. If N passes, it's "better on 2025, not proven", and only a new month can prove it.
- **I expect** that 2 to 4 of the 10 points survive.

### N, first half: huge on paper, gone in real life? (19:20, [output](results/common_score.txt))

| "Almost surely", mean of July to December | Banned found | Random flagged |
|---|---|:---:|
| Basanos | 40.8% | 1.01% |
| Argus alone, as strict as Basanos in every crowd | **50.6%** (+9.73, 99%: 7.76 to 13.24, 6 of 6 months) | 1.01% |
| Argus alone, limits from the other months | **37.0%** | 1.21% |

So the detector before isn't even needed for it: shuffled answers do as well (+9.68), the real ones even cost a little (+7.94). It looks as if "both must agree" wastes a lot, and a stricter Argus alone is better.

**But two things are wrong with the +9.73:**
1. The limits come from the tested month. With 12 crowds and only about 40 flagged people that's a cheat of its own: each limit sits exactly under the next person, so on new people about 12 more of 4,000 would get flagged (0.3 points on top of 1.0).
2. My real-life limits were much kinder than Basanos (heavy posters at most 2%, he flags 2 to 6% of them), so that line isn't a fair comparison either. And in October 3.5% of the heavy posters were flagged, over my 3%. **By my own goal N isn't passed.**

**N3, to settle it (plan written 19:22, before any number):** in the other five months I look how often Basanos flags people in each crowd, and set the limits of the new score there to exactly that. Then the limits go untouched to the tested month. **Goal:** at "almost surely" at least 2 points more banned accounts in the mean and in at least 5 of 6 months, while the mean share of random accounts is at most 0.1 points over Basanos. **I expect** that +4 to +8 stay.

### N3, the result: PASSED. A stricter Argus alone beats the team (2026-12-31, 19:25, [output](results/common_score_carried.txt))

Limits only from the other five months, as strict in every crowd as Basanos was there. "Almost surely", points more than Basanos:

| | July | August | September | October | November | December | Mean | Random accounts, mean |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **N1. Argus alone** | +5.7 | +8.5 | +2.5 | +6.6 | +6.3 | +5.9 | **+5.91** | **-0.03** |
| N2. Common score of both | +4.2 | +7.8 | +3.5 | +5.3 | +5.9 | +3.9 | +5.06 | +0.06 |
| N2 with shuffled answers | +5.2 | +8.8 | +3.0 | +5.8 | +4.5 | +5.4 | +5.44 | -0.03 |

With "maybe" N1 finds 4.27 points more, and flags 0.35 points fewer random accounts. Goal reached: at least 2 points, 6 of 6 months. So about 4 of the 10 points were an illusion, and 6 are real.

**Why?** "Almost surely" was a yes from Argus *and* a yes from the detector before. A bot that Argus is completely sure about dropped out as soon as the older one said no, and the older one says no a lot. So the conjunction discarded information, and it's better to ask Argus *how* sure it is. In these months the older detector adds nothing to that. So the answer to "what's the better combination" is:

> **No combination. One judge less.**

**June, looked at afterwards** ([output](results/strict_argus_june.txt)), always Argus's hardest month: "almost surely" 15.3 to 16.6% (+1.27, 99%: +0.40 to +2.05), but random accounts 0.80 to 0.92%. With "maybe" 29.6 to 33.1% (+3.52) at the same 5.4%. It holds, but small. So the gain isn't the same everywhere.

**Limitation:** N came up by accident, as the comparison line of another test, on months I've looked at many times. It's **better on 2025, not proven.**

**Frozen before any new month is read** (19:35, `scripts/strict_argus.py`, [output](results/strict_argus_frozen.txt)): `strict_argus.joblib`, sha256 `f8ba495ba1fe06a7806bd6424b4268febb8e063ad2eb79db1be56ae618db7b68`. It holds only limits, two for each of 12 crowds. The judges are those of the frozen Basanos. On its teachers: 38.1 to 44.1% "almost surely", both 0.97% random. **Basanos stays the official detector** until a new month has decided.

**The exam, rules fixed now:** February 2026, all accounts of half B with 10 or more comments, both versions on the same accounts, nothing adjusted. The candidate replaces Basanos if all four hold:
1. "Almost surely" finds at least 2 points more banned accounts than Basanos, 95% interval above zero.
2. It hits at most 1.5% of the random accounts (upper end of the 95% interval).
3. With "maybe" it doesn't find fewer, at no more than 0.5 points more random accounts.
4. No protected crowd is hit more than 2 points more often than by Basanos.

It needs about 7.5 GB (January's size) and 6.5 are free, so space comes first. It's also my decision whether to do it before or after the count.

**The count doesn't depend on it.** It never uses the limits, only Argus's score itself and the answer of the detector before (docs/10, section 9).

## 17. February 2026, and the last idea (plan written on 2027-01-01, 12:15, before any number)

### The exam of the candidate: what is still open in the rules

The four rules of section 16 stay word for word. Added, before one account of February is read:
- **The comments:** `RC_2026-02.zst`, 42,543,698,410 bytes, from the same server as January (`seed.pullpush.io`, named in the torrents of Arctic Shift).
- **The posts:** the archive I used until now (open-index/arctic on Hugging Face) is closed since my last visit: it asks for a login. I don't go around that. The posts come from `RS_2026-02.zst`, 17,833,456,376 bytes, same server as the comments (`scripts/stream_posts.py`). Same fields.
- **The ban list:** July 2025 to the end of February 2026, which I had already read for January. January had one more month of reports after it, February has none. So a few more bots are hidden among the "random" accounts, and rule 2 gets a little harder. For both versions alike.
- **Who:** all banned and all random accounts of half B with 10 or more comments, at most 20,000 banned ones, like in January. Seed 1, 2,000 redraws of accounts, both versions on the same redrawn accounts.
- **Protected crowds of rule 4:** heavy posters (20 or more posts), mostly over 18, under 90 days, "almost surely", measured values. Crowds with fewer than 30 accounts don't count.
- **The script** (`scripts/february_exam.py`) is tried out on September 2025 first, where the answer is known. Not on January: that belongs to the frozen Basanos.
- **I expect:** +3 to +6 points, random accounts about 1.1%, passed. The one I worry about is rule 2.

### T: all comments of an account as one long text

**Published first:** Li, Kang and De Bie 2026 (docs/28, section 6): an AI-text judge that guesses on single short comments gets 0.894 when the 50 comments of an account are joined. On made-up bots of one model. My GPT-2 test (docs/23, section 19) read every comment alone.

`scripts/joined.py`. The newest 48 comments of an account, 300 characters each, no links, oldest first, with an empty line between them. The reader is Qwen2.5-1.5B-Instruct, which is already here, much newer than GPT-2, and reads far more at once. It reads at most the first 1,024 tokens. Binoculars itself needs two big models and doesn't fit on my card, so I use its cousin Fast-DetectGPT, which needs one.

1. **Joined:** how likely the words are, how unsure the model is, likelier than its own choice would be, first choice, top 10.
2. **Alone:** the same words, but every comment read by itself. So length can't be the difference, because both see the same words.
3. **The gain** between both: how much does it help to know what the account wrote before? That's new, I found nobody who measured it. A bot that repeats its own pattern should help the model more.

**Three steps, each only if the one before worked:**
- **a) Does the tool work?** My own AI bots against random accounts: AUC of the joined score at least 0.70.
- **b) Does it know anything Argus doesn't?** 1,000 banned and 1,000 random accounts of half B, October 2025 (not a test month). Inside five groups with about the same score of Argus, the best of the numbers needs a mean AUC of at least 0.55 (or at most 0.45). Shuffled for comparison.
- **c) The real test:** all accounts of September to December, like the reader of section 14 (`scripts/new_clue.py`): at least 2 points more in the mean of September and November against shuffled, both months better.

**I expect:** a) yes. b) just about, the gain more than the rest. c) under 2 points, like 15 ideas before it.

**The exam script, tried out on months with known answers (2027-01-01, 12:08):** it runs, and its self-checks fail a made-up bad candidate in all four rules. On September 2025: +3.76 points, but 1.18% random with an upper end of 1.53%, so it would *fail* rule 2 by a hair. On June 2025: +1.53, so it would fail rule 1. Both months helped to teach the judges, so this is a rehearsal and proves nothing. But it shows that the exam isn't a gift.

**Tool check a), two mistakes of mine first:** the "own bots" in my first run were the *twins*, real people cut like my bots (0.645 meant people against people). And the right list also holds 200 real accounts as controls. Both fixed, then run again.

### T, step a): failed, and the paper's jump isn't about joining (2027-01-01, 12:51, [output](results/joined_tool.txt))

AUC of "how likely the words are" (1 = always likelier for bots, 0.5 = guessing, under 0.5 = upside down):

| Writer | Accounts | Joined | Alone |
|---|:---:|:---:|:---:|
| GPT-4o-mini (BotSim-24, against its people) | 129 | 0.95 | 0.94 |
| Qwen 2.5 1.5B (the reader itself) | 13 | 0.93 | 0.99 |
| Qwen 3.5 4B | 14 | 0.73 | 0.76 |
| Ministral 3B | 13 | 0.41 | 0.63 |
| Claude Opus 5.6 | 67 | 0.37 | 0.51 |
| Gemini 4 | 66 | 0.33 | 0.41 |
| Gemini Helium | 67 | 0.22 | 0.33 |

My bots stand against 347 real people cut in the same way. All 275 together: the best joined number gets 0.66 ("how unsure the model is"), Fast-DetectGPT 0.60 turned around. I had asked for 0.70. **Failed.**

- **On the paper's own set, single comments work as well as joined ones** (0.94 and 0.95). So the jump from 0.48 to 0.89 is attributable to their judge Binoculars, which breaks on short texts, and not to joining.
- **It doesn't recognise AI, it recognises relatives and weak writers.** The newest Claude and Gemini models, told to write like a person, are *less* predictable than people. A score whose direction reverses between one bot and the next can't be one rule.

**By the plan T ends here.** But the card is free while February loads, so I still run step b) on real banned accounts, **as an extra outside the plan** (written down before it runs). If that gate opens, step c) follows with its own rules, and this failure stays written next to it.

**Is the new source of the posts the same as the old one? Yes (2027-01-01, 13:10).** I still have January's posts from the closed archive. Compared over the first hours of January 2026: all 1,903 of my old posts are in the new source, and author, community, title, score, number of comments, link, over 18 and flair are identical in every single one. The new source has 24 posts more of the same accounts (1.3%). The comments come from the same server as January's. They're read with two connections now instead of one (the parts are put back in order, 20 MB checked byte for byte).

### T, step b), the extra look at real accounts: gate closed (2027-01-01, 13:34, [output](results/joined_gate.txt))

850 banned and 957 random accounts of October 2025 with at least 100 words (drawn with seed 1, 1,000 each before that).

- **By themselves** some numbers are informative: the gain from knowing the earlier comments gets 0.69 (banned accounts repeat their own pattern more), Fast-DetectGPT alone 0.38, so banned accounts are *less* typical for a language model than others.
- **Conditional on the score of Argus,** so inside groups where it is about the same, nothing is left: the best of 13 numbers gets 0.529, and the best of 13 shuffled ones reaches up to 0.556 by pure luck. The gain falls to exactly 0.500. Argus knows it already, from simpler habits.
- **The criterion was 0.55. Closed, so step c) doesn't run.** That's idea number 16 in a row that adds nothing from the comments of a single account.

**Settings:** Qwen2.5-1.5B-Instruct `989aa77`, half precision, 48 newest comments, 300 characters each, oldest first, first 1,024 tokens, links cut out, an empty line between comments (not counted). Alone: the same tokens, each comment after a fresh start mark. 200 shuffles inside the groups.

### A change of plan: the candidate's exam on January (written on 2027-01-01, about 13:45, before its number was seen)

February is 60 GB, and it takes the whole day. I wanted it faster. January 2026 is already here, complete. Until now I had a rule: January belongs to the frozen Basanos alone, and only a *new* month may decide about the candidate. **I'm changing that rule, and this is why it's still fair:**
- The candidate was frozen on 2026-12-31 at 19:35 (`f8ba495b…`). Its limits come from June to December 2025 only. Neither its judges nor its limits ever saw January, and nobody ever looked at what it does there.
- The idea was found on July to December 2025, not on January.

**What is less clean than February:** I knew Basanos's own January result before the candidate existed. So January isn't untouched, only untouched *by the candidate*. That stays written next to the result.

**The rules are the four of section 16, word for word,** same script, same seed, run once. All four hold: the candidate replaces Basanos. One fails: Basanos stays. Whatever comes out, nothing gets adjusted afterwards, and January is used up for the candidate too.

**I expect** +4 to +7 points, and about 1.2% random accounts.

### THE RESULT: PASSED. The candidate replaces Basanos (2027-01-01, [output](results/2026-01/candidate.txt))

January 2026, 19,980 banned and 7,341 random accounts of half B, both versions on the same accounts, nothing adjusted:

| Share flagged | Basanos: banned / random | **The new one: banned / random** |
|---|:---:|:---:|
| Almost surely | 54.1% / 1.16% | **59.9% / 1.19%** |
| Almost surely or maybe | 72.9% / 5.82% | **76.6% / 6.17%** |
| Almost surely, accounts over two years old | 25.0% / 0.53% | 30.4% / 0.61% |
| Almost surely, mostly over 18 | 42.9% / 2.03% | 58.3% / 3.29% |
| Almost surely, 20 or more posts | 56.6% / 5.23% | 64.0% / 5.88% |
| Almost surely, under 90 days | 70.0% / 3.59% | 74.3% / 3.90% |

| Rule, fixed on 2026-12-31 | Result | |
|---|:---:|---|
| 1. At least 2 points more "almost surely" | +5.80 (5.36 to 6.25) | passed |
| 2. At most 1.5% of random accounts, upper end | 1.19%, upper end 1.44% | passed |
| 3. With "maybe" not fewer, at most 0.5 points more random | +3.64, random +0.35 | passed |
| 4. No protected crowd over 2 points worse | worst: over 18, +1.27 | passed |

- **Almost exactly what 2025 had promised** (+5.91 there, +5.80 here). So the effect replicates, and it was no luck of the months I had looked at so often.
- **What it is:** Argus alone, asked *how* sure it is, with two limits for each of 12 crowds. The older detector has no say any more for modern accounts. One judge less, and better.
- **Who pays:** over 18 posters get hit a bit more often (3.3 instead of 2.0%), and "maybe" flags 0.35 points more random accounts. Both inside my rules, but not nothing.
- **Old accounts stay the biggest hole:** seven of ten banned accounts over two years old still aren't "almost surely".
- **How clean is it?** The rule that January belongs to Basanos alone was changed the same day, before the number was seen (above). A second look at a whole new month would still be nice. But the archive with the ban lists is closed, so months after February 2026 have no labels for me at the moment.

**In force from now on:** `strict_argus.joblib` (`f8ba495b…`) on top of the judges in `best_team.joblib` (`00045a45…`, it needs both files). For comments before 30 November 2022 nothing changes: the judge for old text bots and the detector before. Basanos stays frozen as the one before. **The count of docs/10 doesn't change,** it never used the limits.

**February stopped on purpose** at 6.9 GB of 42.5 (comments, saved point 225) and about 2.6 GB of 17.8 (posts, would have to start over). Kept in `months/stream_2026-02` and `months/posts_2026-02`. To go on: `CONNECTIONS=2 BOUNCER_LIST=bouncer_list_2026 BIG_DISK=... sh scripts/read_months.sh 2026-02`.

### So, is the detector finished?

**With the data I have: yes.** Sixteen ideas in a row yielded nothing new from the comments of a single account, and the one thing that did help was using Argus better. Further improvement would require something I don't have: whole networks instead of 1 in 100, better labels (the survey), and new ban lists. "Perfect" it is not: of 100 banned accounts it finds 60 almost surely and 77 with "maybe".

## 18. Rhadamanthys, and a second look at his exam (2027-01-01, afternoon)

**He has a name now: Rhadamanthys.** In the Greek myths he's one of the judges of the dead, and the strict one. It fits so well: one judge, nobody beside him, and he only says "almost surely" when he really means it. The eyes are still those of Argus.

His exam went fast, maybe too fast for something this important. So everything got checked again before I believe it (`scripts/check_strict.py`, [output](results/2026-01/check_strict.txt)). Nothing was adjusted.

| Question | Answer |
|---|---|
| Is the calculation right? | **Yes.** Done again with separate code from the scores on: 59.9% / 1.19% and 76.6% / 6.17%, the same numbers |
| Are the scores the same as before the exam? | Yes. All 27,321 match those saved on 2026-12-31 for the count (difference under 0.000000000000001) |
| Are the files the frozen ones? | Yes, both fingerprints |
| Is he judged by trees that know the account? | No. Every account goes to the fifth that never saw it |
| Did one big bot factory make the result? | No. Without the ten largest groups made in the same hour: 61.5% (Basanos 55.6%). Without the ten most common main communities: 56.7% (50.7%) |
| Short writers and other languages? | Better than Basanos in all four groups at "almost surely". Short English writers stay hard: "maybe" hits 10.8% of the random ones (before 9.8%) |
| Surely known accounts (126 bots, 286 checked people) | 30.2% of the bots (Basanos 28.6%) and 1 of the 286 people (2). With "maybe" 42.1% (41.3%) and 22 people (19). **So on these mostly old bots he's hardly better** |
| People before ChatGPT (July 2022, 7,524 random accounts) | 0.25% "almost surely" (Basanos 0.17%), with "maybe" 3.7% (2.8%) |

**The number that has to stand beside the 1.2%:** of the random accounts of January, 79% were also there in 2025. Among the **1,545 that weren't, 2.3% get an "almost surely"** and 9.9% with "maybe" (Basanos: 2.1% "almost surely"). Is that a leak? Partly it's age, because new faces are often new accounts. Standardised to the same mixture of ages it's 1.75 against 1.13%. The remaining difference is unexplained: they may be harder people, or bots nobody has caught yet. It doesn't affect the comparison, because Basanos has the same gap. But whoever meets a stranger should think of 2 in 100 and not 1.

**And how untouched was January?** Nobody had looked at Rhadamanthys there before the exam. But Basanos's result, the one of Argus alone at the normal limit (64.8% / 3.3%) and the count were known. Section 16 says that only a new month can really prove it. I moved that exam to January for speed, so it's a fair test, but it does not meet the standard of a month nobody had opened. February would still be that month.

**Verdict:** made correctly, and better than Basanos wherever there are enough accounts to tell. Rhadamanthys stays.

---

<sub>← [Methods in Detail](26_Methods_in_Detail.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Every Idea](28_Every_Idea.md) →</sub>
