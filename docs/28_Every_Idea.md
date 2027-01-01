# Every Idea: What's In, What's Out, and Why

<samp>all of it on one page</samp>

I tried so many things in such a short time that I lost the overview myself. So here is all of it on one page: **each concept, where it comes from, whether my detector uses it, and why or why not.**

Written on 2026-12-31. How to read "checked": *read* means the page itself was read, at least in large parts, *abstract* only the short summary, *found* only a search result. "Points" means: how many more of 100 banned accounts are found, at the same share of random accounts flagged. The numbers are explained in the sections named beside them.

> **Abstract.** All concepts considered in this study are catalogued with their origin in the literature, their measured contribution and the reason for their adoption or rejection. Gains are reported in percentage points of recall at a constant false positive rate.

<details>
<summary><b>Contents</b></summary>

- [1. What my detector uses](#1-what-my-detector-uses)
- [2. What I tried and left out](#2-what-i-tried-and-left-out)
- [3. Ideas from research, explained](#3-ideas-from-research-explained)
- [4. Not tried, and what each would need](#4-not-tried-and-what-each-would-need)
- [5. The last round, and the answer](#5-the-last-round-and-the-answer)
- [6. Is there still something? (search of 2027-01-01)](#6-is-there-still-something-search-of-2027-01-01)

</details>

---

## 1. What my detector uses

**Since 2027-01-01 that's Rhadamanthys** (docs/27, sections 16 to 18). He's made of everything Basanos was made of, with one change: for comments since ChatGPT the detector before has no say any more, and the words come from *how sure* Argus is. So the rows "hand rules", "batches" and "two judges" now only count for the old times and for the live detector.

| Idea | In plain words | Where it comes from | What it brought | Where |
|---|---|---|---|---|
| Hand rules | Never sleeps, repeats itself, comments of even length, bursts, never answers | My own rules, measured one by one. Hours and rhythm are an old idea, for example RSC (section 3) | Old school bots: 87.5% of the 2014 benchmark, no person of 209 blamed | docs/12 |
| Decision trees over habits | The computer learns itself how much each habit counts | Common method (HistGradientBoosting of scikit-learn) | The biggest step: from 8.9% to about half of the banned accounts | docs/17 |
| Batches | Accounts made in the same hour that behave alike | My own way of doing it; the general idea is known from research on coordination, for example Pacheco et al. 2021, [doi](https://doi.org/10.1609/icwsm.v15i1.18075) (only the record checked) | Finds accounts with hardly any text | docs/18, sections 14 to 18 |
| Same handwriting | How close is the writing style to that of known bots? | **LUAR**, Rivera-Soto et al. 2021, [paper](https://aclanthology.org/2021.emnlp-main.70.pdf). A language network made by them, not by me | 6 points on an unseen month | docs/23, sections 11 and 12 |
| Phrase book | Which short pieces of text do banned accounts use more often? | Common method (word pieces with a linear judge) | 2 to 3 points | docs/22, sections 4 and 8 |
| Own bots as teachers | Bots by Claude, Gemini and small free models, never posted | My bot lab. Some kinds follow Trokhymovych et al. 2026, [paper](https://arxiv.org/abs/2606.07219), and EvoBot, Kong et al. 2025, [paper](https://arxiv.org/abs/2508.17711) | Bought accounts in the lab: 45 of 56 instead of 15 | docs/15; docs/22, section 18 |
| Real people cut like my lab bots | Counterexamples, so that he doesn't learn what my lab looks like | My own | Busy real people flagged three times less | docs/22, section 13 |
| Posts, and the titles of the posts | Not only what an account comments. Also: the same title as a known account | The titles: **TrollMagnifier**, Saeed et al. 2021, [paper](https://arxiv.org/abs/2112.00443) | 5 points from the posts, 4 from the titles | docs/22, sections 22 and 33 |
| Fair limits | Heavy posters, over 18 posters and newcomers have their own limits | My own, after I saw that real heavy posters got blamed far too often | Costs a few points, and it's worth it | docs/22, section 31; docs/27 |
| Two judges, three words | Both say BOT: "almost surely". One says so: "maybe" | Teams of judges are an old idea, this way of saying it is mine | "Almost surely" is right far more often: 46.7 times as frequent among banned accounts | docs/22, section 42; docs/27, section 4 |
| How surprised is GPT-2? | Text by GPT-2 hardly surprises GPT-2. Only for the time before ChatGPT | **GLTR**, Gehrmann et al. 2019, [abstract](https://arxiv.org/abs/1906.04043), and relatives | 98% of the real GPT-2 bots of 2019 to 2021. Nothing for the bots of 2025 | docs/23, section 19 |
| The memory test | A Markov bot can only stitch together what's in its source. Only for old times | My own | 28 of 28 real Markov bots, 1.5% of new people | docs/27, sections 2 and 7 |

## 2. What I tried and left out

| Idea | In plain words | Where it comes from | Why not | Where |
|---|---|---|---|---|
| Lists of AI words | "delve" and friends | slop-score and antislop, Paech 2025 | Made from AI stories. Nobody writes like that on Reddit | docs/23, section 2 |
| Learning from published AI texts | 255,725 texts by five AIs | AIGTBench, Sun et al. 2025, [paper](https://arxiv.org/abs/2412.18148) | 0.975 at home, 0.606 on my accounts | docs/23, section 3 |
| Learning from AI agents | A network only for AIs, 3,000 of them as teachers | MoltNet 2026, [paper](https://arxiv.org/abs/2602.13458) | They talk about being agents. No gain | docs/23, section 6 |
| A ready-made detector | A trained language model | Trokhymovych et al. 2026 | Strong alone (21 of 23 AI accounts), but finds the same ones | docs/23, section 10 |
| Own small language network | Learns to read from zero | Common method | Nothing left once the phrase book is there | docs/22, sections 2 and 6 |
| **The reader** | LUAR, taught further by me to tell bots from people | LUAR again | +0.03 points beside Argus. He sees the same bots | docs/27, section 14 |
| An AI as judge | Gemini reads the accounts | Similar to Feng et al. 2024, [abstract](https://arxiv.org/abs/2402.00371) | Finds the same bots as the model | docs/21 |
| Too steady or too sudden | How much does an account change over time? | Behavior Change 2026, [paper](https://arxiv.org/abs/2603.03128) | True signal, but the trees already know it | docs/23, section 8 |
| Behaviour as words | Every action becomes a letter, then it's read like a text | **BLOC**, Nwala, Flammini, Menczer 2023, [paper](https://arxiv.org/abs/2211.00639) (found). Its older relative is "digital DNA" (section 3) | +0.90 points. The best of the late ideas, but only in one of two months | docs/27, section 14 |
| Is it one person at all? | Do two halves of the comments fit together? | My own, with LUAR | +0.09 points | docs/23, section 17 |
| The chameleon | Does the tone change with the place? | My own | Shuffled nonsense did as much | docs/23, section 18 |
| What do others answer? | "Are you a bot?" and 15 other signs | My own | About one point, nothing beside the posts | docs/22, section 23 |
| The same words in different accounts | Copies between accounts | Common in research on coordination | 91% of them were found already | docs/22, section 24 |
| Meeting known bots in threads | The company an account keeps | A small piece of "networks" (section 3) | Only worked in months I knew | docs/18, section 25 |
| The places of its comments | Which subreddits? | My own | +0.2 points, and unfair to places | docs/22, section 37 |
| Against its own past | Earlier months of the same account | My own | Hardly anything | docs/18, section 26; docs/22, section 35 |
| More months as teachers | Simply more data | My own | Flat after two months | docs/22, section 36 |
| Only sure teachers | Leave out doubtful banned accounts | My own; a relative is "confident learning" (section 3) | No change, twice | docs/22, section 39; docs/27, section 14 |
| Flairs and controversial marks | Does it carry a tag, does it divide people? | My own | -0.84 points, once it's compared with the place | docs/27, section 14 |
| Waking up, and answers that don't fit | A long sleep, or a reply beside the topic | My own | Shuffled marks did as much; and the parent comment helps with people just as much as with bots | docs/27, section 13 |
| Average of many models | | Common method | Steadier, not better | docs/23, section 7 |

## 3. Ideas from research, explained

**Detectors that need no ban list.** Usually a detector learns from accounts somebody has already caught. These try without. There are three ways:

1. **Let the text make the labels: OMNI-A** (Ding, December 2026, [read in large parts](https://arxiv.org/html/2612.35937)). A program first learns from ChatGPT's and people's answers to the same questions. Then it reads every comment of an account. If at least 15% look like AI, the account counts as "probably a bot", with at most 1% as "probably a person", and everything between is thrown away. From these homemade labels a second program learns 26 *habits*. The nice trick: in the end it judges by behaviour, not by text.
   - Result on Reddit: 670 of 703 publicly known bots, but 40 of 400 people blamed. And those 400 people had been picked by the same 1% rule, so nobody knows if they're really people.
   - **Why not for me:** its mistakes go into the lessons. A person who polishes their English with ChatGPT becomes a "bot", and a bot that copies people's comments becomes a "person". 10 of 100 people blamed is too many (Basanos: 1.2). And my models already learned that published AI texts don't carry over to Reddit (section 2).
2. **Only learn what people are like.** One-class detection: show the program only normal accounts, and everything strange stands out. Its strong side is that it could find *new* kinds of bots. Its weak side: strange people stand out too. Example: *A one-class classification approach for bot detection on Twitter* ([found](https://www.academia.edu/113547680/A_one_class_classification_approach_for_bot_detection_on_Twitter)). **Tested as "P" in docs/27, section 16.**
3. **Look for groups instead of single accounts: UnDBot** (Peng et al. 2024, [abstract](https://arxiv.org/abs/2404.13595)). It sorts accounts into communities, by what they post, their influence, and who follows whom. Then it asks which communities look like bots. **Why not:** Reddit doesn't show who follows whom, and I'd need everybody, not 1 in 100.

**Networks of accounts.** One bot can look perfectly normal. But thirty accounts that always turn up under the same posts within minutes, or push the same link, give each other away. You draw a line between two accounts whenever they do the same thing at nearly the same time, and look for tight knots.
   - Papers: Iannucci et al. 2025, [read in part](https://arxiv.org/html/2512.19677): one layer for each kind of action, and the closer in time, the thicker the line. Weber and Neumann 2020, [abstract](https://arxiv.org/abs/2010.08180). TrollMagnifier (section 1) did it on Reddit.
   - **Why not whole networks:** I keep all reported accounts, but only 1 in 100 of the others. If two normal people belong together, I see both of them only once in 10,000 times. So in my data nearly only bots would have partners. That looks fantastic and would be a lie. **It needs a month with everybody in it.** The small versions that are fair are tested: batches (in), same titles (in), same words, and meeting known bots (both out).

**AI text scores per account.** A language model reads a text and says how predictable each word is. AI text is suspiciously predictable.
   - Papers: GLTR (section 1), **Fast-DetectGPT**, Bao et al. 2023, [abstract](https://arxiv.org/abs/2310.05130). **TRACE-Bot** 2026, [read](https://arxiv.org/html/2604.02147), takes the mean, spread and extremes per account.
   - **Used only for old times.** For 2025 it brought 0.0 points in August and 0.8 in September (docs/23, section 19). Reddit comments are short, and new models don't write like GPT-2. Li, Kang and De Bie 2026, [paper](https://arxiv.org/abs/2612.16595), say as well that single posts are often too short for it.

**Digital DNA, and how well a life can be compressed.** Every action becomes a letter, so an account becomes a string like ACCTACCT. Bots repeat themselves, so their string can be squeezed smaller. Papers: Cresci et al. 2017, [abstract](https://arxiv.org/abs/1703.04482); Pasricha and Hayes 2019, [read in part](https://ceur-ws.org/Vol-2563/aics_35.pdf). **Not tested by itself,** but its richer relative is (behaviour as words, section 2), and that brought less than a point.

**Habits and reading in one judge.** TRACE-Bot again: on Twitter F1 0.985 together, 0.957 without the text, 0.924 without the behaviour. **Tested as F and "M".** A cousin, LLM-Boost 2025, [abstract](https://arxiv.org/abs/2502.02672), lets the trees start from the language model's answer. Not tested by itself, it's the same mixture in another order.

**When the judges disagree.** CSC, Qian et al. 2026, [read in part](https://arxiv.org/html/2609.23320): first make every judge honest about how sure they are, then treat their disagreement as a clue of its own. **Tested as "J".** It also says something I had seen myself: on one of the sets simple trees were better than the big network.

**Specialists.** Sayyadiharikandeh et al. 2020, [abstract](https://arxiv.org/abs/2006.06867), the idea in Botometer: one judge per kind of bot, and the loudest one counts. F1 for unseen accounts went up by 56% on average. **Tested as "S".**

**The rhythm.** RSC, Ferraz Costa et al. 2015, [read in part](https://repositorio.usp.br/bitstream/handle/BDPI/49186/2711098.pdf?sequence=1&isAllowed=y), and it was even made with Reddit data! The gaps between a person's comments have two humps (about 100 seconds and about 10,000), a spike every 24 hours, heavy tails, and long gaps tend to follow long ones. **Tested as "R".**

**Doubt your teachers.** Confident learning, Northcutt, Jiang, Chuang 2021, [found](https://arxiv.org/abs/1911.00068): identify the labels that are probably wrong and leave them out. **Tested as "L".**

**Bots change.** Alzahrani, Beale, Hendley 2025, [abstract](https://arxiv.org/abs/2512.17067): in 2,615 advertising bots on Twitter all ten measured habits changed over the years. So every detector gets old, mine too. MGDIL, Qiao et al. 2026, [read in part](https://arxiv.org/html/2603.27928), tries to learn only what stays the same everywhere, with a large language model that summarises each account. **Not tested:** it needs many data sets from different sites, and far more computer than I have.

**Sold accounts.** *Detecting Changed-Hands Online Review Accounts* 2021, [found](https://arxiv.org/abs/2106.15352): look for the one moment when the writing changes. **Tested in my own way** (sudden change, docs/15, section 15; the past, docs/18, section 26; July 2022, docs/22, section 38). As a rule of its own it blames too many real people.

## 4. Not tried, and what each would need

| Idea | What's missing |
|---|---|
| Whole networks | One month with *all* accounts |
| Does an account contradict itself? ("as a nurse", and a week later "as a truck driver") | A strong language model that reads every account. I found no paper that does it, so it could be something new! |
| Learning from accounts without any label | Much more computer than my laptop. Such training is done on large machines |
| Large language models with a summary of each account (MGDIL, BotEvo) | The same |
| Names, pictures and details of the profile | The archives don't have them, and names are only a small signal by my own rule |
| Better labels | Time and people: the survey, and accounts banned by Reddit itself |

## 5. The last round, and the answer
All in docs/27, section 16. The ruler was Basanos himself, not only Argus, and it was checked with made-up clues first.

| Idea | Points gained | |
|---|:---:|---|
| J. Disagreement as a clue | -0.14 | out |
| P. A judge that only knows people | +0.01 | out |
| S. Specialists | +0.31 | out |
| R. The rhythm | +0.30 | out |
| M. The reader and behaviour words among the habits | +0.34 | out |
| L. Doubt your teachers | +0.24 | out |
| Z. All together | +0.09 | out |
| **N. Argus alone, with stricter limits, instead of "both must agree"** | **+5.91, in 6 of 6 months** | **passed January 2026 with +5.80, in use since 2027-01-01** |

**So can I say that nothing more can be added?** Almost, and the exact statement is this:
- **From the comments and posts of one account in one month: yes, the information is exhausted.** Fifteen new ideas since the evening of 2026-12-29 (waking up, fitting answers, the reader, flairs, cleaner teachers, behaviour words, all of those together, the reader mixed in, and the seven here) and not one brought 2 points. A language network that only reads, and habits that are only counted, converge on the same bots.
- **From better use of what the detector already knows: no, there was still something,** and I only found it by accident. That's why I don't write "perfect" here.
- **From new kinds of data: probably a lot.** Whole networks, and better labels (section 4).
- **The hole that stays:** old accounts. Of 81 confirmed bots over two years old, 11 are found "almost surely".

## 6. Is there still something? (search of 2027-01-01)

| Found | How closely read | What it means for me |
|---|---|---|
| [Li, Kang, De Bie 2026](https://arxiv.org/abs/2612.16595), content-based detection of modern bots | mostly the full text | A judge for AI text (Binoculars) is blind on single short comments (0.48, where 0.5 is guessing), but gets 0.894 when 50 comments of an account are joined into one text. Only on made-up bots of one model, and the authors themselves show that length alone gives 0.71. My GPT-2 surprise (docs/23, section 19) read each comment by itself. **Tried on 2027-01-01 (docs/27, section 17): failed its first step, and an extra look at real accounts found nothing that Argus does not know.** Single comments work as well as joined ones on their set, and on Claude and Gemini the score turns upside down |
| [Igiraneza, Fraser, Hinch 2026](https://arxiv.org/abs/2507.06061), Precise Quantifier | sections 1 to 4.1, the rest as a summary | A better way to count, with [code](https://github.com/BDI-pathogens/rPQ). Might narrow my wide intervals (0.06 to 5.43). Nothing special reported for shares under 5%. **Used since 2027-01-01** in a version of my own with groups and weights (docs/10, section 12): a third narrower |
| [Tasche 2019](https://arxiv.org/abs/1906.04119), intervals for shares | first half, the rest as a summary | A better detector gives shorter intervals; small shares are hard. Explains why six of my counts failed |
| [Silva et al. 2026](https://arxiv.org/abs/2610.17533), chance model for coordinated accounts | full text | Compares pairs with what chance would give. Built for retweets, hashtags and links; says nothing about samples. My 1 in 100 breaks most pairs. Needs a whole network month |
| [La Cava, Aiello, Tagarelli 2025](https://arxiv.org/abs/2510.07226), AI text on Reddit | first half, the rest as a summary | Mean about 2% at the peak, up to 9% in single communities. Texts of 250 tokens or more only, 51 communities, 2022 to 2024 |
| [Miklian, Katsos 2026](https://arxiv.org/abs/2606.12073), "That's AI Slop, You Bot!" | abstract only | Counts *accusations*, not AI comments. A figure of 24.4% is going around, I couldn't confirm it, so I don't use it |
| [Orenstein, Birman 2026](https://arxiv.org/abs/2608.15893), attacks on language models as bot judges | first third, the rest as a summary | Bots can talk such a judge out of it (up to 48% less accuracy). One more reason not to let a chat model decide |
| Compromised accounts by change points (TAAI 2024) | search result only | Bought accounts: near my own test of waking up (docs/27, section 13), which failed |

---

<sub>← [From Argus to Rhadamanthys](27_The_Team.md) &nbsp;·&nbsp; [All pages](../README.md#read-more)</sub>
