# Signals and Weights

Started 2026-12-23. The definition is in [docs/10](10_Definition_and_Dead_Internet_Plan.md). This file decides what we measure and how much each part counts. In the code so far: the "never sleeps" rule, the sleep gradient and the burst gradient (section 5). The weights of the four layers have not changed.

---

## 1. Principles agreed so far

1. **Two ways to be BOT, and either is enough.** The account's own behaviour is automated, or it works together with other accounts as one will.
2. **Working together needs repeated signs.** Shared opinion alone never counts.
3. **Writing style adds to the score but never decides alone.**
4. **Variety can lower the automated score, never the working-together score.**
5. **The label is about now.** Recent behaviour is scored separately from old history.
6. **Too little data gives UNKNOWN.**
7. **Defensive for now.** BOT needs strong evidence. Bots found must still be reported next to people wrongly flagged, because calling everyone HUMAN would also flag no people.

---

## 2. How well each current signal works alone

Measured on the `dev` half: 49 automated bots and 105 humans (`python scripts/signal_strength.py`). AUC is the chance that a random bot scores higher than a random human. 0.5 is useless and 1.0 is perfect.

| Signal | AUC | Reading |
|---|---|---|
| Final score, all combined | 1.00 (rounded) | Ranks these easy bots almost perfectly |
| Username looks like a bot | 0.87 | Inflated: our bot lists were partly built from names |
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

**Could not be tested:** account age, karma, dormancy and most network signals. Their data is missing or needs other accounts, so a 0.50 there means no information, not a bad signal.

**Limits**

- Easy, automated bots from 2014 only. Nothing here applies to directed accounts or language-model bots.
- Only 49 bots, so small differences between signals mean little.
- These are the same accounts used for tuning. The final test needs new ones.

---

## 3. Signal: repeated comments

**Hard rule (owner, 2026-12-24):** an account that posts the same comment everywhere, over a long time, is BOT. SUSPECT is not a real answer here. The assistant had proposed SUSPECT for short identical comments.

**Test:** all 12,227,698 comments from 1 to 11 June 2014 with a known author (`python scripts/identical_comments.py`). Identical means the same text, ignoring capitals and spacing.

| Rule | Accounts caught | Of these, only say "added" |
|---|---|---|
| 20+ comments, 90% identical, any length of time | 51 | 9 |
| 20+ comments, 90% identical, on 5+ days | 27 | 0 |
| **20+ comments, 90% identical, on 7+ days** | **23** | **0** |
| 10+ comments, 90% identical, on 7+ days | 31 | 2 |
| 10+ comments, 80% identical, any length of time | 243 | 84 |

**Review of the 23:** 17 bots, 5 people who had erased their comments, 1 unclear (`data/review_identical_rule.csv`).

- **The time limit matters most.** People trading in game subreddits type "added" many times, but over a few days.
- **Erased comments are the trap.** Some people overwrite old comments with ".", "[deleted]" or a joke, so the archive shows the same text every time. The replies they received answer real statements on many topics, which shows the original text was different.
- **How to avoid it:** erased comments are ignored (question 11, section 4). Our copy of the data has no field saying a comment was edited.

**Limits**

- One reviewer, who also saw the names and the text.
- The numbers 20, 90% and 7 were chosen after seeing this data. They need a test on another month.
- The window is 11 days, so "a long time" could not be tested beyond that.
- The rule is narrow. It catches 7 of the 96 benchmark bots, so other signals must find the rest.

### In the detector

**Decision (owner, 2026-12-24):** the same comment everywhere for a long time is BOT, but only when it is an actual comment. The text that is shown after a comment was erased does not count.

- **Rule:** 20 or more comments, at least 90% the same text, on 7 or more different days. Gives BOT with a score of at least 0.90.
- **Erased comments are left out first.** This covers "[deleted]", "[removed]", ".", "I posted nothing...", "This comment has been overwritten ..." and similar. The *whole* comment must be such a text, except for the known messages of erase tools. So a bot that writes "This comment was automatically removed for violating the rules" still counts.
- **The "edited" mark is used where a source gives it.** Erase tools edit the comments first. If more than half of the repeated comments were edited, the rule does not apply. Our collectors now keep this mark. Our archive copy does not have it, so this part is only tested on made-up data.
- **Erased comments are now ignored by every text signal,** not only here. An account with fewer than 5 comments left is UNKNOWN.

**Test on all 12,227,698 comments** (`python scripts/identical_comments.py measure FOLDER`):

| | Bots, of 17 | People who erased, of 5 | Unclear, of 1 |
|---|---|---|---|
| Rule without protection | 17 | 5 | 1 |
| **Rule in the detector** | **17** | **1** | 1 |

- The one person left replaced every comment with "I like turtles." No list of texts can catch that. The edited mark or the replies they received would.
- Judging erased accounts by the replies they received is decided (question 11), but not in the code yet. It needs whole threads.

**Proposed for near-identical longer text, not yet confirmed:** ignore quotes, commands to other bots and very short comments, then use the share of comments that follow one template.

---

## 4. Erased comments

**Rule (owner, 2026-12-24):** only the comments that are left count. If many are erased, look at who the account replied to and who replied to it, and judge whether the missing comments were something a person or a bot would write. The exact text is not needed. The assistant had proposed UNKNOWN whenever too little text is left.

**Test of the idea:** can other people's replies alone show what an account is? Dev half of the benchmark, 49 bots and 105 humans (`python scripts/context_only.py`).

