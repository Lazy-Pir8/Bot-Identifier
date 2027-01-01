# Open Archives, and Why This Project Needs Them

<samp>what if nobody can check anymore</samp>

The only thing that really works against good bots is looking at the history of an account. And exactly that history is getting locked away, one door after the other. So what happens when nobody from outside can check anymore who is a human and who is not? Then we just have to believe the platform. That's why I really respect projects like the Internet Archive, Arctic Shift and Hugging Face, and I want that something comes out of this project for that cause.

Written 2026-12-27. The long version, as a story, is [docs/20](20_The_Story_of_the_Open_Record.md).

> **Abstract.** It is argued that the detection of contemporary bots depends on long public account histories, and that access to these histories is being progressively restricted. Three developments are traced: the growing fluency of automated text, the declining ability of readers and classifiers to recognise it, and the closure of public archives. Sections 1 to 6 are intended to support the introduction and discussion of a paper. For each source the depth of verification is stated.

<details>
<summary><b>Contents</b></summary>

- [1. The point](#1-the-point)
- [2. The long story: three lines that meet](#2-the-long-story-three-lines-that-meet)
- [3. What has happened to access on Reddit](#3-what-has-happened-to-access-on-reddit)
- [4. How many bots are on Reddit? Nobody outside knows](#4-how-many-bots-are-on-reddit-nobody-outside-knows)
- [5. Thank you: the people who keep the record](#5-thank-you-the-people-who-keep-the-record)
- [6. What I want this project to leave behind](#6-what-i-want-this-project-to-leave-behind)

</details>

## 1. The point

> **Finding modern bots depends on history, and access to history is closing.**

- A single comment by a language model carries hardly any diagnostic information. What gives bots away is many comments together: times, lengths, places, the age of the account, other accounts made in the same hour. The detector finds about 60 to 69% of banned accounts this way ([docs/18](18_Two_Months_New_Signals.md), section 21, still to be confirmed), and needs at least 10 comments to use its learned model. Batches need *everybody's* comments, not only those of one account.
- At first I thought checking history was pretty much dead. It's the other way round: **it is what works.** What's dying is the outsider's access to it. Without open archives, independent verification becomes impossible: only the platform itself could check how many of its users are people, and nobody could check the platform.

## 2. The long story: three lines that meet

The whole motive in one paragraph: **bots became good at sounding like people. At the same time readers and detectors lost the ability to tell from the text. What is left is long public history, and exactly that is being closed or lost.** Each step below has its own good reason. Together they leave the public unable to check who it is talking to.

"Abstract" means the authors' abstract was read. "Search summary" means the article is known only from a search result, and it should be opened before the paper cites it.

### Line 1: the bots come

| Date | What happened | Source | Checked |
|---|---|---|---|
| 2014 | Reddit bots are mostly open helpers. In the June 2014 data of this study the known ones are easy to find by repeated text | docs/09, docs/10 | Measured here |
| 2018-04 | Reddit publishes 944 accounts tied to a Russian influence operation: people and programs posing as ordinary users | docs/11, section 5 | Dataset used |
| 2020-10 | An account run with GPT-3 answers questions in r/AskReddit for about a week before it is noticed, some answers with hundreds of upvotes. **It was given away by its history: "I looked at the history and saw they were posting once per minute"** | [The Register](https://www.theregister.com/2020/10/09/reddit_gpt3_bot/), [The Next Web](https://thenextweb.com/news/someone-let-a-gpt-3-bot-loose-on-reddit-it-didnt-end-well) | Opened, in part |
| 2021 | The "dead internet theory" gets its name in a forum post. The Atlantic makes it widely known, and calls it far-fetched with some truth in it | [Wikipedia](https://en.wikipedia.org/wiki/Dead_Internet_theory), survey: [Muzumdar et al. 2025](https://arxiv.org/abs/2502.00007) | Search summary |
| 2022-11 | ChatGPT is released. Fluent text now costs almost nothing | General knowledge | |
| 2024 | A security company counts 51% of web **traffic** as automated, the first time in ten years that it passes people. 53% in 2025. **Traffic is not posts:** search engines and scrapers are in it | [Thales/Imperva 2025](https://cpl.thalesgroup.com/about-us/newsroom/2025-imperva-bad-bot-report-ai-internet-traffic), [2026](https://www.imperva.com/blog/bad-bot-report-2026-bots-agentic-age/) | Search summary. The company sells bot protection |
| 2024-11 to 2025-03 | Researchers secretly run AI accounts in r/changemyview, over 1,700 comments | docs/11, section 5 | News summary |
| 2026-03 | Reddit announces human checks for suspicious accounts and says it removes about 100,000 a day | docs/11, section 5 | News summary |

### Line 2: they become hard to recognise

| Date | What was found | Source | Checked |
|---|---|---|---|
| 2023-03 | 4,600 people in six experiments could not tell AI-written self-descriptions from human ones. They trusted signs such as "I" and family topics, and a model can use those signs to seem "more human than human" | [Jakesch et al., PNAS](https://arxiv.org/abs/2206.07271) | Abstract |
| 2023-07 | OpenAI withdraws its own detector of AI text for low accuracy. At its start it had found 26% of AI text and wrongly flagged 9% of human text | [TechCrunch](https://techcrunch.com/2023/07/25/openai-scuttles-ai-written-text-detector-over-low-rate-of-accuracy/) | Opened, in part |
| 2023 to 2025 | Rewriting AI text a few times greatly lowers the hit rate of many kinds of detectors, and hardly harms the text | [Can AI-Generated Text be Reliably Detected?](https://arxiv.org/abs/2303.11156) | Abstract |
| 2023 to 2025 | 15 Reddit moderators: no robust tools, their own signs are slow and inaccurate, "there has to be a lot that we're missing" | [Moderating AI-Generated Content on Reddit](https://arxiv.org/abs/2311.12702) | Abstract |
| 2025-03 | In five-minute talks with a person and a machine at once, GPT-4.5 with a persona was taken for the human 73% of the time, more often than the real people | [Large Language Models Pass the Turing Test](https://arxiv.org/abs/2503.23674) | Abstract |
| 2026-06 | In 25 million comments, accusing others of being AI grows fast, but the signs that really separate AI text do not predict who is accused. **So people are also hurt by wrong suspicion** | ["That's AI Slop, You Bot!"](https://arxiv.org/abs/2606.12073) | Abstract |
| 2026-12 | Data of this study: a strong language model that reads the same accounts blind is about as good as this detector, not better. The best single signs are habits over many comments | docs/18, docs/12 | Measured here, the comparison is not complete yet |

**Methodological consequence:** the unit of analysis has to be behaviour over time and across accounts, not the single text. The bot of 2020 was already caught that way.

### Line 3: the public record is closed or lost

| Date | What happened | Source | Checked |
|---|---|---|---|
| 2013 to 2023 | 38% of a sample of web pages from 2013 were gone ten years later. Of all sampled pages of these years, a quarter | [Pew Research Center 2024](https://www.pewresearch.org/data-labs/2024/05/17/when-online-content-disappears/) | Opened, in part |
| 2023-02 | Twitter ends free API access. In a survey of 167 researchers: 30 projects cancelled, 47 stalled, 27 moved to another platform, **most often to Reddit** | [Columbia Journalism Review](https://cjr.org/tow_center/qa-what-happened-to-academic-research-on-twitter.php) | Opened, in part |
| 2023-05 | Reddit cuts off Pushshift | docs/11, section 5 | Secondary source |
| 2024 onwards | Reddit licenses its users' posts to Google and OpenAI for AI. The same content becomes a paid good | [Built In](https://builtin.com/articles/reddit-perplexity-data-scraping-lawsuit) | Search summary |
| 2024-08 | Meta closes CrowdTangle, against the wish of researchers. Its replacement is open only to approved institutions | [NPR](https://www.npr.org/2024/08/14/nx-s1-5074143/meta-shutters-tool-used-to-fight-disinformation-despite-outcry) | Opened, in part |
| 2024-10 | The Internet Archive is attacked, data of 31 million user accounts is stolen | [NPR](https://www.npr.org/2024/10/20/nx-s1-5159000/internet-archive-hack-leak-wayback-machine) | Search summary |
| 2025 | Reddit sues Anthropic (June), then Perplexity and three data companies (October), over taking its data | [PBS](https://www.pbs.org/newshour/nation/reddit-sues-ai-company-over-alleged-industrial-scale-scraping-of-its-users-comments) | Search summary |
| 2025-08 | Reddit limits the Wayback Machine to its homepage | Section 3 | |
| 2026 | News publishers do the same, more than 340 local outlets by May. The director of the Wayback Machine calls it collateral damage of the fight between AI companies and publishers. No publisher has confirmed that its text was taken from there | [Nieman Lab, January](https://www.niemanlab.org/2026/01/news-publishers-limit-internet-archive-access-due-to-ai-scraping-concerns/), [May](https://www.niemanlab.org/2026/05/more-than-340-local-news-outlets-are-limiting-the-internet-archives-access-to-their-journalism/) | Search summary |
| 2026-09 to 12 | Reddit announces the end of its public API. Arctic Shift stops receiving data | Section 3 | Read |

### Where the lines meet

1. Language models were trained on open conversation between people.
2. They now write into the same places, and nobody can tell from one comment.
3. To protect the data from AI companies, platforms close it to everybody, also to archives and researchers.
4. So the public is deprived of the means to measure how much of the conversation is still human, at the very moment when it matters most.

That's why I'm doing this. **It is an argument, not a finding:** nothing here shows that bots drive people away, or that closing the data was done to hide bots.

**To disclose in the paper:** Claude, made by Anthropic, works on this project with me and wrote this text. Anthropic is one of the companies in this story, as a maker of language models and as a defendant in Reddit's lawsuit. Yes, I see the irony.

## 3. What has happened to access on Reddit

| Date | Event | Source | Checked |
|---|---|---|---|
| 2023-05 | Reddit cut off Pushshift, then the main research archive | docs/11, section 5 | Secondary source |
| 2025-06 | Users can hide their posts and comments on their profile. Moderators still see 28 days for people active in their subreddit. Ordinary readers can no longer check a hidden account | [TechCrunch](https://techcrunch.com/2025/06/03/reddit-now-lets-you-hide-content-like-posts-and-comments-from-your-user-profile/) | Search summary |
| 2025 | Moderators report that bot farms use hidden profiles. Reddit says its own detection does not depend on them | [PPC Land](https://ppc.land/reddit-profile-privacy-feature-enables-bot-farms-to-conceal-spam-operations/) | Search summary. One date in it does not fit |
| 2025-08 | Reddit limited the Wayback Machine of the Internet Archive to its homepage. Its reason: companies took Reddit data from there to train AI | [Engadget](https://www.engadget.com/social-media/reddit-is-restricting-its-availability-to-the-internet-archives-wayback-machine-170035482.html), [9to5Mac](https://9to5mac.com/2025/08/12/reddit-blocks-non-profit-wayback-machine-from-archiving-the-site/) | Search summary, several papers agree |
| 2026-09-30 | Reddit announced the end of its public Data API: unregistered apps lose access from 2027-01-12, the rest in March 2027 | [PPC Land](https://ppc.land/reddit-to-halt-public-data-api-access-in-march-2027-as-14-000-apps-register/), [question to Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift/issues/76) | Issue read, the announcement itself not |
| 2026-10 | Comment numbers are no longer in order, so archives cannot simply count through them. The maintainer of Arctic Shift expects 90 to 95% of comments from now on, not all | [Issue 53](https://github.com/ArthurHeitmann/arctic_shift/issues/53) | Read |
| **2026-12-17** | **Arctic Shift stopped receiving new data.** The maintainer: "Reddit started blocking something". Days later the site went down. They expect it to come back, but do not know when. November 2026 is the last month published | [Issue 99](https://github.com/ArthurHeitmann/arctic_shift/issues/99) | Read |

**Both sides, to be fair**

- Reddit's reasons aren't empty: companies do take data without asking, and archives keep comments that people wanted to erase. That applies to this project too, so no names and no texts of people get published.
- Hidden profiles protect real people from being followed around. The same switch protects bot farms.
- There is still a door for some: Reddit for Researchers, by application. I haven't tried it, and it's not clear whether it stays open after March 2027.

## 4. How many bots are on Reddit? Nobody outside knows

Like there has to be something for that, right? I went looking, and this is all there is:

| Number | What it really says | Source |
|---|---|---|
| About 100,000 accounts removed a day | What Reddit removes. Not how many remain | [TechCrunch](https://techcrunch.com/2026/03/25/reddit-bots-new-human-verification-requirements), news summary |
| 4.5% of comments, 7.8% of posts | From **known** bots only, October 2025 to September 2026, and 69% of those comments are AutoModerator. Hidden bots are missing, so it is a floor | [Krutytskyi 2026](https://doi.org/10.5281/zenodo.24141580), not peer reviewed |
| About 2%, up to 9% in some places and months | Text written by a machine, 2022 to 2024, in 51 subreddits. Not bots. The authors call it very conservative | [La Cava et al. 2025](https://arxiv.org/abs/2510.07226) |

No number for **hidden** bots was found, and no Reddit report that gives their share.

**A number to avoid:** a search summary said that AI text on Reddit rose to 24% in 2026. The abstract of [that study](https://arxiv.org/abs/2606.12073) is about how people *accuse* others of using AI, not about how much AI text there is.

**How it can be measured.** This is the cool part: the detector doesn't have to be perfect. Provided that its error rates are known, the observed share can be corrected for them:

> share of bots = (share flagged − share of people flagged by mistake) / (share of bots found − share of people flagged by mistake)

An example with invented mistakes, **not a result:** 2.9% of accounts flagged, 60% of bots found, 1% of people flagged by mistake gives (2.9 − 1) / (60 − 1) = 3.2% of accounts.

What makes it hard:

1. The share of people flagged by mistake isn't known exactly, because the "random" accounts hold unreported bots (docs/18, section 16). It is the most important number, and the label check by hand (docs/14) is how to get it.
2. It's known how many *banned* bots are found. Bots that nobody caught may be harder.
3. Accounts with fewer than 10 comments are hardly judged. Bots write more than people, so accounts, comments and replies need separate numbers.

This is the second research question (docs/10, section 5).

## 5. Thank you: the people who keep the record

**This study stands on work that others did, mostly unpaid, for everybody.** While much of section 2 is about loss, this is the other half of the story, and the one that gives me hope: each time something was about to disappear, somebody saved it.

### Those this project uses directly

| Project | What it gave this project | Link |
|---|---|---|
| **Arctic Shift**, by Arthur Heitmann | Since 2023 it has carried on where Pushshift was cut off: monthly files of nearly all public Reddit comments. Every modern month in this study comes from it. When Reddit changed its comment numbers in 2026, the maintainer found another way within weeks | [GitHub](https://github.com/ArthurHeitmann/arctic_shift) |
| **Pushshift**, by Jason Baumgartner and others | The first large open Reddit archive, collected since 2015 and going back to Reddit's beginning. The 2014 data here goes back to this work | [Paper](https://arxiv.org/abs/2001.08435), [2015 collection at the Internet Archive](https://archive.org/details/2015_reddit_comments_corpus) |
| **Hugging Face**, and the people who upload there | Free hosting of files I could never store on my laptop. A month of 38 GB is read from there in pieces | [open-index/arctic](https://huggingface.co/datasets/open-index/arctic), [Binxk/pushshift-reddit](https://huggingface.co/datasets/Binxk/pushshift-reddit) |
| **PullPush** | Open search in old Reddit data | [pullpush.io](https://pullpush.io/) |
| **BotBouncer**, by fsvreddit, and the moderators who report to it | The largest open list of banned bots I know. The detector learned from it | [GitHub](https://github.com/fsvreddit/bot-bouncer) |
| The makers of the labelled sets | BotSim-24, Palmer 2020, BotBouncer 2026 and others | [docs/13](13_Datasets_and_References.md) |

### Those who keep the whole web

| When | What they did | Source | Checked |
|---|---|---|---|
| 1996 | Brewster Kahle founds the **Internet Archive**. In 2001 its Wayback Machine opens to everybody | [Wikipedia](https://en.wikipedia.org/wiki/Wayback_Machine) | Search summary |
| 2004 onwards | Libraries and the Internet Archive save US government websites at each change of president (**End of Term Archive**) | [Internet Archive blog](https://blog.archive.org/2026/08/24/archiving-democracy-how-the-u-s-end-of-term-web-archive-preserves-government-history/), [eotarchive.org](https://eotarchive.org/) | Search summary |
| 2007 | Gil Elbaz founds **Common Crawl**, a free copy of large parts of the web for anybody. It says over 10,000 papers cite it. Pew's count of lost pages in section 2 used it. AI companies use it too, which shows both sides of open data | [commoncrawl.org](https://commoncrawl.org/), [Wikipedia](https://en.wikipedia.org/wiki/Common_Crawl) | Search summary |
| 2009 to 2010 | Yahoo closes GeoCities, home of millions of early personal pages. Volunteers of **Archive Team** around Jason Scott copy what they can and give it away a year later, about 1 TB | [Archive Team](https://wiki.archiveteam.org/index.php/GeoCities), [Techdirt](https://www.techdirt.com/articles/20101029/03055711647/archive-of-geocities-released-as-a-1tb-torrent.shtml) | Opened, in part |
| 2015-07 | Jason Baumgartner finishes 14 months of collecting all public text of Reddit | [Archive Team wiki](https://wiki.archiveteam.org/index.php/Reddit) | Opened, in part |
| 2023 | After Pushshift is cut off, **Arctic Shift** begins in August | [GitHub](https://github.com/ArthurHeitmann/arctic_shift) | Read |
| 2025-02 | US government data disappears from websites. Volunteers form the **Data Rescue Project**. After a year it reports over 2,500 datasets saved by over 900 volunteers | [A Year in Data Rescue](https://www.datarescueproject.org/a-year-in-data-rescue/) | Opened. Its own count |
| 2025-10 | The Wayback Machine reaches **one trillion saved pages**, a year after the attack on it, and two months after Reddit shut it out | [Internet Archive blog](https://blog.archive.org/2025/10/31/one-trillion-web-pages-archived-internet-archive-celebrates-a-civilization-scale-milestone/) | Opened, in part |

**What this history teaches (a conclusion of this project, not a quote).** The record was rarely saved by the company that owned it. It was saved by a few people who began in time. Several of the archives above hang on one person or a handful, and in December 2026 the one this study depends on stood still: Reddit had blocked something, the site broke, and its only maintainer was travelling. **So the best thanks is to help carry the load:** keep copies, share what may be shared, cite them, and donate where one can.

**How I want to thank them:** by name in the paper, with a full reference for each source (docs/13), and by keeping my own results as open as theirs.

## 6. What I want this project to leave behind

I don't like things getting monopolised and capitalised by corporations. The internet is free, and it's better when humans interact with humans, not bots. Its public record shouldn't belong to a few companies.

**What can be given back**

| Idea | State |
|---|---|
| **An open bot index of Reddit:** the share of accounts, comments and replies that come from bots, month by month, with an honest range and the method in the open. The number nobody publishes | Goal 2. Possible for every month in the archives |
| An open detector that anybody can run and check | In this repository |
| Tables without names: batches of accounts, places full of bots, limits, results | Partly in this repository |
| My mistakes and dropped ideas, written down, so that others do not repeat them | In these docs |
| A copy of the months that were read | On my second disk. Private Kaggle copy planned. Public only without names and text (docs/13) |
| A way to read a month of 38 GB on a laptop, also with interruptions | `scripts/stream_month.py`, `scripts/resumable_zstd.c` |

**What follows for the work itself**

1. **The past is safe for now, the future isn't.** Months up to November 2026 are published. After that nobody can promise anything. So the published months should be read while they're there, and best those of 2026. The copy on Hugging Face used here ends with December 2025, so for 2026 the download links of Arctic Shift itself are needed.
2. **From October 2026 on the files miss about 5 to 10% of comments.** Comparisons with earlier months must allow for it.
3. The table of account creation dates (`src/features/account_number.py`) should be extended while new accounts can still be seen in the data.
4. A detector that needs live access may stop working in 2027. The study must not depend on it. The browser extension should be able to work with what is visible on the page.

---

<sub>← [Whole Months of Reddit](18_Two_Months_New_Signals.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [The Story of the Open Record](20_The_Story_of_the_Open_Record.md) →</sub>
