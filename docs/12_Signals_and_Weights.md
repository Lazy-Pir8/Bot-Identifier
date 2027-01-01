# Signals and Weights

<samp>what gives a bot away</samp>

What gives a bot away? Like does it never sleep, does it say the same thing again and again, does it never answer anybody. This page goes through every sign one by one, and for each one the question is the same: does it really work, or does it only sound good? Some that sounded really good were totally useless.

Started 2026-12-23. It's one of the longest pages, because every version of every rule is in it, also the sleep limit that I changed three times in one day. Claude Code tested something and showed me the numbers, I decided, and it went into the code. In the code so far: the "never sleeps" rule, the sleep gradient, the burst gradient (section 5) and everything marked as such below. The weights of the four layers haven't changed. The definition of a bot is in [docs/10](10_Definition_and_Dead_Internet_Plan.md).

> **Abstract.** Each candidate signal is evaluated in isolation by its area under the ROC curve (AUC) before it is admitted to the detector. On the 2014 benchmark, repeated templates (0.86) and the absence of a daily rest period (0.76) are informative, whereas political focus (0.51) is not, and short generic comments (0.12) point in the opposite direction: they are more typical of people. All revisions of every rule, and the decisions behind them, are documented.

<details>
<summary><b>Contents</b></summary>

- [1. The principles](#1-the-principles)
- [2. How well each old signal works alone](#2-how-well-each-old-signal-works-alone)
- [3. Signal: repeated comments](#3-signal-repeated-comments)
- [4. Erased comments](#4-erased-comments)
- [5. Signal: never sleeps](#5-signal-never-sleeps)
- [6. Four hidden bots](#6-four-hidden-bots)
- [7. Signal: comments that follow a template](#7-signal-comments-that-follow-a-template)
- [8. Wait, how can anybody even know who is a bot?](#8-wait-how-can-anybody-even-know-who-is-a-bot)
- [9. Labels made by other people](#9-labels-made-by-other-people)
- [10. How each rule changed](#10-how-each-rule-changed)
- [11. The questions, and what I decided](#11-the-questions-and-what-i-decided)

</details>

---

## 1. The principles

1. **Two ways to be BOT, and either is enough.** The account's own behaviour is automated, or it works together with other accounts as one will.
2. **Working together needs repeated signs.** Shared opinion alone never counts.
3. **Writing style adds to the score but never decides alone.**
4. **Variety can lower the automated score, never the working-together score.**
5. **The label is about now.** Recent behaviour is scored separately from old history.
6. **Too little data gives UNKNOWN.**
7. **Defensive for now.** BOT needs strong evidence. Bots found must still be reported next to people wrongly flagged, because calling everyone HUMAN would also flag no people. (I went back and forth on this one. Later I loosened it: a few people wrongly flagged are OK if it catches many more bots.)

---

## 2. How well each old signal works alone

Measured on the `dev` half: 49 automated bots and 105 humans (`python scripts/signal_strength.py`). AUC is the chance that a random bot scores higher than a random human. 0.5 is useless and 1.0 is perfect.

| Signal | AUC | Reading |
|---|:---:|---|
| Final score, all combined | 1.00 (rounded) | Ranks these easy bots almost perfectly |
| Username looks like a bot | 0.87 | Inflated: the bot lists were partly built from names |
| Repeated templates | 0.86 | Strong, and independent of the name |
| Active around the clock | 0.77 | Useful, but humans score 0.41 on average, so it is noisy |
| No daily rest gap | 0.76 | Useful, and humans score low (0.05) |
| One subreddit only | 0.70 | Moderate |
| Links to the same sites | 0.67 | Moderate |
| Even readability | 0.66 | Moderate |
| Bursts of posting | 0.59 | Weak |
| Subreddit hopping | 0.53 to 0.54 | Almost nothing |
| Political subreddit focus | 0.51 | Nothing |
| Even gaps between posts | 0.50 | Never fired. Many bots answer people, so their timing follows people |
| Karma farming subreddits | 0.50 | Never fired |
| AI-like tone | 0.50 | Never fired. Expected in 2014 |
| Bot phrase list | 0.44 | Slightly the wrong way |
| Short generic comments | 0.12 | **Clearly the wrong way.** People write short comments more often than bots |

**Not testable here:** account age, karma, dormancy and most network signals. Their data is missing or needs other accounts, so a 0.50 there means no information, not a bad signal.

**Limitations**

- **Scope.** Easy, automated bots from 2014 only. Nothing here applies to directed accounts or language-model bots.
- **Sample size.** Only 49 bots, so small differences between signals mean little.
- **No independence.** These are the same accounts used for tuning. The final test needs new ones.

---

## 3. Signal: repeated comments

**Hard rule (my decision, 2026-12-24):** an account that posts the same comment everywhere, over a long time, is BOT. A human can type messages too, but there's no way every single one is literally identical for that long. Claude had proposed SUSPECT for short identical comments, but if I mark that as suspect, I'm not giving answers. Some hard rules are needed, and this is one of them.

**Test:** all 12,227,698 comments from 1 to 11 June 2014 with a known author (`python scripts/identical_comments.py`). Identical means the same text, ignoring capitals and spacing.

| Rule | Accounts caught | Of these, only say "added" |
|---|:---:|:---:|
| 20+ comments, 90% identical, any length of time | 51 | 9 |
| 20+ comments, 90% identical, on 5+ days | 27 | 0 |
| **20+ comments, 90% identical, on 7+ days** | **23** | **0** |
| 10+ comments, 90% identical, on 7+ days | 31 | 2 |
| 10+ comments, 80% identical, any length of time | 243 | 84 |

**Review of the 23:** 17 bots, 5 people who had erased their comments, 1 unclear (`data/review_identical_rule.csv`).

- **Duration is the decisive parameter.** People trading in game subreddits type "added" many times, but over a few days.
- **Erased comments are the trap.** Some people overwrite old comments with ".", "[deleted]" or a joke, so the archive shows the same text every time. The replies they received answer real statements on many topics, which demonstrates that the original text was different.
- **How to avoid it:** erased comments are ignored (question 11, section 4). The archive copy used here has no field saying a comment was edited.

**Limitations**

- **One reviewer,** who also saw the names and the text, so the labels are not blind.
- **Post hoc limits.** The numbers 20, 90% and 7 were chosen after seeing this data. They need a test on another month.
- **Observation window.** It covers 11 days, so "a long time" couldn't be tested beyond that.
- **Low coverage.** The rule is narrow. It catches 7 of the 96 benchmark bots, so other signals must find the rest.

### In the detector

**Decision (2026-12-24):** same comment everywhere for a long time is BOT, but only when it's an actual comment. If the text is just what's shown after a comment was deleted, leave it, don't count it.

- **Rule:** 20 or more comments, at least 90% the same text, on 7 or more different days. Gives BOT with a score of at least 0.90.
- **Erased comments are left out first.** This covers "[deleted]", "[removed]", ".", "I posted nothing...", "This comment has been overwritten ..." and similar. The *whole* comment must be such a text, except for the known messages of erase tools. So a bot that writes "This comment was automatically removed for violating the rules" still counts.
- **The "edited" mark is used where a source gives it.** Erase tools edit the comments first. If more than half of the repeated comments were edited, the rule doesn't apply. The collectors now keep this mark. The archive copy doesn't have it, so this part is only tested on made-up data.
- **Erased comments are now ignored by every text signal,** not only here. An account with fewer than 5 comments left is UNKNOWN.

**Test on all 12,227,698 comments** (`python scripts/identical_comments.py measure FOLDER`):

| | Bots, of 17 | People who erased, of 5 | Unclear, of 1 |
|---|:---:|:---:|:---:|
| Rule without protection | 17 | 5 | 1 |
| **Rule in the detector** | **17** | **1** | 1 |

- The one person left replaced every comment with "I like turtles." Legend. No list of texts can catch that. The edited mark or the replies they received would.
- Judging erased accounts by the replies they received is decided (question 11), but not in the code yet. It needs whole threads.

**Proposed for near-identical longer text, not yet confirmed:** ignore quotes, commands to other bots and very short comments, then use the share of comments that follow one template.

---

## 4. Erased comments

It's kinda strange, people deleting their old comments. Why would anybody do that? To erase their identity, to become a totally unknown Reddit user? I wanted this in the record, because who knows, watching this behaviour might bring me closer to the goal.

**My rule (2026-12-24):** only the comments that are left count. If many are erased, look at who the account replied to and who replied to it, and judge whether the missing comments were something a person or a bot would write. The exact text isn't needed. (Claude had proposed UNKNOWN whenever too little text is left.)

**Test of the idea:** can other people's replies alone show what an account is? Dev half of the benchmark, 49 bots and 105 humans (`python scripts/context_only.py`).

| Using only the conversation around the account | Bots (median) | Humans (median) | 5 people who erased (median) |
|---|:---:|:---:|:---:|
| Replies received per comment | 0.05 | 0.55 | 0.46 |
| Length of the replies, in characters | 39 | 94 | 90 |
| Share of replies that say "bot" | 17% | 0% | 0% |

- **Discrimination.** At least 5% of replies say "bot": 25 of 30 bots, 3 of 104 humans, 0 of 5 people who erased. Only accounts with 5 or more replies are counted, which leaves out 19 of the 49 bots.
- **The idea works for open bots!** The five people who erased look like people.
- **It fails for bots that hide.** The four in section 6 received 957 replies, and 4 of them say "bot". People believed them. So human-looking replies must not clear an account by themselves.
- **A confound:** many of these bots have "bot" in their name, which makes people say it.

### Why people erase, and when

| Finding | Source |
|---|---|
| Reasons given by 156 people, on social media in general: no longer relevant 64%, fixing mistakes 49%, too little attention 29%, cleaning up for a new relationship 23%, for a new job 23%, controversy or harassment 8%, embarrassing 6% | [Minaei et al.](https://arxiv.org/abs/2008.11317) |
| When, same study: 24% of deletions within two minutes, 35% after a week | Same |
| Reddit, three advice subreddits: about half of posts are deleted by their authors, most within the first day and week. Reasons from 30 interviews: keeping it off their profile, problem solved, unhelpful or aggressive replies, no longer relevant | [Reagle 2023](https://doi.org/10.5210/fm.v28i6.13193), from a search summary |
| Tools exist to overwrite a whole history at once, with any text. They edit first and then delete | [Power Delete Suite](https://github.com/j0be/PowerDeleteSuite) |
| Many users erased their histories during the June 2023 protest over API prices. Some said Reddit restored them | Forum posts only, not confirmed |
| Bad actors delete too. On Twitter some accounts deleted in bulk to post over 26,000 tweets a day and avoid limits | [Torres-Lugo et al. 2022](https://arxiv.org/abs/2203.13893) |

So erasing is no evidence of a bot by itself: ordinary people do it often. My guess, hiding one's identity, is one of the real reasons, but in the survey it is not the most common one.

**To study when newer data arrives:** how often people and bots erase, how soon after posting, all at once or a little at a time, and what sets it off. Arctic Shift files from November 2023 on check every comment again after 36 hours and mark `is_edited` and `was_deleted_later`. Erasing after those 36 hours won't show.

---

## 5. Signal: never sleeps

Everybody has to sleep. Bots don't. It's the most intuitive signal of all, so the only open parameter is: how long is too long?

**Test:** the longest stretch without a single 5-hour pause, for all 138,553 accounts with 20 or more comments (`python scripts/never_sleeps.py`).

| Stretch without a 5-hour pause | Benchmark bots (dev) | Benchmark humans (dev) | All accounts |
|---|:---:|:---:|:---:|
| 24 hours or more | 33 of 49 | 0 of 105 | 872 |
| 48 hours or more | 26 of 49 | 0 of 105 | 102 |
| **72 hours or more** | **24 of 49** | **0 of 105** | **74** |
| 96 hours or more | 21 of 49 | 0 of 105 | 63 |

The human median is 8 hours and the longest is 21.

**Review of the 74:** 39 are benchmark bots. Of the other 35, 30 are bots, 2 look like people and 3 are unclear (`data/review_never_sleeps.csv`).

- **24 hours is too short.** Hundreds of accounts reach it, most of them unreviewed, and people do stay up for a day.
- **The two who look like people** went 93 and 86 hours. They may sleep under 5 hours, share the account, or be automated.
- **Quiet bots are missed:** a bot that rarely posts leaves long pauses.
- **Limitation.** The limits were chosen on this data, by one reviewer who saw the names.

**Hard rule (2026-12-24):** 72 hours without a 5-hour pause is definitely a BOT. 24 hours is not a hard rule, just so no person gets called a bot for one crazy night.

**Is 48 hours enough?** That was my first thought, so all 102 accounts that reach 48 hours were reviewed (`python scripts/hard_rules.py`).

| Rule | Accounts | Bots | Look like people | Unclear |
|---|:---:|:---:|:---:|:---:|
| 48 hours without a 5-hour pause | 102 | 84 | **15** | 3 |
| 72 hours without a 5-hour pause | 74 | 69 | 2 | 3 |
| 48 hours without a 4-hour pause | 72 | 67 | 2 | 3 |
| **48 hours without a 3-hour pause** | **57** | **56** | **0** | **1** |
| 72 hours / 5-hour pause, or 48 hours / 3-hour pause | 76 | 71 | 2 | 3 |

- Some people sleep a little under 5 hours for two nights, and that alone reaches 48 hours.
- The benchmark humans didn't show this: none of the 209 reached 48 hours. Only the full population did.
- The 48-hour, 3-hour version was accepted (question 13), and then replaced by the best fit below.

**Are the hard rules sufficient alone?** No. The identical-comment rule and the last row of the table together find 45 of 96 benchmark bots (25 of 49 dev, 20 of 47 test) and flag 0 of 209 humans. They miss 51 bots, so weighted signals are still needed for the rest.

### Best fit

I wanted the best fit, not a guess: shorter and longer breaks, more and fewer hours, whatever works best and still flags nobody wrongly (question 13). So an exhaustive search was run over all combinations of 11 break lengths, from 1 to 8 hours, on 138,553 accounts (`python scripts/fit_sleep_rule.py`). Another 154 accounts near the limits were labelled blind, with **names and hours hidden** (`data/review_sleep_blind.csv`): 146 look like people, 7 are bots, 1 is unclear. That gives 141 known bots.

| Break | Longest any likely person lasted | Bots above that |
|---|:---:|:---:|
| 1 hour | 35 hours | 22 |
| 2 hours | 35 hours | 47 |
| 2.5 hours | 38 hours | 57 |
| **3 hours** | **45 hours** | **59** |
| 4 hours | 68 hours | 55 |
| **5 hours** | **93 hours** | **62** |
| 6 hours or more | the whole window | 0 |

**Hard rule in force** (raised for a few hours on 2026-12-24, then restored, see "Full month" below): BOT if active for **48 hours without a 3-hour break, or 96 hours without a 5-hour break**.

| Rule | Bots found, of 141 | Likely people | Unclear |
|---|:---:|:---:|:---:|
| 72 hours / 5-hour break (before) | 69 | 2 | 3 |
| 48 hours / 3-hour break | 56 | 0 | 1 |
| **Both parts of the new rule** | **68** | **0** | **1** |

- **Under 36 hours is never safe,** whatever the break. Someone kept going for 35 hours without even a 1-hour break.
- **72 hours became 96** for the 5-hour break, because two likely people reached 86 and 93 hours.
- **Validation on unused accounts:** limits chosen on a random half were tested on the other half, 200 times. With no safety margin, the 3-hour break flagged 0.58 likely people on average. With 15% added it flagged none. For the 5-hour break it was 0.87, and 0.46 with 15% added.
- **So the margins are thin.** Both limits sit only 3 hours above the longest likely person. On a bigger dataset someone will probably pass them, the 96-hour one first. Fit them again on newer data.
- **Label quality.** "Likely person" is one reviewer's judgement from five comments. The account that reached 45 and 93 hours never took a 6-hour break in ten days, so it may be a bot or a shared account.

### Full month: raise the limits or not?

The rule was first accepted on the condition that it flags no people. So it was repeated on **all of June 2014**, 360,432 accounts with 20 or more comments (`python scripts/sleep_full_month.py`):

| Rule | Bots | Likely people | Unclear or not reviewed |
|---|:---:|:---:|:---:|
| 36 hours / 3-hour break, or 72 hours / 5-hour break | 87 | 12 | 16 |
| 42 hours / 3-hour break, or 84 hours / 5-hour break | 82 | 5 | 11 |
| 48 hours / 3-hour break, or 84 hours / 5-hour break | 81 | 3 | 6 |
| **48 hours / 3-hour break, or 96 hours / 5-hour break (in force)** | **77** | **1** | **3** |
| 60 hours / 3-hour break, or 144 hours / 5-hour break | 67 | 1 | 0 |
| 66 hours / 3-hour break, or 192 hours / 5-hour break | 58 | 0 | 0 |

- The person wrote about 1,490 comments in 188 hours, on topic and nearly all different, with several pauses of 4 to 5 hours. 45 of them were read, and it still looks like a person, or several people sharing one account.
- First the limits were raised to 66 and 192 hours, so that no person is flagged.
- **Then I asked: isn't that skipping a lot of bots?** I don't care if it flags a few humans if that catches a whole lot more bots. So the limits went **back to 48 and 96** the same day: 19 more bots for 1 person.
- Going lower is a bad trade: 48 and 84 hours gains 4 bots for 2 more people, and 36 and 72 gains 10 for 11.
- Of the 19 bots the higher limits skipped, other signals still caught 17. Two were called HUMAN.

### Signal below the hard rule

Longest time without a 3-hour break, for accounts the hard rule doesn't catch:

| Hours | Bots | Likely people | Suggested strength |
|---|:---:|:---:|---|
| 36 to 48 | 6 | 5 | Strong |
| 30 to 36 | 4 | 12 | Medium |
| 24 to 30 | 4 | 33 | Weak |

It never decides alone. Its weight is set together with the others.

### In the detector

- The hard rule is in `src/features/temporal_analyzer.py` and gives BOT with a score of at least 0.90. The signal was added later the same day, see "Replacing the old round-the-clock signal" below.
- **It needs long histories.** A busy bot writes 100 comments in a few hours.

| Newest comments read | Bots the rule finds, of 141 |
|---|:---:|
| 100 (the old limit) | 4 |
| 250 | 46 |
| 500 | 59 |
| 1,000 | 65 |
| All | 68 |

**No limit (2026-12-24):** keeping only the newest 100 comments has no benefit. A thousand give a much better picture. So the detector now reads every comment a source offers, page by page. It stops asking after 20 seconds per source and keeps what arrived.

**The older signals still see only the newest 100.** They count events, so on long histories they fire on ordinary busy people. Test with names hidden:

| | 100 comments | Everything, for all signals | Everything for the sleep rule, 100 for the rest (in use) |
|---|:---:|:---:|:---:|
| Benchmark bots called BOT, of 96 | 59 | 70 | 70 |
| Benchmark humans called SUSPECT, of 209 | 6 | 11 | 6 |
| Busy likely people called SUSPECT, of 161 | 38 | **119** | 39 |

- The cause is the old "active around the clock" signal. It counts which hours of the day were ever used, and over many days a person covers most of them. It fired on 152 of the 161 instead of 64.
- No person in these groups was called BOT in any version.
- The middle column was measured with at most 5,000 comments per account.
- The old signal has since been replaced, see below.

**Benchmark with full histories:** 87 of 96 bots (84 before) and 2 of 209 people wrong, unchanged. With names hidden: 70 of 94 bots (58 before) and 0 of 209 people. The rule was fitted on accounts that include these, so expect less on new data.

### Burst: many comments in a short time

**My idea (2026-12-24):** measure comments *per time*, over the whole history. 1,000 comments in a month isn't an issue. In a day, it might be. So no fixed limit but a gradient.

**Second thought, same day:** 1,000 comments in a week shouldn't be a big deal either, people do comment that much. 0.8 is way too high for that. Find a better level.

**Formula in use**

- A very busy person writes up to **N(h) = 70 × h^0.43** comments within h hours. This fits the level that 99.9% of 138,553 accounts stay under: 12 in a minute, 70 in an hour, 275 in a day, 634 in a week.
- **Score = log(count / N) / log(11)**, kept between 0 and 1. The score is 1 above the fastest likely person found, who reached 10.8 times N.

| 1,000 comments within | First formula | **In use** |
|---|:---:|:---:|
| A month | 0 | **0** |
| A week | 0.8 | **0.19** |
| A day | 1 | **0.54** |

**There is no best limit.** At 3 times N or more there are 9 bots and 15 likely people. Above 10.8 times N one bot remains. The two distributions overlap at every speed, so the burst stays a small signal.

**First formula (replaced)**

- A busy person writes up to **N(h) = 30 × h^0.4** comments within h hours. This fits the level that 99% of 138,553 accounts stay under.
- For windows of 1, 5 and 15 minutes, 1, 6 and 24 hours, 3 and 7 days: take the account's highest count, and compare it with N(h).
- **Score = log(count / N) / log(6)**, kept between 0 and 1. The highest window counts.

| Window | 99% of accounts stay under | N(h) | Score is 1 from |
|---|:---:|:---:|:---:|
| 1 minute | 4 | 6 | 35 |
| 5 minutes | 8 | 11 | 67 |
| 1 hour | 30 | 30 | 180 |
| 1 day | 92 | 107 | 642 |
| 7 days | 250 | 233 | 1,397 |

With this first formula, 1,000 comments spread over a month score 0, over a week about 0.8, and in one day 1.

**Bursts are weak evidence.** Contrary to what one would think, the fastest accounts are mostly people (`python scripts/fast_posters.py`). 78 fast accounts were labelled with names hidden: 70 look like people, 5 are bots, 3 are unclear (`data/review_fast_posters.csv`).

| Burst score | Accounts | Bots | Likely people | Unclear | Not reviewed |
|---|:---:|:---:|:---:|:---:|:---:|
| 0.8 or more | 89 | 22 | 39 | 3 | 25 |
| 1.0 | 45 | 11 | 27 | 2 | 5 |

- The fast people paste long guides, count numbers together in r/counting, write roleplay or tip coins.
- Typing speed doesn't solve it. Of 67 accounts with over 300 characters a minute for an hour, 50 look like people, because they paste text.
- So the burst keeps its small weight, and can no longer decide a verdict alone. The old code let it.

### Replacing the old round-the-clock signal

The old signal counted which hours of the day were ever used. The new one is the longest time without a 3-hour break: 0 at 24 hours, 1 at 48 hours. Names hidden, full histories:

| | Old signal, burst can decide | Old signal, weak burst | **New signal, weak burst (in use)** |
|---|:---:|:---:|:---:|
| Benchmark bots called BOT, of 95 | 69 | 69 | 69 |
| Benchmark people called SUSPECT, of 209 | 6 | 6 | **0** |
| Busy likely people called SUSPECT, of 161 | 57 | 36 | **0** |
| Fast likely people called SUSPECT or BOT, of 70 | 19 | 6 | 4 |

- `AutoModerator` was left out for speed.
- **Cost:** 15 benchmark bots that were SUSPECT are now HUMAN.
- The 4 people still called BOT repeat the same words ("Heh", "to the moon") or removal messages. The template check decides alone there, against the decision in section 7. It is rebuilt next.

**Benchmark after this step**

| | Names visible, before | Names visible, now | Names hidden, now |
|---|:---:|:---:|:---:|
| Bots called BOT | 87 of 96 | **75 of 96** | 70 of 94 |
| People called BOT | 2 of 209 | **0 of 209** | 0 of 209 |

With names visible, 12 bots were lost. 15 of the 21 missed bots have a bot-like name. The rule "bot-like name plus some odd timing" had been met by almost everyone, because the old timing signal was noisy, so in effect the name alone was deciding. What a name should count for was question 15.

**After decision 15 (names count little) and the second burst formula:** 74 of 96 bots with names visible, 70 of 94 with names hidden, and 0 of 209 people in both. Names can never be enough. People are creative, and somebody hiding a bot would never give it a bot name.

---

## 6. Four hidden bots

This gave me goosebumps. Found while reviewing section 5: `poslime`, `neutlime`, `neglime` and `PM_ME_YOUR_COCK_` (`python scripts/hidden_bots.py`).

- **They look human.** Casual, varied comments in 132 to 386 subreddits, with 957 replies from others.
- **They never sleep.** Each commented for 120 to 242 hours without a 5-hour pause.
- **They share a hidden trace.** 86% to 90% of their comments contain an invisible character (U+FEFF). Only 771 accounts in the whole window used it at all.
- **They share text.** Pairs of them posted up to 14 identical comments longer than 25 characters.
- **The detector gives all four SUSPECT at 0.41** from their newest 100 comments, just over the 0.40 line. With 1,000 comments, the new sleep rule makes them BOT.

Several comments talk about a video ("I've watched this video so many times now"), so they were probably copied from YouTube. That's a guess, not checked.

**Why this matters:** these are the first bots in the study that pass as people. In 2014! They also demonstrate that the "human" group may contain hidden bots.

---

## 7. Signal: comments that follow a template

**Decision (2026-12-24):** a signal, not a hard rule, because people reuse sentences too. Posting the *same* comment everywhere for a long time stays a hard rule (section 3).

**Moderators are HUMAN.** A person who pastes removal messages is easy to recognise by what they write elsewhere, where they're just a normal user doing their thing.

**Test:** 92 accounts paste removal messages in at least 30% of their comments. 12 were already labelled bots (`python scripts/moderators.py`).

| At least 5 different comments... | 80 other accounts | 12 known bots |
|---|:---:|:---:|
| in subreddits where they remove nothing (my guess) | 49 | 2 |
| that are not removal messages, in any subreddit | **77** | 3 |

- **The idea works.** Counting ordinary comments in the moderator's own subreddit too finds more of them, because many moderators talk there as well.
- **It isn't proof.** `AutoModerator` passes because it posts many kinds of message. One other account passes because it has a few human-sounding comments among 1,704 removals, and it never sleeps.
- **It must not cancel a hard rule.** The hidden bots in section 6 also write varied comments everywhere.
- **Limitation.** The 80 were not checked one by one. The samples shown look like people.

**Use:** varied ordinary comments lower the template signal. They don't lower the sleep rule.

---

## 8. Wait, how can anybody even know who is a bot?

I asked this right in the middle of everything, because it's the question the whole study stands on. The answer: no ground truth exists. Reddit doesn't say which accounts are bots, so every "bot" or "likely person" here is a judgement by the reviewer (Claude), from reading comments.

| Points to a bot | Points to a person |
|---|---|
| It says it is a bot, and behaves like one | Answers what the other person actually said |
| The same message with only a name or link changed | Personal stories, moods, jokes that fit the moment |
| Reacts to a trigger word everywhere | Changes subject and style, makes and corrects mistakes |

| Group | How it was labelled | How sure |
|---|---|---|
| 96 benchmark bots | From public bot lists, then their comments read | High |
| 209 benchmark humans | Random accounts, checked for signs of a bot | Good, but a hidden bot could be among them |
| 102 accounts in the sleep test | Five comments each, names and hours visible | Medium |
| 154 more accounts | Five comments each, names and hours hidden | Medium |
| 78 fast accounts | Five comments each, names hidden | Medium |
| 7 accounts that set the sleep limits | Read again, nine comments each with the comment they answered. All still look like people | Higher |

**Consequences for validity**

- **A bot that writes like a person would be labelled a person.** The four hidden bots looked human until their timing was checked.
- So "0 likely people flagged" means none that *look* like people. It doesn't prove that no person was flagged, or that everyone else is human.
- **My decision, 2026-12-24:** I'll assume Claude's labels are right for now, because without that nothing moves forward. The reviewer is **Claude Opus 5.6**, and the paper must name it.
- **The paper can't just state that the model is good enough.** It has to show it, by having a person label a sample and reporting the agreement. This can wait until the signals and weights are done.
- Errors are possible, and no amount of care rules them out.
- Only one reviewer has labelled. A second person should label a sample without seeing the first answers, and the agreement should be reported.

---

## 9. Labels made by other people

**My idea (2026-12-24):** there are already lists of bots and people out there, and their comments are in the data. So put both together, and study accounts where somebody else already decided. That takes away most of the dependence on Claude's labels.

### Sources

| Group | Who made the label | Accounts with 20+ comments |
|---|---|:---:|
| Listed bots, June 2014 | Public bot lists (`data/bot_candidates.csv`) | 112: 89 in the benchmark, 23 new |
| Experts, June 2014 | Moderators of r/askscience and r/AskHistorians, who approve each expert tag | 120 |
| Bots, Palmer dataset | A public bot list, comments collected by that author. Newest comments from 2010 to 2020 | 315 |
| People, Palmer dataset | The author read their posts. Mostly 2020 | 110, of which 109 could be tested |

- **Separation in time.** The June test uses only days **after** the 11-day window on which the rules were fitted.
- **Overlap.** Some bots are in both datasets and in the benchmark, so the bot groups are not independent.
- **Selection.** Experts and well-known users aren't typical people. Moderators and heavy posters are harder, see below.

### Detector results

| Group | Names visible, called BOT | Names hidden, called BOT |
|---|:---:|:---:|
| Experts | **0 of 120** (at most 3.1%) | **0 of 120** |
| Palmer people | **0 of 109** (at most 3.4%) | **0 of 109** |
| Listed bots in the benchmark, new days | 69 of 89 (77.5%) | 63 of 89 (70.8%) |
| Listed bots, new | 13 of 23 (56.5%) | 9 of 23 (39.1%) |
| Palmer bots | 194 of 315 (61.6%) | 160 of 315 (50.8%) |
| Palmer bots that are not in the benchmark | 132 of 222 (59.5%) | 109 of 222 (49.1%) |

- **No person was even SUSPECT.** The detector is safe, but its sensitivity is low.
- **The benchmark was too kind.** It gave 77%. On bots that aren't in it, the detector finds 57% (June) and 60% (Palmer) with names visible, and 39% and 49% with names hidden.
- **Scripts:** `python scripts/outside_labels.py`, `python scripts/palmer_test.py`

### The lists contain mistakes

- **New June bots:** 10 were missed. Five of them write like ordinary people and have "bot" in their name. A sixth is unclear.
- **Palmer bots:** 121 were missed. A random 40 were read: 32 bots, 3 ordinary people, 5 unclear.
- **Conclusion.** A list is good evidence, but it contains label noise. The labels are in `data/review_listed_bots.csv`.

### Which behaviour separates them

AUC is the chance that a random bot scores higher than a random person: 1 is perfect, 0.5 is useless. "Beyond" is the share of bots above every person in that dataset.

| Behaviour, newest 100 comments | AUC June | Beyond | AUC Palmer | Beyond |
|---|:---:|:---:|:---:|:---:|
| **Comments resemble each other** | **0.985** | **89%** | **0.938** | **68%** |
| Few different words | 0.961 | 79% | 0.901 | 58% |
| Similar length | 0.912 | 76% | 0.867 | 59% |
| Same opening words | 0.878 | 65% | 0.875 | 57% |
| Has a link | 0.836 | 78% | 0.799 | 58% |
| Same layout | 0.792 | 49% | 0.596 | 24% |
| Longest time without a 3-hour break (whole history) | 0.782 | 50% | 0.592 | 17% |
| Few subreddits | 0.754 | 0% | 0.634 | 25% |
| Burst (whole history) | 0.632 | 26% | 0.525 | 5% |

- **Resemblance** is measured by compression, which is such a clever trick: how much smaller do 50 comments become when they are packed together instead of one by one? Copied parts shrink, new thoughts don't. The typical bot scores 0.83 and the typical person 0.33 to 0.39.
- Six listed accounts that read like people or are unclear were left out of the June bots. No Palmer account was left out.
- `python scripts/known_behaviour.py`

### Resemblance on harder accounts

Claude's labels, which include moderators, fast posters and people who rarely sleep. All of June, 64 bots and 231 likely people:

| Resemblance at least | Bots | Likely people |
|---|:---:|:---:|
| 0.55 | 56 | 13 |
| 0.65 | 51 | 5 |
| 0.70 | 50 | 3 |
| 0.80 | 40 | 3 |

- **Who scores high without being a bot?** The three people at 0.80 or more repeat one word or phrase, or paste tip messages. The next ones count in r/counting or paste moderation notes.
- **Conclusion.** Resemblance is a strong signal, but not a hard rule alone. (At that point it was **not in the code yet**, see below.)
- **Limitation.** The limits above were looked at on the same accounts, so the final one must be confirmed on newer data.

---

### Two modern datasets, and the biggest gap in the detector

The same test on accounts from after ChatGPT (sources in [docs/13](13_Datasets_and_References.md)). Resemblance in accounts with 20 or more comments:

| Set | Bots at 0.65 or more | People at 0.65 or more |
|---|:---:|:---:|
| June 2014 | 85 of 106 | 0 of 120 |
| Palmer 2020 | 226 of 315 | 1 of 110 |
| BotSim-24, simulated | **0 of 426** | 2 of 600 |
| BotBouncer 2026 | **0 of 202** | 1 of 290 |

- **Resemblance finds simple bots and misses modern ones.** Modern bots write every comment new, and their distribution coincides with that of people (0.38 and 0.39, people 0.36 and 0.37). This is where it got real: old bots are a solved game, modern ones aren't.
- **It's still safe:** 4 of 1,120 people. One of them is `PoliticsModeratorBot`, a bot that BotSim-24 lists as a person.

### Resemblance in the detector

**Decision (2026-12-24):** a strong signal with real weight, but never enough alone. I want many signals, old ones reformed and new ones added, just to get better and better.

- It replaces the old template check, which compared only neighbouring comments and decided alone.
- **Score:** 0 at a resemblance of 0.50, 1 at 0.80. Uses the newest 50 comments, needs 10, and skips erased ones.
- **Weight:** a full score gives 0.90 in the text layer.
- **BOT needs 0.65 or more and one second sign:** links in at least 80% of comments, comments of nearly the same length (spread 0.45 or less), or 30 hours or more without a 3-hour break. Without one, the account is SUSPECT.
- Fast posting was tried as a second sign and removed. It wrongly made people BOT who count in r/counting or paste a phrase.

**Results at that point**, with the 66 and 192 hour limits and without even length (names visible / hidden):

| Set | Bots called BOT, before | Now | People called BOT, now |
|---|---|:---:|:---:|
| The 2014 benchmark | 74 of 96 / 70 of 94 | **80 of 96** / 73 of 94 | 0 of 209 |
| June 2014, listed bots and experts | 82 / 72 of 106 | **88** / 77 of 106 | 0 of 120 |
| Palmer 2020 | 194 / 160 of 315 | **203** / 178 of 315 | 0 of 109 |
| BotSim-24 | not measured | **0 of 426** | 1 of 600, which is `PoliticsModeratorBot` |
| BotBouncer 2026 | not measured | **0 of 202** | 0 of 290 |
| Claude's labels, hard cases | not measured | 56 of 64 | 2 of 231 |

- June 2014, Palmer 2020 and Claude's labels were used to choose the limits. BotSim-24 and BotBouncer 2026 were looked at before the final code, but no limit was changed for them.
- The two people still called BOT among the hard cases repeat one word or phrase, so their comments also have the same length. For such accounts the length is not an independent sign.
- `python scripts/all_sets.py`, `python scripts/own_labels.py`

### Similar length: the first sign that also works on modern bots

Finally something! Bots write comments that are all about the same length. People don't: "lol" here, a whole essay there. Spread of comment lengths, divided by the mean. AUC, bots against people:

| June 2014 | Palmer 2020 | BotSim-24 | BotBouncer 2026 |
|---|:---:|:---:|:---:|
| 0.913 | 0.867 | 0.808 | 0.782 |

| Spread at most | BotBouncer bots, of 202 | BotBouncer people, of 290 | BotSim people, of 600 |
|---|:---:|:---:|:---:|
| 0.45 | **66** | **0** | 13 |
| 0.50 | 77 | 0 | 21 |

- **Comparison.** No other behaviour measured is above 0.72 on both modern sets.
- **Unchecked labels.** The 13 BotSim people had not been read at this point. They may be real people or wrong labels.
- **Role.** It started as a second sign only. Question 17 asked whether it should count on its own, see below.

### Even length in the detector

**Decision (2026-12-24):** a medium signal, maybe not as high as resemblance but good enough to capture modern bots. It can flag a few humans, but only at the price of catching many bots. Definitely keeping it.

- **Rule:** spread of 0.45 or less with 20 or more comments, 0.35 or less with 10 to 19. The mean length must be 60 characters or more, because one-word comments are even without meaning anything.
- **Weight:** it lifts the score to just over the BOT line (0.65). Resemblance with a second sign gives 0.70 or more.
- **Changed on 2026-12-26:** a mean of 15 characters is enough if 90% of the comments differ from each other. This doubles the banned accounts it finds (docs/15, section 3).
- **It counts alone.** So far modern bots show no other sign that can be measured, so asking for a second one would catch almost none of them. I'm sure there are other signs. They just need to be found.

**What it costs: ordinary accounts** (`python scripts/even_length.py`). Of 34,752 random accounts from June 2014 with 20 or more comments, 95 meet the rule. Three comments of each were read:

- About 47 look like ordinary people. That is **1.4 in 1,000 accounts**.
- The rest are mostly openly automated accounts, and a few people who paste removal messages or links.
- For accounts with 10 to 19 comments, 87 of 31,969 meet the rule (2.7 in 1,000). These were not read.

**The 13 BotSim "people" were read.** Ten are news outlets posting article summaries (CNN, Bloomberg, Newsweek and others), one is `PoliticsModeratorBot`, and two paste news excerpts. None is a person chatting. So the detector was right and the labels were wrong!

**Results with even length added** (before the next signal), names visible / hidden:

| Set | Bots called BOT, before | Now | People called BOT, now |
|---|:---:|:---:|:---:|
| **BotBouncer 2026, 20+ comments** | 0 of 202 | **64** / 65 of 202 | 0 of 290 |
| **BotBouncer 2026, 10 to 19 comments** | not measured | **59** / 59 of 227 | 0 of 168 |
| BotSim-24, 20+ comments | 0 of 426 | **0** / 0 of 426 | 13 of 600, listed above |
| BotSim-24, 10 to 19 comments | not measured | 0 / 0 of 137 | 5 of 297 |
| The 2014 benchmark | 80 of 96 / 73 of 94 | **84** / 79 of 94 | 0 of 209 |
| June 2014, listed bots and experts | 88 / 77 of 106 | **93** / 83 of 106 | 0 of 120 |
| Palmer 2020 | 203 / 178 of 315 | **227** / 205 of 315 | 1 of 109 |
| Claude's labels, hard cases | 56 of 64 | 58 of 64 | 5 of 231 |

- **Together: 123 of 429 modern banned accounts (29%), and 0 of 458 verified people.**
- **It doesn't find bots written by GPT-4o-mini in BotSim-24.** Their lengths vary more.
- **No independent confirmation yet.** The limits were chosen while looking at these same sets, so the result must be confirmed on new data.
- **Easy to avoid.** A bot that varies its length escapes. The signal needs others beside it.
- **Label uncertainty.** Nobody knows how many of the banned accounts are programs. Some may be human spammers.

---

### Writing habits: agreeing, and never saying "I"

**My hunch (2026-12-24):** bots agree with everything. A human using AI can still say no, in a polite way, but they do say no. A bot agrees very, very much. So take it as a signal, not a strong one though.

**Test** (`python scripts/writing_habits.py`), accounts with 10 or more comments: 992 modern bots and 1,355 people. AUC above 0.5 means bots do it more, below 0.5 people do.

| Habit | BotSim-24 | BotBouncer 2026 |
|---|:---:|:---:|
| Opens by agreeing ("exactly", "true", "I agree") | 0.73 | 0.52 |
| Disagrees | 0.43 | 0.33 |
| **Agrees minus disagrees** | **0.76** | **0.60** |
| **Says I, me or my** | **0.12** | **0.26** |
| Swears | 0.19 | 0.36 |
| Uses numbers | 0.15 | 0.30 |
| Long dash | 0.77 | 0.52 |
| Ends without a full stop | 0.16 | 0.64 |
| Asks questions | 0.78 | 0.41 |

- **The hunch holds in both sets,** but is weak alone.
- **Rarely speaking of oneself is the strongest habit.** Modern bots say "I" in 8% and 19% of comments, people in 25% and 33%. Makes sense if you think about it: there is no "I" there.
- **Same direction in both sets:** swearing and using numbers. They became part of the human words below.
- **Inconsistent, so not usable:** long dashes, full stops and questions point different ways in the two sets.
- **No effect on the older sets.** Simple bots don't write like this.

**First version of the rule** (question 18, changed by question 21 below): it never decides alone. It supports comments of *fairly* even length (spread 0.70 or less) when all of this holds:

- agrees at least 5 percentage points more often than it disagrees,
- says I, me or my in at most 15% of comments,
- has 15 or more comments, with a mean length of 60 characters or more.

**Chosen on one half, checked on the other,** accounts that even length alone doesn't find:

| | Bots, half A | People, half A | Bots, half B | People, half B |
|---|:---:|:---:|:---:|:---:|
| BotSim-24 | 130 of 279 | 2 of 452 | 135 of 284 | 7 of 445 |
| BotBouncer 2026 | 10 of 218 | 0 of 237 | 15 of 211 | 2 of 221 |

- **Selection bias.** Both halves and the cost below were seen before settling on 0.70, so half B is not a clean test. A wider limit found more bots, but more people too.
- **Contribution of agreeing.** Without that part, the best version found 92 bots for 9 people in half B. With it, a version of about the same strength found 88 for 3.

**What it costs:** 39 of 46,343 random accounts from June 2014 (0.8 in 1,000), nearly all ordinary people (`python scripts/agreeable.py`). In the modern sets, 11 people were newly called BOT. All 11 were read, and all look like ordinary people writing short political comments.

**Results of the first version**, names visible:

| Set | Bots, even length only | **Bots, first version** | People called BOT |
|---|:---:|:---:|:---:|
| **BotBouncer 2026** | 123 of 429 | **148 of 429 (34%)** | 2 of 458 |
| **BotSim-24** | 0 of 563 | **265 of 563 (47%)** | 27 of 897 |
| Both modern sets | 123 of 992 | **413 of 992 (42%)** | 29 of 1,355 |
| The 2014 benchmark | 84 of 96 | 84 of 96 | 0 of 209 |
| June 2014, listed bots and experts | 93 of 106 | 93 of 106 | 0 of 120 |
| Palmer 2020 | 227 of 315 | 227 of 315 | 1 of 109 |
| Claude's labels, hard cases | 58 of 64 | 58 of 64 | 6 of 231 |

- **Who the people are.** Of the 27 BotSim people, 13 were read before (ten news outlets, one bot, two that paste news) and 9 now (ordinary people). Five were not read.
- **Most of the gain is on simulated bots.** They were all written by one model with one kind of instruction, so they share a style. On real banned accounts the gain is smaller, 25 of 429.
- **Topic.** Most of these comments are about news and politics. Generalisation to other topics is untested.

### Human words: protecting people

**Decision (2026-12-26):** swearing and numbers are a weak signal, maybe not for spotting a bot but for spotting a *human*. So use them to protect people, never to label a bot. And why stop at swears and numbers? Compare all words and symbols and find what really makes the difference.

**Test** (`python scripts/word_analysis.py`): 3,473 words, word pairs and symbols, counted per 100 words so that long comments get no advantage. Links are left out. A sign had to point the same way in both modern sets, on half A of the accounts. Half B then checked it.

- **230 signs point to people, only 5 to bots.** On half B, 228 and 5 point the same way, so the result replicates.
- **Interpretation.** Words can recognise a person much better than a bot. The idea to use them only as protection fits perfectly.
- **The five of bots** are "this", "just", "real", "how" and the curly apostrophe. They are not used.

| Group | Signs used | A typical person, per 100 words |
|---|---|:---:|
| Speaks of itself | I, me, my, I'm, I've, I'd, I'll, myself | 1.4 |
| Speaks of the past | was, were, had, did, didn't, wasn't, said, got, went, been, used | 1.5 |
| Weighs things | would, could, wouldn't, probably, maybe, think, sure | 0.8 |
| Plans and wants | have, want, going, do, don't, can't | 1.4 |
| Speaks to the reader | you, you're, your | 0.7 |
| Swears | eight common swear words | 0.14 |
| Is exact | numbers, %, quotes, slashes, words in capitals | 3.2 |

Words about a topic, such as "year" or "the US", were left out by hand.

**The score** is the mean over the seven groups, each counted up to the typical level. 0 means none of the habits, 1 means all of them.

| Set | Chance that a person scores above a bot, halves A / B | Bots, median | People, median |
|---|:---:|:---:|:---:|
| BotSim-24, simulated | 1.00 / 1.00 | 0.22 | 0.77 |
| BotBouncer 2026, banned | 0.76 / 0.85 | 0.63 | 0.86 |
| **Palmer 2020, not used to choose the words** | **0.92 / 0.90** | 0.45 | 0.89 |

- This is one of the best signs of a person there is so far, and it also works on old bots.
- Many real banned bots still write with human words. One in twenty scores 0.94 or more.
- "Is exact" doesn't hold for old bots, which use many numbers.

**Where to use it.** Accounts left as BOT, bots / people, when 0.6 or more human words protect:

| Rule | Set | No protection | With protection |
|---|---|:---:|:---:|
| Even length | BotBouncer 2026 | 123 / 0 | 84 / 0 |
| Even length | BotSim-24 | 0 / 18 | 0 / 14 |
| Resemblance | Palmer 2020 | 235 / 1 | 201 / 0 |
| **Agreeing, with looser limits** | BotSim-24 | 372 / 39 | **372 / 11** |
| **Agreeing, with looser limits** | BotBouncer 2026 | 43 / 19 | **26 / 0** |

- On even length and resemblance it would free far more bots than people, so it is **not used there**. Hard rules are not affected either.
- **It protects in the weak agreeing rule only.** That allows looser limits there.

**Rule in the detector now:** BOT when an account agrees at least 5 points more often than it disagrees, says I in at most 25% of comments (was 15%), has a length spread of 0.80 or less (was 0.70), has 15 or more comments with a mean of 60 characters, **and has fewer than 0.6 human words.**

**Cost on random accounts** (46,343 from June 2014, `python scripts/agreeable.py`):

| Limits | Accounts called BOT | In 1,000 |
|---|:---:|:---:|
| First version | 39 | 0.84 |
| Looser, no protection | 256 | 5.52 |
| **Looser, with protection, in force** | **14** | **0.30** |

**Results now**, names visible:

| Set | Bots before | **Bots now** | People called BOT, before | Now |
|---|:---:|:---:|:---:|:---:|
| **BotBouncer 2026** | 148 of 429 | **149 of 429 (35%)** | 2 of 458 | **0** |
| **BotSim-24** | 265 of 563 | **372 of 563 (66%)** | 28 of 897 | 29 |
| Both modern sets | 413 of 992 | **521 of 992 (53%)** | 30 of 1,355 | 29 |

The benchmark, June 2014, Palmer 2020 and Claude's labels did not change.

**Limitations**

- **On real banned accounts it finds almost no new bots,** one more. The gain there is that no person is called BOT any more. The gain in bots is on simulated ones, which all come from one model.
- **Selection bias.** The groups were chosen on half A, but the limits 0.6, 0.80 and 25% after seeing all the data.
- **English only.** Other languages have none of these words, so those people are not protected.
- **It will age.** A bot can be told to write "I" and "was".

### Behaviour in conversations: first test, on 2014

**Decision (2026-12-26):** time to move on to how accounts *converse*. And do it now, not later: download some data, analyse it while more is downloading, delete it, get the next piece. No limit on data. That gives a much bigger sample even on my small disk.

**Test** (`python scripts/conversations.py 2014 FOLDER`): complete threads of 1 to 11 June 2014, accounts with 10 or more comments. 117 bots (benchmark and public lists) and 531 people (benchmark and experts). Medians:

| Behaviour | Bots | People | AUC |
|---|:---:|:---:|:---:|
| Replies received per comment | 0.06 | 0.57 | 0.07 |
| Replies that say "bot" or "AI" (mean) | 14% | 0.3% | 0.89 |
| **Answers those who reply to it** | **0%** | **31%** | **0.11** |
| **Answers when asked a question** | **0%** | **57%** | **0.13** |
| Answers that continue a conversation | 0% | 32% | 0.12 |
| Minutes before answering | 0.8 | 88 | 0.13 |
| Answers within 30 seconds | 25% | 0% | 0.84 |
| Starts a thread | 100% | 29% | 0.68 |
| Shares words with what it answers | 0.18 | 0.16 | 0.51 |

- On simple bots this is among the best things measured. The signs about answers need at least 5 replies or answers, so they cover 45 to 63 of the 117 bots.
- Whether an answer shares words with the comment it answers says nothing.
- **Never answering is rare for people once enough others have replied,** same accounts:

| Replies received | Bots that never answer | People that never answer | People that answer 20% or more | Bots that answer 20% or more |
|---|:---:|:---:|:---:|:---:|
| 5 or more | 67% of 63 | 3.9% of 509 | 75% | 14% |
| 10 or more | 60% of 48 | 2.6% of 417 | 75% | 15% |
| 20 or more | 53% of 36 | 0.4% of 273 | 81% | 17% |

- **These are old, simple bots.** The same test on accounts banned in 2025 and 2026 came next (`sh scripts/read_months.sh`, starting with October 2025). First look below. At this point nothing was in the detector.
- In the BotBouncer dataset itself, 47% of the comments of banned accounts start a thread, against 22% for people.

### Never answers anyone: in the detector

**Test** (`python scripts/own_habits.py`): some habits need only the account's own comments. Every comment on Reddit answers either a post, which starts a thread, or a person.

| | Bots | People |
|---|:---:|:---:|
| **BotBouncer 2026: only starts threads, never answers a person** | **99 of 429** | **1 of 458** |
| BotSim-24, the same | 306 of 563 | 230 of 897 |
| BotBouncer 2026, share of comments that start a thread, median | 47% | 14% |

- It isn't proof. 0.9% of random accounts of June 2014 with 10 or more comments do it too, and 6.4% in the first day of October 2025.
- BotBouncer: AUC 0.70 and 0.76 on the two halves.

**Rule in the detector:** BOT when all comments start threads (10 or more), **and** the length spread is 0.70 or less with a mean of 40 characters or more, **and** the account has fewer than 0.5 human words. So the main sign needs a second one, and human words protect.

**Results now**, names visible:

| Set | Bots before | **Bots now** | People called BOT, before | Now |
|---|:---:|:---:|:---:|:---:|
| **BotBouncer 2026** | 149 of 429 | **168 of 429 (39%)** | 0 of 458 | **0** |
| **BotSim-24** | 372 of 563 | **437 of 563 (78%)** | 29 of 897 | 38 |
| Both modern sets | 521 of 992 | **605 of 992 (61%)** | 29 of 1,355 | 38 |
| Claude's labels, hard cases | 58 of 64 | 59 of 64 | 6 of 231 | 6 |

The benchmark, June 2014 and Palmer 2020 did not change. Random accounts of June 2014: 0.23 in 1,000. The limits were chosen after seeing all these data.

### First day of October 2025: two warnings

Preliminary, about 23 hours of Reddit, accounts with 10 or more comments in that time.

**1. Modern banned bots do answer people.** 30 banned accounts and 36 people from BotBouncer:

| | Banned accounts | People |
|---|:---:|:---:|
| Answers those who reply to it, mean | 29% | 34% |
| Minutes before answering, median | 77 | 60 |
| Answers within 30 seconds | 0% | 0% |

So "ignores replies" and "answers in seconds", which were so strong in 2014, may not generalise to modern bots. They are **not** in the detector as signs of their own. More days are needed.

**2. Games write comments in a person's name.** The rule for never answering fired on 28 of 2,097 random accounts (`python scripts/never_answers.py FOLDER --read`). Claude Opus 5.6 read them: 15 are players of one Reddit game, which posts "New mission discovered by ..." from the player's own account. Others are open tools (removal messages, votes, job advertisements, news summaries), and at least two look like hidden advertising or AI advice. How to treat game messages was question 24, answered below.

### Replies: does it answer, and how fast

**Decision (2026-12-26):** a user who never replies can be a bot, but also just a human. Many people don't reply. So it's for sure not a standalone signal. It can raise the score of an account that other signals already suspect. Keep it if it's really strong on old bots, and make sure it never works against finding modern ones.

**Test on 2014**, 117 bots and 531 people. The detector missed 20 of these bots:

| Sign | Missed bots that show it | People that show it |
|---|:---:|:---:|
| Answers under 5% of 10 or more replies | 6 of 20 | 14 of 531 |
| Half or more of its answers within 2 minutes | 6 of 20 | 1 of 531 |
| Half or more within 30 seconds | 5 of 20 | 0 of 531 |

The 14 people score 0.20 or less on everything else.

**Rule in the detector:** only when the other signals already give 0.25 or more. Ignoring replies adds 0.25, answering within 30 seconds adds 0.30, both add 0.40. **Answering people never lowers a score,** so a modern bot gains nothing by it.

**Result on these 2014 accounts:** 103 of 117 bots are found, from 97. People called BOT: 0 of 531, as before. The limits were chosen on the same accounts.

- **Data requirement.** It needs whole threads. The live collectors don't have them, so today it works only on data read by `scripts/stream_month.py`.
- **You'd expect modern bots to answer faster than people. In this data they don't!** First five days of October 2025: median 85 minutes for 58 banned accounts, 72 for 141 people. One of the 58 gave half of its answers within 2 minutes.
- **Specificity:** of 8,426 random accounts of 2025, 3 gave 80% or more of their answers within 30 seconds, and all 3 look automated. At 50%, most look like people chatting live.

### Messages of games and apps

**My idea (2026-12-26):** treat them like erased comments. Even better, make a dataset of these common comments, the ones that look automated but only exist because of some function on Reddit, and use it to clear people of bot signs. And find unknown ones on the fly, also by looking at what the account does elsewhere. Surely a gamer uses Reddit for other things too.

- **How to recognise them:** names, links and numbers are taken out of each text. Game messages come from many accounts in very few subreddits. Common phrases such as "Happy birthday!" also come from many accounts, but from as many subreddits. No text was in between.
- **The list:** `data/platform_messages.csv`, made by `python scripts/platform_messages.py FOLDER`. A text is listed when 8 or more accounts of the sample of 1 in 100 use it in at most 3 subreddits. First version: 13 texts, 11 in use. Two were switched off by hand, because people type them themselves.
- **Unknown messages:** a text that an account repeats in one subreddit only is left out when its other comments, 10 or more, read like a person's (0.6 or more human words, little resemblance).
- **A first version of this was too generous.** It also left out the messages of real bots with several templates, and lost one bot. The condition on the other comments repaired it.
- Times of game messages still count, because the person was there.
- Fewer than 5 comments left: UNKNOWN. A tool that does nothing else stays BOT.
- **Risk:** a group of spam accounts active in one subreddit could get its text on the list. New entries must be read.
- `scripts/stream_month.py` now searches all comments, not only the sample, for such texts and for accounts that say they are bots.

### A much bigger set of modern bots, and a cold shower

**Source:** BotBouncer writes one public post per reported account, with the outcome (`python scripts/bouncer_list.py`). From October to December 2025: **180,842 accounts, 163,992 of them banned.** Before this there were 429 banned accounts with enough comments. From 429 to 163,992, a treasure!

**First look** (`python scripts/month_signals.py FOLDER 10 look`): 1 to 4 October 2025, accounts with 10 or more comments in these days.

| Group | Accounts | BOT | SUSPECT |
|---|:---:|:---:|:---:|
| **Banned** | 2,392 | **8.9%** | 5.6% |
| Random | 4,000 | 1.8% | 1.6% |
| People of BotBouncer 2026 | 78 | 0% | 0% |

- **8.9% is far below the 39% on the BotBouncer dataset.** That one hurt. That dataset has whole histories and was used to choose limits. This is a new sample, but only three to four days per account.
- Some random accounts are bots too, so 1.8% is not the share of errors.
- 16 of the missed accounts were read. Many look like ordinary people. Others are short sexual compliments, trades of upvotes, or hidden advertising. BotBouncer can be wrong. Its stated scope is close to my definition: automatic accounts and inauthentic promotion, but not people who promote something by hand (docs/13).
- **My decision (2026-12-26, question 25): every account banned by BotBouncer counts as a BOT.** I need a dataset of modern bots that is certain, so behaviour can be compared with something. Without that I don't see how anybody arrives at conclusions about weights and signals. Claude had suggested to count only banned accounts with a second sign of automation. Rejected.
- What follows: only the outcome "banned" counts. Pending, organic, declined and other outcomes stay out of the bot group. Accounts are never removed from it because they look human.
- For the paper: this is BotBouncer's judgement, not a check of my own. Wrong bans would make the detector look worse than it is, and could pull weights towards normal human behaviour.

**Which signals separate them** (`python scripts/banned_signals.py FILE`), AUC on two halves:

| Signal | AUC | Banned, median | Random, median |
|---|:---:|:---:|:---:|
| Resemblance of comments | 0.71 / 0.70 | 0.42 | 0.35 |
| Next comment within 60 seconds | 0.67 / 0.67 | 13% | 5% |
| Answers that continue a conversation | 0.35 / 0.35 | 17% | 33% |
| Replies received per comment | 0.36 / 0.35 | 0.28 | 0.42 |
| Human words | 0.37 / 0.35 | 0.66 | 0.77 |
| Answers those who reply to it | 0.38 / 0.37 | 21% | 33% |
| Length spread | 0.41 / 0.38 | 0.75 | 0.85 |
| Minutes before answering | 0.54 / 0.56 | 49 | 38 |

So modern banned bots do reply less than random accounts, but the effect is far smaller than for old bots.

**All signals together,** fitted on half A and tested on half B:

| Signals used | AUC | Banned accounts found when 2% of random ones are flagged |
|---|:---:|:---:|
| **All** | **0.79** | **21%** |
| Conversations only | 0.77 | 17% |
| Text only | 0.73 | 16% |
| Times only | 0.69 | 12% |
| The detector today | 0.67 | about 9%, at 1.8% |

- **Conversations are the best group of signals on modern bots.**
- **The same measurements, weighed better, would find more than twice as many** at about the same cost. This is the case for new weights, later, on more data.
- **No single signal is strong on modern bots.** Discrimination arises only from the combination.

### Who are the people? Can a human be recognised for sure?

**Decision (2026-12-26, question 26):**

- Choose signals and weights on random accounts, but **not on all accounts that nobody reported**, because bots that BotBouncer missed are among them. Pick the humans among them with my own signals, using their history.
- Accounts that BotBouncer calls human (organic) count as people.
- The final test uses checked humans and banned bots that were not used for choosing.

**The thought behind it:** it might be hard to catch a modern bot, but recognising a *human* should be much easier, if there's good history. If the system can't even do that, something is going in the wrong direction. Test on the first look at October 2025 (`python scripts/sure_humans.py FILE`):

**1. The label HUMAN of the detector was no proof of a human at that time.** It meant "no sign of a bot found".

| Group | Called HUMAN |
|---|:---:|
| Banned accounts | **85.4%** of 2,390 |
| Banned, 30 or more comments | 79.4% of 690 |
| Random accounts | 96.6% of 3,974 |
| Checked people | 98.9% of 94 |

**2. Keeping only the accounts that look most human works much better.** All signals together, fitted on half A, measured on half B (1,234 banned, 1,980 random, 53 checked people):

| Random accounts kept | Banned accounts that slip in | Checked people kept |
|---|:---:|:---:|
| Most human 10% | 1.9% | 7.5% |
| **Most human 25%** | **5.9%** | 28.3% |
| Most human 50% | 15.2% | 58.5% |

- **Result.** A group of rather sure humans can be made, but only a part of all people can be recognised that way. The others stay "not sure".
- **More comments did not help here:** with 30 or more, 5.9% slip in at 25% as well. This is a few days per account. Longer histories are not tested yet.

**3. Danger: circular reasoning.** If humans are picked by a signal and the same signal is then tested on them, it always looks good. So humans are picked with some groups of signals, and another group is tested on them:

| Humans picked by | Banned that slip in, at 25% |
|---|:---:|
| Conversations only | 7.1% |
| Text only | 8.7% |
| Times only | 11.8% |

Even one group alone is good enough to clean the random accounts. The final test on checked humans stays outside of this.

### Three answers: BOT, HUMAN, not sure

**Decision (2026-12-26, question 27):** not every account must be BOT or HUMAN. Start with a large "not sure" space, and gradually shrink it with better signals and weights. HUMAN needs signs of a human.

**My example:** somebody who is active in different subreddits and posts different messages should surely be a human, right? Tested on 1 to 7 October 2025, 2,626 banned, 3,981 random, 97 checked people (`python scripts/human_rules.py FOLDER`):

| Rule | Banned that pass | Random that pass | Checked people that pass |
|---|:---:|:---:|:---:|
| 3+ subreddits, 95%+ different messages | **53.4%** | 72.3% | 89.7% |
| 10+ subreddits, 95%+ different messages | 25.4% | 28.4% | 54.6% |
| The first rule, and human words 0.8+ | 18.5% | 35.7% | 58.8% |
| The first rule, and 40%+ of its answers continue a conversation | 8.0% | 19.2% | 29.9% |

- **Nope! Variety alone doesn't show a human.** Banned accounts write in 8 subreddits (median), random ones in 7. Nearly all their messages are different too (99%).
- **The converse is still useful:** the same message again and again is a sign of a bot.
- **Best simple rule:** the comments don't resemble each other (under 0.33), and the account answers 20% or more of the people who reply to it. Chosen on half A. On half B 4.3% of banned, 15.9% of random and 18.2% of checked people pass. A looser one (0.36) lets 8.0%, 25.6% and 27.3% pass.
- **All signals together** do a little better: 6.0% of banned at 25% of random accounts.
- **Limitation.** One week per account at most. Whole histories may give a clearer picture.

**Decision (2026-12-26, question 28):** the middle rule, about 4% of banned accounts and 16% of random ones. It is now in the detector (`surely_human` in `src/features/conversation_analyzer.py`):

- HUMAN needs all of these: a score under 0.40, resemblance under 0.33, 5 or more replies received, 20% or more of them answered, and answers to 2 or more different people.
- Under 0.40 without these signs: **UNSURE**. SUSPECT (leaning to bot) and UNKNOWN (too little data) stay. They are also "not sure".
- Signs of a person never lower the score of an account that looks like a bot.

**Loopholes that were closed:**

| Loophole | What was done |
|---|---|
| Under 10 usable comments, resemblance is 0, which means "not measured" but looked like "very different comments" | Counts as missing. It had let in 2 of 668 random accounts and no banned one |
| Two bots that answer each other look like people | It must answer 2 or more different accounts. A larger ring can still pass |
| The browser extension showed low scores in green, like a person | UNSURE is grey |
| The benchmark counted "not called a bot" as right for people | It now also prints how many people and bots are called HUMAN |

**The detector itself,** 1 to 9 October 2025 (`python scripts/check_labels.py month FILE`), and 2014 (`python scripts/check_labels.py 2014 FOLDER`):

| Group | Accounts | BOT | SUSPECT | UNSURE | HUMAN |
|---|:---:|:---:|:---:|:---:|:---:|
| Banned, half A | 1,355 | 11.5% | 6.4% | 78.1% | 3.7% |
| **Banned, half B** | 1,372 | 11.2% | 5.5% | 79.3% | **3.8%** |
| Random, half A | 2,042 | 1.3% | 1.2% | 82.4% | 14.7% |
| **Random, half B** | 1,958 | 1.7% | 1.2% | 84.0% | **12.6%** |
| People of BotBouncer 2026 | 76 | 0 | 0 | 63 of 76 | 13 of 76 |
| **2014, bots** | 117 | 104 | 3 | 10 | **0** |
| **2014, people** | 531 | 0 | 1 | 379 | **151 (28%)** |

- **Validation.** The limits were chosen on half A. Half B gives nearly the same.
- **Without whole threads nobody is called HUMAN.** This is so for the browser extension, the live scan and the benchmark. They can say BOT, SUSPECT or UNSURE.
- **Circularity:** people picked by this rule must not be used to test resemblance or answering.


### All of October 2025

The first whole month of Reddit! 37.8 GB read in 1,386 pieces in 228 minutes, then 41,060 accounts with 10 or more comments analysed in 9 minutes. The output of every script is in [results/2025-10](results/2025-10). The detector is the one with the learned model (docs/17).

| Group | Accounts | BOT | SUSPECT | UNSURE | HUMAN | UNKNOWN |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Banned, all** | 19,408 | 36.0% | 7.6% | 54.3% | 2.0% | 0.1% |
| Random, all | 15,000 | 2.3% | 1.7% | 85.4% | 10.4% | 0.2% |
| **Banned, not in the data of the learned model** | 8,786 | **30.6%** | 5.5% | 60.9% | 2.6% | 0.3% |
| **Random, not in that data** | 6,642 | **2.4%** | 1.1% | 81.7% | 14.4% | 0.3% |
| People of BotBouncer 2026 | 286 | 1 account | 3 | 247 | 35 | 0 |
| Reported, found to be organic | 70 | 3 accounts | 1 | 61 | 5 | 0 |

- **Use the rows "not in the data".** The rows "all" contain accounts the model was trained on. The accounts outside have fewer comments, or reached 15 comments only later in the month.
- **It is still the same month**, and rules were chosen while looking at October. The fair test is December.
- **The large "not sure" group is the work ahead:** 61% of the banned accounts outside the data.

**Which signals separate banned from random accounts** (19,383 and 14,977 with a verdict), AUC on two halves:

| Signal | AUC | Banned, median | Random, median |
|---|:---:|:---:|:---:|
| Answers that continue a conversation | 0.30 / 0.30 | 9% | 29% |
| Resemblance of comments | 0.70 / 0.70 | 0.44 | 0.37 |
| Answers those who reply to it | 0.31 / 0.31 | 8% | 28% |
| Human words | 0.33 / 0.33 | 0.66 | 0.79 |
| Next comment within 60 seconds | 0.66 / 0.66 | 10% | 3% |
| Replies received per comment | 0.34 / 0.34 | 0.26 | 0.41 |
| Length spread | 0.35 / 0.35 | 0.73 | 0.90 |

The two halves agree to within 0.01, so a month is enough data for single signals. **With whole histories, conversations separate better than in the first look** (0.35 then, 0.30 now).

**All signals together,** fitted on half A and tested on half B. Found when 1%, 2% and 5% of random accounts are flagged:

| Signals used | AUC | 1% | 2% | 5% |
|---|:---:|:---:|:---:|:---:|
| **All** | **0.84** (0.79 in the first look) | 20% | 30% | 47% |
| Conversations only | 0.81 | 12% | 21% | 37% |
| Text only | 0.78 | 13% | 20% | 34% |
| Times only | 0.65 | 9% | 15% | 27% |

This is a simple regression without the 46 habits. **The learned model doesn't use conversations,** and they are the best group here. Joining the two was tried next and gave no real gain (docs/17, "Added later").

**Who is surely human?** Keeping the quarter of random accounts that looks most human lets in 4.8% of banned accounts (all signals), 5.0% (conversations only) or 7.6% (text only). Simple rules, chosen on half A and shown on half B:

| Rule | Banned | Random | Checked people |
|---|:---:|:---:|:---:|
| Resemblance under 0.33, answers 40% of those who reply | 1.0% | 5.8% | 4.1% |
| 2 or more subreddits, resemblance under 0.33, 20% of answers continue a conversation | 2.3% | 10.9% | 9.1% |
| Human words 0.6, resemblance under 0.36, 20% continue | 4.2% | 17.7% | 20.8% |
| Human words 0.6, resemblance under 0.40, 20% continue | 7.8% | 28.6% | 41.6% |

All four also need 95% different messages. The last one would call many more people HUMAN, and that choice is still mine to make. Nothing was changed in the detector.

**A trap found on the way.** After a month is analysed, the comments of most random accounts are deleted. Those with a verdict stay, but only one in five of the "not sure" ones, so the comments left are not a fair sample. `human_rules.py` now uses only the fair one in five (2,953 random accounts). `month_signals.py` now writes the 46 habits and the verdict of the learned model to `habits.parquet` before anything is deleted. Without that, the model could not have been trained again on later months. Older lab scripts still expect a month that is being read, and don't run on a finished one.

### All of December 2025

47,159 accounts, never used for any choice. The test of the detector is in docs/17, "the big test on December 2025". Output of every script: [results/2025-12](results/2025-12).

| Group | Accounts | BOT | SUSPECT | UNSURE | HUMAN | UNKNOWN |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Banned, all | 24,813 | 48.1% | 7.9% | 42.5% | 1.3% | 0.1% |
| Random, all | 15,000 | 3.6% | 2.2% | 83.6% | 10.6% | 0.0% |

**The ranking of the single signals is stable,** which is reassuring. AUC, October then December: answers that continue a conversation 0.30, 0.25. Answers those who reply 0.31, 0.27. Resemblance 0.70, 0.70. Human words 0.33, 0.33. Next comment within 60 seconds 0.66, 0.68. Length spread 0.35, 0.31.

| Signals used (simple regression) | AUC October | AUC December | Found at 1% / 2% / 5% of random, December |
|---|:---:|:---:|:---:|
| All | 0.84 | **0.87** | 27% / 36% / 55% |
| Conversations only | 0.81 | 0.84 | 20% / 28% / 43% |
| Text only | 0.78 | 0.82 | 13% / 23% / 40% |
| Times only | 0.65 | 0.68 | 12% / 19% / 33% |

**Who is surely human?** Keeping the quarter of random accounts that looks most human lets in 3.1% of banned accounts (October 4.8%). Nothing was changed in the detector.

### Old and modern bots, where it stood before the learned model

| Group | Bots found | People called BOT |
|---|:---:|:---:|
| Old bots, 2014, with threads | 104 of 117 (89%) | 0 of 531 |
| The 2014 benchmark, mostly old bots | 84 of 96 (88%) | 0 of 209 |
| Palmer 2020, 20+ comments | 227 of 315 (72%) | 1 of 109 |
| **Banned accounts, October 2025** | **310 of 2,727 (11%)** | not known. 1.5% of random accounts |

- **Possible bias.** Some limits were chosen on the older groups, so new old bots may be found a little less often.
- **The cause is not established.** It isn't certain that good language models are the only reason. A ban doesn't tell how an account was run. Among 16 missed accounts that were read, some wrote only a few words, some traded upvotes or hid advertising, and some talked normally.
- **In short:** bots that repeat themselves are found. Bots that vary their text or write very little are missed.

### My own bots, written by a language model

**The idea (2026-12-26):** a modern language model such as Claude would be one of the hardest bots to catch. So let an instance of it act as a Reddit bot, at different levels and with the purposes real bots have. Then study its comments and history, and make the detector better. It may read real posts and comments and writes its answers to a local file. This runs next to the normal work.

**Never posted.** At first I also thought about letting it comment on real posts. Claude declined, and it was not done: real people would be deceived without consent, and it's against the rules of Reddit. In 2024 and 2025 the University of Zurich did exactly this and was widely criticised (docs/11, section 5). Simulating it locally gives the data without fooling anybody.

**Design** (`python scripts/own_bots.py`):

- 8 random real accounts, not reported to BotBouncer, with 15 answers each to other people's comments.
- A bot answers **the same comments**. Subreddit, topic and time are equal, so only the writing differs.
- Three levels, each written by a fresh instance of Claude Opus 5.6 that was not given the signals of the detector or the real answers: **1.** a simple comment bot, **2.** a bot with an invented person for each account, **3.** the same with hidden advertising for an app that does not exist.
- Sexual, violent and very personal topics are left out, and political campaigning is forbidden.

**What it can and can't show:**

- It shows how the writing of one model differs from people. Other bots use other models and other instructions.
- It can't show timing, or how other people answer, because those would be invented.
- **Warning from BotSim-24:** the detector finds 365 of 426 bots that its authors made with GPT-4o-mini (86%), but 11% of real banned accounts. Made bots can be much easier than real ones. So my bots give ideas and tests, and every new signal must also work on the banned accounts.
- **Not fully blind:** the instances had short project notes in their starting context, and knew that a bot detector is tested. They report that no signals were in it that they used. The real comments were cut at 150 characters and came without the title of the post.

**First try:** 3 x 8 accounts, 15 comments each (360 comments). Too small for exact numbers.

| Writer | Called BOT | Length spread, median | Under 40 characters | Says I, my or me |
|---|:---:|:---:|:---:|:---:|
| The real accounts, same places | 0 of 8 | 0.79 | 13% of comments | |
| **1. Simple bot** | **8 of 8** | 0.25 | 0% | 30% |
| **2. With a person** | **4 of 8** | 0.35 | 2% | 77% |
| **3. With hidden advertising** | **0 of 8** | 0.49 | 1% | 80% |

- **All three levels write comments of too even length,** hardly ever very short or very long ones. That's what betrays them: AUC 0.97 or more against the real accounts. So even the smartest bot has a tell!
- **Resemblance is no help.** These bots score as low as people (0.28 to 0.30, real accounts 0.31), so the first sign of "surely human" doesn't stop a good model. The second one, answering people, was not tested.
- **Human words** work on level 1 only (0.62 against 0.81).
- **A confound:** all 120 comments per level were written in one go, which may make them more even than those of a real bot.

**Does it hold for real banned accounts?** (`python scripts/own_bots_check.py FOLDER`), 15 or more comments, 1 to 11 October 2025:

| Median | 2,284 banned | 3,238 random | My bots, 1 / 2 / 3 | AUC, two halves |
|---|:---:|:---:|:---:|:---:|
| Length of a comment | **36** | 78 | 233 / 168 / 159 | 0.31 / 0.29 |
| Comments under 40 characters | **55%** | 26% | 0 / 0 / 0 | 0.66 / 0.69 |
| Comments with paragraphs | 0% | 10% | 0 / 0 / 7% | 0.30 / 0.28 |
| Comments with a question | 8% | 14% | 10 / 10 / 10% | 0.34 / 0.35 |
| Length spread | 0.78 | 0.90 | 0.25 / 0.35 / 0.49 | 0.38 / 0.37 |

- **Most banned accounts don't write like my bots.** They write very short comments, half as long as those of random accounts. Accounts with even, medium length comments are only 4 to 8% of the banned ones.
- **Interpretation.** The modern bots that get missed are mostly not talkative language models. A model can be told to write briefly, so this doesn't prove that they don't use one.
- **Writing very short comments is one of the best single signs so far.** It can't decide alone, since many people write briefly too.
- **A looser limit for even length was not adopted.** From 0.45 to 0.50 it finds 7.1% of banned accounts, from 6.0%, but also 1.8% of random ones, from 1.1%.

**Continued as the bot lab:** 104 accounts, two models, all kinds: [docs/15](15_Bot_Lab.md).

### The list of what to measure

**Decision (2026-12-24):** keep this for when more data is available. Conversation should be harder to fake than writing style. To measure, with whole threads:

- Does the account ever answer when someone replies to it?
- How fast does it reply, and is the delay always about the same?
- Does its reply fit what the other person said, or could it stand anywhere?
- Does it change its mind, ask back, or remember earlier parts of the conversation?
- How do others react: do they call it a bot, or ignore it?
- Does it return to the same people or subreddits?

**Needs:** complete threads with reply times, from recent months. The labelled datasets hold only the accounts' own comments.

---

## 10. How each rule changed

Every version, so nothing has to be pieced together later. Dates are 2026-12-24 unless noted.

### Which text rules may decide alone (2026-12-26)

| Version | Rule | Why it changed |
|---|---|---|
| Until now | Resemblance with a second sign, even length, agreeable, plain style and never answers decided alone in every language | 4.7% of random accounts of other languages were called BOT |
| Tried | They always need the learned model | BotSim fell from 372 to 40 of 426 bots |
| **In force** | **Alone only in English with 60 or more words. Otherwise the model must be over its 8% limit. Copies (0.70, 1,000 characters) count in every language** (docs/18) | |

### Never sleeps

| Version | Rule for BOT | Why it changed |
|---|---|---|
| V1 | Hours of the day that were ever used | Fired on ordinary busy people |
| 1 | 72 hours without a 5-hour break (question 12) | Flagged two likely people at 86 and 93 hours |
| 2 | 48 hours without a 3-hour break, or 96 without a 5-hour break (question 13) | The full month showed one likely person above it |
| 3 | 66 hours without a 3-hour break, or 192 without a 5-hour break | Flagged nobody, but skipped 19 bots |
| **4, in force** | **48 / 3 or 96 / 5 again** (question 17b) | I accept a few people wrongly flagged for many more bots |

### Repeated text

| Version | Rule | Why it changed |
|---|---|---|
| V1 | Neighbouring comments share words. Decided alone | Flagged people who paste |
| 1 | Decided to be a signal only, for templates (question 14) | |
| **2, in force** | **Resemblance by compression, 0.65 or more plus a second sign** (question 16) | Best single behaviour on simple bots |
| Next to it, in force since question 19 | The identical comment everywhere for 7 or more days: BOT, unless it is an erase text (questions 10 and 19) | |

- **Second signs tried:** fast posting was allowed and then removed, because it made four likely people BOT.

### Bursts

| Version | 1,000 comments in a week score | Why it changed |
|---|---|---|
| V1 | Could decide alone | Most of the fastest accounts are people |
| 1 | 0.8 | Too high, people do comment that often |
| **2, in force** | **0.19** | Level that 99.9% of accounts stay under |

### Other changes

| Topic | Before | In force | Question |
|---|---|---|:---:|
| Bot-like name | With any odd timing, gave BOT | Small signal, never enough | 15 |
| Comments read | Newest 100 | All, with no limit | 14 |
| Even comment length | Not measured | Added as a second sign, then allowed to decide alone | 17 |
| Agreeing, not saying "I" | Not measured | Weak signal, supports fairly even length. Limits: spread 0.70, "I" in 15% of comments | 18 |
| The same rule, with protection | No protection | Limits 0.80 and 25%, but accounts with 0.6 or more human words are left alone | 21 |
| Never answers anyone | Not measured | Supports, with fairly even length. Human words protect | 23 |
| Does not reply, or replies within 30 seconds | Not measured | Adds to a score of 0.25 or more. Never lowers one | 23, 24 |
| Messages of games and apps | Counted as the person's text | Left out, like erased comments | 24 |
| Even length of short comments | Only from a mean of 60 characters | Also from 15 to 60, if 90% of the comments differ | Bot lab |
| Plain style | Not measured | Five of ten things people do are never done, with fairly even length and few human words. Decides alone, just over the BOT line | Bot lab |
| **Learned model** | Not there | 300 small trees over 46 habits, trained on banned and random accounts. Decides alone, just over the BOT line (docs/17) | 29 |
| Rules with human words, other languages | Judged by English words | The agreeing rule and the plain rule skip them | 29 |
| Swearing and numbers | Not used | Two of seven groups of human words. Only protect people | 21 |
| Wrongly flagged people | Defensive, avoid them | A few are acceptable for many more bots | 7, then 17b |
| Limits of the learned model | 1% of random accounts for BOT, 2% for SUSPECT | 3% for BOT, 5% for SUSPECT | 31 |
| Who labels | Claude Opus 5.6 only | Also lists and datasets made by others. A person will check 50 | 14b, 15c |

### Benchmark after each change

305 accounts from June 2014, names visible / hidden:

| Code | Bots called BOT | People called BOT |
|---|:---:|:---:|
| Full histories read, sleep rule version 2 | 87 of 96 / 70 of 94 | 2 / 0 of 209 |
| New sleep and burst signals | 75 / 70 | 0 / 0 |
| Softer burst, names count little | 74 / 70 | 0 / 0 |
| Resemblance, sleep rule version 3 | 80 / 73 | 0 / 0 |
| Even length, sleep rule version 4 | 84 / 79 | 0 / 0 |
| Agreeing and not saying "I" | 84 / 79 | 0 / 0 |
| Same comment everywhere, erased comments ignored | 84 / 79 | 0 / 0 |
| Human words protect in the agreeing rule | 84 / 79 | 0 / 0 |
| Never answers anyone | 84 / 79 | 0 / 0 |
| Messages of games left out | 84 / 79 | 0 / 0 |
| Even length of short comments, plain style | 84 / 79 | 0 / 0 |
| Learned model | **84 / 79** | **0 / 0** |
| Learned model with looser limits | **84 / 79** | **0 / 0** |

---

## 11. The questions, and what I decided

Question numbers continue from docs/10.

| No. | Question | Answer |
|---|---|---|
| 7 | Which mistake is worse: calling a person a bot, or missing a bot? | **Calling a person a bot is worse. Defensive for now.** Much human behaviour can look like a bot's, and those people must still be HUMAN. I first leaned towards an aggressive approach, so as not to miss smart bots, and may revisit this once signals and weights are decided (2026-12-23) |
| 8 | Which kind of bot first? | **Automated single accounts.** Groups working together come later (2026-12-23) |
| 9 | Which years? | **Every useful source and year.** Storage is not a limit, because I will free up space (2026-12-23) |
| 10 | Is an account that posts the identical comment every time a BOT, or only SUSPECT? | **BOT, as a hard rule**, when it goes on for a long time. A person repeats themselves, but not literally the same text everywhere for that long (2026-12-24) |
| 11 | Should erased comments be ignored? | **Yes. Only the comments that are left count.** When many are erased, use the conversation around them to judge whether a person or a bot wrote them. Also study why and when people erase (2026-12-24) |
| 12 | Is an account that never sleeps a BOT? | **Yes, at 72 hours without a 5-hour pause. 24 hours is not a hard rule.** 48 hours was looked at too, but that flags 15 accounts that look like people, so it is still open (2026-12-24) |
| 13 | Should 48 hours without a 3-hour break also mean BOT? | **Yes, if it flags no people. Then find the best time and break length and use that.** Result: 48 hours / 3-hour break, or 96 hours / 5-hour break (2026-12-24) |
| 14 | Is a moderator who pastes the same message a bot? Are templates a hard rule? | **HUMAN, recognised by their ordinary comments elsewhere. Templates are a signal, not a hard rule.** Also: read every available comment, with no limit (2026-12-24) |
| 14b | How should bursts count, and who labels? | **Comments per time, over the whole history, as a gradient. Old signals may be changed the same way.** The model's labels are accepted for now (2026-12-24) |
| 15 | What does a bot-like name count for? | **Never enough. A small signal**, because people pick such names, and hidden bots do not (2026-12-24) |
| 15b | Is 1,000 comments in a week a big deal? | **No.** The burst formula was relaxed, see section 5 |
| 15c | How can I become certain who is a bot? | **Use lists made by others together with the histories I have, and study behaviour there.** Publish about 50 of the model's labels, so that anyone can check them. I will take part in the labelling, together with Claude |
| 16 | Should resemblance between comments be the main text signal? | **An important, strong signal with weight, not necessarily the main one. A high score needs another sign** (2026-12-24) |
| 16b | Which data should be used? | **Also bot lists and any other datasets that can be found**, not only the archives. Every source must be referenced in the reports ([docs/13](13_Datasets_and_References.md)) |
| 17 | Should very even comment length count on its own? | **Yes, as a medium signal: below resemblance, but enough to catch modern bots.** Better signals will be looked for (2026-12-24) |
| 17b | How many people may be wrongly flagged? | **A few, if that catches many more bots.** This softens the defensive rule of question 7. The sleep rule goes back to 48 and 96 hours |
| 18 | Where to look next for modern bots: writing style, or behaviour in conversations? | **Writing style now, as a weak signal. Bots agree very much, while people using AI still disagree politely.** Behaviour in conversations is kept for later, because it needs more data (2026-12-24) |
| 19 | How should the same-comment rule treat people who erased their comments? | **The same comment everywhere is BOT only when it is an actual comment. What is shown after erasing does not count** (2026-12-24) |
| 20 | Who checks the labels, and when? Did the lists made by others not make this unnecessary? | **By hand, later, and the weights after that.** The lists did help: about 3,000 accounts labelled by others now test the detector. The check is still needed for the 305 benchmark accounts and hard cases, which only a language model labelled (2026-12-25) |
| 21 | Should swearing and few numbers support the search for modern bots? | **Not to label bots, only to protect people, and weak. Compare all words and symbols, not only these two** (2026-12-26) |
| 22 | Get recent whole threads now, to test behaviour in conversations? | **Yes, and a big sample: download, analyse, delete, repeat** (2026-12-26) |
| 23 | Should ignoring replies be enough for BOT, or always need a second sign? | **Let bigger data decide. Keep downloading, analysing and deleting while the work goes on, and make signals from what is there. A long run on much more data later fixes weights and signals. No separate night process** (2026-12-26). Until then it needs a second sign |
| 24 | Ignore comments that a game or app posts in a person's name? | **Yes, like erased comments. Collect them in a dataset, also with research, and find unknown ones from the rest of the account's history** (2026-12-26) |
| 23b | How to use replies? | **Never alone. They raise the score of an account that other signals suspect. Whether it answers and how fast go together, for old bots** (2026-12-26) |
| 25 | Which banned accounts count as bots? | **All accounts banned by BotBouncer. I need a fixed set of modern bots to compare with** (2026-12-26) |
| 26 | Which accounts are the people? | **Random accounts that the detector's own signals recognise as human, not simply all unreported ones. Accounts that BotBouncer calls human count too. Final test on checked humans and banned bots** (2026-12-26) |
| 27 | What to say when it is not sure? | **"Not sure". Start with a large unsure group and shrink it by finding more sure bots and more sure humans** (2026-12-26) |
| 28 | How many bots may slip into the sure humans? | **The middle rule: about 4% of banned accounts, 16% of random ones** (2026-12-26) |
| 29 | Study the banned accounts with very short comments first? And can homemade bots help? | **Yes, study all of them and improve the system. More data is planned anyway. New signals or better weights are wanted** (2026-12-26). Result: docs/17 |
| 30 | May the detector count where an account writes, such as r/BossFights? | **Yes, as extra support. Never BOT by itself, that would flag many humans** (2026-12-26). Tested: 3.0 points more banned accounts for 0.13 points more random ones (docs/17, "Added later"). Goes in after the December test |
| 31 | How many ordinary accounts may be flagged to catch more bots? | **Test each case and choose the best. Two limits, one for BOT and one for SUSPECT** (2026-12-26). Chosen by tests: 3% for BOT, 5% for SUSPECT. Banned accounts found 35.2% to 42.7%, random 2.4% to 3.3% (docs/17, "Added later: how loose") |

---

<sub>← [Research Evidence](11_Research_Evidence.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Datasets and References](13_Datasets_and_References.md) →</sub>
