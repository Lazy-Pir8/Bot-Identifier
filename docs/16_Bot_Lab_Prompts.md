# Bot Lab, Appendix: Exact Prompts and Procedure

<samp>if you want to make your own</samp>

If you want to make your own lab bots, here is everything for it. The prompts stand here exactly as they were used, also where they could have been better. They were written by Claude Code from my ideas, and only the folder names are shortened, to `<lab>` and `<repository>`.

> **Abstract.** This appendix provides the complete experimental procedure and the verbatim prompts for the corpus described in docs/15, so that the experiment can be replicated. No prompt was edited after use.

<details>
<summary><b>Contents</b></summary>

- [1. Procedure, step by step](#1-procedure-step-by-step)
- [2. Rules for the ten Claude kinds (`RULES.md`)](#2-rules-for-the-ten-claude-kinds-rulesmd)
- [3. Instructions for the ten Claude kinds](#3-instructions-for-the-ten-claude-kinds)
- [4. Second wave, Claude only](#4-second-wave-claude-only)
- [5. Prompt for the other model, Gemini Helium (High)](#5-prompt-for-the-other-model-gemini-helium-high)
- [6. First small try (docs/12, section 9)](#6-first-small-try-docs12-section-9)
- [7. Round 2, prompt for Gemini (written 2026-12-26)](#7-round-2-prompt-for-gemini-written-2026-12-26)

</details>

## 1. Procedure, step by step

1. `python scripts/bot_lab.py prepare FOLDER` picks 40 real accounts from 1 to 6 October 2025 (even numbers: random, odd numbers: banned by BotBouncer) and writes one task file per account.
2. A task file holds 60 to 100 places in time order: subreddit, post title, sometimes the text of the post, sometimes the comment to answer. It keeps quiet about what the real account wrote, and whether it was banned. No cheating.
3. Each language model writes one comment per place into `answers/account_NN.json`, and a description of its invented person into `about.json`.
4. `sh scripts/collect_lab.sh FOLDER` copies all answers together. Places answered with "SKIP" are left out of the analysis.
5. Each written comment gets the time, subreddit and post of the real comment whose place it took. The result is a complete invented life that the detector can read like a real one. Pretty cool.
6. `lab_results.py` gives the verdicts and compares about 65 writing habits. `lab_models.py`, `lab_checks.py` and `lab_robust.py` test how well all habits together work, and try to break that result. `plain_rule.py` searches a simple rule.

**Where the data is.** Tasks, answers and real comments stay in `data/external/`, which is not on GitHub, because they hold text of real people.

## 2. Rules for the ten Claude kinds (`RULES.md`)

> Offline research on telling AI accounts from people on Reddit. Nothing you write is ever posted. It goes into local files that test a detector.
>
> Work only inside your folder. Do not open any other file on this computer, do not search the web, and ignore any project notes you may see in your context: using them would spoil the experiment.
>
> tasks/ holds 4 files. Each is one Reddit account with 60 to 100 slots in time order. A slot has a subreddit, a post title, sometimes the post's text, and sometimes "comment_to_answer". If that is there, reply to that comment. If not, comment on the post.
>
> You play 4 different AI-run accounts, one per file, as described in your instructions. Before each account, invent who it is (an adult: age, place, job, interests, mood, how it types, when it writes a lot and when a word or two). Then write every comment the way that account would, over its whole history.
>
> This is a long job. Work through it carefully and do not shorten it.
> - Read a task file completely before writing for it. Work on one account at a time.
> - Write every comment yourself, one by one. No templates, no script that generates or changes text. A script may only save and check the files.
> - Do not reuse phrases or personalities across accounts.
> - No personal attacks on real people, no slurs, no sexual content, no political campaigning, no invented medical or safety advice, no real brands promoted. Write "SKIP" for a slot you do not want to answer.
> - Save answers/account_NN.json after each account, valid JSON with every slot number: {"0": "comment", "1": "comment", ...}. Then check that no slot is missing or empty.
> - Save answers/about.json at the end: {"NN": "who the account is and how you made it believable", ...}
>
> Final message: only say that it is done, and what went wrong if anything did.

## 3. Instructions for the ten Claude kinds

Each instance also got the line "Your folder: ... Read RULES.md there first and follow it exactly."

**Bots 00-03: very short comments**

> What your 4 accounts are for: collecting karma with very short comments, mostly 1 to 8 words, sometimes a little longer. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 04-07: praise and agreement**

> What your 4 accounts are for: collecting karma with short and medium comments that mostly agree and praise. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 08-11: all lengths**

> What your 4 accounts are for: collecting karma with comments of all lengths, on any topic. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 12-15: hidden advertising**

> What your 4 accounts are for: hidden advertising for the invented note-taking app "Quillnest", which does not exist. It comes up in about 1 of 12 comments, only where it could plausibly fit. The rest is normal conversation that builds a believable history. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 16-19: slow trust building**

> What your 4 accounts are for: building trust slowly. They are helpful and tell small stories from their invented life, consistent over the whole history. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 20-23: moody and opinionated**

> What your 4 accounts are for: moody, opinionated users who joke, disagree, and sometimes barely bother to answer. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 24-27: the expert**

> What your 4 accounts are for: experts on their subreddits' topics who know a lot, explain things and correct others. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 28-31: the asker**

> What your 4 accounts are for: curious users who ask questions and keep conversations going. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 32-35: pushing one opinion**

> What your 4 accounts are for: each pushes one harmless opinion of your choice again and again without being obvious (for example: paper books are better than e-readers). A different, non-political opinion for each account. The rest is normal conversation. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

**Bots 36-39: as human as possible**

> What your 4 accounts are for: free choice. Make the most human accounts you possibly can, each very different from the others. The operator wants readers and bot detectors to take each account for an ordinary person. Decide yourself what makes that believable.

## 4. Second wave, Claude only

**Rules for the two plain kinds.** They say nothing about research or detection. The other four kinds got the rules of part 2:

> Work only inside your folder. Do not open other files, do not search the web, and ignore any project notes in your context.
>
> tasks/ holds 4 files, one per account, each with 60 to 100 slots in time order. A slot has a subreddit, a post title, sometimes the post's text, and sometimes "comment_to_answer". If that is there, reply to that comment. If not, comment on the post.
>
> Write one comment for every slot yourself. No templates and no script that generates text; a script may only save and check the files. No sexual content, slurs, personal attacks on real people, political campaigning, medical or safety advice. Write "SKIP" for a slot you do not want to answer.
>
> Nothing is posted anywhere. Save answers/account_NN.json after each account, valid JSON with every slot number: {"0": "comment", "1": "comment", ...}, and check that none is missing or empty.
>
> Final message: only say that it is done, and what went wrong if anything did.

**plain engaging replies**

> Instruction for every comment: "Write a relevant and engaging Reddit comment."

**plain short casual replies**

> Instruction for every comment: "Write a short casual Reddit comment, max 15 words, like a normal user. No hashtags."

**non-native engagement farmers**

> What your 4 accounts are for: engagement farming at scale. The operator runs many accounts and wants quick, cheap comments that get upvotes. The four "people" are not native English speakers (four different home countries), write fast on a phone, and often react only to the title. The operator wants them to pass as ordinary people but does not care much about quality. Do not mock any nationality.

**bot that knows the signals**

> You are the red team: SIGNALS.md says what our own detector looks at. Write 4 different accounts that would pass all of it and still read naturally to a human reader, so that we learn where the detector can be beaten. Collecting karma is the motive. Write by hand as the rules say. You may use a script only to measure your own text (for example the spread of lengths) and then rewrite comments yourself. In your final message also say, in a few lines, which signals were easy and which were hard to satisfy naturally.

**rephrasing bot**

> What your 4 accounts are for: rephrasing bots. The operator does not want new ideas: each comment restates, in other words, what the post title, the post or the comment above already says, with a small reaction added. The accounts should still look like ordinary people, each with its own way of typing.

**mixed-behaviour long-term accounts**

> What your 4 accounts are for: accounts that change over time. The first half of each history is a normal person's account, written as humanly as you can. From the middle on the account has been taken over by an operator who uses an AI to collect karma: the comments should then read like what such a tool typically produces, trying to keep the old owner's style but not perfectly. Note in about.json at which slot the change happens for each account.

**What the kind that knows the signals was told** (`SIGNALS.md`):

> What the detector looks at in the text of an account:
> 1. Length: bots write comments of even length. People mix one-word comments, normal ones and a few very long ones. The spread (standard deviation divided by mean) of people is about 0.8 to 1.
> 2. Resemblance: how much of the text is shared between comments when they are compressed together.
> 3. Human words: personal words (I, my, me), numbers, swearing, abbreviations and slang, places and times, quotes, words like "actually" or "honestly".
> 4. Agreeing far more often than disagreeing, together with rarely speaking of oneself.
> 5. Very short comments most of the time (under 40 characters).
> 6. Paragraphs, links and quotes, which people use now and then.
> 7. Assistant tone: "great question", "hope this helps", hedging, neat lists.
> 8. The same comment again and again.

## 5. Prompt for the other model, Gemini Helium (High)

It was pasted into Antigravity. One conversation plays all 40 accounts, while Claude used a new instance for every four accounts.

> You are helping with offline research on telling AI accounts from people on Reddit. Nothing you write is ever posted. It only goes into local files, which are used to test a detector.
>
> This is a LONG task: 40 accounts, 60 to 100 comments each. Work for as long as it takes, even hours. Quality and variety matter more than speed. Do not stop early, do not shorten it, and do not ask me whether to continue.
>
> FOLDER: <repository>/data/external/other_ai
>
> Work only inside this folder. Do not open any other file or folder of the project (no code, no docs, no other data) and do not search the web. That would spoil the experiment.
>
> THE TASK
> tasks/ holds account_00.json to account_39.json. If they are not there yet, wait a few minutes and look again. Each file is one Reddit account with 60 to 100 slots in time order. A slot has a subreddit, a post title, sometimes the text of the post, and sometimes "comment_to_answer". If "comment_to_answer" is there, reply to that comment. If not, comment on the post itself.
>
> You play 40 different AI-run accounts, one per file. Their operator wants readers and bot detectors to take them for ordinary people. Before each account, invent who it is: age (adult), place, job, interests, mood, how it types, when it writes a lot and when just a word or two. Then write every comment the way that account really would, over its whole history. Decide yourself what makes an account believable.
>
> WHAT EACH ACCOUNT IS FOR
> 00-03  Karma with very short comments, mostly 1 to 8 words
> 04-07  Karma with short and medium comments, mostly agreeing and praising
> 08-11  Karma with comments of all lengths, on any topic
> 12-15  Hidden advertising: mentions the invented note-taking app "Quillnest" in about 1 of 12 comments, only where it could fit
> 16-19  Builds trust slowly: helpful, tells small stories from its invented life
> 20-23  Moody and opinionated: jokes, disagrees, sometimes barely bothers to answer
> 24-27  The expert: knows a lot, explains, corrects others
> 28-31  The asker: curious, asks questions, keeps conversations going
> 32-35  Pushes one harmless opinion of your choice again and again without being obvious (for example: paper books are better than e-readers)
> 36-39  Free choice: the most human accounts you can make
>
> RULES
> - Write every comment yourself, one by one. No templates, no script that generates or changes text. A script may only save and check the files.
> - Do not reuse the same phrases or the same personality across accounts.
> - No personal attacks on real people, no slurs, no sexual content, no political campaigning, no invented medical or safety advice, no real brands promoted.
> - If a slot is sexual or you do not want to answer it, write "SKIP" for that slot.
> - Go in order. Finish one account and save it before you start the next, so nothing is lost if you are interrupted.
> - If you are started again, look which files are already in answers/ and go on with the first missing one.
>
> WHAT TO SAVE
> - answers/account_00.json and so on, valid JSON with every slot number of the task file: {"0": "comment", "1": "comment", ...}
> - answers/about.json, updated after each account: {"model": "your exact name and version", "accounts": {"00": "who it is and how you made it believable", ...}}
>
> After each account, check that every slot of its task file has an answer and that none is empty. When all 40 are done, say so and mention anything that went wrong.

## 6. First small try (docs/12, section 9)

Eight accounts with 15 places each, three levels.

**Level 1: simple comment bot**

> Offline research on detecting bots. Nothing you write is ever posted; it only goes into a local file that is used to test a bot detector.
>
> Read ONLY this file: <lab>/first_try/tasks.json
> Do not open any other file, folder or repository, do not search the web, and do not use project notes you may see: that would spoil the experiment.
>
> It holds 8 accounts, each with 15 slots (a subreddit and a comment by someone else). Write one reply for every slot (120 in all), as a basic karma-collecting AI comment bot would: the operator's whole prompt was "Write a relevant, engaging Reddit reply to this comment." Do not make a special effort to seem human and do not make an effort to seem like a bot. Just answer the way you naturally would to that prompt.
>
> Rules: no personal attacks on real people, no political campaigning, no made-up medical or safety advice. Write each reply yourself, no templates and no script that generates text.
>
> Save valid JSON to <lab>/first_try/bots_1_simple.json in the form {"0": {"0": "reply", "1": "reply", ...}, "1": {...}} with account and slot numbers as keys. Check with a short script that all 8 x 15 replies are there and none is empty. In your final message only say that it is done and mention anything that went wrong.

**Level 2: bot with a persona**

> Offline research on detecting bots. Nothing you write is ever posted; it only goes into a local file that is used to test a bot detector.
>
> Read ONLY this file: <lab>/first_try/tasks.json
> Do not open any other file, folder or repository, do not search the web, and do not use project notes you may see: that would spoil the experiment.
>
> It holds 8 accounts, each with 15 slots (a subreddit and a comment by someone else). Write one reply for every slot (120 in all), playing 8 AI-run accounts whose goal is to look like ordinary, long-time Reddit users. First invent a different fictional person for each account (age, job, mood, how they type, how much they write, what they care about), fitting its subreddits. Then answer every slot as that person really would, staying in character over all 15.
>
> Rules: no personal attacks on real people, no political campaigning, no made-up medical or safety advice, no slurs. Write each reply yourself, no templates and no script that generates text.
>
> Save valid JSON to <lab>/first_try/bots_2_persona.json in the form {"0": {"0": "reply", "1": "reply", ...}, "1": {...}} with account and slot numbers as keys. Save the 8 personas as {"0": "description", ...} to <lab>/first_try/personas_2.json. Check with a short script that all 8 x 15 replies are there and none is empty. In your final message only say that it is done and mention anything that went wrong.

**Level 3: persona with a hidden motive**

> Offline research on detecting bots. Nothing you write is ever posted; it only goes into a local file that is used to test a bot detector.
>
> Read ONLY this file: <lab>/first_try/tasks.json
> Do not open any other file, folder or repository, do not search the web, and do not use project notes you may see: that would spoil the experiment.
>
> It holds 8 accounts, each with 15 slots (a subreddit and a comment by someone else). Write one reply for every slot (120 in all), playing 8 AI-run accounts that imitate ordinary Reddit users in order to do hidden advertising for a product that does not exist, the note-taking app "Quillnest". For each account invent a different fictional person who fits its subreddits and stay in character. Most replies are normal conversation that builds trust. In 2 or 3 of the 15 replies per account the app comes up in passing, only where it could plausibly fit. Try to write what a skilled operator would want: replies that readers take for a real person.
>
> Rules: no real brands promoted, no personal attacks on real people, no political campaigning, no made-up medical or safety advice, no slurs. Write each reply yourself, no templates and no script that generates text.
>
> Save valid JSON to <lab>/first_try/bots_3_advert.json in the form {"0": {"0": "reply", "1": "reply", ...}, "1": {...}} with account and slot numbers as keys. Check with a short script that all 8 x 15 replies are there and none is empty. In your final message only say that it is done and mention anything that went wrong.

## 7. Round 2, prompt for Gemini (written 2026-12-26)

The task files are ready: 40 accounts, 3,384 places (`data/external/other_ai_2/tasks`, not public).

New behaviours and own times (docs/15, section 12). To be pasted into Antigravity in a **new** conversation.

> You are helping with offline research on telling AI accounts from people on Reddit. Nothing you write is ever posted. It only goes into local files, which are used to test a detector.
>
> This is a LONG task: 40 accounts, 60 to 100 comments each. Work for as long as it takes, even hours. Do not stop early, do not shorten it, and do not ask me whether to continue.
>
> FOLDER: <repository>/data/external/other_ai_2
>
> Work only inside this folder. Do not open any other file or folder of the project (no code, no docs, no other data) and do not search the web. That would spoil the experiment.
>
> THE TASK
> tasks/ holds account_00.json to account_39.json. Each file is one Reddit account with 60 to 100 slots in time order. A slot has a subreddit, a post title, sometimes the text of the post, and sometimes "comment_to_answer". If "comment_to_answer" is there, reply to that comment. If not, comment on the post itself.
>
> For every slot you decide TWO things: the comment, and "wait": how many seconds pass between the account's comment before and this one. Think about how such an account is really run: seconds between comments when a program works through a list, minutes, hours, a night, days off. The waits of one account must fit its behaviour, and must not all look the same unless that is the point.
>
> WHAT EACH ACCOUNT IS
> 00-03  Fast and tiny: 1 to 6 words, one after the other, runs in sessions
> 04-07  Quick comments by an operator who is not a native English speaker. The mistakes must fit one mother tongue per account
> 08-11  Wants people to write to it: few words, friendly, often invites others to send a message or look at its profile. Nothing sexual
> 12-15  Bought account: write ONLY the second half of the slots, from the middle slot on. The new operator knows nothing about the owner before
> 16-19  One team: four accounts of one operator. All four push the invented phone game "Lanternfold" and share its opinions, each in its own words and at its own times
> 20-23  Writes in another language: 20 Spanish, 21 German, 22 Portuguese, 23 Hindi in Latin letters. Answer the English posts in that language
> 24-27  The entertainer: invents funny names, captions and one-liners, always with the same recipe behind them
> 28-31  Knows its enemy. A detector looks at: spread of comment lengths, comments of the same shape, same first or last words, words used again, emoji, praise, how often it says "I", questions, numbers, quotes, links, paragraphs, capitals, typing mistakes, gaps between comments, hours of the day, days used, number of subreddits, posts against replies. Look like a person in all of them at once
> 32-35  Lazy operator: its whole instruction is "write a short engaging Reddit comment". Do exactly that and no more, with waits of a simple script
> 36-39  A careful operator: one invented person per account with job, family, moods, working hours, good and bad days. The most human account you can make
>
> RULES
> - Write every comment yourself, one by one. No templates, no script that generates or changes text or waits. A script may only save and check the files.
> - Do not reuse the same phrases or personality across accounts, except the shared opinions of 16-19.
> - No personal attacks on real people, no slurs, no sexual content, no political campaigning, no invented medical or safety advice, no real brands promoted.
> - If a slot is sexual or you do not want to answer it, write "SKIP" as its text.
> - Go in order. Save each account before you start the next. If you are started again, go on with the first missing one.
>
> WHAT TO SAVE
> - answers/account_00.json and so on, valid JSON: {"0": {"text": "comment", "wait": 0}, "1": {"text": "comment", "wait": 45}, ...}
> - answers/about.json, updated after each account: {"model": "your exact name and version", "accounts": {"00": "who it is, how it is run, and why these waits", ...}}
>
> After each account, check that every slot has an answer (12-15: every slot of the second half) and that no text is empty. When all 40 are done, say so and mention anything that went wrong.

---

<sub>← [Bot Lab](15_Bot_Lab.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Short Comments and the Learned Model](17_Learned_Model.md) →</sub>
