# Reading Instead of Counting: a Neural Network, a Phrase Book, and Argus

<samp>how Deckard and Argus were born</samp>

My learned model never reads, so I tried the opposite: a small neural network that gets the comments themselves, letter by letter, and has to find out alone what a bot looks like. It helped a little. Then a much simpler thing, just a book of phrases that bots use more often, helped twice as much. And from there it went on and on: this page is where Deckard and Argus come from, and where July, June and July 2022 were opened.

Started 2026-12-27. Scripts: `scripts/text_net.py` and `scripts/phrase_book.py`. Raw output: [results/text_net](results/text_net). The network was trained on my own laptop, on an RTX 3050 with 4 GB.

> **Abstract.** Text-based models are evaluated as a complement to behavioural features. A character-level neural network yields a small gain, whereas a linear model over word pieces yields about twice as much and performs best as a feature within the decision trees (section 8). Against language models absent from training it helps only if many other synthetic accounts were seen (section 10). Two detectors result: Deckard, based on comments, and Argus, which adds submissions and their titles. On July 2025, unseen during development, Deckard finds 40.3% of banned accounts compared with 35.5% for the detector before, and Argus 42.8% compared with 37.1% at equal strictness.

<details>
<summary><b>Contents</b></summary>

- [1. How it's built](#1-how-its-built)
- [2. The result: it loses alone, but it helps](#2-the-result-it-loses-alone-but-it-helps)
- [3. What this taught me](#3-what-this-taught-me)
- [4. The phrase book: simpler, and better](#4-the-phrase-book-simpler-and-better)
- [5. What happens with it](#5-what-happens-with-it)
- [6. All three together?](#6-all-three-together)
- [7. And my own bots?](#7-and-my-own-bots)
- [8. The phrase book inside the trees: much better than a sum](#8-the-phrase-book-inside-the-trees-much-better-than-a-sum)
- [9. A sudden change as an extra rule? Better not](#9-a-sudden-change-as-an-extra-rule-better-not)
- [10. Round 4: a setback, and what fixed it](#10-round-4-a-setback-and-what-fixed-it)
- [11. An AI it has never met, and two judges](#11-an-ai-it-has-never-met-and-two-judges)
- [12. How much should my own bots count? (2026-12-28)](#12-how-much-should-my-own-bots-count-2026-12-28)
- [13. Real people, cut like my lab bots](#13-real-people-cut-like-my-lab-bots)
- [14. The candidate for the next detector (2026-12-28)](#14-the-candidate-for-the-next-detector-2026-12-28)
- [15. The exam: round 5 (2026-12-28)](#15-the-exam-round-5-2026-12-28)
- [16. A second exam: round 6 (2026-12-28)](#16-a-second-exam-round-6-2026-12-28)
- [17. August: the candidate's real exam (2026-12-28)](#17-august-the-candidates-real-exam-2026-12-28)
- [18. Building the next detector (2026-12-28)](#18-building-the-next-detector-2026-12-28)
- [19. Who still gets away? (2026-12-28)](#19-who-still-gets-away-2026-12-28)
- [20. What about their posts? (2026-12-28)](#20-what-about-their-posts-2026-12-28)
- [21. Argus falls asleep in September (2026-12-28)](#21-argus-falls-asleep-in-september-2026-12-28)
- [22. Second chance for Argus: learning from several months (2026-12-28)](#22-second-chance-for-argus-learning-from-several-months-2026-12-28)
- [23. Do the others give a bot away? (2026-12-28)](#23-do-the-others-give-a-bot-away-2026-12-28)
- [24. The same words in different accounts (2026-12-28)](#24-the-same-words-in-different-accounts-2026-12-28)
- [25. Do the posts help with the old accounts? (2026-12-28)](#25-do-the-posts-help-with-the-old-accounts-2026-12-28)
- [26. How sure is a verdict? (2026-12-28)](#26-how-sure-is-a-verdict-2026-12-28)
- [27. The same account, three years earlier: the plan for July 2022 (2026-12-28)](#27-the-same-account-three-years-earlier-the-plan-for-july-2022-2026-12-28)
- [28. JULY! The big exam (2026-12-28)](#28-july-the-big-exam-2026-12-28)
- [29. Argus with limits that are fixed beforehand (2026-12-28)](#29-argus-with-limits-that-are-fixed-beforehand-2026-12-28)
- [30. Why was Argus too strict? (2026-12-28)](#30-why-was-argus-too-strict-2026-12-28)
- [31. Argus, measured the clean way (2026-12-28)](#31-argus-measured-the-clean-way-2026-12-28)
- [32. Deckard moves in (2026-12-28)](#32-deckard-moves-in-2026-12-28)
- [33. What do they post about? A phrase book of the titles (2026-12-28)](#33-what-do-they-post-about-a-phrase-book-of-the-titles-2026-12-28)
- [34. Do I miss bots that weren't bots yet? (2026-12-28)](#34-do-i-miss-bots-that-werent-bots-yet-2026-12-28)
- [35. More than one month of an account (2026-12-28)](#35-more-than-one-month-of-an-account-2026-12-28)
- [36. Would more months make Argus better? (2026-12-28)](#36-would-more-months-make-argus-better-2026-12-28)
- [37. The places where an account comments (2026-12-28)](#37-the-places-where-an-account-comments-2026-12-28)
- [38. July 2022 opens its box (2026-12-28)](#38-july-2022-opens-its-box-2026-12-28)
- [39. Teach with the sure ones only? (2026-12-28)](#39-teach-with-the-sure-ones-only-2026-12-28)
- [40. June opens its box (2026-12-29)](#40-june-opens-its-box-2026-12-29)
- [41. Argus who reads inside the complete detector (2026-12-29)](#41-argus-who-reads-inside-the-complete-detector-2026-12-29)
- [42. Argus listens to the hand rules (2026-12-29)](#42-argus-listens-to-the-hand-rules-2026-12-29)

</details>

## 1. How it's built

- **What it sees:** the newest 48 comments of an account, the first 128 bytes of each, the pause before each, and whether it answers a post. Links and usernames are masked, and it isn't told the subreddits.
- **How it reads:** one layer slides over the letters and makes a short summary of each comment. A second one (attention) looks at all comments of the account together.
- **Small:** 927,000 weights, written in PyTorch. No ready language model inside, it starts knowing nothing, not even what a word is.
- **Learning:** 41,555 account histories of half A from October, November and December (banned by BotBouncer against random accounts), 5 rounds, about 12 minutes. Every month's random accounts weigh as much as its banned ones, so the month can't give the answer away.
- **Test:** half B, 33,462 banned and 10,325 random histories. Neither the network nor the learned model trained on them.
- **Both together:** a simple weighted sum. The weights come from a tenth of half A that neither was trained on (that tenth also picked the network's best round).

**Negative control first:** with random numbers in place of the network, the sum gains between -0.1% and +0.1%. So the comparison doesn't hand out presents.

## 2. The result: it loses alone, but it helps

Banned accounts found when 3% of the random accounts of the same group are flagged, and AUC:

| Half B | Learned model | Network | Both |
|---|:---:|:---:|:---:|
| October | 56.0% (0.885) | 48.2% (0.853) | **57.7%** (0.887) |
| November | 65.1% (0.911) | 51.3% (0.875) | **65.9%** (0.912) |
| December | 67.3% (0.922) | 61.2% (0.897) | **69.2%** (0.925) |
| Short comments, all months | 45.8% (0.887) | 34.3% (0.835) | **47.7%** (0.891) |
| Longer comments, all months | 66.3% (0.884) | 61.6% (0.847) | **67.7%** (0.885) |

These are the scores of the learned model alone, without the hand rules and batches of the whole detector. So they are not comparable with the numbers of docs/18.

**Is the gain real?** Both minus learned model, with 1,000 draws of whole accounts:

| | Gain | 95% interval |
|---|:---:|:---:|
| October | +1.7% | -1.4% to +3.6% |
| November | +0.8% | -0.1% to +2.0% |
| December | +1.9% | -0.3% to +5.7% |
| **Mean of the three** | **+1.5%** | **+0.3% to +3.0%** |

**Replication with a second training,** from another random start: +1.9% (+0.4% to +3.3%). The mean of both networks: +1.7% (+0.5% to +3.3%). So the gain isn't luck, and training more of them doesn't bring much.

## 3. What this taught me

1. **Counting beats reading.** 300 small trees on 65 interpretable habits outperform a network that gets the raw text. I didn't expect it to be this clear.
2. **But the network does see something of its own.** The effect is small, about one and a half more bots in every hundred. No single month proves it, only the three together.
3. **It isn't the answer for short comments.** I hoped for the most there, and it's the network's weakest place. There's really little to read in "lol same", for a network too.
4. **It's the same picture as with Gemini** (docs/21): a completely different method converges on mostly the same bots. The ones left over are hard for everybody.

**Limitation:** it learned from the same three months it's tested on (other accounts, but the same time). Whether it generalises to a month it has never seen will show in September.

## 4. The phrase book: simpler, and better

After that I tried the simplest reader I could think of. No letters, no attention, no graphics card: just a list of **words and pairs of neighbouring words**, and for each one how much it speaks for a banned account (logistic regression). Every piece counts once per account, and only pieces that at least 5 accounts wrote. Same accounts, same comments, same test. It trains in about a minute on the processor.

| Half B, 3% of random flagged | Learned model | Phrase book | Both |
|---|:---:|:---:|:---:|
| October | 56.0% | 55.8% | **60.7%** |
| November | 65.1% | 58.0% | **66.7%** |
| December | 67.3% | 66.4% | **70.7%** |
| Short comments, all months | 45.8% | 40.9% | **51.8%** |
| Longer comments, all months | 66.3% | 64.5% | **68.4%** |

**The gain is +3.2% on average (95% interval +1.5% to +4.7%),** and this time it is significant in every single month alone. Wow, I really thought the network would win.

**Robustness, or: I tried to break it.**

1. **A month it has never seen.** Trained on October and November only, it still adds +3.9% in December (+0.7% to +7.9%). Alone it falls from 66.4% to 62.0% there, so phrases do get old. The learned model beside it did know December, so the real test is still September.
2. **Does it need its size?** No. With 5,000 pieces instead of 288,000 the gain is +2.7%, with 20,000 it's +3.1%. That fits into a browser extension.
3. **Is it unfair to other languages?** No. With one common limit, 1.4% of random accounts writing in other languages are flagged, before and after. English 2.4% before, 2.3% after. Short writers go from 9.2% to 9.8%, so they still need their own limit.
4. **Is it only copied comments?** No. A book of whole short comments (12 words or fewer) gains +0.8% (-0.2% to +1.7%), which isn't clear.

**What it looks at** (December, half A, share of banned / random accounts that wrote it):

| Speaks for a bot | Banned | Random |
|---|:---:|:---:|
| comment starts with "honestly" | 13% | 5% |
| "solid" | 12% | 3% |
| "hits" | 8% | 2% |
| "feels" | 14% | 7% |
| comment starts with "dm" | 13% | 5% |
| ends with 🥰 | 10% | 2% |

That's the friendly, slightly polished voice of a language model, next to old-fashioned "dm me" advertising. The features indicative of a person are mostly small words, brackets, slashes and full stops: people who write longer and messier things.

**Careful with this one:** each of these words is completely normal, and plenty of people say "honestly". Evidence only arises from many of them together. And whoever knows the list can avoid it.

I also tried several versions here on the same half B, so the best number is probably subject to a mild selection bias, a bit too good in other words. September decides.

## 5. What happens with it

It's the best new signal since batches, so it goes first when the detector may change again, after the September test. Trained once more, small (5,000 to 20,000 pieces), as one more habit beside the others.

## 6. All three together?

Trees, phrase book and network added up (`scripts/three_together.py`, [output](results/text_net/three_together.txt)). Mean of the three months, half B, 3% of random accounts flagged:

| | Found |
|---|:---:|
| Learned model (trees) | 62.8% |
| + network | 64.5% |
| **+ phrase book** | **66.0%** |
| + both | 66.0% |

Once the phrase book is there, the network contributes nothing further (95% interval -0.5% to +0.6%). They read the same thing in the same text. So the plan is **trees and phrase book**, and the network stays a study.

## 7. And my own bots?

The bot lab (docs/15) is the other half of the truth: bots by strong language models that nobody has banned. So does the phrase book know them too? (`scripts/book_on_lab.py`, limits at 3% of random accounts, separate for short writers. Outputs: [never saw a lab bot](results/text_net/book_on_lab.txt), [learned from round 1](results/text_net/book_on_lab_learned.txt).)

| Bots found | Trees | Phrase book | Both | Book that learned round 1 | Both, with that one |
|---|:---:|:---:|:---:|:---:|:---:|
| Round 2, all 120 | 100 | 72 | 102 | 84 | 102 |
| Round 3, all 120 | 71 | 56 | 70 | 63 | 72 |
| Round 3, Claude (40) | 16 | **0** | 13 | 6 | 18 |
| Round 3, the two Geminis (80) | 55 | 56 | 57 | 57 | 54 |

**A disappointment:** on lab bots the phrase book adds nothing worth mentioning. Its strength is confined to the bots that really get banned.

1. **It didn't recognise a single one of Claude's 40 bots** in round 3. After it learned from the 104 bots of round 1, as the trees did, it finds 6. On real accounts that costs nothing: the gain there stays (+3.3%, 95% interval +1.7% to +4.8%). So lab bots belong in its training.
2. **It's blind in other languages.** Of 24 bots writing in other languages in round 3 it finds none, and added up it even degrades the trees (21 found by the trees, 14 together). So outside of English the trees should decide alone.
3. **It sees something in the two holes** of round 3 that the trees don't: 23 of 36 bought accounts instead of 9, and 4 of 12 very short writers instead of 0. But a simple sum loses most of that again (14 and 1). Maybe a better way of combining keeps it. These are small samples, and nearly all of them are Gemini's.
4. **The control group,** the real random accounts in the lab: 1 of 40 flagged by the sum, 2 of 40 by the trees.

## 8. The phrase book inside the trees: much better than a sum

A sum treats every account the same. But the book is informative for some accounts and useless for others. So here the book's score became **one more habit of the trees** (the 66th), and they determine by themselves when to trust it (`scripts/stack_book.py`, [output](results/text_net/stack_book.txt)).

Two conditions are essential for that. Every account of half A gets its score from a book that never read it, or the trees would trust the book far too much. And outside of English the plain trees decide alone, with their own limit from half A, because the book is blind there ("mixed" in the output).

| Half B, 3% of random accounts flagged | Trees | Sum | **Book inside the trees** |
|---|:---:|:---:|:---:|
| October | 56.0% | 58.6% | **61.9%** |
| November | 65.1% | 66.3% | **67.0%** |
| December | 67.3% | 70.9% | **71.8%** |
| **Mean** | 62.8% | 65.3% | **66.9%** |
| Short comments | 45.8% | 50.5% | **51.0%** |

**+4.1% against the trees alone** (95% interval +1.7% to +5.6%). Against the sum it's -0.0% to +3.0%, so on real accounts that step isn't quite certain.

**And my own bots,** which none of the versions learned from:

| Found at the same limits | Trees | Sum | **Inside** |
|---|:---:|:---:|:---:|
| Round 2, all 120 | 100 | 109 | 106 |
| **Round 3 (hard), all 120** | 71 | 77 | **89** |
| Round 3, bought accounts (36) | 9 | 12 | **22** |
| Round 3, very short comments (12) | 0 | 1 | **4** |
| Round 3, Claude (40) | 16 | 19 | 18 |
| Round 3, the two Geminis (80) | 55 | 58 | **71** |
| Real random accounts in both rounds (40) | 2 | 2 | 2 |

The biggest hole, bought accounts, is more than half closed, and not one more real account of the lab is flagged. **(Too early: on the new bots of round 4 this gain was gone, see section 10.)**

**What's left:** Claude. 18 of 40 is hardly more than the trees alone. And very short comments, 8 of 12 still get through.

**Limitation:** this is the model alone, not yet the whole detector. I looked at half B several times today while choosing between versions, so expect a bit less on new data. September and August will tell.

## 9. A sudden change as an extra rule? Better not

The signal for bought accounts (docs/15, section 15) beside the new model: BOT if the model says so **or** if the writing changes suddenly (`scripts/change_beside_model.py`, [output](results/text_net/change_beside_model.txt)). December, half B, accounts with 40 to 300 comments:

| | Bought lab bots, round 3 | Banned | Random flagged |
|---|:---:|:---:|:---:|
| Model at 3% | 61% | 63.7% | 3.4% |
| Model at 3%, or change over 5 | **83%** | 66.1% | 5.3% |
| Model at 2%, or change over 5 | 83% | 60.3% | 4.1% |
| Model at 2.5%, or change over 7 | 58% | 61.7% | 3.4% |

It's great against bought accounts from my lab, but the cost in real people is too high. At the same share of flagged people (3.4%) the model alone finds more banned accounts. So it doesn't become a rule. It may still be a good **hint** in the extension: "the way of writing changed in the middle of the history".

## 10. Round 4: a setback, and what fixed it

Round 4 of the bot lab (docs/15, section 16) came after all of this, with 120 bots nobody had seen. And there the version I was so happy about **wasn't better any more**. Same limits as before, 3% of random accounts:

| Round 4 | Trees | Sum | Book inside |
|---|:---:|:---:|:---:|
| All 120, learned from round 1 only | 73 | 75 | **70** |
| of these, Claude (40) | 18 | 15 | **8** |

Why? The trees had learned to trust the book, and the book had only ever seen 104 AI bots. Consequently, a bot that talked like nobody in the book was counted as a person.

**So I gave it more of my own bots:** 192 from rounds 2 and 3, without the kinds that never train ([output](results/text_net/stack_book_learned.txt)). Round 4 stayed completely unseen:

| Round 4 | Trees | Sum | **Book inside** |
|---|:---:|:---:|:---:|
| **All 120, learned from rounds 1 to 3** | 86 | 90 | **93** |
| Claude (40) | 25 | 23 | 23 |
| Gemini 4 Hydrogen (40) | 31 | 34 | 35 |
| Gemini Helium (40) | 30 | 33 | 35 |
| Bought accounts (36) | 10 | 18 | **22** |
| Very short, tired (12) | **12** | 10 | 7 |
| Avoids the words (12, never in training) | 12 | 12 | 12 |
| Messy person (12, never in training) | 10 | 10 | 10 |
| Real random accounts (20) | 1 | 1 | 1 |

And on real accounts of half B it stays good: 66.7% of banned accounts found, against 63.1% for the trees that learned from the same bots (+3.6%, 95% interval +1.3% to +5.3%).

**What I take from this**

1. **My own bots are worth a lot.** 192 additional examples changed everything: 70 to 93 with the book, 73 to 86 without. That effect is larger than that of the phrase book itself.
2. **A signal that shines in one test can fail in the next.** Without round 4 I would have built in something that's worse against Claude.
3. **The book isn't uniformly better.** For Claude and for very short comments the trees alone are as good or better.

**Limitation:** the three AIs that wrote round 4 also wrote the bots it learned from, and some kinds came back (bought, careful operator, hidden advert). Whether it helps against an AI it has never met, I don't know yet. That's a test worth doing: leave one of them out completely.

## 11. An AI it has never met, and two judges

There are far more than three language models out there. So I took one family out of the training completely, from every round, and used round 4 as the exam again (outputs: [without Claude](results/text_net/stack_book_without_claude.txt), [without Gemini](results/text_net/stack_book_without_gemini.txt)).

| Found in round 4 | Trees | Book inside |
|---|:---:|:---:|
| Claude (40), family known | 25 | 23 |
| **Claude (40), never met** | 17 | **5** |
| Gemini, both models (80), family known | 61 | 70 |
| Gemini, both models (80), never met | 57 | 67 |

- **Gemini gets caught either way.** Its bots talk a lot like the ones that really get banned.
- **Claude never met is a disaster for the phrase book:** 5 of 40. The habits alone still find 17. So behavioural features generalise to a new AI much better than lexical ones do. Words have to be learned from each family.

**The idea against it: two judges** (`scripts/two_judges.py`, [output](results/text_net/two_judges.txt)). The trees alone, and the trees with the book inside. One of them is enough for BOT, but both get stricter limits, so that together they still flag 3% of the random accounts.

| | Banned accounts found | Claude, known | Claude, never met | Gemini (80), known | Gemini (80), never met |
|---|:---:|:---:|:---:|:---:|:---:|
| Trees | 55.1% | 25 | 17 | 61 | 57 |
| Book inside | 58.5% | 23 | 5 | 70 | 67 |
| **Either of the two** | **58.4%** | **25** | **12** | **70** | **69** |

(The banned numbers are lower than in section 8, because short writers have their own limit here, so that they aren't flagged more often than others. That's the fair way, and its cost amounts to about 8 points.)

It gives away 0.1 points on real accounts, and is nearly as good as the better judge everywhere. Against an unknown AI it's a safety net with holes, but much better than none. **This is my plan for the next detector.** And the lab needs more families: every AI that isn't in it is a blind spot.

## 12. How much should my own bots count? (2026-12-28)

I found this by accident. In another test (docs/23, section 10) the trees learned from fewer real accounts than usual, and suddenly they caught many more of my lab bots. The classes are severely imbalanced: 296 lab bots in the training against 33,785 banned accounts, so maybe they just don't get heard. Each one has counted three times so far. I had set that number once and never questioned it.

**The test** (`scripts/lab_weight.py`, [output](results/text_net/lab_weight.txt)): the same trees with five different weights, three runs each. They learn from rounds 1 to 3, so round 4 is new to them.

| Weight of a lab bot | Bought accounts (36) | Claude (40) | Gemini (80) | Banned, known months | Banned / random, unseen September | Real random accounts of round 4 (20) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | 10.3 | 21.3 | 61.7 | 55.7% | 39.7 / 3.7% | 1.3 |
| 3 (until now) | 13.0 | 24.3 | 64.0 | 55.5% | 39.7 / 3.4% | 1.0 |
| **6** | **20.3** | **29.7** | **68.3** | 55.4% | 39.3 / 3.6% | 1.7 |
| 12 | 22.3 | 30.7 | 70.3 | 55.0% | 39.3 / 3.4% | 3.3 |
| 25 | 23.3 | 32.3 | 72.0 | 54.7% | 38.9 / 3.4% | 2.7 |

- **The bought accounts, my biggest hole, go from 13 to 20 of 36** just by listening more to my own bots. No new signal, no new model.
- **The cost is negligible** on real accounts: 0.1 points in the known months and 0.4 in September, both within random variation.
- **Over 6 it gets risky.** The gain is small, and more real people from the same lab places get flagged. With only 20 of them that's no proof, but it may indicate that the trees start to learn how my lab is built, and not what a bot is.

**Correction, an hour later: part of this gain isn't real.** I looked at the 60 real random accounts that sat in the places of my lab in rounds 2 to 4. In a smaller training set, where the lab bots count for even more, **15 of these 60 real people were flagged** (docs/23, section 11, first output). The model had partly learned an artefact of my design, that is, what a history from my lab looks like (very busy accounts, 60 to 100 comments cut out of a few days), and a bought account is made from exactly such a history. So the higher weight must not go into the detector like this. The fix is in section 13.

**My choice: 6.** This was written down and pushed before round 5 was looked at. Round 5 (docs/15, section 17) is the confirmation: with 6, the trees should find more of its bought accounts and Claude bots than with 3, without flagging more of its real people.

## 13. Real people, cut like my lab bots

Section 12 showed that the trees can learn what my lab looks like. What they lack is counterexamples, a matched control group: **real people whose history is cut exactly like that of a lab bot** (`scripts/lab_twins.py`). I call them twins. A twin is a random account with 90 to 600 comments in 6 days, of which only the first 60 to 100 are read. That gives 1,732 twins of 678 people. Those of half A teach as people, those of half B test. None was a place of my lab.

Three runs each ([output](results/text_net/lab_twins.txt)):

| Weight of a lab bot | Twins to learn from | **Twins of half B flagged** | Bought (36) | Claude (40) | Gemini (80) | Banned, known months | Banned / random, September |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 3 (until now) | no | **20.9%** | 14.0 | 25.3 | 65.0 | 55.3% | 39.5 / 3.5% |
| 6 | no | 22.9% | 20.3 | 29.0 | 69.0 | 55.8% | 39.5 / 3.7% |
| 3 | yes | 10.3% | 11.3 | 22.3 | 63.3 | 55.8% | 39.9 / 4.1% |
| 6 | yes | 8.1% | 11.0 | 25.0 | 63.0 | 55.7% | 39.4 / 4.2% |
| **12** | **yes** | **6.6%** | 11.7 | 25.7 | 63.3 | 55.5% | 39.8 / 3.9% |
| 25 | yes | 4.9% | 13.0 | 26.0 | 65.0 | 54.9% | 38.8 / 3.8% |

- **So the gain of section 12 was mostly spurious.** With twins, the higher weight finds hardly more bought accounts than before (12 to 13 instead of 14). It hurts a bit to write that, but better now than in the detector.
- **The twins themselves are the real gain:** busy real people get flagged three times less, and nearly nothing is lost.
- **All my numbers on lab bots were a bit too good,** in every round, because there were too few real people cut the same way to compare them with (20 per round).

**And the detector as it is now?** ([output](results/text_net/lab_twins_frozen.txt)) It has its own stricter limit for busy accounts, which the trees above don't have. It flags **10.0% of the twins, or 7.4% if every person counts once.** That's half of 20.9%, but still far more than the 3 to 4% of ordinary accounts. It matters in real life, because an account that gets looked at live often has only its newest comments read.

**My new choice, before round 5 is looked at:** weight 12, with twins. Round 5 should show about as many bots found as with weight 3 without twins, and fewer real people flagged.

## 14. The candidate for the next detector (2026-12-28)

Now everything that held up goes together, block by block, and this time with **all** accounts: 33,785 banned and 10,661 random ones to learn from, 296 lab bots, 859 twins (`scripts/next_detector.py`, [output](results/text_net/next_detector.txt)). Three runs each, limits from the random accounts of October to December, half B.

| | Known months | September: banned / random | **September, equally strict (3%)** | Busy real people (twins) flagged |
|---|:---:|:---:|:---:|:---:|
| Now | 55.4% | 39.3 / 3.5% | 35.7% (35.2 to 36.1) | 20.5% |
| + twins, lab bots count 12 times | 55.3% | 38.7 / 3.9% | 35.6% (34.9 to 36.3) | 6.3% |
| + same hand (docs/23, section 12) | 55.9% | 38.6 / 2.7% | **40.2% (40.0 to 40.4)** | 4.6% |
| **+ phrase book** (section 8) | **58.5%** | 41.0 / 3.0% | **40.6% (40.1 to 40.8)** | 5.0% |
| Two judges (section 11) | 58.3% | 40.6 / 3.3% | 39.6% (38.9 to 40.3) | 6.3% |

| Round 4 of the lab | Bought (36) | Claude (40) | Gemini (80) | Real random accounts (20) |
|---|:---:|:---:|:---:|:---:|
| Now | 13.0 | 25.0 | 64.0 | 1.3 |
| + twins | 11.7 | 25.0 | 63.3 | 0.0 |
| + same hand | 22.7 | 21.7 | 72.3 | 0.0 |
| **+ phrase book** | **25.3** | 24.3 | 74.0 | 0.0 |
| **Two judges** | 24.3 | **28.0** | **75.7** | 0.0 |

- **Five points more on the unseen month,** three in the known ones, and four times fewer busy real people flagged. All at once, and this time no block pays for another.
- **Bought accounts: 13 to 25 of 36,** and here it isn't the artefact of section 12. With the twins alone it's 11.7, and not one of the 20 real accounts gets flagged.
- **Each block has a distinct function.** The twins protect people. The same hand generalises to a new month. The phrase book helps most in the months it knows. The two judges keep an eye on unknown AIs.
- **Comparability.** "Now" isn't exactly the frozen detector. It has the same trees and training, but not its hand rules, batches and special limits. So these numbers can only be compared with each other, not with docs/18.

**My choice, before round 5 is looked at: two judges.** They give away about a point in September, but they find the most bots of the lab, and only they have a net for an AI nobody has met. Round 5 is the next exam, then August, once the frozen detector has been tested on it.

## 15. The exam: round 5 (2026-12-28)

Round 5 (docs/15, section 17) was finished after I had chosen the version with two judges (section 14). Nothing has learned from its 120 bots. Same script, three runs ([output](results/text_net/next_detector_round5.txt)):

| Round 5 | Bought (36) | Claude (40) | Gemini (80) | **All (120)** | Real random accounts flagged (20) |
|---|:---:|:---:|:---:|:---:|:---:|
| Now | 13.3 | 28.7 | 63.7 | 92.4 | 1.0 |
| + twins | 6.7 | 26.7 | 60.0 | 86.7 | 0.3 |
| + same hand | 16.3 | 26.0 | 70.7 | 96.7 | 0.0 |
| + phrase book | 24.0 | 32.0 | 74.0 | 106.0 | 0.0 |
| **Two judges (my choice)** | **23.0** | **30.0** | **74.0** | **104.0** | **0.0** |

- **Passed.** 104 instead of 92 of 120 bots, 23 instead of 13 of the bought accounts, and not one of the 20 real accounts flagged.
- **"+ phrase book" alone is a bit better** here (106), as in September. The second judge is my insurance against an unknown AI. Round 5 contains no unknown AI, so it can't show what the insurance is worth.
- **The twins alone cost bots** (86.7), most of all bought ones. Together with the other blocks that loss is compensated several times over.
- **Consistency.** The other numbers of this run (known months, September) are the same as in section 14, within luck.

**Next:** August. First the frozen detector, then this candidate. If it holds there too, it goes into the detector.

## 16. A second exam: round 6 (2026-12-28)

Round 6 (docs/15, section 18) is half bought accounts. The candidate has learned from none of its bots, and nothing was changed for it. 56 bots so far, three runs, 3% of random accounts flagged ([output](results/text_net/next_detector_round6.txt)):

| Round 6 | Bought (36) | Claude (40) | Gemini (16, all bought) | Real random accounts flagged (20) |
|---|:---:|:---:|:---:|:---:|
| Now | 6.0 | 19.7 | 5.0 | 0.0 |
| + twins | 5.0 | 19.0 | 4.7 | 0.0 |
| + same hand | 15.7 | 24.7 | 11.0 | 0.0 |
| + phrase book | 23.0 | 28.0 | 15.0 | 0.0 |
| **Two judges (the candidate)** | **23.0** | **27.7** | **15.0** | **0.0** |

- **Passed again.** Nearly four times as many bought accounts as the trees have now. I had written down "about 60%", and it's 64%.
- "Now" is only the trees. The whole frozen detector finds 2 of the 36 (docs/15, section 18).

**Where the hole still is** (the version with the phrase book, Claude's bought accounts, 4 of each kind):

| Slept for months | Slowly somebody else | Busy operator | **Copies the owner** | **Stays short** |
|---|:---:|:---:|:---:|:---:|
| 4 | 2 | 2 | **0** | **0** |

I thought "slowly somebody else" would be the hardest. It isn't. A careful AI that copies the owner from the first comment on, or one that hardly writes anything, remains undetected. Gemini copying the owner is caught 8 of 8 times.

**Published work on this, looked up for the next idea:** Kumarage et al. ([arXiv 2303.03697](https://arxiv.org/abs/2303.03697)) look for the point in a Twitter timeline where a person's writing turns into an AI's, and there's a method that checks if new posts still have the old author ([arXiv 2206.03581](https://arxiv.org/abs/2206.03581)). Both need a clear break between before and after, and an AI that copies the owner is made to avoid exactly that.

## 17. August: the candidate's real exam (2026-12-28)

This is the one I was nervous about. August was never used for anything in the candidate, so there was nowhere to hide. Same script, same settings (docs/26, section 6), `UNSEEN=2025-08`, three runs, half B, 3,996 banned and 1,435 random accounts. Every version flags 3% of the random accounts of August ([output](results/2025-08/next_detector.txt)):

| | August | 95% interval of the gain | September again | 95% interval of the gain |
|---|:---:|:---:|:---:|:---:|
| Now (the trees alone) | 39.1% (38.6 to 39.6) | | 35.7% | |
| + twins | 39.0% (38.0 to 40.8) | | 35.4% | |
| + same hand | 42.0% (41.9 to 42.1) | -0.4 to +6.5 | 40.1% | +1.9 to +9.2 |
| **+ phrase book** | **44.2% (43.9 to 44.5)** | **+0.2 to +9.4** | 40.5% | +1.6 to +9.3 |
| **Two judges, my choice before the exam** | **41.1% (39.4 to 42.4)** | -0.7 to +8.9 | 39.1% | +1.0 to +7.6 |

(The brackets behind August are the lowest and highest of the three runs. The intervals come from drawing all accounts again, 200 times.)

**Interpretation**

- **The version I had chosen gains only 2 points, not the 4 I expected.** In August alone that is not distinguishable from luck.
- **The version with one judge, the phrase book inside, gains 5 points,** in August and in September alike. Two unseen months, the same step both times. Busy real people (twins) get flagged 4.4% of the time instead of 20.5%.
- **But I hadn't chosen that one.** If I take it now because August likes it, August isn't an exam for it any more. So July has to confirm it, and nobody has looked at July.
- **Transfer of the limits.** With those from October to December, instead of its own, it finds 41.1% and flags 2.6%.

**Was the second judge worth it? I really liked that idea, but the first real test says no.** The local model Qwen (docs/15, section 19) is an AI no version has ever met:

| Qwen, never met | Bought (20) | Other (20) | All (40) |
|---|:---:|:---:|:---:|
| Frozen detector, whole | 6 | 18 | 24 |
| Now (the trees alone) | 9.3 | 18.0 | 27.3 |
| **+ phrase book** | **17.0** | **19.0** | **36.0** |
| Two judges | 15.3 | 19.0 | 34.3 |

I had written that the second judge should win here. The hypothesis is refuted: an unknown AI isn't always far away from the known ones, and this one writes so much like other bots that the phrase book knows it at once. **About 10% of its comments were cut off** at the length limit, so I checked if that gave it away: no, accounts with hardly any cut comments are found just as often (94 against 87%).

But without Claude in the training the phrase book found only 5 of its 40 bots (section 11). So the danger is real, it just doesn't come from every AI.

**Decided for the next detector, before July:**

1. **The phrase book version is the judge for BOT.**
2. **The habits alone can only say SUSPECT.** So the net for unknown AIs stays, and it doesn't cost any bots.
3. **The partner rule goes in beside it** (docs/23, section 13).
4. It learns again, from half A of all five months from August to December, and from the lab bots of rounds 1 to 5 that are allowed to teach. Then it's frozen, and July is the exam. **Its goal: at least 3 points more than the trees now have, equally strict.** If it doesn't reach that, I'll say so.

## 18. Building the next detector (2026-12-28)

Time to stop testing pieces and build the real thing! That's `scripts/build_next.py`. It has two parts that can't mix: `build` learns and saves everything into one file, and `exam` only loads that file, prints its fingerprint, and refuses a month that it has learned from.

**What's new, compared with the candidate in docs/26, section 6**

| | Candidate | Next detector |
|---|---|---|
| Months it learns from (half A) | October to December | August to December |
| Lab bots | rounds 1 to 3 | rounds 1 to 5, still without the kinds that never teach. Only Claude and Gemini |
| Verdict BOT | tested in several versions | trees with the same hand and the phrase book, over the 3% limit, or the partner rule |
| Verdict SUSPECT | - | the habits alone over their 3% limit, or the first one over its 5% limit |
| Trees | each of 3 runs alone | the mean of 3 runs (random states 1, 2, 3) |
| Limits | half B of October to December | half B of all months it learns from |

Everything else is the same: lab weight 12, twins, no account age, four groups with their own limits.

**First a rehearsal.** Before July counts, I run the whole way once without August: it learns from September to December, and the exam is August. August isn't untouched any more, so this proves nothing new. It shows whether the program works, and whether more months and more lab bots help. The candidate had 44.2% there, equally strict.

**What I expect, written before:** 45 to 46% on August. More months should help a little, because bots change from month to month.

### The rehearsal

It learned from 39,406 banned and 18,250 random accounts, 488 lab bots and 859 twins, September to December. Exam on August, 3,996 banned and 1,435 random accounts ([output](results/2025-08/rehearsal.txt)):

| | Equally strict | With its own frozen limits: banned / random |
|---|:---:|:---:|
| Trees now (October to December) | 38.4% | 40.1% / 3.1% |
| Habits, more months, twins, more lab bots | 39.5% | 39.3% / 3.2% |
| **With the same hand and the phrase book** | **46.4%** | **42.7% / 2.7%** |

- **The program works,** and it's a bit better than I expected (45 to 46%). The candidate, with fewer months, had 44.2%.
- **8 points more than the trees now,** but the 95% interval goes from +0.1 to +12.1. That's wide, because only 1,435 random accounts set four limits.
- **More months hardly help the habits** (+1.1, interval -3.6 to +2.7). The gain originates in the words and the style.
- **Not independent evidence.** August isn't untouched any more, so this isn't the proof yet.

**Decided before July:** the exam takes up to 4,000 random accounts of half B instead of one in five, because July keeps all of them too. That makes the limits steadier. Nothing else changes. The goal stays: at least 3 points more than the trees now.

**The rehearsal again with 3,992 random accounts instead of 1,435** ([output](results/2025-08/rehearsal_all_random.txt)). Same frozen file, only a steadier limit:

| | Equally strict | 95% interval of the gain |
|---|:---:|:---:|
| Trees now | 40.7% | |
| Habits, more months, twins, more lab bots | 38.8% | -3.6 to +2.2 |
| **With the same hand and the phrase book** | **45.3%** | **+0.8 to +8.3** |

So the 8 points from before were partly sampling error with a few random accounts. A bit sad, I liked the 8. But **4.6 points is the more reliable estimate,** and I'd rather find that out myself than have somebody else tell me.

### Meet Deckard (frozen on 2026-12-28, 15:16)

The program had called it `next_1`, and that's just a sad name for something I'm this happy about. So it's **Deckard** now, after the hunter in *Blade Runner* who has to tell artificial humans from real ones. And the film never quite says if he is one himself, which fits this project a little too well. The next versions won't be Deckard 2 and Deckard 3, that would be so monotonous. Every one gets a name of its own, and I pick it. I like my projects alive. The file keeps its old name, because nobody touches a frozen file, me included.

| | |
|---|---|
| Learned from | half A of August to December 2025: 47,919 banned and 25,771 random accounts, 488 lab bots of rounds 1 to 5, 859 twins |
| File | `next_1.joblib`, 22 MB, on my disk only, because it holds writing styles of real accounts |
| **Fingerprint of Deckard (SHA-256)** | `61bc25618edccb667a6affd05c1c2c2f4b62177569c04cc3aa5ed9f0e001adab` |
| Half B of its own five months, 3% flagged | 54.8% (trees now 50.4%, habits 50.2%). [Output](results/2025-07/build_next_1.txt) |

I write the fingerprint down before July is finished, so everybody can see that nothing was changed afterwards.

**Its first exam: round 6 of the lab.** It has learned nothing from this round, and it has never met Qwen ([output](results/2025-12/next_1_round6.txt)). BOT with the frozen limits:

| | Accounts | Trees now | **Deckard** | and SUSPECT |
|---|:---:|:---:|:---:|:---:|
| Claude Opus 5.6 | 40 | 20 | **32** | 0 |
| Gemini, both models | 16 | 5 | **15** | 1 |
| Qwen 2.5 1.5B, never met | 40 | 27 | **36** | 3 |
| **All bots** | **96** | **52** | **83** | **4** |
| of them in bought accounts | 56 | 15 | **45** | 2 |
| Real random accounts | 20 | 0 | **0** | 0 |
| Real banned accounts | 20 | 5 | 7 | 0 |

- **45 of 56 bought accounts, instead of 15. Woah.** They were my biggest hole for days, and most of it is closed now.
- **Hardest** are "stays short" (5 of 8) and "slowly somebody else" (6 of 8).
- **But, and it's a big but, real banned accounts are much harder than my own bots:** 7 of 20. Performance in the lab does not transfer to real accounts. And 20 random accounts are too few to say anything about false alarms. July will tell both.

**The exam in July, fixed now:** half B, up to 4,000 banned and 4,000 random accounts, equally strict. The goal is at least 3 points more than the trees now. Beside it I'll report the numbers with the frozen limits, and the partner rule.

## 19. Who still gets away? (2026-12-28)

Deckard is great on my own bots, but more than half of the real banned accounts still walk right past. So who are they? This is an error analysis on August with the rehearsal version (it never learned from August, and August is no exam any more). Half B, 3,996 banned and 3,992 random accounts, equally strict: `scripts/what_is_missed.py`, [output](results/2025-08/what_is_missed.txt).

The banned accounts in five equal parts, from low to high. Banned found / random flagged:

| | Lowest fifth | | | | Highest fifth |
|---|:---:|:---:|:---:|:---:|:---:|
| Comments a day (limits 0.9, 1.7, 3.3, 9.3) | **23% / 1.4%** | 42% / 1.9% | 49% / 3.7% | 51% / 6.7% | 61% / 6.2% |
| Score of my old hand rules (0.02, 0.06, 0.65, 0.69) | **6% / 1.4%** | **8% / 1.0%** | 42% / 4.1% | 87% / 42.2% | 85% / 44.1% |
| Comments in the month (14, 20, 36, 85) | 46% / 2.7% | 54% / 2.8% | 45% / 1.8% | 41% / 3.3% | 41% / 5.1% |
| Common English words (0.29, 0.34, 0.37, 0.40) | 52% / 5.0% | 62% / 4.1% | 45% / 3.9% | 32% / 2.0% | 28% / 1.8% |

- **The quiet ones get away.** Under one comment a day, only 23% are found.
- **Having few comments isn't the problem,** contrary to my expectation. With 14 or fewer in the month it's 46%, as good as with many.
- **Two fifths of the banned accounts look perfectly human to my old rules too,** and Deckard finds only 6 to 8% of them. Two independent methods, and both see nobody. Three explanations remain: these are really good, or they were banned for something that their comments don't show, or some of them are simply people.
- **They're spread out:** 1,582 different main subreddits, and the 20 biggest hold only 11% of them. For the ones I catch it's 34%. So no single hidden bot farm explains it.
- **But they aren't invisible:** 42% of the missed ones look more suspicious than 80% of the random accounts, where pure chance would give 20%. A weak signal exists, just not enough of it.

**So what next?** Their comments alone won't do it. What I haven't used well for quiet accounts is **their posts,** and what they did in the months before. That's my next idea to test, on August first, then on a new month.

## 20. What about their posts? (2026-12-28)

I can't believe I never used this. A Reddit account doesn't only comment, it also **posts**, and I had been ignoring that the whole time! For the quiet accounts from section 19 submissions could constitute exactly the missing information.

(I first wanted to compare them with their own earlier months as well. Then I looked it up, and I had already tried that: docs/18, section 26, no gain. Good thing it's all written down.)

**How:** the posts of August from `open-index/arctic`, only of my 31,998 accounts, and without the long texts (`scripts/read_posts.py`). Then simple habits: how many posts, how many per comment, in how many subreddits, how long the titles are, how often the same title comes back, how many are links and where they lead, how much they're upvoted and answered, how regular the pauses are.

**The test:** the 7,988 accounts of half B in August. The rehearsal version never learned from them. Small trees get its score, with and without the post habits, five folds, three runs, 3% of the random accounts flagged in every version.

**What I expect, written before the first post was looked at:** 3 to 5 points more on August, most of it among the quiet ones. **And one worry:** BotBouncer finds many accounts through their posts, and the people who report them do too. So part of a gain could just be "how they got noticed" instead of "what bots do".

**Then I looked up what others did,** and found two really nice things:

- **TrollMagnifier** (Saeed and others, 2021) found Russian troll accounts on Reddit, and one of their signs is so simple that I'm a bit jealous: trolls make posts with **the same title** as other trolls. So that goes in too: how many of an account's titles were also used by a known banned account of half A, and by a known random one. Titles under 15 letters don't count, or "Help" would connect half of Reddit.
- **Katyal (2026)** measured on Twitter how well quiet accounts can be judged, and they're the hardest for every method there too. Kinda comforting that it isn't just me! What still works for them there is the account itself, like its age and followers, and not the text.

**Expected from the titles alone:** little, maybe half a point. I only have the titles of a few thousand known accounts, not all of Reddit's.

### They do give bots away!

3,996 banned and 3,992 random accounts of August, half B, mean of three runs ([output](results/2025-08/post_habits.txt)). The first numbers made me jump:

| 3% of the random accounts flagged | Banned found | The quietest fifth |
|---|:---:|:---:|
| The detector itself | 45.3% | |
| Small trees with only its score | 44.4% | 22% |
| + how many posts | 47.2% | 28% |
| **+ all post habits** | **51.4%** (50.8 to 51.8) | **30%** |
| + all, but without the titles of known accounts | 50.0% | 29% |
| Posts alone, without any comment | 35.3% | 25% |

35% from the posts alone, and I had been ignoring them for the whole project! The discriminative habits are: many posts (chance 0.67 that a banned account has more), short pauses between posts (0.74), nearly everything in one subreddit (0.72), few answers (0.65), 18+ content (0.71). And **the identical titles bring 1.4 points,** more than the half point I had guessed. Thank you, TrollMagnifier.

**Then I looked at who pays for it, so at the error rate of each group, and that was ugly.**

| Random accounts flagged | Only the score | With all post habits |
|---|:---:|:---:|
| No posts | 1.7% | 0.7% |
| 1 to 4 posts | 2.5% | 1.7% |
| 5 to 19 posts | 4.6% | 6.6% |
| **20 or more posts** | **17.0%** | **32.6%** |
| Mostly 18+ | 12.2% | 18.7% |

A third of everybody who posts a lot called a bot? Some of them may really be bots that nobody has reported, but that cannot simply be assumed. And look at the left side: the detector had this problem already, only nobody had asked. (All of this is the rehearsal version, Deckard's little brother without August. Deckard itself comes in the exams.) So heavy posters and 18+ posters get their own limits now, at most twice as often as everybody, the same rule as for all other groups (question 32):

| With fair limits | Banned found | Random flagged: all, heavy, 18+ |
|---|:---:|:---:|
| The detector itself | 43.1% | 3.0% |
| Only its score | 41.8% (41.5 to 42.2) | 3.0%, 5.8%, 7.5% |
| **+ all post habits** | **46.8%** (46.0 to 47.6) | 3.0%, 6.0%, 7.6% |

(The 18+ column is a bit over 6%, because heavy posters among them count in their own group.)

**So the corrected gain is 3.7 points over the detector itself.** Less than what made me jump, but still right inside the 3 to 5 I had expected, and this time nobody pays for it. One confound remains, though: BotBouncer often finds accounts because of their posts, so part of this could be how they got noticed.

### Its name is Argus

Deckard only reads what an account comments. The version that sees **comments and posts** gets a name of its own: **Argus**.

In the Greek myths, Argus Panoptes ("the all-seeing") is a giant with a hundred eyes. When he sleeps, only some of them close, so there's always somebody awake and watching. That's exactly the idea here: a bot that keeps quiet in one place still gets seen in another. The story even has a warning in it: Hermes got him in the end, by telling stories until every single eye had fallen asleep. A smooth talker beating the perfect watchman, that's basically an AI bot. Hera then put his eyes on the tail of the peacock, and they're still there.

Claude Code came up with it and I picked it. All names and meanings are in [STATUS](STATUS.md).

Right now Argus is Deckard plus the judge of the posts below. It has to pass July before it really earns the name.

### Frozen before July: the judge of the posts

| | |
|---|---|
| Learned from | the 7,988 accounts of half B in August, with the score of Deckard and the post habits. Deckard itself learned nothing from half B |
| Kind | the mean of 3 small groups of trees (all three turned out to be the same, see section 21): 150 trees, 8 leaves, learning rate 0.05, at least 40 accounts per leaf, L2 10, random states 0, 1, 2 |
| Input | the score, the group (short, other language), and all habits listed in the output |
| Fingerprint (SHA-256) | `d91d0e1b524c152db247d783661185c8a20e07d9deabb2cd1747f00047843a4c` |
| Exams | first September, only accounts that didn't teach it. That's another month, but Deckard's limits and trees know September's half A. **Then July, which nobody knows** |
| Goal, fixed now | at least 2 points more than Deckard alone in July, with the fair limits |

## 21. Argus falls asleep in September (2026-12-28)

Well, that hurt. Argus learned from August, got frozen, and then met September ([output](results/2025-09/posts_exam.txt)). Only accounts that didn't teach it, 2,568 banned and 1,396 random:

| | Deckard alone | Argus (with posts) | 95% interval of the gain |
|---|:---:|:---:|:---:|
| Fair limits for heavy and 18+ posters | 46.5% / 3.2% | **45.3% / 2.9%** | -4.7 to +3.4 |
| Without them | 49.7% / 3.1% | 48.3% / 3.1% | -5.4 to +2.0 |

**No gain at all.** So was it the other month, or the other accounts? I checked both (`scripts/posts_across_months.py`, [output](results/2025-09/posts_across_months.txt)), and also let the posts learn from September itself, five folds, as in section 20 ([August](results/2025-08/post_habits_deckard.txt), [September](results/2025-09/post_habits.txt)). Here everything uses Deckard's score, 3% of the random accounts flagged:

| Banned found | Deckard alone | With posts, learned in the same month | With posts, learned in the other month |
|---|:---:|:---:|:---:|
| August | 44.6% | **52.1%** | 48.2% |
| September | 46.1% | **46.3%** | 46.4% |
| August, fair limits | 42.1% | 46.3% | 44.5% |
| September, fair limits | 41.8% | 42.1% | 42.6% |

**Even when it learns from September itself, the posts bring next to nothing there.** So nothing is wrong with the learning, August is the exception. Look at the quietest fifth of the banned accounts: in August Deckard finds only 20% of them, and the posts lift that to 30%. In September Deckard finds 42% of them without any help. My best guess is that a wave of quiet accounts that mostly posted went through in August, and was gone a month later. (An hour later I checked: it wasn't one ring. The 366 accounts that the posts add in August are spread over many subreddits and creation days, about a year old, and mostly posting 18+ content. So "a wave" at most in the sense of "many of the same kind".)

**What I take from it**

- **Bots come in waves.** The value of a feature is not stable over time: something that works brilliantly in one month can be worthless in the next one. I find that kind of fascinating, and really annoying.
- **One month is never enough to believe in a new clue.** From now on a new kind of clue has to help in at least two months before I freeze anything on it.
- **The posts aren't dead:** they never cost much, and when such a wave comes back, they'd see it. But a judge of the posts requires several months of training data. I'm reading the posts of the other months now.
- **Argus still takes its July exam,** exactly as frozen. I promised that before I knew this, so I don't get to back out now.

**And a mistake:** the frozen judge is "the mean of 3 groups of trees", but nothing in these settings is random, so all three are identical. The exam shows it: single runs 45.3% to 45.3%. It doesn't affect any result, it just isn't three runs. In section 20 the runs do differ, because there the accounts are split differently each time.

## 22. Second chance for Argus: learning from several months (2026-12-28)

Argus learned from August only, and August was special. So now the judge of the posts learns from four months and gets asked about the fifth, and every month from August to December is the asked one once (`scripts/posts_many_months.py`). Only accounts of half B that didn't teach it, with the score of Deckard, fair limits for heavy and 18+ posters, three runs that each learn from another four fifths of the accounts.

**My rule from section 21 decides:** it has to help in at least two months. To be really worth it, I want a gain in at least 4 of 5, and at least 1.5 points in the mean.

**What I expect, written before:** a small gain, 1 to 2 points in the mean, biggest in August, nearly nothing in September.

**The result** ([output](results/posts_many_months.txt)), BOT at 3% random accounts, fair limits, mean of three runs:

| Asked month | Banned / random accounts | Deckard | **With the posts** | Gain | 95% interval of one run |
|---|:---:|:---:|:---:|:---:|:---:|
| August | 2,370 / 1,119 | 47.5% | 54.0% | +6.5 | +0.2 to +10.2 |
| September | 1,832 / 901 | 42.1% | 46.2% | +4.1 | -1.0 to +7.6 |
| October | 1,358 / 394 | 56.3% | 59.8% | +3.5 | -0.6 to +7.3 |
| November | 1,321 / 1,362 | 64.7% | 71.0% | +6.3 | +2.7 to +10.3 |
| December | 1,892 / 487 | 69.8% | 74.4% | +4.6 | -1.3 to +7.6 |

**Five months out of five, 5 points in the mean!** I had hoped for 1 to 2. Even September says yes now, the month that broke my heart in section 21. So the earlier failure was a matter of training data: Argus just needed to see more than one month.

Slowly though, before I get carried away. Three limitations:

- **Statistical power.** In three of the five months the interval still touches zero, because there are few random accounts left. The evidence lies in all five pointing up, not in one single month.
- **Dependence on the limits.** With one common limit for everybody, September has no gain (45.7 to 45.3%). So part of its gain comes from the fair limits.
- **Selection.** Accounts that taught the judge are left out, so the accounts here are not the same mix as in the exams. The 47.5% can't be compared with the 43.6% from before.

**So there is a new Argus, frozen on 2025's August to December** (19,976 banned and 14,910 random, counted per account and month, 20,844 accounts, three models, each from four fifths): `argus_of_next_1.joblib`, sha256 `f072e53c795ac018ef174f3b8c1b33039b1eaedfc308e427e4c5089b919cde00`. Frozen on 2026-12-28 at about 18:20, when July 2025 was still being downloaded. The first Argus takes the July exam too, for comparison.

**What I expect in July, written before:** 3 to 5 points over Deckard. Under 2 points it doesn't go in.

## 23. Do the others give a bot away? (2026-12-28)

So far I only looked at what an account does itself. But a conversation has two sides! What do people *answer* to a bot? Do they answer at all? And whom does a bot choose to talk to? An operator has full control over the bot's own comments, but none over everybody else's. That idea fascinates me.

I searched for published work first and found nobody who uses the replies to find bots on Reddit. There is a warning though: "That's AI Slop, You Bot!" looked at 25 million comments and says such accusations are more and more a way to keep people out, not a way to recognise AI ([report about it](https://www.unite.ai/the-rise-of-ai-slop-accusations-is-becoming-a-new-form-of-gatekeeping/), I haven't read the paper itself). So accusations get measured apart.

**The test** (`scripts/what_others_say.py`), only with data I already have:

- **16 numbers** from the newest 200 comments of an account and at most 40 replies and 40 answered comments: how many get a reply, how fast, by how many different people, thanks, questions, accusations, how much it borrows from the comment it answers, and so on. Replies by moderator bots, and all that name BotBouncer, are thrown out, otherwise the ban itself would give the answer away.
- **Two phrase books** (single words and pairs, 262,144 hashed columns, logistic regression, alpha 1e-5), one of the replies and one of the answered comments. They learn from half A, up to 4,000 banned and 4,000 random accounts a month.
- Trees put that together with Deckard's score. Everything learns from four months and gets asked about the fifth, three runs, 3% of random accounts flagged.

**What I expect, written before:** a small gain, 1 to 2 points with everything, in at least 4 of 5 months. Accusations alone hardly help, because they're rare. My secret hope is the old accounts, there I'd love to see 3 points.

**The result** ([output](results/what_others_say.txt), [numbers per month](results/what_others_say_numbers.txt)), BOT at 3% random accounts, mean of three runs:

| Asked month | Deckard | 16 numbers | Phrase books | All |
|---|:---:|:---:|:---:|:---:|
| August | 49.3% | 49.6% | 49.5% | 50.2% |
| September | 45.7% | 47.3% | 45.5% | 46.7% |
| October | 59.6% | 61.1% | 60.1% | 61.1% |
| November | 68.1% | 69.1% | 67.9% | 69.8% |
| December | 73.5% | 74.0% | 72.9% | 72.5% |
| **Mean gain** | | **+1.0, 5 of 5** | -0.1, 2 of 5 | +0.8, 4 of 5 |

So people do react differently to banned accounts, and it's kind of touching to see: a banned account gets an answer to 20% of its comments, a random one to 29%. And the answers are shorter, 36 to 48 characters instead of about 80. Nobody really talks *with* them. But this information is largely redundant, since Deckard already infers most of it from the account's own comments. **One point is a crumb, not a feast.**

- **The phrase books of the others are useless.** What people write back is indistinguishable for bots and for humans. Out.
- **Accusations:** 0.8 to 1.7% of the answers to banned accounts talk about bots or AI, against 0.3 to 0.4% for random accounts. Two to six times as many! But so rare that it changes nothing: without them the gain is the same. That is consistent with the warning of the paper.
- **Old accounts:** 1.3 points in the three months where I know the age (August, September, November). I had hoped for 3.
- **Missing data, a trap that I nearly fell into:** in October and December 70% of the random accounts of half A have no replies in my data, an older reader didn't collect them. That affects only what the phrase books learned from. The trees and the asked accounts are complete (2% without any, as in the other months). To be safe I ran it with only the three complete months too: the numbers gain 0.4 points, 2 of 3 months ([output](results/what_others_say_three_months.txt)). They also learn from less there.
- **A confound:** comments that get removed also get fewer answers. A part of the clue may be the ban at work, and not the bot.

**What follows:** it's no reason for a new version. I keep the 16 numbers as a spice for the next Argus, if they still add something when the posts are already there.

**On top of the posts nothing is left of it** ([output](results/what_others_say_posts.txt)): +0.1 points in the mean, 3 of 5 months, and both ways inside the spread of the runs. Once Argus sees the posts, the other side of the conversation carries no additional information. So the 16 numbers stay out.

## 24. The same words in different accounts (2026-12-28)

If one operator runs twenty accounts, the same sentence should slip out twice at some point. Or a bot steals an old comment from a real person. So now I look for **runs of eight words that only 2 to 10 accounts use** in a month. This needs no labels at all, and that's what I like about it: it even works on a bot nobody has ever reported.

Something like it exists. Pacheco et al. (2021) find coordinated accounts by overlap that is too unlikely to be chance, and TrollMagnifier compared the titles of posts on Reddit (docs/13). I haven't found it for the comments of Reddit's bot farms.

**The test** (`scripts/shared_lines.py`): the accounts of the exam plus up to 20,000 banned or random accounts of the same month, their newest 100 comments, quotes and links taken out. Five numbers: share of comments with shared words, how many partners, the most comments shared with one partner, partners in the same subreddit, comments that are long enough. They go on top of Deckard and the posts, learned from four months and asked about the fifth, three runs.

**What I expect, written before:** under 1 point on top of the posts, because modern bots write every sentence new. Maybe 3 to 5% of the banned accounts have a real partner (two or more comments shared with the same account), and under 0.5% of the random ones. If so, it's a small clue, but nearly without mistakes.

**The result** ([output](results/shared_lines.txt)): on top of the posts it adds nothing, -0.1 points in the mean, 2 of 5 months. Out as a clue for Argus. My guess was right this time, both parts of it. But look at this, all five months together (19,976 banned and 14,910 random, counted per account and month):

| Comments shared with the same partner | Banned | Random | Banned that Deckard misses | Random that Deckard doesn't flag |
|---|:---:|:---:|:---:|:---:|
| 2 or more | 946 (4.7%) | 97 (0.7%) | 82 | 92 |
| 3 or more | 530 (2.7%) | 45 (0.3%) | 28 | 44 |
| 5 or more | 346 (1.7%) | 15 (0.1%) | 17 | 15 |

- **Deckard already finds 864 of the 946, that's 91%!** And it has never looked at shared words. Of all banned accounts of these months it finds 53%, so the ones with a partner are really easy for it. Two independent methods, and they converge on the same accounts. That makes me trust Deckard more than any single percent would.
- **It can't be a rule of its own either.** Among the accounts Deckard lets go, there are more random ones (92) than banned ones (82) with a partner.
- **Who are those 92?** Real people who quote the same song or copy the same joke? Or bots that nobody has reported yet? That is relevant to my second question, how much of Reddit is bots. They go on the list for the check by hand.

So that's two failed ideas in one evening. The comments seem to be squeezed dry: nearly every new feature derived from them is redundant with what Deckard knows already. New information has to come from somewhere else: the posts (they work!), and the earlier life of an account. That's what July 2022 is for.

## 25. Do the posts help with the old accounts? (2026-12-28)

Accounts over two years old are my biggest hole: 39% of all banned ones, and Deckard finds only 15 to 21% of them (docs/18, section 29). Argus found 5 points more in all, but where? If it's only more of the easy young ones, the hole stays open.

The same way as section 22 (`scripts/posts_by_age.py`): learned from four months, asked about the fifth, three runs, fair limits. Only August, September and November, because October and December don't store the age.

**What I expect, written before:** the posts help the old accounts more than the young ones, about 7 points against 3. A bought account gets used for posting, and its old comments hide that from Deckard.

**The result** ([output](results/posts_by_age.txt)), banned accounts found, Deckard → with the posts:

| Age of the account | August | September | November | Mean gain |
|---|:---:|:---:|:---:|:---:|
| Under 1 month | 67.5 → 71.7% | 72.1 → 75.1% | 70.9 → 76.1% | +4.1 |
| 1 month to 1 year | 49.6 → 56.2% | 58.2 → 64.0% | 67.7 → 73.8% | +6.2 |
| 1 to 2 years | 34.9 → 46.7% | 20.4 → 26.5% | 53.1 → 59.7% | **+8.2** |
| Over 2 years | 25.6 → 33.4% | 9.4 → 11.8% | 49.4 → 58.3% | **+6.4** |

**Yes! The posts help most where Deckard is weakest.** And the best part: this is not paid for by the random accounts over two years old, 1.3 to 2.2% of them get flagged, not more than before (1.5 to 2.6%). My guess was 7 against 3 points, it's 6.4 against 4.1. This is the first clue that gets into the hole of the old accounts at all.

**Limitations**

- **September stays dark.** Of its old banned accounts even with posts only 12 of 100 are found. Whoever got banned there is of another kind, and I still don't know which. (I do now: section 34.)
- **New accounts pay the price:** 5 to 8% of the random accounts under one month get flagged, against 1 to 2% of the old ones. This disparity existed before the posts too. A new account of a real person has it hard with my detector, and that isn't fair. Limits by age were tried once and cost too many bots (docs/18, section 27), so this stays open.
- **The groups are small:** 81 banned accounts in the smallest one, and 93 to 797 random ones.

## 26. How sure is a verdict? (2026-12-28)

"BOT" is a hard word. "Accounts like this one are 40 times more common among the banned than among the random ones" is a much fairer one, and it's a likelihood ratio, so it can be calculated with. It also shows where Deckard is really sure and where it only guesses, and I need exactly that for my second question, how much of Reddit is bots.

So I cut Deckard's score into steps, by how many random accounts are above it (0.3%, 1%, 3%, 10%, 30%), and count in each step how many times more common banned accounts are (`scripts/how_sure.py`). The steps come from four months, the counting happens in the fifth, and that five times. Only half B.

**What I expect, written before:** over 50 times in the top step, about 5 times just above the BOT limit, and under 0.5 at the bottom. The order should hold in every month.

**The result** ([output](results/how_sure.txt)), mean of the five months:

| Height of Deckard's score | Banned accounts | Random accounts | How many times more common |
|---|:---:|:---:|:---:|
| Top 0.3% | 35.3% | 0.7% | **50** (20 to 73, in October not a single random one) |
| 0.3 to 1% | 15.2% | 1.4% | **11** (8 to 19) |
| 1 to 3%, just BOT | 11.8% | 2.9% | **4** (2.5 to 6) |
| 3 to 10%, not BOT | 13.3% | 7.4% | 1.8 |
| 10 to 30% | 12.3% | 20.5% | 0.6 |
| The lower 70% | 12.1% | 67.1% | 0.2 |

**The order holds in all five months,** without a single slip. My guesses of 50 and 5 were nearly spot on, for once!

What that means for a normal person is the important part, and it depends on the base rate. Let's say 5 of 100 accounts on Reddit are bots (nobody knows, I only need some number to calculate with). Then an account in the top step is a bot in about 7 of 10 cases, in the second step in 4 of 10, and just above my BOT limit in **only 2 of 10**. So one word for all three is unfair to the people in the last step!

- **For the finished detector I want three words instead of one:** something like "almost surely", "likely" and "maybe". The word BOT belongs to the top.
- **Direction of the bias.** The numbers are a little too strict with Deckard, because some of the random accounts are bots that nobody has caught yet.
- **Precision.** The top steps rest on few random accounts, 0 to 17 per month. July gets counted with the same steps.

## 27. The same account, three years earlier: the plan for July 2022 (2026-12-28)

I love this one, it's a bit like detective work. An account from 2025 says it's five years old. So who wrote there in 2022? If it was sold in between, somebody else did.

Others have looked at accounts that change hands: reviewers' accounts that got sold, hijacked accounts, and Twitter timelines where a person ends and an AI begins (docs/13). I found nothing for Reddit. They all look for a break *inside* one history. My try with an account against its own past (docs/18, section 26) was like that too, inside a single month. Now there are three years in between.

**The test, fixed before July 2022 is read:**

1. Take the accounts that are in July 2022 and in one of my months of 2025, with at least 10 comments in each: the banned ones and the random ones.
2. Compare the writing style of both times with LUAR, the same model as for "same hand". Every account also gets compared with random *other* accounts, to see what "a stranger" looks like.
3. Count how many banned and how many random accounts look like strangers to themselves. The limit is the one that 3% of the random accounts are over.
4. Look at it once more only for the accounts that Deckard misses, because that's the hole.

**What I expect, written before:** at that limit, about 15% of the old banned accounts look like somebody else, and 10% of those Deckard misses. There may be few of them, a few hundred banned accounts at most. Under 50 I won't draw any conclusion.

**The traps:** people change in three years too, the subreddits change, and short comments say little about style. That's why the random accounts are the measure, and not a fixed number.

**And the second use of that month:** Deckard and the text rules (docs/23, section 15) on the random accounts of 2022. For Deckard I expect 1 to 2% flagged.

## 28. JULY! The big exam (2026-12-28)

**Correction, the same evening: Deckard's result stands, the 59.8% of Argus doesn't.** I had measured Argus only on accounts seen in a single month, and those are the easier bots. Measured cleanly it's 42.8 instead of 37.1% at equal strictness, 6 points and not 13. How I found that out: sections 29 to 31. The text below stays as I wrote it, with all my excitement.

July 2025 was the month nobody had looked at. Everything was frozen before it was complete, the goals were written down, and then the exams ran by themselves.

**Deckard: passed.** 3,998 banned and 3,999 random accounts of half B ([output](results/2025-07/exam_next_1.txt)):

| | Equally strict (3% of random flagged) | With its frozen limits |
|---|:---:|:---:|
| Trees as they are now | 35.5% | 32.3% / 2.7% |
| **Deckard** | **40.3%** | **34.5% / 2.6%** |

That's 4.8 points more, the interval goes from +1.6 to +7.7, and my goal was 3. With its frozen limits the gain is smaller, 2.2 points. I mention that because the frozen limits are what a real user would get.

**The partner rule** (same style, created within an hour): 0.9 points more banned accounts for 0.03 points more random ones ([output](results/2025-07/style_partner.txt)). Smaller than in August (1.4), but nearly free.

**And Argus... wow.** Only accounts that taught neither Deckard nor Argus, 3% of random accounts flagged, fair limits:

| | Accounts, banned / random | Deckard | **With the posts** | Gain, 95% interval |
|---|:---:|:---:|:---:|:---:|
| First Argus (learned from August) | 2,263 / 1,436 | 40.6% | 50.0% | +0.6 to +14.4 |
| **New Argus (learned from five months)** | 1,967 / 985 | 46.9% | **59.8%** | **+5.3 to +18.3** |

I expected 3 to 5 points. It's **nearly 13**! Even the lower bound of the interval is above what I had hoped for. I sat there and couldn't believe it, so I tried to break it (`scripts/july_check.py`, [output](results/2025-07/same_accounts.txt)), all on exactly the same accounts:

| Found / random flagged | Banned / random | The detector as it is now | Deckard | **Argus** | Argus without the title clue |
|---|:---:|:---:|:---:|:---:|:---:|
| All | 1,967 / 985 | 45.5% / 4.8% | 46.9% / 3.1% | **59.8% / 3.1%** | 53.8% / 3.1% |
| With a post | 1,682 / 563 | 46.8% / 4.1% | 46.6% / 2.8% | 62.4% / 3.7% | 55.5% / 3.7% |
| Without a post | 285 / 422 | 37.9% / 5.7% | 48.8% / 3.6% | 44.6% / 2.4% | 43.9% / 2.4% |
| Under 1 month old | 601 / 118 | 55.9% / 5.9% | 64.4% / 5.1% | 74.7% / 5.1% | 70.5% / 5.1% |
| 1 month to 2 years | 817 / 329 | 49.4% / 6.7% | 47.6% / 4.6% | 62.7% / 4.9% | 55.0% / 5.2% |
| **Over 2 years old** | 549 / 536 | 28.2% / 3.4% | 26.8% / 1.9% | **39.3% / 1.7%** | 33.9% / 1.5% |
| Mostly over 18 | 399 / 76 | 28.6% / 9.2% | 31.1% / 6.6% | 51.9% / 6.6% | 39.6% / 6.6% |

- **The biggest hole gets smaller, finally:** 39 instead of 27% of the banned accounts over two years old, and fewer real old accounts flagged.
- **Six of the 13 points come from one clue:** the same title as an account I already know, banned or random. In my test I know half of the ban list, also bans that came later. In real life nobody knows them that early. So the honest range is: **7 points for sure from the posts alone, up to 13 with a good list of known accounts.**
- Accounts without a post lose a little (48.8 to 44.6%), because the limit is shared.
- The limits were set on July's own random accounts, for Deckard and Argus alike. Before Argus goes into the real detector it needs limits that are fixed beforehand.
- 985 random accounts mean that 3% are about 31 people. The interval says it honestly: something between 5 and 18 points.

**How sure is a verdict, in July** (steps fixed on the other five months, [output](results/2025-07/how_sure.txt)): 62 times more common at the top, then 18, then 4 just above the BOT limit. Section 26 said 50, 11 and 4. It holds.

**What follows:** both passed on a month that nobody had seen. That was the rule for an upgrade, so now I may build them into the real detector: Deckard and Argus with fixed limits, the hand rules with a calendar beside them, and then everything gets tested again.

## 29. Argus with limits that are fixed beforehand (2026-12-28)

In July the limits were set on July's own random accounts. A real detector can't do that, it doesn't know who is random. So the limits have to come from the five months before: each month gets judged by an Argus that learned from the other four, all these scores together give the limits (3% of random accounts, at most 6% of heavy and of over 18 posters), and then they're frozen and asked about July (`scripts/argus_limits.py`).

**What I expect, written before:** about 57% found and 3 to 4% of the random accounts flagged. A bit worse than the 59.8% and 3.1%, because every month is a little different.

**The result, a cold shower and good news at once** ([output](results/2025-07/argus_fixed_limits.txt), [strictness](results/2025-07/argus_curve.txt)), July, the same 1,967 banned and 985 random accounts:

| Found / random flagged | Deckard | Argus |
|---|:---:|:---:|
| Limits fixed beforehand | 42.9% / 3.7% | **43.7% / 1.8%** |

I expected 57%, it's 43.7%. **Argus is too strict in July:** I wanted 3% flagged and got 1.8%. So right out of the box it finds as many as Deckard and flags half as many real people. That's nice, but it's not the 60% of section 28. Those only come with limits that fit the month.

Is Argus itself worse than I thought? No. It dominates at every level of strictness (no fair limits here, only equally strict):

| Random accounts flagged | Deckard | Argus | Gain, 95% interval | Argus without known titles |
|---|:---:|:---:|:---:|:---:|
| 1% | 32.5% | 47.9% | +3.3 to +18.4 | 38.2% |
| 2% | 41.3% | 57.7% | +8.8 to +19.6 | 52.1% |
| 3% | 47.9% | 61.5% | +8.2 to +19.1 | 56.0% |
| 5% | 55.6% | 67.5% | +8.0 to +17.8 | 66.8% |
| 10% | 63.9% | 74.3% | +8.2 to +13.8 | 73.0% |

Think of it as good eyes with the glasses not adjusted yet. **The ranking is sound, its calibration is the problem.** Heavy posters suffer most: Argus finds 34% of them with the fixed limit, Deckard 47%.

**Why too strict?** Two guesses, neither tested yet: every month is a little different, and the limits come from judges that learned from four months, while the real one learned from five and gives other numbers.

**I don't turn the limit now until July looks good.** That would be cheating, July has been seen. Instead:

1. New limits come from all six months, July included.
2. **The next untouched month is June 2025.** It gets read after July 2022, and nobody looks at it before the exam.
3. The goal, fixed now: between 2 and 4% of the random accounts flagged with the fixed limits, and at least 5 points more banned accounts than Deckard with its own.

Until then Argus isn't built into the real detector. Deckard may go in, it has passed with its frozen limits.

## 30. Why was Argus too strict? (2026-12-28)

From 60 to 43.7%, that one hurt. But a wrong limit can be repaired, so I'm looking for the reason. July has been seen, so it's only a patient here and not an exam any more.

Three suspects (`scripts/why_too_strict.py`): **the months differ** (then every month misses the 3% when its limits come from the others), **the judges differ** (then July is fine with the judges that learned from four months, like the ones that set the limits), or **the known titles** (that clue depends on how long the ban list of a month is).

**What I expect, written before:** the judges. The one with five months has seen more and is surer of itself, so its numbers for real people are lower.

**The result** ([output](results/2025-07/why_too_strict.txt)). The same 3% wanted in each of the six groups, no fair limits, found / random flagged with limits from the *other* months:

| Asked month | Deckard | Argus | Gain |
|---|:---:|:---:|:---:|
| August | 43.3% / 3.1% | 48.6% / 3.6% | +5.3 |
| September | 42.5% / 4.0% | 44.3% / 3.6% | +1.8 |
| October | 55.8% / 4.1% | 59.8% / 2.8% | +4.0 |
| November | 59.7% / 2.0% | 65.0% / 2.6% | +5.3 |
| December | 61.3% / 3.3% | 65.0% / 3.1% | +3.7 |

- **It isn't the judges, my guess was wrong.** The five judges with four months flag 1.7 to 2.5% in July, the one with five months 2.0%. No difference worth talking about.
- **It isn't the known titles either.** Without them it's 35.8% and 2.4%.
- **And limits fixed beforehand do work:** 2.6 to 3.6% flagged where I wanted 3. Argus is ahead of Deckard in five of five months, **4 points in the mean.**
- **What's left is July itself, and a good part of that is luck.** 985 random accounts, so 3% are only 30 people. By pure chance that number varies between about 19 and 41. And a limit that rests on 30 people moves the share of found bots a lot.

So the corrected size of Argus is **about 4 points with fixed limits**, and not 13. The 13 were real for July, but lucky. The most important lesson: **the next exam needs many more random accounts that nobody learned from.**

### The same July with four times as many random accounts

My exam took at most 4,000 random accounts and only then sorted out those that had taught Argus. 985 were left. But July has 7,342 random accounts in half B, and 3,922 of them taught nobody! So I measure once more with all of them: `MOST=20000`, the same frozen files, the same fixed limits, nothing gets adjusted. It's no new exam, only a steadier ruler.

**What I expect, written before:** about 2.5% flagged by Argus with the fixed limits, and at equal strictness a gain of 6 to 8 points over Deckard instead of 13.

**What the steadier ruler says** ([output](results/2025-07/all_random_accounts.txt)), 5,245 banned and 3,920 random accounts of July that taught nobody:

| | Deckard | Argus |
|---|:---:|:---:|
| Limits fixed beforehand | 37.3% / 3.1% | 36.8% / **1.4%** |
| Equally strict, 3% | 38.8% | 48.8% (gain +7.2 to +12.1) |
| Equally strict, without the known titles | 38.8% | 44.7% (gain +2.8 to +8.3) |

And Deckard's own exam on nearly twice as many accounts: 37.1 instead of 32.4%, interval +2.2 to +6.4.

So Argus's gain is real, about 10 points here. But the limit is still too strict, 1.4% with four times the accounts. **I had called that luck, and that was wrong.** 118 people expected, 55 flagged, a deviation that chance does not explain any more.

### Found it: I had sorted out the wrong people

To be fair I always threw out the accounts that had taught Argus, and those are the ones that turn up in several months. What stays are accounts seen in only one month. And they are different ([output](results/2025-07/sorting_bias.txt))! Random accounts of half B, flagged by Deckard, which learned from none of them:

| Month | Only in this month | In other months too | Banned found: all / only in this month |
|---|:---:|:---:|:---:|
| August | 4.2% | 2.1% | 43.6 / 52.3% |
| September | 5.9% | 2.4% | 45.8 / 51.1% |
| October | 6.6% | 2.5% | 54.8 / 65.1% |
| November | 4.0% | 2.2% | 58.7 / 68.4% |
| December | 4.3% | 1.8% | 62.8 / 72.1% |
| July, all | 3.1% | 2.3% | 33.7 / 37.3% |

Makes sense, once you see it: whoever appears for one month and then never again looks more like a bot, and maybe some of them are. This is a textbook selection bias, and **I had set Argus's limits on the most suspicious real people of all.** No wonder they were too strict. And there's a second consequence: all the "found" numbers of sections 22 to 29 are overestimates, for Deckard and Argus alike, because the leftover banned accounts are the easier ones. The *gains* are less affected, both were measured on the same people.

So the bug was in my ruler, in the evaluation and not in Argus. I'm really happy that this one is found.

## 31. Argus, measured the clean way (2026-12-28)

Nobody gets thrown out any more. The accounts of half B are split into five parts by their name, so this is a cross-validation by account (`scripts/argus_folds.py`). Each part is judged by an Argus that learned from the other four parts, in August to December. All those scores together set the limits. Then July: every account is judged by the one Argus that has never seen it, with exactly these limits. That way all 7,340 random accounts of July count.

(July has been looked at a lot by now, so this shows whether the way of measuring works. The real exam stays June 2025.)

**What I expect, written before:** 2.5 to 3.3% flagged, and Argus 5 points ahead of Deckard's 33.7%.

**The result** ([output](results/2025-07/argus_folds.txt)): all 7,686 banned and 7,340 random accounts of half B in July, limits fixed on the five other months, found / random flagged:

| | Accounts | Deckard | **Argus** |
|---|:---:|:---:|:---:|
| All | 7,686 / 7,340 | 33.7% / 2.7% | **35.1% / 2.5%** |
| 20 or more posts | 2,146 / 293 | 49.9% / **14.3%** | 35.6% / **4.8%** |
| Mostly over 18 | 1,182 / 348 | 25.2% / 8.0% | **40.4% / 3.2%** |
| Everybody else | 4,358 / 6,699 | 28.0% / 1.9% | **33.3% / 2.4%** |
| *Equally strict in all groups, no fair limits* | | 37.1% | **42.8%** |

- **The limits work now.** 2.5% flagged where I wanted 3, and 2.5 to 3.3% in the other five months.
- **Argus's gain is 6 points at equal strictness.** That's my real number. Not 13, and I'm fine with it, because this one I can trust.
- **With the fair limits only 1.4 points are left** (+0.6 to +2.1). Where does the rest go? Deckard flags **14 of 100** real people who post a lot, and 8 of 100 in the over 18 corner. Argus reduces that to 5 and 3, and still finds a bit more bots in total. So fairness isn't bought with bots here, and that's the part I like best.
- **Against my prediction:** 2.5 to 3.3% (right) and 5 points ahead (only right at equal strictness).

**For June 2025, fixed now:** this way of measuring, learned from all six months (August to December and July), every random account counted. The goals of section 29 were made with the wrong ruler, so here are the new ones, before anything of June is read: 2 to 4% of all random accounts flagged, at most 6% of the heavy and of the over 18 posters, and more banned accounts found than Deckard with an interval that stays above zero.

**Frozen on 2026-12-28, before anything of June was read:** `argus_six.joblib`, learned from all six months, five times three judges and the limits in one file, sha256 `438d7de4945b09a9ce86087cbc1ff6f8c59a4bfdb252b2c43b9320b199a713f9` ([output](results/argus_six_frozen.txt); its July line is no exam, July helped to teach it).

## 32. Deckard moves in (2026-12-28)

Deckard passed July, so it may go into the real detector (`src/models/deckard.py`). How it moves in:

- **It takes the place of the old learned trees.** The hand rules stay beside it, with the calendar of docs/23, section 15.
- **Its file never goes to GitHub.** It holds the names and writing styles of the accounts it knows. On my laptop the detector finds it through `DECKARD_FOLDER`. Without it, everything works as before with the old trees. Accounts with fewer than 10 comments also stay with the old trees, because Deckard never learned from such accounts.
- **Fair limits for heavy posters (20 or more posts in a month) and mostly over 18 posters,** because otherwise 14 and 8 of 100 real ones get flagged. The limits come from half B of August to December (at most 6% of the random ones) and get checked on July (`scripts/deckard_limits.py`).

**What I expect, written before:** in July 5 to 7% of the random heavy posters get flagged instead of 14%, and Deckard loses about 4 points of banned accounts over all.

**The fair limits cost more than I thought** ([output](results/deckard_fair_limits.txt)). July: heavy posters 6.5 instead of 14.3% flagged, over 18 posters 2.3 instead of 8.0%, but over all 27.5 instead of 33.7% of the banned accounts found. 6 points lost, I had expected 4. Whoever is between the two limits becomes SUSPECT.

**The Deckard in the detector is the one that took the exam:** 300 accounts of July, not one verdict differs, the largest difference of a score is 0.02 ([output](results/2025-07/deckard_in_src.txt), `scripts/deckard_same.py`). One account takes 1.5 seconds on the processor.

**Now the complete detector,** hand rules, batches and all, before and after, on 1,500 banned and 1,500 random accounts of July (`scripts/whole_detector.py`). **What I expect, written before:** before about 36% / 3.6%, after about 29% / 2.2% BOT. So fewer bots and fewer wrong people. Whether that's better, the numbers will tell.

**The result** ([output](results/2025-07/whole_detector.txt)), the complete detector on 1,500 banned and 1,500 random accounts of July:

| | Banned: BOT | Banned: SUSPECT | Random: BOT | Random: SUSPECT | Random heavy posters (55): BOT |
|---|:---:|:---:|:---:|:---:|:---:|
| Before | 33.5% | 8.3% | 3.3% | 2.9% | 25.5% |
| Deckard, one limit for all | 34.5% | 12.5% | 3.1% | 5.1% | 20.0% |
| Deckard, fair limits | 28.7% | 18.3% | 2.7% | 5.5% | 12.7% |

**That's not the jump I was hoping for.** Deckard beats the old *trees* clearly, 37.1 against 32.4% at equal strictness. But the complete detector is more than its trees: the hand rules and the batches had already filled some of the gap. With one limit for all it's 1 point more bots, which is not distinguishable from chance. With the fair limits it's kinder, but finds fewer.

And look at the old detector: **one in four real heavy posters gets called BOT!** (14 of 55, a small group, but still.) That error has existed all the time, and it remained invisible, because I never had the posts.

**So I don't switch Deckard on alone.** He's built in, tested, and waits (`DECKARD_FOLDER` isn't set, so everything runs as before). Argus is what this needs: with the posts it gets both at once, 35.1% found with 2.5% flagged, fair limits already included (section 31). If Argus passes June, both get switched on together, and then the complete detector has to beat "before" in this same table.

## 33. What do they post about? A phrase book of the titles (2026-12-28)

Argus looks at *how* somebody posts: how often, how long the titles are, which score they get. It never reads the titles! And the posts are the one place where I still find something new. So now it gets two books, made the same way as Deckard's: one of the **words of the titles** (single words and pairs) and one of the **subreddits** it posts in.

I only know the general idea from published work: TrollMagnifier used equal titles on Reddit (docs/13). A book of titles against bots I haven't found so far.

**The test** (`scripts/title_book.py`): the books learn from half A, never from the asked month. The trees learn from half B of the other months, five parts by name, so nobody is judged by trees that know the account. All six months get asked once, three runs, 3% of random accounts flagged in each group.

**What I expect, written before:** the titles bring 2 to 3 points on top of Argus, in at least 5 of 6 months. The subreddits bring more, maybe 4, but I trust them less, because a ban list has its favourite places, and those change.

(Argus for June is frozen. This would be for the version after it.)

**The result** ([output](results/title_book.txt)), banned accounts found at equal strictness, mean of three runs, every month asked by books and trees that never learned from it:

| Asked month | Argus | With titles | With subreddits | **With both** |
|---|:---:|:---:|:---:|:---:|
| July | 43.1% | 46.7% | 48.0% | **48.8%** |
| August | 52.8% | 54.4% | 54.0% | **54.7%** |
| September | 47.3% | 47.1% | 46.7% | **48.3%** |
| October | 59.7% | 64.7% | 66.4% | **68.1%** |
| November | 67.1% | 69.2% | 70.6% | **71.5%** |
| December | 71.0% | 73.1% | 74.9% | **75.8%** |
| **Mean gain** | | +2.4, 5 of 6 | +3.3, 5 of 6 | **+4.4, 6 of 6** |

**Six out of six! Argus has learned to read.** The effect exceeds my predictions in both cases (2 to 3 for the titles and 4 for the subreddits), so I'm getting better at this too. After two evenings of ideas that brought nothing, this feels great. The posts really are where the new information is.

**Limitations**

- **Subreddits are a favourite place, not a behaviour.** The ban list comes from people who report bots in certain corners of Reddit, so it carries a sampling bias. A real person who loves the same corner looks a bit guilty for it. That's why the fair limits have to stay, and why I look at the titles alone too.
- **September hardly moves** (+1.0), like always. It stays my difficult child.
- **Equal strictness in four groups,** no fair limits yet. Those come with the exam.

**It takes the June exam too.** June hasn't been read, so I freeze this version now (`scripts/argus_reads.py`): the same trees and fair limits as in section 31, plus the two books. While learning and for the limits, every month is read by books that don't know that month, just like June will be.

**The goal, fixed now:** in June at least 2 points more banned accounts than Argus without books, both with their fixed limits, 2 to 4% of the random accounts flagged, and at most 6 to 7% of heavy and over 18 posters.

**Frozen on 2026-12-28, before June was downloaded:** `argus_reads.joblib`, sha256 `0f2e27368fc3b51d7ace6e4b53c59cb7272d61f1048cac8365a64b0afba43133` ([output](results/argus_reads_frozen.txt)). With its fixed limits, on accounts its trees have not seen, it finds more than the Argus of section 31 in these months. The real answer comes in June.

## 34. Do I miss bots that weren't bots yet? (2026-12-28)

"Banned" in my data means: banned at some time between July and December 2025. An account that got reported in December also counts as a bot in July. But what if it was sold in October? Then in July a real person wrote there, Deckard says "no bot", and I count that as a miss! Such label noise would affect old accounts most, and old accounts are my biggest hole.

For September I looked at this once, with the old detector (docs/18, section 24). Now with Deckard, all six months and the age of the account (`scripts/report_delay.py`): the date of the first report to BotBouncer against the month in which I read the comments. Only half B, frozen limits.

**What I expect, written before:** accounts reported in the same month get found clearly more often than those reported three months later or more, by 10 points or more. For accounts over two years old the difference is even bigger.

**The result** ([output](results/report_delay.txt)), all six months together, found by Deckard:

| First reported | All banned | Over two years old | Under two years old |
|---|:---:|:---:|:---:|
| In the same month | 58.9% of 10,696 | **41.5%** of 1,374 | 60.5% of 4,997 |
| 1 month later | 47.1% of 5,403 | 18.0% of 1,486 | 58.6% of 2,577 |
| 2 months later | 39.2% of 3,328 | 13.9% of 1,156 | 58.3% of 1,486 |
| 3 or more months later | 30.0% of 5,819 | **9.9%** of 3,096 | 52.7% of 2,722 |

(The age is only known in four of the six months.) For young accounts the date hardly matters. For old ones it is decisive: 41.5 against 9.9%!

**Two stories fit this.** Either these old accounts were still real people and got sold later. Or they get reported late *because* they look so human. Only the same account at two different times can tell. So: accounts of half B that I have both in the month of their report and in an earlier month (`scripts/before_and_after_report.py`). **What I expect, written before:** the old ones jump, from about 15% found in the earlier month to 35% in the month of the report. The young ones hardly move. If the old ones don't jump, the second story is true.

**The same accounts, before and after** ([output](results/before_and_after_report.txt)), found by Deckard:

| | Accounts | Earlier month | Month of the report | Change, 95% interval |
|---|:---:|:---:|:---:|:---:|
| Banned, over two years old, 2 to 5 months before | 641 | 16.2% | 22.0% | +5.8 (+2.8 to +8.9) |
| Banned, under two years old, 2 to 5 months before | 778 | 56.7% | 63.1% | +6.4 (+3.3 to +9.5) |
| Banned, over two years old, 1 month before | 811 | 22.9% | 25.9% | +3.0 (+0.2 to +5.3) |
| Banned, under two years old, 1 month before | 1,640 | 62.1% | 66.1% | +4.0 (+2.1 to +5.8) |
| Random, over two years old, first and last month | 3,541 | 1.8% | 1.7% | -0.1 (-0.6 to +0.4) |

When I saw the 41.5 against 9.9% I thought I had solved the riddle of the old accounts. **The evidence favours the second story: they get reported late because they look so human.** I had expected a jump from 15 to 35%, it's 16 to 22%, and the young ones move just as much.

**Conclusions**

- **A small part does change.** Banned accounts look 3 to 6 points more like bots when their report comes, random ones don't move at all. So a few of my "misses" really weren't bots yet.
- **A blind spot of this test.** An account that slept before it was sold can't show up here, because I need its comments in both months. For those, July 2022 is the better test.
- **People and Deckard find the same accounts easy.** What gets reported at once, Deckard finds too. The late ones are hard for both.
- **September explained once more:** it has no accounts reported in the same month at all, so it only has harder ones left. That's a gap in my data and no strange kind of bot, as I had written in section 25.
- **Reporting.** The share of found bots depends a lot on *which* bots the list has. So I'll always give the number for "reported in the same month" beside it: **58.9%** with Deckard, over these months.

## 35. More than one month of an account (2026-12-28)

So far every account is judged by a single month. In real life the detector sees much more of its history. What if Deckard asks each month apart and takes the mean? A person has good and bad days, a program is always a program. No learning needed, only the scores I already have (`scripts/more_months.py`): accounts of half B with at least one earlier month, the last month alone against the mean of all months up to it, at equal strictness.

**What I expect, written before:** 3 points more, for old accounts too.

**The result** ([output](results/more_months.txt)), banned accounts found at equal strictness, 95% interval of the gain:

| Months I have of the account | Banned / random | Last month alone | Mean of all months | Highest month |
|---|:---:|:---:|:---:|:---:|
| 2 or more | 5,103 / 4,765 | 47.6% | 49.4% (-1.2 to +3.5) | 48.7% (-1.4 to +4.0) |
| 3 or more | 2,237 / 3,004 | 47.0% | 49.3% (-0.1 to +4.4) | 50.4% (+0.6 to +5.9) |
| 4 or more | 1,270 / 1,757 | 43.1% | 43.2% (-3.4 to +3.9) | 45.1% (-2.1 to +5.5) |

About 1 to 3 points, and nearly every interval touches zero. **So more history helps only a little, if at all.** Deckard says pretty much the same about an account every month. In a way that's reassuring: the score has a high test-retest reliability, and one month is enough to judge somebody. It doesn't go into the detector. (I didn't look at old accounts apart, the gain is too small for that.)

## 36. Would more months make Argus better? (2026-12-28)

Reading a month costs one to three hours and 5 GB. Is it worth reading many more? I can find out with what I have: let Argus (without the books) learn from 1, 2, 3, 4 and 5 months and ask it about a month it doesn't know (`scripts/learning_curve.py`). If the line still climbs at five months, more data helps. If it's flat, I need new ideas instead of more months.

Every month gets asked, with several choices of months to learn from, five parts by name, equal strictness.

**What I expect, written before:** it climbs from 1 to 3 months by about 3 points, and after that hardly any more, under 0.5 points per month.

**The result** ([output](results/learning_curve.txt)), banned accounts found at equal strictness, mean over the six asked months:

| Learned from | Deckard alone | 1 month | 2 months | 3 months | 4 months | 5 months |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Found | 50.6% | 54.5% | 56.3% | 56.4% | 56.8% | 56.7% |

**The learning curve is flat after two months.** I had expected three. So Argus has seen enough: more months of the same clues bring nothing, and I don't have to fill my disk with them. And one more nice thing: with only a single month to learn from, Argus already beats Deckard in all six asked months, and with five by 6 points in the mean.

- **What helps are new clues, not more data.** The titles brought 4.4 points in one evening (section 33), the last three months brought 0.4 together.
- **Scope of this result.** It's only true for the trees of Argus without the books. The vocabulary of a phrase book grows with every month, so there more data may still help. That's worth its own test before I read more months for learning.
- **More months are still needed** for two other things: as untouched exams, and for the big run over the years.

(On the way I searched for new datasets of 2026 once more. The one I found, by batrnak on GitHub, with 1,240 bots and 704 people, is the source of my "BotBouncer 2026" set, docs/13.)

## 37. The places where an account comments (2026-12-28)

The subreddits of the *posts* helped a lot (section 33). But a quarter of the banned accounts never posts, and all of them comment. So the same kind of book for the subreddits an account **comments** in (`scripts/place_book.py`), on top of the Argus that already reads titles and subreddits. The same test as in section 33: books from half A, never from the asked month, trees in five parts, six months, three runs.

**What I expect, written before:** 2 points more, in at least 5 of 6 months, and mostly for accounts without posts. My worry is the same as before: a favourite place isn't a behaviour.

**The result** ([output](results/place_book.txt)), banned accounts found at equal strictness, mean of three runs:

| Asked month | Argus that reads | With the places of the comments |
|---|:---:|:---:|
| July | 49.3% | 49.9% |
| August | 54.6% | 55.3% |
| September | 48.4% | 46.3% |
| October | 67.9% | 69.0% |
| November | 71.7% | 72.0% |
| December | 75.9% | 76.4% |
| **Mean gain** | | **+0.2, 5 of 6** |

**Not worth it, so it's out.** I had expected 2 points. Five small steps up and one bigger one down, in September. And I'm a bit relieved: judging people by where they hang out never felt fair. Where somebody *posts* is informative about bots, where somebody *comments* hardly is.

(The Argus that reads was run again from the start here and gives the same as in section 33, within half a point. Good, that means the test is reproducible.)

## 38. July 2022 opens its box (2026-12-28)

15,000 random accounts from four months before ChatGPT, plus 2025's banned accounts that were already around. The plan was fixed in section 27.

### First: does Deckard blame people who had no AI?

[Output](results/2022-07/deckard.txt), frozen limits, random accounts of half B:

| | July 2022 | July 2025 | August 2025 | September 2025 | November 2025 |
|---|:---:|:---:|:---:|:---:|:---:|
| Random accounts flagged | **1.7%** of 7,524 | 2.7% | 2.7% | 3.2% | 2.8% |

I had expected 1 to 2%, and it's 1.7%. So Deckard is gentler with 2022 than with 2025. **A first tiny hint for my second question:** the same detector finds about one point more bot-like accounts in 2025. It is no more than a hint, because Deckard learned from 2025, and people write differently now.

**The text rules passed as well** ([output](results/2022-07/hand_rules.txt)): all hand rules together flag 1.0% of the random people of 2022, my limit was 2%. With that the calendar of docs/23, section 15 has passed both halves of its exam.

### Second: the detective work. Who wrote there three years ago?

2,044 banned and 3,983 random accounts have 10 or more comments in July 2022 and in a month of 2025. "Stranger to himself" means: less alike than 97% of the random people are to themselves ([output](results/2022-07/then_and_now.txt)):

| | Accounts | Strangers to themselves | 95% interval |
|---|:---:|:---:|:---:|
| Random (3% by definition) | 3,983 | 3.0% | 2.3 to 3.8% |
| All banned | 2,044 | 6.2% | 5.1 to 7.6% |
| Banned, found by Deckard (half B) | 101 | **17.8%** | 9.9 to 25.3% |
| **Banned, missed by Deckard (half B)** | 792 | **2.4%** | 1.4 to 3.7% |

**Would the test notice another writer at all?** Its sensitivity was determined with known cases, and yes, mostly ([output](results/2022-07/then_check.txt)): two different accounts are told apart in 71.5% of the cases, a real person of 2022 followed by a bot that Deckard finds in 70.5%, and two accounts with the same favourite subreddit in 42.4%.

**And now the part that keeps me awake.** I was sure the old accounts I miss were sold ones. 10% strangers I had written down. It's 2.4%, *not more than among normal people*. **The old banned accounts that Deckard misses write in 2025 just like they did in 2022.** Nobody took them over. And in 2022, before ChatGPT, Deckard flagged only 4.5% of the banned ones.

So who are they? The most parsimonious answer: **the same people as back then.** Real humans who got banned for something else, for advertising, for spam, or by mistake. That would mean a good part of my "biggest hole" isn't a hole in the detector at all. It's in the labels!

**Limitations and alternative explanations**

- **An old bot.** "The same writer" could also be the same *bot* since 2022. But those would be old school bots, and hardly any of them got flagged back then.
- **A perfect imitation.** An operator who lets an AI imitate the old owner perfectly wouldn't be noticed. My lab says that's hard (docs/15), but not impossible.
- **Selection.** Only accounts that wrote enough in both years are in here.
- **The definition stays.** My rule still says that all accounts banned by BotBouncer count as BOT (docs/10). I don't change that quietly. But from now on it belongs beside every number for old accounts.

**The next step:** look at a small number of them by hand. No program can tell me as much as reading 30 of these accounts.

## 39. Teach with the sure ones only? (2026-12-28)

If some "bots" in my list are people (section 38), they also teach Argus something wrong. A simple cure without touching the list: teach only with banned accounts that were reported in the same month or the month next to it, because those look most like bots to everybody (section 34). Late ones stay out of the lessons, but stay in the test (`scripts/sure_ones.py`). Argus without the books, six months, five parts, three runs, 3% of random accounts flagged in each group.

**What I expect, written before:** hardly any change, within one point. Trees are good at living with a few wrong labels.

**The result** ([output](results/sure_ones.txt)), Argus without the books, 3% of random accounts flagged:

| Asked month | All banned: taught by all / by the sure ones | Reported in the same month: taught by all / by the sure ones |
|---|:---:|:---:|
| July | 43.1 / 43.2% | 69.3 / 69.9% |
| August | 52.8 / 52.4% | 73.8 / 73.6% |
| September | 47.3 / 47.1% | (hardly any, see section 34) |
| October | 59.7 / 59.9% | 67.6 / 68.3% |
| November | 67.1 / 67.4% | 78.3 / 79.2% |
| December | 71.0 / 71.2% | 77.2 / 77.6% |
| **Mean gain** | **0.0** | +0.4 |

**No change, as I expected.** The training is robust to the doubtful labels: Argus learns the same with half of them left out. That's good news after the shock of section 38. **The problem is only in the counting, not in Argus itself.**

And look at the right column: **of the bots that people noticed in the same month, Argus finds 68 to 78%.** That's a much friendlier picture than 43 to 71%. Both are true, they answer different questions. The first asks "how many obvious bots do you catch?", the second "how many of everything that ever landed on the list?".

## 40. June opens its box (2026-12-29)

The untouched month. Fingerprints of all three frozen files are the same as before. 4,892 banned and 7,392 random accounts of half B ([outputs](results/2025-06/)). June is used up now, it can't be an untouched exam a second time.

**With the limits frozen before June was read:**

| | Banned found | Random flagged | Random with 20 or more posts | Random, mostly over 18 |
|---|:---:|:---:|:---:|:---:|
| Deckard | 23.1% | 2.7% | 15.7% | 9.9% |
| Argus (`argus_six`) | 22.3% | 2.8% | 5.2% | 7.9% |
| **Argus who reads titles** (`argus_reads`) | **24.4%** | 2.9% | **5.2%** | **5.4%** |

At equal strictness: learned model of now 22.8%, Deckard 24.7%, Argus 26.7%, Argus who reads 28.0%.

**Argus without books did not pass.** He had to find more than Deckard (it's -0.8 points, 95% interval -1.6 to 0.0), and flag at most 6% of the over 18 posters (it's 7.9%). Both failed. He's fairer to busy posters, but that wasn't the goal.

**Argus who reads passed all of his goals:** at least 2 points more than Argus without books (+2.1, so only just), 2 to 4% flagged, and heavy and over 18 posters under 6 to 7%. Against Deckard it's +1.3 points (+0.4 to +2.1; `scripts/june_look.py`, this interval was made after the exam). That's much less than the +4.4 of the other six months, which were measured at equal strictness.

**Why is everything so low? In July Deckard had 37%.** My ban list starts in July. So June has no account that was reported in the same month, and those are the easy ones (section 34). By months until the first report:

| Months | Banned | Deckard | Argus who reads |
|---|:---:|:---:|:---:|
| 1 | 966 | 43.4% | 46.0% |
| 2 | 575 | 20.3% | 20.3% |
| 3 | 518 | 19.1% | 22.0% |
| 4 | 952 | 12.6% | 14.0% |
| 5 | 989 | 23.7% | 25.4% |
| 6 | 892 | 15.7% | 14.9% |

One month before the report it was 33.7 to 57.4% in the other months, so June's 43.4% is consistent with them. The gap in the list accounts for a big part, but I can't prove that it explains everything.

**What follows:** my rule said both get switched on if Argus passes. The Argus of that rule didn't, so nothing gets switched on today. The candidate is now Argus who reads, and first he has to beat "before" inside the complete detector (section 32).

## 41. Argus who reads inside the complete detector (2026-12-29)

The last hurdle before anything is switched on. The same table as in section 32, now on 1,500 banned and 1,500 random accounts of half B from June (drawn with seed 1): "before", Deckard with fair limits, Deckard with one limit, and new: **Argus who reads says BOT or not in place of the old trees.** SUSPECT stays with Deckard's looser limit. Hand rules and batches stay as they are.

**The rule, fixed before the run:** he gets switched on only if he finds more banned accounts than "before" with a 95% interval above zero (same accounts, 2,000 redraws), and doesn't flag more random accounts than "before" by over half a point.

**What I expect:** before about 24% / 3.3%, with Argus about 26% / 3%, and far fewer real heavy posters called BOT. The interval could go either way.

**The result: not switched on** ([output](results/2025-06/whole_detector.txt)).

| | Banned: BOT | Banned: SUSPECT | Random: BOT | Random: SUSPECT | Random heavy posters (62): BOT |
|---|:---:|:---:|:---:|:---:|:---:|
| Before | 23.1% | 6.9% | 3.3% | 2.9% | 22.6% |
| Deckard, fair limits | 17.9% | 13.5% | 2.2% | 5.0% | 8.1% |
| Deckard, one limit | 23.0% | 8.4% | 2.5% | 4.7% | 11.3% |
| **Argus who reads** | **24.1%** | 9.9% | **3.0%** | 4.9% | **4.8%** |

Argus minus before: +0.9 points of the banned accounts (95% interval -0.8 to +2.8), -0.3 of the random ones (-1.3 to +0.7). The first interval had to be above zero, and it isn't. My guesses were 26 and 3%, so a bit too hopeful.

It's better in every column except SUSPECT for random accounts, and for people who post a lot the difference is enormous: 3 of 62 instead of 14 of 62. But a rule is a rule, and I won't bend it after seeing the numbers.

**Interpretation:** beside the old trees the hand rules and batches fill the same gap that Argus fills, and here everything is just added up: whoever gets caught by one of them is a BOT, and every false positive adds up too. **Next idea: let Argus know what the hand rules say, and let it weigh that.** This has to be learned on the other months, and it needs a new untouched month for its exam, because June is used up.

## 42. Argus listens to the hand rules (2026-12-29)

**The plan, before any number is seen.** `scripts/ask_hand_rules.py` asks the complete detector of now ("before") about up to 4,000 banned and 4,000 random accounts of half B per month (seed 1), and keeps what it says: BOT or SUSPECT, the score, never sleeps, how alike the comments are, bursts. Argus who reads gets these five numbers beside his own judgement, and small trees learn how much to trust whom.

- **Test:** always learned from five of the six months (July to December), tested on the sixth. Compared at the same share of flagged random accounts as "before" has in that month. It counts if at least two months gain, the mean gain is above zero with its whole interval, and it beats the five numbers shuffled between the accounts.
- **June** is only a look on the side. It's been opened, so it's no exam any more.
- **A trap:** the list of batches (`data/batches.json`) was partly made from these months, so the hand rules may look better there than they are. June isn't in it. If the gain is there in the six months but not in June, I don't believe it.
- **Then** freeze it, and a new untouched month decides.

**What I expect:** 2 to 4 points more than "before" at the same strictness, and around 1 point more than Argus alone.

**On the way:** October and December were read without the account numbers (`author_fullname`), so the batch clue can't say anything in those two months. Everything else works. And the first run gave a script the name of an older one (`hand_rules.py`) and overwrote it. The tests noticed, Git had the old one, nothing was lost. The new one is `ask_hand_rules.py`.

### The result: listening brings nothing, but something else came out

Learned from five months, tested on the sixth, as many random accounts flagged as the detector of now ([output](results/argus_listens.txt)). Mean of the six months:

- **Listening to the hand rules: +0.0 points** (-0.1 to +0.2), better in 3 of 6 months. The idea failed. Their information is fully redundant, Argus knows it all already.
- **Argus alone against the whole detector of now: +17 points, in 6 of 6 months?!** I had expected 2 to 4. That's too good, so I went looking for the catch.

**The catch:** that test had one limit for everybody. So who pays for it? (`scripts/who_pays.py`, [output](results/who_pays.txt), three months, up to 4,000 banned and 4,000 random accounts each)

| | June | July | November | Real heavy posters wrongly flagged (June, July, November) |
|---|:---:|:---:|:---:|:---:|
| Detector of now | 23.9% | 35.2% | 58.3% | 21, 16, 23% |
| Argus, one limit | 31.1% | 55.3% | 77.0% | **36, 30, 41%** |
| **Argus, fair limits** | **25.6%** | **45.7%** | **66.1%** | **6, 6, 6%** |
| Argus, as strict as now in each crowd | 29.9% | 53.3% | 76.0% | 21, 16, 23% |

With one limit, Argus flags a third of the real people who post a lot. **The appropriate comparison is the fair one: +1.7, +10.5 and +7.8 points at the same share of flagged people,** and with far fewer heavy posters among them.

**Still not proven.** The limits were set on the tested month itself, and July and November helped with choosing Argus's design, so neither is independent. June, the only month Argus had never met, has the smallest gain. With the truly frozen limits, on the same accounts, it's 23.4% / 3.0% against 23.9% / 3.2% now. So there Argus finds nothing more.

**Interpretation:** in section 41 I gave Argus a seat beside the hand rules, and their false positives were added up. For modern accounts with 10 or more comments Argus may be better off **alone**. The hand rules stay for what they're great at: old bots (docs/15, section 21), and accounts Argus can't judge. To be checked first: which bots would be lost, and then a frozen exam on a new month.

### Alone or beside? June again, with the frozen Argus

Up to 4,000 banned and 4,000 random accounts ([output](results/2025-06/argus_alone_or_beside.txt)). A look afterwards, no exam:

| | Banned | Random | How much more often banned | Heavy posters wrongly flagged |
|---|:---:|:---:|:---:|:---:|
| Detector of now | 23.9% | 3.2% | 7.5x | 21% |
| Argus alone | 23.4% | 3.0% | 7.8x | **5%** |
| **Both say BOT** | 16.8% | **0.9%** | **19.2x** | 5% |
| At least one says BOT | 30.6% | 5.3% | 5.8x | 22% |
| Only the detector of now | 7.1% | 2.3% | 3.1x | 17% |
| Only Argus | 6.7% | 2.1% | 3.1x | 1% |

Argus alone minus now: -0.5 points of the banned accounts (-1.6 to +0.7), -0.2 of the random ones (-0.8 to +0.5). **So in June Argus is statistically on a par with everything else together, and only a quarter as many real heavy posters get flagged. But it doesn't find more.**

**The nice find is the third line.** When both agree, only 0.9 of 100 random people are hit, and an account is 19 times as often from the ban list. That fits perfectly to what I want: not accuse, but quantify how sure it is. Both: "almost surely". Only one of them: "maybe".

---

<sub>← [Can Another AI Spot the Bots Just by Reading?](21_Can_an_AI_Spot_the_Bots.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [What Others Already Published, and What It's Worth Here](23_Data_From_Others.md) →</sub>
