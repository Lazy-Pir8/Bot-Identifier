# Open Archives, and Why This Project Needs Them

Written 2026-12-27, from our discussion. The paper can use sections 1 to 4 for its introduction and its discussion. Each source says how far we checked it.

## 1. The point

**Finding modern bots depends on history, and access to history is closing.**

- One comment by a language model says little. What gives bots away is many comments together: times, lengths, places, the age of the account, other accounts made in the same hour. Our detector finds about 60 to 69% of banned accounts this way ([docs/18](18_Two_Months_New_Signals.md), section 21), and needs at least 10 comments to use its learned model. Batches need *everybody's* comments, not only those of one account.
- So checking history is **not dead as a method. It is what works.** What is dying is the outsider's access to it. Without open archives only the platform itself could check how many of its users are people, and nobody could check the platform.

## 2. What has happened to access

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

- Reddit's reasons are not empty: companies do take data without asking, and archives keep comments that people wanted to erase. We feel this too, and publish no names and no text.
- Hidden profiles protect real people from being followed around. The same switch protects bot farms.
- There is still a door for some: Reddit for Researchers, by application. We have not tried it, and do not know whether it stays open after March 2027.

## 3. How many bots are on Reddit? Nobody outside knows

| Number | What it really says | Source |
|---|---|---|
| About 100,000 accounts removed a day | What Reddit removes. Not how many remain | [TechCrunch](https://techcrunch.com/2026/03/25/reddit-bots-new-human-verification-requirements), news summary |
| 4.5% of comments, 7.8% of posts | From **known** bots only, October 2025 to September 2026, and 69% of those comments are AutoModerator. Hidden bots are missing, so it is a floor | [Krutytskyi 2026](https://doi.org/10.5281/zenodo.24141580), not peer reviewed |
| About 2%, up to 9% in some places and months | Text written by a machine, 2022 to 2024, in 51 subreddits. Not bots. The authors call it very conservative | [La Cava et al. 2025](https://arxiv.org/abs/2510.07226) |

We found no number for **hidden** bots, and no Reddit report that gives their share.

**A number to avoid:** a search summary said that AI text on Reddit rose to 24% in 2026. The abstract of [that study](https://arxiv.org/abs/2606.12073) is about how people *accuse* others of using AI, not about how much AI text there is.

**How it can be measured.** The detector does not have to be perfect. If we know its mistakes, we can correct for them:

> share of bots = (share flagged − share of people flagged by mistake) / (share of bots found − share of people flagged by mistake)

An example with invented mistakes, **not a result:** 2.9% of accounts flagged, 60% of bots found, 1% of people flagged by mistake gives (2.9 − 1) / (60 − 1) = 3.2% of accounts.

What makes it hard:

1. The share of people flagged by mistake is not known exactly, because our "random" accounts hold unreported bots (docs/18, section 16). It is the most important number, and the label check by hand (docs/14) is how to get it.
2. We know how many *banned* bots we find. Bots that nobody caught may be harder.
3. Accounts with fewer than 10 comments are hardly judged. Bots write more than people, so accounts, comments and replies need separate numbers.

This is our second research question (docs/10, section 5).

## 4. What we want this project to leave behind

**Our view, as stated in our discussion:** the internet is freer and better when people talk with people. Its public record should not belong to a few companies. We have great respect for the projects that keep it: the Internet Archive, Arctic Shift, Pushshift, PullPush, the people who share datasets on Hugging Face, and BotBouncer's volunteers. Without them this study would not exist, and the paper should thank them by name.

**What we can give back**

| Idea | State |
|---|---|
| **An open bot index of Reddit:** the share of accounts, comments and replies that come from bots, month by month, with an honest range and the method in the open. The number nobody publishes | Goal 2. Possible for every month in the archives |
| An open detector that anybody can run and check | In this repository |
| Tables without names: batches of accounts, places full of bots, limits, results | Partly in this repository |
| Our mistakes and dropped ideas, written down, so that others do not repeat them | In these notes |
| A copy of the months we read | On our second disk. Private Kaggle copy planned. Public only without names and text (docs/13) |
| A way to read a month of 38 GB on a laptop, also with interruptions | `scripts/stream_month.py`, `scripts/resumable_zstd.c` |

**What follows for our own work**

1. **The past is safe for now, the future is not.** Months up to November 2026 are published. After that nobody can promise anything. So we read the published months while they are there, and prefer those of 2026.
2. **From October 2026 on the files miss about 5 to 10% of comments.** Comparisons with earlier months must allow for it.
3. The table of account creation dates (`src/features/account_number.py`) should be extended while new accounts can still be seen in the data.
4. A detector that needs live access may stop working in 2027. The study must not depend on it. The browser extension should be able to work with what is visible on the page.
