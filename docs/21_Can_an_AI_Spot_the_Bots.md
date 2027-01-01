# Can Another AI Spot the Bots Just by Reading?

$`\color{#ff4500}{\large\mathsf{Gemini\ against\ my\ detector}}`$

My detector never really reads, it counts: gaps, lengths, places, words. So what if I just give the comments to a strong AI and ask it, is this a bot? Does it see something that the counting misses? I was really curious about this one, and it ended almost in a tie.

2026-12-27. Script: `scripts/judge_accounts.py`. Raw output: [judge_gemini.txt](results/2025-12/judge_gemini.txt).

| $`\color{#24a0ed}{\Huge\mathbf{0.877}}`$ | $`\color{#e86f00}{\Huge\mathbf{0.849}}`$ | $`\color{#2aa84a}{\Huge\mathbf{0.886}}`$ |
|:---:|:---:|:---:|
| $`\color{#7a8096}{\large\mathsf{my\ detector}}`$ | $`\color{#7a8096}{\large\mathsf{Gemini}}`$ | $`\color{#7a8096}{\large\mathsf{both\ together}}`$ |

> [!NOTE]
> **Abstract.** A large language model (Gemini) is compared with the learned model on 304 identical accounts. Reading alone attains an AUC of 0.849, the learned model 0.877, and their combination 0.886. The differences are not statistically distinguishable at this sample size. Both approaches detect, and miss, largely the same accounts.

## 1. What was done

- **Accounts:** 304 from December 2025, 144 banned by BotBouncer and 160 random ones. All from half B, which the learned model never trained on.
- **Judge:** Gemini Helium (High). It got the newest 40 comments of each account with time, subreddit, and whether it answers a post or a comment. No usernames.
- **No hints:** eight accounts at a time, mixed. It was told there may be any number of bots, also none or all. It answered with a chance from 0 to 100 and its reasons.
- **Compared with:** the learned model inside my detector, on the same accounts. Not the whole detector with all its rules.

## 2. The result: almost a tie

| | AUC | Banned found when 2% / 5% / 10% of random accounts are flagged |
|---|---|---|
| Learned model | 0.877 | 58% / 63% / 72% |
| Gemini, just reading | 0.849 | 53% / 60% / 68% |
| Both together | **0.886** | **62% / 68% / 78%** |

Gemini was never trained on a single one of these accounts, and still it comes this close. And on the other side: a small model of 300 trees that runs on my laptop in no time keeps up with a huge language model.

**But careful:** with 304 accounts these differences are too small to be sure. Learned model against Gemini: between -0.015 and +0.068. Both together against the learned model alone: between -0.013 and +0.033. Zero is inside both, so nobody has won yet.

## 3. They catch the same bots, and miss the same bots

This is the part that fascinates me.

| Called a bot by | Banned (144) | Random (160) |
|---|---|---|
| Gemini (50 or more) | 78 | 4 |
| Learned model | 77 | 3 |
| Both | 68 | 2 |
| At least one | 87 | 5 |

Two completely different ways of looking, one counts and one reads, and they agree on 68 accounts. Adding Gemini brings only 10 new ones.

**57 of 144 banned accounts (40%) are found by neither.** Gemini isn't even in doubt there: for 77% of them it says 10 or less, so "surely a person". Its reasons speak of typos, slang, personal details and real replies.

So who are these 57? Three possibilities, and this test can't tell which:

1. **Really good bots,** which write like people.
2. **Accounts that were people first** and were sold or taken over, with mostly human comments in what was read.
3. **Not bots at all.** BotBouncer could be wrong about some, or it saw something that isn't in the comments, such as posts, the profile, or a group of accounts.

This matters a lot. If many of them are number 3, nobody can ever find 100% of "banned" accounts, and the detector is better than its numbers look.

## 4. What Gemini goes by

Counting the words in its reasons for the banned accounts it caught: bursts, evenly spaced comments, many unrelated subreddits, top-level comments only, generic praise, repeated openings, and typing details like long dashes and curly quotes. Nearly all of that is already measured in my detector. That's probably why the two agree so much.

## 5. What it can't show

- One model, one month, 304 accounts.
- Only accounts with at least 15 comments and without adult topics. Many bots live exactly there, so the numbers don't hold for all of Reddit.
- The "random" accounts may include bots nobody reported. The 2 that both judges flag would be the first to look at.
- The age of the accounts isn't known for December, so the learned model worked without one of its good signals.
- Gemini may have seen Reddit data in its training. Names were hidden, but it can't be ruled out.

## 6. What follows

- **Gemini doesn't go into the detector.** The gain isn't proven, it's slow, and it would send people's comments to a company each time. The detector should run at home.
- **It's a good second opinion,** though. Useful for picking which accounts to look at by hand.
- **Next:** find out who the 57 are. Their age, batch and posts could tell the three possibilities apart. (Done, section 7.)

## 7. Who are the 57? (added later the same day)

I couldn't let this one go. `scripts/who_is_missed.py`, [output](results/2025-12/who_is_missed.txt).

| | Missed by both (57) | Found by one or both (87) | Random (160) |
|---|---|---|---|
| Median age of the account | **1,908 days** | **92 days** | 1,632 days |
| Under 180 days old | 18% | 74% | 10% |
| Comments with a link | 10.3% | 3.6% | 5.5% |
| Score of the learned model (0 is the limit) | -2.07 | 1.82 | -2.49 |

(Age is known for 67% of the banned accounts and 91% of the random ones.)

**The missed ones are old accounts, about 5 years in the median. The found ones are 3 months old.** In nearly every number the missed ones look like random people, not like the other banned accounts.

**Then the comments were read**, five from each account, by Claude Code. That's one reader and few comments, so take it as an impression:

- **Around 10 do something odd:** swapping TikTok referral links, referral codes, only pictures without a word, "PM" again and again in trading subreddits, the same congratulation many times, or helping people in a way that smells like advertising a job service.
- **The rest look like ordinary people,** with hobbies, bad jokes, typos, arguments, and in Arabic, German, Spanish or Filipino too.

**What this means**

- "Brilliant bots that write like people" is the least likely answer. If they were mostly new AI accounts, they wouldn't be 5 years old.
- What's left: **old accounts that were sold or hacked** and did their bot work somewhere else (posts, or another month), **people who spam by hand**, and **wrong bans**. By my own definition a human spammer is HUMAN (docs/10), but every banned account counts as BOT in this study (question 25). Here the two rules collide.
- So the labels aren't clean. If many of the 57 are people, a perfect detector could find only somewhere between 60% and 100% of the banned accounts, and nobody knows where exactly. The 59 to 68% in docs/18 would then be much better than it sounds.
- **That's a guess with a number in it, not a result.** To really know it, the posts of these accounts have to be looked at, and some accounts have to be judged by a human without knowing the label.

**Next:** look at their posts (not only comments), and add some of them to the label check by hand (docs/14).
