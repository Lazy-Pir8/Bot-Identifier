# The team: my best detector (started 2026-12-29)

All my good judges know different things. The hand rules know the old school, Argus knows the bots of 2025, the GPT-2 judge knows the children of GPT-2. Alone, each of them is blind somewhere. So now they become one team! After that I freeze it, and then it's time to measure the crowd (docs/24, point 23).

**Published first.** [Sayyadiharikandeh et al. (2020)](https://arxiv.org/abs/2006.06867), the people behind Botometer, did just this for Twitter: one judge per kind of bot, and the most suspicious one decides. On accounts from unknown collections their F1 was 56% better on average. What they warn about, and I saw it myself in docs/22, section 41: the wrong alarms of all judges add up. So every judge has to be strict.

## 1. The plan, fixed before any number (2026-12-29)

**A. Markov bots: the memory test** (`scripts/memory_test.py`). A Markov chain chooses the next word from the last two words and forgets everything before. A person remembers the whole sentence. So GPT-2 guesses the next word of a comment twice: once with everything before it, once with only the last four tokens. For people the long memory should help a lot, for Markov bots hardly. I found similar ideas (what shuffling does to a text, [Luminol-AIDetect](https://arxiv.org/abs/2604.25860)), but nobody who did it for Markov bots.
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
|---|---|---|
| Detector of now | 50.5% | 3.8% |
| Argus, no rule for newcomers | 56.4% | 2.9% |
| **Argus, fair to newcomers too** | **52.9%** | **2.9%** |
| **Both say BOT** | **40.8%** | **1.0%** |
| At least one | 62.6% | 5.7% |

Real people wrongly flagged, four months where I know the age (July, August, September, November):

| | Heavy posters | Over 18 | Under 30 days | Under 90 days |
|---|---|---|---|---|
| Detector of now | 16 to 27% | 8 to 11% | 8 to 14% | 6 to 10% |
| Argus, fair to newcomers too | 2 to 7% | 3 to 5% | **2 to 6%** | **3 to 5%** |
| Both say BOT | 2 to 6% | 1 to 3% | 2 to 4% | 2 to 3% |

So he finds a bit more than everything I had, hits fewer people, and newcomers and busy people are finally treated like everybody else. The rule for newcomers costs 3.5 points (I expected 2 to 3). "Both" hits 0.8 to 1.3% of people, I wanted under 1% in every month, so nearly. In November it finds 49%, just as I guessed.

**June, the month that is only a look on the side, is worse:** Argus with the newcomer rule 20.9% / 3.0% against 23.9% / 3.2% now, and still 6.9% of the newest accounts flagged. "Both": 15.3% / 0.8%. July to December helped with designing Argus, so the truth for an unknown month may lie between the two.

### D: remembering doesn't help

The mean over earlier months: **-1.8 points** (-2.3 to -1.4), worse in 6 of 6 ([output](results/remember.txt)). I had expected +2. In the same table the *highest* score looked good, but I only had that idea after seeing it, so I checked it strictly (`scripts/remember_highest.py`, [output](results/remember_highest.txt)): +2.7 points of the banned ones, but also +1.4 of the random ones. People seen in four or more months get flagged at 5 to 6% instead of 2 to 3%. The longer I watch somebody, the more often they look strange once. Not used. For the big run over all months it may be worth another try, with own limits for every number of months.