| Using only the conversation around the account | Bots (median) | Humans (median) | 5 people who erased (median) |
|---|---|---|---|
| Replies received per comment | 0.05 | 0.55 | 0.46 |
| Length of the replies, in characters | 39 | 94 | 90 |
| Share of replies that say "bot" | 17% | 0% | 0% |

- At least 5% of replies say "bot": 25 of 30 bots, 3 of 104 humans, 0 of 5 people who erased. Only accounts with 5 or more replies are counted, which leaves out 19 of the 49 bots.
- **The idea works for open bots.** The five people who erased look like people.
- **It fails for bots that hide.** The four in section 6 received 957 replies, and 4 of them say "bot". People believed them. So human-looking replies must not clear an account by themselves.
- Many of these bots have "bot" in their name, which makes people say it.

### Why people erase, and when

| Finding | Source |
|---|---|
| Reasons given by 156 people, on social media in general: no longer relevant 64%, fixing mistakes 49%, too little attention 29%, cleaning up for a new relationship 23%, for a new job 23%, controversy or harassment 8%, embarrassing 6% | [Minaei et al.](https://arxiv.org/abs/2008.11317) |
| When, same study: 24% of deletions within two minutes, 35% after a week | Same |
| Reddit, three advice subreddits: about half of posts are deleted by their authors, most within the first day and week. Reasons from 30 interviews: keeping it off their profile, problem solved, unhelpful or aggressive replies, no longer relevant | [Reagle 2023](https://doi.org/10.5210/fm.v28i6.13193), from a search summary |
| Tools exist to overwrite a whole history at once, with any text. They edit first and then delete | [Power Delete Suite](https://github.com/j0be/PowerDeleteSuite) |
| Many users erased their histories during the June 2023 protest over API prices. Some said Reddit restored them | Forum posts only, not confirmed |
| Bad actors delete too. On Twitter some accounts deleted in bulk to post over 26,000 tweets a day and avoid limits | [Torres-Lugo et al. 2022](https://arxiv.org/abs/2203.13893) |

So erasing is not evidence of a bot by itself: ordinary people do it often. The owner's guess, hiding one's identity, is one of the real reasons, but not the most common one in the survey.

**To study when newer data arrives:** how often people and bots erase, how soon after posting, all at once or a little at a time, and what sets it off. Arctic Shift files from November 2023 on check every comment again after 36 hours and mark `is_edited` and `was_deleted_later`. Erasing after those 36 hours will not show.

---

## 5. Signal: never sleeps

**Test:** the longest stretch without a single 5-hour pause, for all 138,553 accounts with 20 or more comments (`python scripts/never_sleeps.py`).

| Stretch without a 5-hour pause | Benchmark bots (dev) | Benchmark humans (dev) | All accounts |
|---|---|---|---|
| 24 hours or more | 33 of 49 | 0 of 105 | 872 |
| 48 hours or more | 26 of 49 | 0 of 105 | 102 |
| **72 hours or more** | **24 of 49** | **0 of 105** | **74** |
| 96 hours or more | 21 of 49 | 0 of 105 | 63 |

The human median is 8 hours and the longest is 21.

**Review of the 74:** 39 are benchmark bots. Of the other 35, 30 are bots, 2 look like people and 3 are unclear (`data/review_never_sleeps.csv`).

- **24 hours is too short.** Hundreds of accounts reach it, most of them unreviewed, and people do stay up for a day.
- **The two who look like people** went 93 and 86 hours. They may sleep under 5 hours, share the account, or be automated.
- Quiet bots are missed: a bot that rarely posts leaves long pauses.
- The limits were chosen on this data, by one reviewer who saw the names.

**Hard rule (owner, 2026-12-24):** 72 hours without a 5-hour pause is BOT. 24 hours is not a hard rule, so that no person is called a bot for it.

**Is 48 hours enough?** The owner suggested it, so all 102 accounts that reach 48 hours were reviewed (`python scripts/hard_rules.py`).

| Rule | Accounts | Bots | Look like people | Unclear |
|---|---|---|---|---|
| 48 hours without a 5-hour pause | 102 | 84 | **15** | 3 |
| 72 hours without a 5-hour pause | 74 | 69 | 2 | 3 |
| 48 hours without a 4-hour pause | 72 | 67 | 2 | 3 |
| **48 hours without a 3-hour pause** | **57** | **56** | **0** | **1** |
| 72 hours / 5-hour pause, or 48 hours / 3-hour pause | 76 | 71 | 2 | 3 |

- Some people sleep a little under 5 hours for two nights, and that alone reaches 48 hours.
- The benchmark humans did not show this: none of the 209 reached 48 hours. Only the full population did.
- The 48-hour, 3-hour version was accepted (question 13), and then replaced by the best fit below.

**Are the hard rules enough alone?** No. The identical-comment rule and the last row of the table together find 45 of 96 benchmark bots (25 of 49 dev, 20 of 47 test) and flag 0 of 209 humans. They miss 51 bots, so weighted signals are still needed for the rest.

### Best fit

The owner asked for the best time and break length, with no person flagged (question 13). All combinations of 11 break lengths, from 1 to 8 hours, were tried on 138,553 accounts (`python scripts/fit_sleep_rule.py`). Another 154 accounts near the limits were labelled with **names and hours hidden** (`data/review_sleep_blind.csv`): 146 look like people, 7 are bots, 1 is unclear. That gives 141 known bots.

| Break | Longest any likely person lasted | Bots above that |
|---|---|---|
| 1 hour | 35 hours | 22 |
| 2 hours | 35 hours | 47 |
| 2.5 hours | 38 hours | 57 |
| **3 hours** | **45 hours** | **59** |
| 4 hours | 68 hours | 55 |
| **5 hours** | **93 hours** | **62** |
| 6 hours or more | the whole window | 0 |

**Hard rule in force** (raised for a few hours on 2026-12-24, then restored, see "Full month" below): BOT if active for **48 hours without a 3-hour break, or 96 hours without a 5-hour break**.

| Rule | Bots found, of 141 | Likely people | Unclear |
|---|---|---|---|
| 72 hours / 5-hour break (before) | 69 | 2 | 3 |
| 48 hours / 3-hour break | 56 | 0 | 1 |
| **Both parts of the new rule** | **68** | **0** | **1** |

- **Under 36 hours is never safe,** whatever the break. Someone kept going for 35 hours without even a 1-hour break.
- **72 hours became 96** for the 5-hour break, because two likely people reached 86 and 93 hours.
- **Check on unused accounts:** limits chosen on a random half were tested on the other half, 200 times. With no safety margin, the 3-hour break flagged 0.58 likely people on average. With 15% added it flagged none. For the 5-hour break it was 0.87, and 0.46 with 15% added.
- **So the margins are thin.** Both limits sit only 3 hours above the longest likely person. On a bigger dataset someone will probably pass them, the 96-hour one first. Fit them again on newer data.
- "Likely person" is one reviewer's judgement from five comments. The account that reached 45 and 93 hours never took a 6-hour break in ten days, so it may be a bot or a shared account.

### Full month: raise the limits or not?

The rule was first accepted on the condition that it flags no people. We repeated it on **all of June 2014**, 360,432 accounts with 20 or more comments (`python scripts/sleep_full_month.py`):

| Rule | Bots | Likely people | Unclear or not reviewed |
|---|---|---|---|
| 36 hours / 3-hour break, or 72 hours / 5-hour break | 87 | 12 | 16 |
| 42 hours / 3-hour break, or 84 hours / 5-hour break | 82 | 5 | 11 |
| 48 hours / 3-hour break, or 84 hours / 5-hour break | 81 | 3 | 6 |
| **48 hours / 3-hour break, or 96 hours / 5-hour break (in force)** | **77** | **1** | **3** |
| 60 hours / 3-hour break, or 144 hours / 5-hour break | 67 | 1 | 0 |
| 66 hours / 3-hour break, or 192 hours / 5-hour break | 58 | 0 | 0 |

- The person wrote about 1,490 comments in 188 hours, on topic and nearly all different, with several pauses of 4 to 5 hours. We read 45 of them and still see a person, or several people sharing one account.
- We first raised the limits to 66 and 192 hours, so that no person is flagged.
- **Decision (owner, same day):** a few people wrongly flagged are acceptable if many more bots are caught. So the limits went **back to 48 and 96**: 19 more bots for 1 person.
- Going lower is a bad trade: 48 and 84 hours gains 4 bots for 2 more people, and 36 and 72 gains 10 for 11.
- Of the 19 bots the higher limits skipped, other signals still caught 17. Two were called HUMAN.

### Signal below the hard rule

Longest time without a 3-hour break, for accounts the hard rule does not catch:

| Hours | Bots | Likely people | Suggested strength |
|---|---|---|---|
| 36 to 48 | 6 | 5 | Strong |
| 30 to 36 | 4 | 12 | Medium |
| 24 to 30 | 4 | 33 | Weak |

It never decides alone. Its weight is set together with the others.

### In the detector

- The hard rule is in `src/features/temporal_analyzer.py` and gives BOT with a score of at least 0.90. The signal was added later the same day, see "Replacing the old round-the-clock signal" below.
- **It needs long histories.** A busy bot writes 100 comments in a few hours.

| Newest comments read | Bots the rule finds, of 141 |
|---|---|
| 100 (the old limit) | 4 |
| 250 | 46 |
| 500 | 59 |
| 1,000 | 65 |
| All | 68 |

**No limit (owner, 2026-12-24):** the detector now reads every comment a source offers, page by page. It stops asking after 20 seconds per source and keeps what arrived.

**The older signals still see only the newest 100.** They count events, so on long histories they fire on ordinary busy people. Test with names hidden:

| | 100 comments | Everything, for all signals | Everything for the sleep rule, 100 for the rest (in use) |
|---|---|---|---|
| Benchmark bots called BOT, of 96 | 59 | 70 | 70 |
| Benchmark humans called SUSPECT, of 209 | 6 | 11 | 6 |
| Busy likely people called SUSPECT, of 161 | 38 | **119** | 39 |

- The cause is the old "active around the clock" signal. It counts which hours of the day were ever used, and over many days a person covers most of them. It fired on 152 of the 161 instead of 64.
- No person in these groups was called BOT in any version.
- The middle column was measured with at most 5,000 comments per account.
- The old signal has since been replaced, see below.

**Benchmark with full histories:** 87 of 96 bots (84 before) and 2 of 209 people wrong, unchanged. With names hidden: 70 of 94 bots (58 before) and 0 of 209 people. The rule was fitted on accounts that include these, so expect less on new data.

### Burst: many comments in a short time

**Decision (owner, 2026-12-24):** measure comments *per time*, over the whole history. Many comments over a long time are fine, over a short time they are not. Use a gradient, not a fixed limit.

**Second decision, same day:** 1,000 comments in a week should not be a big deal, so 0.8 is too high. Find a better level.

**Formula in use**

- A very busy person writes up to **N(h) = 70 × h^0.43** comments within h hours. This fits the level that 99.9% of 138,553 accounts stay under: 12 in a minute, 70 in an hour, 275 in a day, 634 in a week.
- **Score = log(count / N) / log(11)**, kept between 0 and 1. The score is 1 above the fastest likely person we found, who reached 10.8 times N.

| 1,000 comments within | First formula | **In use** |
|---|---|---|
| A month | 0 | **0** |
| A week | 0.8 | **0.19** |
| A day | 1 | **0.54** |

**There is no best limit.** At 3 times N or more there are 9 bots and 15 likely people. Above 10.8 times N one bot remains. No speed separates the two groups, so the burst stays a small signal.

**First formula (replaced)**

- A busy person writes up to **N(h) = 30 × h^0.4** comments within h hours. This fits the level that 99% of 138,553 accounts stay under.
- For windows of 1, 5 and 15 minutes, 1, 6 and 24 hours, 3 and 7 days: take the account's highest count, and compare it with N(h).
- **Score = log(count / N) / log(6)**, kept between 0 and 1. The highest window counts.

| Window | 99% of accounts stay under | N(h) | Score is 1 from |
|---|---|---|---|
| 1 minute | 4 | 6 | 35 |
| 5 minutes | 8 | 11 | 67 |
| 1 hour | 30 | 30 | 180 |
| 1 day | 92 | 107 | 642 |
| 7 days | 250 | 233 | 1,397 |

With this first formula, 1,000 comments spread over a month score 0, over a week about 0.8, and in one day 1.

**Bursts are weak evidence.** The fastest accounts are mostly people (`python scripts/fast_posters.py`). 78 fast accounts were labelled with names hidden: 70 look like people, 5 are bots, 3 are unclear (`data/review_fast_posters.csv`).

| Burst score | Accounts | Bots | Likely people | Unclear | Not reviewed |
|---|---|---|---|---|---|
| 0.8 or more | 89 | 22 | 39 | 3 | 25 |
| 1.0 | 45 | 11 | 27 | 2 | 5 |

- The fast people paste long guides, count numbers together in r/counting, write roleplay or tip coins.
- Typing speed does not solve it. Of 67 accounts with over 300 characters a minute for an hour, 50 look like people, because they paste text.
- So the burst keeps its small weight, and can no longer decide a verdict alone. The old code let it.

### Replacing the old round-the-clock signal

The old signal counted which hours of the day were ever used. The new one is the longest time without a 3-hour break: 0 at 24 hours, 1 at 48 hours. Names hidden, full histories:

| | Old signal, burst can decide | Old signal, weak burst | **New signal, weak burst (in use)** |
|---|---|---|---|
| Benchmark bots called BOT, of 95 | 69 | 69 | 69 |
| Benchmark people called SUSPECT, of 209 | 6 | 6 | **0** |
| Busy likely people called SUSPECT, of 161 | 57 | 36 | **0** |
| Fast likely people called SUSPECT or BOT, of 70 | 19 | 6 | 4 |

- `AutoModerator` was left out for speed.
- **Cost:** 15 benchmark bots that were SUSPECT are now HUMAN.
- The 4 people still called BOT repeat the same words ("Heh", "to the moon") or removal messages. The template check decides alone there, against the decision in section 7. It is rebuilt next.

**Benchmark now**

| | Names visible, before | Names visible, now | Names hidden, now |
|---|---|---|---|
| Bots called BOT | 87 of 96 | **75 of 96** | 70 of 94 |
| People called BOT | 2 of 209 | **0 of 209** | 0 of 209 |

With names visible, 12 bots were lost. 15 of the 21 missed bots have a bot-like name. The rule "bot-like name plus some odd timing" had been met by almost everyone, because the old timing signal was noisy, so the name alone was deciding. What a name should count for was question 15.

**After decision 15 (names count little) and the second burst formula:** 74 of 96 bots with names visible, 70 of 94 with names hidden, and 0 of 209 people in both.

---

## 6. Four hidden bots

Found while reviewing section 5: `poslime`, `neutlime`, `neglime` and `PM_ME_YOUR_COCK_` (`python scripts/hidden_bots.py`).

- **They look human.** Casual, varied comments in 132 to 386 subreddits, with 957 replies from others.
- **They never sleep.** Each commented for 120 to 242 hours without a 5-hour pause.
- **They share a hidden trace.** 86% to 90% of their comments contain an invisible character (U+FEFF). Only 771 accounts in the whole window used it at all.
- **They share text.** Pairs of them posted up to 14 identical comments longer than 25 characters.
- **Our detector gives all four SUSPECT at 0.41** from their newest 100 comments, just over the 0.40 line. With 1,000 comments, the new sleep rule makes them BOT.

Several comments talk about a video ("I've watched this video so many times now"), so they were probably copied from YouTube. That is a guess, not checked.

**Why this matters:** these are the first bots in the study that pass as people. They also show that our "human" group may contain hidden bots.

---

## 7. Signal: comments that follow a template

**Decision (owner, 2026-12-24):** a signal, not a hard rule, because people reuse sentences too. Posting the *same* comment everywhere for a long time stays a hard rule (section 3).

**Moderators are HUMAN (owner).** A person who pastes removal messages can be recognised by their ordinary comments elsewhere.

**Test:** 92 accounts paste removal messages in at least 30% of their comments. 12 were already labelled bots (`python scripts/moderators.py`).

| At least 5 different comments... | 80 other accounts | 12 known bots |
|---|---|---|
| in subreddits where they remove nothing (owner's idea) | 49 | 2 |
| that are not removal messages, in any subreddit | **77** | 3 |

- **The idea works.** Counting ordinary comments in the moderator's own subreddit too finds more of them, because many moderators talk there as well.
- **It is not proof.** `AutoModerator` passes because it posts many kinds of message. One other account passes because it has a few human-sounding comments among 1,704 removals, and it never sleeps.
- **It must not cancel a hard rule.** The hidden bots in section 6 also write varied comments everywhere.
- The 80 were not checked one by one. The samples shown look like people.

**Use:** varied ordinary comments lower the template signal. They do not lower the sleep rule.

---

## 8. How we decide that an account is a bot or a person

There is no answer key. Reddit does not say which accounts are bots, so every "bot" or "likely person" here is a judgement by the reviewer (Claude), from reading comments.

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

**Weak points**

- **A bot that writes like a person would be labelled a person.** The four hidden bots looked human until their timing was checked.
- So "0 likely people flagged" means none that *look* like people. It does not prove that no person was flagged, or that everyone else is human.
- **Owner's decision, 2026-12-24:** the model's labels are accepted for now, so that the work can move on. The reviewer is **Claude Opus 5.6**, and the paper must name it.
- **The paper cannot just state that the model is good enough.** It has to show it, by having a person label a sample and reporting the agreement. This can wait until the signals and weights are done.
- Errors are possible, and no amount of care rules them out.
- Only one reviewer has labelled. A second person should label a sample without seeing the first answers, and the agreement should be reported.

---

## 9. Labels made by other people

**Decision (owner, 2026-12-24):** use accounts that are already on lists of bots or people, extract their comments, and study their behaviour. This removes most of the dependence on our own labels.

### Sources

| Group | Who made the label | Accounts with 20+ comments |
|---|---|---|
| Listed bots, June 2014 | Public bot lists (`data/bot_candidates.csv`) | 112: 89 in our benchmark, 23 new |
| Experts, June 2014 | Moderators of r/askscience and r/AskHistorians, who approve each expert tag | 120 |
| Bots, Palmer dataset | A public bot list, comments collected by that author. Newest comments from 2010 to 2020 | 315 |
| People, Palmer dataset | The author read their posts. Mostly 2020 | 110, of which 109 could be tested |

- The June test uses only days **after** the 11-day window on which the rules were fitted.
- Some bots are in both datasets and in our benchmark, so the bot groups are not independent.
- Experts and well-known users are not typical people. Moderators and heavy posters are harder, see below.

### Detector results

| Group | Names visible, called BOT | Names hidden, called BOT |
|---|---|---|
| Experts | **0 of 120** (at most 3.1%) | **0 of 120** |
| Palmer people | **0 of 109** (at most 3.4%) | **0 of 109** |
| Listed bots in the benchmark, new days | 69 of 89 (77.5%) | 63 of 89 (70.8%) |
| Listed bots, new | 13 of 23 (56.5%) | 9 of 23 (39.1%) |
| Palmer bots | 194 of 315 (61.6%) | 160 of 315 (50.8%) |
| Palmer bots that are not in our benchmark | 132 of 222 (59.5%) | 109 of 222 (49.1%) |

- **No person was even SUSPECT.** The detector is safe, but it misses many bots.
- The benchmark gave 77%, so it was too kind. On bots that are not in it, we find 57% (June) and 60% (Palmer) with names visible, and 39% and 49% with names hidden.
- `python scripts/outside_labels.py`, `python scripts/palmer_test.py`

### The lists contain mistakes

- **New June bots:** 10 were missed. Five of them write like ordinary people and have "bot" in their name. A sixth is unclear.
- **Palmer bots:** 121 were missed. We read a random 40: 32 bots, 3 ordinary people, 5 unclear.
- So a list is good evidence, but not certain. The labels are in `data/review_listed_bots.csv`.

### Which behaviour separates them

AUC is the chance that a random bot scores higher than a random person: 1 is perfect, 0.5 is useless. "Beyond" is the share of bots above every person in that dataset.

| Behaviour, newest 100 comments | AUC June | Beyond | AUC Palmer | Beyond |
|---|---|---|---|---|
| **Comments resemble each other** | **0.985** | **89%** | **0.938** | **68%** |
| Few different words | 0.961 | 79% | 0.901 | 58% |
| Similar length | 0.912 | 76% | 0.867 | 59% |
| Same opening words | 0.878 | 65% | 0.875 | 57% |
| Has a link | 0.836 | 78% | 0.799 | 58% |
| Same layout | 0.792 | 49% | 0.596 | 24% |
| Longest time without a 3-hour break (whole history) | 0.782 | 50% | 0.592 | 17% |
| Few subreddits | 0.754 | 0% | 0.634 | 25% |
| Burst (whole history) | 0.632 | 26% | 0.525 | 5% |

- **Resemblance** is measured by compression: how much smaller 50 comments become when they are packed together instead of one by one. Copied parts shrink, new thoughts do not. The typical bot scores 0.83 and the typical person 0.33 to 0.39.
- Six listed accounts that we read as people or unclear were left out of the June bots. No Palmer account was left out.
- `python scripts/known_behaviour.py`

### Resemblance on harder accounts

Our own labels, which include moderators, fast posters and people who rarely sleep. All of June, 64 bots and 231 likely people:

| Resemblance at least | Bots | Likely people |
|---|---|---|
| 0.55 | 56 | 13 |
| 0.65 | 51 | 5 |
| 0.70 | 50 | 3 |
| 0.80 | 40 | 3 |

- The three people at 0.80 or more repeat one word or phrase, or paste tip messages. The next ones count in r/counting or paste moderation notes.
- So resemblance is a strong signal, but not a hard rule alone. It is **not in the code yet**.
- The limits above were looked at on the same accounts, so the final one must be confirmed on newer data.

---

### Two modern datasets, and the biggest gap in the detector

The same test on accounts from after ChatGPT (sources in [docs/13](13_Datasets_and_References.md)). Resemblance in accounts with 20 or more comments:

| Set | Bots at 0.65 or more | People at 0.65 or more |
|---|---|---|
| June 2014 | 85 of 106 | 0 of 120 |
| Palmer 2020 | 226 of 315 | 1 of 110 |
| BotSim-24, simulated | **0 of 426** | 2 of 600 |
| BotBouncer 2026 | **0 of 202** | 1 of 290 |

- **Resemblance finds simple bots and misses modern ones.** Modern bots write every comment new, and score like people (0.38 and 0.39, people 0.36 and 0.37).
- It is still safe: 4 of 1,120 people. One of them is `PoliticsModeratorBot`, a bot that BotSim-24 lists as a person.

### Resemblance in the detector

**Decision (owner, 2026-12-24):** a strong signal with real weight, but never enough alone. Keep many signals, reform old ones and add new ones.

- It replaces the old template check, which compared only neighbouring comments and decided alone.
- **Score:** 0 at a resemblance of 0.50, 1 at 0.80. Uses the newest 50 comments, needs 10, and skips erased ones.
- **Weight:** a full score gives 0.90 in the text layer.
- **BOT needs 0.65 or more and one second sign:** links in at least 80% of comments, comments of nearly the same length (spread 0.45 or less), or 30 hours or more without a 3-hour break. Without one, the account is SUSPECT.
- Fast posting was tried as a second sign and removed. It wrongly made people BOT who count in r/counting or paste a phrase.

**Results at that point**, with the 66 and 192 hour limits and without even length (names visible / hidden):

| Set | Bots called BOT, before | Now | People called BOT, now |
|---|---|---|---|
| Our benchmark | 74 of 96 / 70 of 94 | **80 of 96** / 73 of 94 | 0 of 209 |
| June 2014, listed bots and experts | 82 / 72 of 106 | **88** / 77 of 106 | 0 of 120 |
| Palmer 2020 | 194 / 160 of 315 | **203** / 178 of 315 | 0 of 109 |
| BotSim-24 | not measured | **0 of 426** | 1 of 600, which is `PoliticsModeratorBot` |
| BotBouncer 2026 | not measured | **0 of 202** | 0 of 290 |
| Our own labels, hard cases | not measured | 56 of 64 | 2 of 231 |

- June 2014, Palmer 2020 and our own labels were used to choose the limits. BotSim-24 and BotBouncer 2026 were looked at before the final code, but no limit was changed for them.
- The two people still called BOT among the hard cases repeat one word or phrase, so their comments also have the same length. For such accounts the length is not an independent sign.
- `python scripts/all_sets.py`, `python scripts/own_labels.py`

### Similar length: the first sign that also works on modern bots

Spread of comment lengths, divided by the mean. AUC, bots against people:

| June 2014 | Palmer 2020 | BotSim-24 | BotBouncer 2026 |
|---|---|---|---|
| 0.913 | 0.867 | 0.808 | 0.782 |

| Spread at most | BotBouncer bots, of 202 | BotBouncer people, of 290 | BotSim people, of 600 |
|---|---|---|---|
| 0.45 | **66** | **0** | 13 |
| 0.50 | 77 | 0 | 21 |

- No other behaviour we measured is above 0.72 on both modern sets.
- The 13 BotSim people have not been read yet. They may be real people or wrong labels.
- It started as a second sign only. Question 17 asked whether it should count on its own, see below.

### Even length in the detector

**Decision (owner, 2026-12-24):** a medium signal, weaker than resemblance but strong enough to catch modern bots. A few people may be flagged, if many bots are caught.

- **Rule:** spread of 0.45 or less with 20 or more comments, 0.35 or less with 10 to 19. The mean length must be 60 characters or more, because one-word comments are even without meaning anything.
- **Weight:** it lifts the score to just over the BOT line (0.65). Resemblance with a second sign gives 0.70 or more.
- **It counts alone.** Modern bots show no other sign that we can measure, so asking for a second one would catch almost none of them.

**What it costs: ordinary accounts** (`python scripts/even_length.py`). Of 34,752 random accounts from June 2014 with 20 or more comments, 95 meet the rule. We read three comments of each:

- About 47 look like ordinary people. That is **1.4 in 1,000 accounts**.
- The rest are mostly openly automated accounts, and a few people who paste removal messages or links.
- For accounts with 10 to 19 comments, 87 of 31,969 meet the rule (2.7 in 1,000). These were not read.

**The 13 BotSim "people" were read.** Ten are news outlets posting article summaries (CNN, Bloomberg, Newsweek and others), one is `PoliticsModeratorBot`, and two paste news excerpts. None is a person chatting.

**Results with even length added** (before the next signal), names visible / hidden:

| Set | Bots called BOT, before | Now | People called BOT, now |
|---|---|---|---|
| **BotBouncer 2026, 20+ comments** | 0 of 202 | **64** / 65 of 202 | 0 of 290 |
| **BotBouncer 2026, 10 to 19 comments** | not measured | **59** / 59 of 227 | 0 of 168 |
| BotSim-24, 20+ comments | 0 of 426 | **0** / 0 of 426 | 13 of 600, listed above |
| BotSim-24, 10 to 19 comments | not measured | 0 / 0 of 137 | 5 of 297 |
| Our benchmark | 80 of 96 / 73 of 94 | **84** / 79 of 94 | 0 of 209 |
| June 2014, listed bots and experts | 88 / 77 of 106 | **93** / 83 of 106 | 0 of 120 |
| Palmer 2020 | 203 / 178 of 315 | **227** / 205 of 315 | 1 of 109 |
| Our own labels, hard cases | 56 of 64 | 58 of 64 | 5 of 231 |

- **Together: 123 of 429 modern banned accounts (29%), and 0 of 458 verified people.**
- **It does not find bots written by GPT-4o-mini in BotSim-24.** Their lengths vary more.
- The limits were chosen while looking at these same sets, so the result must be confirmed on new data.
- **Easy to avoid.** A bot that varies its length escapes. The signal needs others beside it.
- We do not know how many of the banned accounts are programs. Some may be human spammers.

---

### Writing habits: agreeing, and never saying "I"

**Decision (owner, 2026-12-24):** look at how modern bots write. Bots agree very much, while a person who uses AI can still disagree, politely. Use it as a weak signal.

**Test** (`python scripts/writing_habits.py`), accounts with 10 or more comments: 992 modern bots and 1,355 people. AUC above 0.5 means bots do it more, below 0.5 people do.

| Habit | BotSim-24 | BotBouncer 2026 |
|---|---|---|
| Opens by agreeing ("exactly", "true", "I agree") | 0.73 | 0.52 |
| Disagrees | 0.43 | 0.33 |
| **Agrees minus disagrees** | **0.76** | **0.60** |
| **Says I, me or my** | **0.12** | **0.26** |
| Swears | 0.19 | 0.36 |
| Uses numbers | 0.15 | 0.30 |
| Long dash | 0.77 | 0.52 |
| Ends without a full stop | 0.16 | 0.64 |
| Asks questions | 0.78 | 0.41 |

- **The owner's idea holds in both sets,** but is weak alone.
- **Rarely speaking of oneself is the strongest habit.** Modern bots say "I" in 8% and 19% of comments, people in 25% and 33%.
- Swearing and using numbers also lean the same way in both sets. They are not used yet.
- Long dashes, full stops and questions point different ways in the two sets, so they are not safe signs.
- On the older sets these habits do not work. Simple bots do not write like this.

**Rule in the detector:** it never decides alone. It supports comments of *fairly* even length (spread 0.70 or less) when all of this holds:

- agrees at least 5 percentage points more often than it disagrees,
- says I, me or my in at most 15% of comments,
- has 15 or more comments, with a mean length of 60 characters or more.

**Chosen on one half, checked on the other,** accounts that even length alone does not find:

| | Bots, half A | People, half A | Bots, half B | People, half B |
|---|---|---|---|---|
| BotSim-24 | 130 of 279 | 2 of 452 | 135 of 284 | 7 of 445 |
| BotBouncer 2026 | 10 of 218 | 0 of 237 | 15 of 211 | 2 of 221 |

- We looked at both halves and at the cost below before settling on 0.70, so half B is not a clean test. A wider limit found more bots, but more people too.
- Without the agreeing part, the best version found 92 bots for 9 people in half B. With it, a version of about the same strength found 88 for 3.

**What it costs:** 39 of 46,343 random accounts from June 2014 (0.8 in 1,000), nearly all ordinary people (`python scripts/agreeable.py`). In the modern sets, 11 people were newly called BOT. All 11 were read, and all look like ordinary people writing short political comments.

**Results now**, names visible:

| Set | Bots, even length only | **Bots, now** | People called BOT, now |
|---|---|---|---|
| **BotBouncer 2026** | 123 of 429 | **148 of 429 (34%)** | 2 of 458 |
| **BotSim-24** | 0 of 563 | **265 of 563 (47%)** | 27 of 897 |
| Both modern sets | 123 of 992 | **413 of 992 (42%)** | 29 of 1,355 |
| Our benchmark | 84 of 96 | 84 of 96 | 0 of 209 |
| June 2014, listed bots and experts | 93 of 106 | 93 of 106 | 0 of 120 |
| Palmer 2020 | 227 of 315 | 227 of 315 | 1 of 109 |
| Our own labels, hard cases | 58 of 64 | 58 of 64 | 6 of 231 |

- Of the 27 BotSim people, 13 were read before (ten news outlets, one bot, two that paste news) and 9 now (ordinary people). Five were not read.
- **Most of the gain is on simulated bots.** They were all written by one model with one kind of instruction, so they share a style. On real banned accounts the gain is smaller, 25 of 429.
- Most of these comments are about news and politics. Other topics may differ.

### For later: how accounts behave in conversations

**Decision (owner, 2026-12-24):** keep this for when more data is available. It should be harder to fake than writing style. To measure, with whole threads:

- Does the account ever answer when someone replies to it?
- How fast does it reply, and is the delay always about the same?
- Does its reply fit what the other person said, or could it stand anywhere?
- Does it change its mind, ask back, or remember earlier parts of the conversation?
- How do others react: do they call it a bot, or ignore it?
- Does it return to the same people or subreddits?

**Needs:** complete threads with reply times, from recent months. The datasets we have hold only the accounts' own comments.

---

## 10. How each rule changed

Every version, so that nothing has to be pieced together. Dates are 2026-12-24 unless noted.

### Never sleeps

| Version | Rule for BOT | Why it changed |
|---|---|---|
| V1 | Hours of the day that were ever used | Fired on ordinary busy people |
| 1 | 72 hours without a 5-hour break (question 12) | Flagged two likely people at 86 and 93 hours |
| 2 | 48 hours without a 3-hour break, or 96 without a 5-hour break (question 13) | The full month showed one likely person above it |
| 3 | 66 hours without a 3-hour break, or 192 without a 5-hour break | Flagged nobody, but skipped 19 bots |
| **4, in force** | **48 / 3 or 96 / 5 again** (question 17b) | The owner accepts a few people for many more bots |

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
| 1 | 0.8 | The owner: too high, people do comment that often |
| **2, in force** | **0.19** | Level that 99.9% of accounts stay under |

### Other changes

| Topic | Before | In force | Question |
|---|---|---|---|
| Bot-like name | With any odd timing, gave BOT | Small signal, never enough | 15 |
| Comments read | Newest 100 | All, with no limit | 14 |
| Even comment length | Not measured | Added as a second sign, then allowed to decide alone | 17 |
| Agreeing, not saying "I" | Not measured | Weak signal, supports fairly even length | 18 |
| Wrongly flagged people | Defensive, avoid them | A few are acceptable for many more bots | 7, then 17b |
| Who labels | Claude Opus 5.6 only | Also lists and datasets made by others. A person will check 50 | 14b, 15c |

### Benchmark after each change

305 accounts from June 2014, names visible / hidden:

| Code | Bots called BOT | People called BOT |
|---|---|---|
| Full histories read, sleep rule version 2 | 87 of 96 / 70 of 94 | 2 / 0 of 209 |
| New sleep and burst signals | 75 / 70 | 0 / 0 |
| Softer burst, names count little | 74 / 70 | 0 / 0 |
| Resemblance, sleep rule version 3 | 80 / 73 | 0 / 0 |
| Even length, sleep rule version 4 | 84 / 79 | 0 / 0 |
| Agreeing and not saying "I" | 84 / 79 | 0 / 0 |
| Same comment everywhere, erased comments ignored | **84 / 79** | **0 / 0** |

---

## 11. Discussion log

Question numbers continue from docs/10.

| No. | Question | Answer |
|---|---|---|
| 7 | Which mistake is worse: calling a person a bot, or missing a bot? | **Calling a person a bot is worse. Defensive for now.** Much human behaviour can look like a bot's, and those people must still be HUMAN. The owner first leaned towards an aggressive approach, so as not to miss smart bots, and may revisit this once signals and weights are decided (owner, 2026-12-23) |
| 8 | Which kind of bot first? | **Automated single accounts.** Groups working together come later (owner, 2026-12-23) |
| 9 | Which years? | **Every useful source and year.** Storage is not a limit, because the owner will free up space (owner, 2026-12-23) |
| 10 | Is an account that posts the identical comment every time a BOT, or only SUSPECT? | **BOT, as a hard rule**, when it goes on for a long time. A person repeats themselves, but not literally the same text everywhere for that long (owner, 2026-12-24) |
| 11 | Should erased comments be ignored? | **Yes. Only the comments that are left count.** When many are erased, use the conversation around them to judge whether a person or a bot wrote them. Also study why and when people erase (owner, 2026-12-24) |
| 12 | Is an account that never sleeps a BOT? | **Yes, at 72 hours without a 5-hour pause. 24 hours is not a hard rule.** The owner also suggested 48 hours, but that flags 15 accounts that look like people, so it is still open (owner, 2026-12-24) |
| 13 | Should 48 hours without a 3-hour break also mean BOT? | **Yes, if it flags no people. Then find the best time and break length and use that.** Result: 48 hours / 3-hour break, or 96 hours / 5-hour break (owner, 2026-12-24) |
| 14 | Is a moderator who pastes the same message a bot? Are templates a hard rule? | **HUMAN, recognised by their ordinary comments elsewhere. Templates are a signal, not a hard rule.** Also: read every available comment, with no limit (owner, 2026-12-24) |
| 14b | How should bursts count, and who labels? | **Comments per time, over the whole history, as a gradient. Old signals may be changed the same way.** The model's labels are accepted for now (owner, 2026-12-24) |
| 15 | What does a bot-like name count for? | **Never enough. A small signal**, because people pick such names, and hidden bots do not (owner, 2026-12-24) |
| 15b | Is 1,000 comments in a week a big deal? | **No.** The burst formula was relaxed, see section 5 |
| 15c | How do we become certain who is a bot? | **Use lists made by others together with our histories, and study behaviour there.** Publish about 50 of the model's labels, so that anyone can check them. The owner will take part in labelling |
| 16 | Should resemblance between comments be the main text signal? | **An important, strong signal with weight, not necessarily the main one. A high score needs another sign** (owner, 2026-12-24) |
| 16b | Which data should be used? | **Also bot lists and any other datasets that can be found**, not only the archives. Every source must be referenced in the reports ([docs/13](13_Datasets_and_References.md)) |
| 17 | Should very even comment length count on its own? | **Yes, as a medium signal: below resemblance, but enough to catch modern bots.** Better signals will be looked for (owner, 2026-12-24) |
| 17b | How many people may be wrongly flagged? | **A few, if that catches many more bots.** This softens the defensive rule of question 7. The sleep rule goes back to 48 and 96 hours |
| 18 | Where to look next for modern bots: writing style, or behaviour in conversations? | **Writing style now, as a weak signal. Bots agree very much, while people using AI still disagree politely.** Behaviour in conversations is kept for later, because it needs more data (owner, 2026-12-24) |
| 19 | How should the same-comment rule treat people who erased their comments? | **The same comment everywhere is BOT only when it is an actual comment. What is shown after erasing does not count** (owner, 2026-12-24) |
| 20 | Who checks the labels, and when? Did the lists made by others not make this unnecessary? | **The owner will do it later, and the weights after that.** The lists did help: about 3,000 accounts labelled by others now test the detector. The check is still needed for our own 305 benchmark accounts and hard cases, which only a language model labelled (owner, 2026-12-25) |
