# Can Another AI Spot the Bots Just by Reading?

<samp>Gemini against my detector</samp>

My detector never really reads, it counts: gaps, lengths, places, words. So what if I just give the comments to a strong AI and ask it, is this a bot? Does it see something that the counting misses? I was really curious about this one, and it ended almost in a tie.

2026-12-27. Script: `scripts/judge_accounts.py`. Raw output: [judge_gemini.txt](results/2025-12/judge_gemini.txt).

| $`\Huge\mathbf{0.877}`$ | $`\Huge\mathbf{0.849}`$ | $`\Huge\mathbf{0.886}`$ |
|:---:|:---:|:---:|
| my detector | Gemini | both together |

> **Abstract.** A large language model (Gemini) is compared with the learned model on 304 identical accounts. Reading alone attains an AUC of 0.849, the learned model 0.877, and their combination 0.886. The differences are not statistically distinguishable at this sample size. Both approaches detect, and miss, largely the same accounts.

<details>
<summary><b>Contents</b></summary>

- [1. What was done](#1-what-was-done)
- [2. The result: almost a tie](#2-the-result-almost-a-tie)
- [3. They catch the same bots, and miss the same bots](#3-they-catch-the-same-bots-and-miss-the-same-bots)
- [4. What Gemini goes by](#4-what-gemini-goes-by)
- [5. What it can't show](#5-what-it-cant-show)
- [6. What follows](#6-what-follows)
- [7. Who are the 57? (added later the same day)](#7-who-are-the-57-added-later-the-same-day)

</details>

## 1. What was done

So the idea is really simple: same accounts, two judges, and then look who is better.

- **Accounts.** 304 from December 2025, of which 144 were banned by BotBouncer and 160 drawn at random. All of them belong to half B, which was withheld from the training of the learned model.
- **Judge.** Gemini Helium (High). It received the newest 40 comments of each account, with time, subreddit, and whether the comment answers a post or another comment. Usernames were removed.
- **Blinding.** Eight accounts at a time, mixed. It was told there may be any number of bots, also none or all. For each account it returned a probability from 0 to 100 together with its reasons.
- **Comparison.** The learned model inside my detector, on identical accounts. Not the whole detector with all its rules.

## 2. The result: almost a tie

| | AUC | Banned found when 2% / 5% / 10% of random accounts are flagged |
|---|:---:|:---:|
| Learned model | 0.877 | 58% / 63% / 72% |
| Gemini, just reading | 0.849 | 53% / 60% / 68% |
| *Both together* | **0.886** | **62% / 68% / 78%** |

Gemini was never trained on a single one of these accounts and it still comes this close, which is kind of crazy. But also the other way around: a small model of 300 trees, which runs on my laptop in no time, keeps up with a huge language model.

**Statistical caution.** With 304 accounts the observed differences do not reach significance. The interval for the learned model against Gemini extends from -0.015 to +0.068, and for the combination against the learned model alone from -0.013 to +0.033. Both contain zero, so nobody has won yet.

## 3. They catch the same bots, and miss the same bots

This is the part that fascinates me.

| Called a bot by | Banned (144) | Random (160) |
|---|:---:|:---:|
| Gemini (50 or more) | 78 | 4 |
| Learned model | 77 | 3 |
| *Both* | 68 | 2 |
| *At least one* | 87 | 5 |

So these are two totally different ways of looking, one only counts and the other one only reads, and still they agree on 68 accounts. The marginal contribution of Gemini is 10 additional detections.

> **57 of 144 banned accounts (40%) are found by neither.**

And Gemini isn't even in doubt there. For 77% of them it assigns 10 or less, which is like saying "surely a person", and it justifies that with typos, slang, personal details and real replies.

So who are these 57? Three explanations are consistent with the data, and this experiment cannot discriminate between them:

1. **Really good bots,** which write like people.
2. **Accounts that were people first** and were later sold or taken over, so that the comments under examination are predominantly human.
3. **Not bots at all.** BotBouncer may have erred, or it relied on evidence that isn't in the comments, such as posts, the profile, or a group of accounts.

It matters a lot which one it is. If many of them are number 3, then a recall of 100% on "banned" accounts is unattainable in principle, and the detector is better than its numbers look.

## 4. What Gemini goes by

I counted the words in its reasons for the banned accounts it caught. The recurrent criteria are temporal bursts, evenly spaced comments, a multitude of unrelated subreddits, exclusively top-level comments, generic praise, repeated openings, and typographic details such as long dashes and curly quotes.

But nearly all of that is already measured in my detector. That's probably why the two agree so much.

## 5. What it can't show

- **Scope.** One model, one month, 304 accounts.
- **Selection.** Only accounts with at least 15 comments and without adult topics were included. Many bots live exactly there, so the numbers don't hold for all of Reddit.
- **Label contamination.** The "random" accounts may include bots nobody reported. The 2 that both judges flag would be the first to look at.
- **A missing covariate.** Account age is not available for December, so the learned model worked without one of its good signals.
- **Prior exposure.** Gemini may have seen Reddit data in its training. Names were hidden, but it can't be ruled out.

## 6. What follows

- **Gemini doesn't go into the detector.** The improvement is unproven, the procedure is slow, and it would transmit people's comments to a company each time. I want the detector to run at home.
- **But as a second opinion it's good,** like for picking which accounts to look at by hand.
- **Next:** find out who the 57 are. Their age, batch and posts could tell the three possibilities apart. (Done, section 7.)

## 7. Who are the 57? (added later the same day)

I couldn't let this one go. Script: `scripts/who_is_missed.py`, [output](results/2025-12/who_is_missed.txt).

| | Missed by both (57) | Found by one or both (87) | Random (160) |
|---|:---:|:---:|:---:|
| Median age of the account | **1,908 days** | **92 days** | 1,632 days |
| Under 180 days old | 18% | 74% | 10% |
| Comments with a link | 10.3% | 3.6% | 5.5% |
| Score of the learned model (0 is the limit) | -2.07 | 1.82 | -2.49 |

<sub>Age is known for 67% of the banned accounts and 91% of the random ones.</sub>

**The missed ones are old accounts, about 5 years in the median, and the found ones are 3 months old.** On nearly every measured dimension the missed accounts are closer to the random population than to the other banned accounts.

**Then the comments were read,** five from each account, by Claude Code. That constitutes a single reader and a small sample, so take it as an impression and not as a measurement:

- **Around 10 do something odd,** like swapping TikTok referral links, referral codes, only pictures without a word, "PM" again and again in trading subreddits, the same congratulation many times, or helping people in a way that smells like advertising a job service.
- **The rest look like ordinary people,** with hobbies, bad jokes, typos, arguments, and in Arabic, German, Spanish or Filipino too.

### So what does this mean?

"Brilliant bots that write like people" is the least plausible hypothesis. If they were mostly new AI accounts, they wouldn't be 5 years old. What remains is **old accounts that were sold or hacked** and did their bot work somewhere else (posts, or another month), **people who spam by hand**, and **erroneous bans**.

And here two of my own rules collide: a human spammer is HUMAN by my definition (docs/10), but every banned account counts as BOT in this study (question 25).

Consequently the reference labels are contaminated. If many of the 57 are people, the attainable recall of a perfect detector lies somewhere between 60% and 100%, and nobody knows where exactly. The 59 to 68% in docs/18 would then be much better than it sounds.

> **That's a guess with a number in it, not a result.** To really know it, the posts of these accounts have to be looked at, and some accounts have to be judged by a human without knowing the label.

**Next:** look at their posts (not only comments), and add some of them to the label check by hand (docs/14).

---

<sub>← [The Story of the Open Record](20_The_Story_of_the_Open_Record.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Reading Instead of Counting](22_Text_Network.md) →</sub>
