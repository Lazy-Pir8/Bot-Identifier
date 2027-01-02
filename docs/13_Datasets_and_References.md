# Datasets and References

<samp>who collected all of this before me</samp>

Nothing here would work without the people who collected all this data before me and just shared it for free. So this page lists every archive, dataset and bot list that I used or checked, where it's from, which version, and how its labels were made. Earlier studies are in [docs/11](11_Research_Evidence.md), section 4. A new source goes in here *before* it gets used.

> **Abstract.** All external resources are listed with source, version, licence and labelling procedure. Versions refer to the Git commits seen on 2026-12-24 unless stated otherwise. "No licence" indicates that the authors published none; such data are referenced but not redistributed.

---

## 1. Comment archives

| Source | What is used | Licence | Reference |
|---|---|---|---|
| Arctic on Hugging Face, version `da567f94` (seen 2026-12-23) | All 84 comment files of June 2014, 3.78 GB: 36,699,088 comments by 1,956,710 accounts that were not deleted | "other" | open-index. *arctic* [dataset]. Hugging Face. <https://huggingface.co/datasets/open-index/arctic> |
| Arctic Shift | Live search, down when last tested. Monthly files up to November 2026, not downloaded yet | No licence | Heitmann, A. *arctic_shift* [software and data]. GitHub. <https://github.com/ArthurHeitmann/arctic_shift> |
| Copy of the monthly Arctic Shift files on Hugging Face, version `11a8bff9` (seen 2026-12-26) | All comments of October (37.8 GB) and December 2025 (38.2 GB), read in pieces. November and September are next. Files run from 2005 to December 2025 | None given | Binxk. *pushshift-reddit* [dataset]. Hugging Face. <https://huggingface.co/datasets/Binxk/pushshift-reddit> |
| Posts of r/BotBouncer, August to December 2025 (August and September added on 2026-12-27), from Arctic on Hugging Face, version `da567f94` | 254,873 reported accounts with outcome, 229,599 banned (before: 180,842 and 163,992). Names stay on my laptop | "other" | fsvreddit. *bot-bouncer* [software]. GitHub. <https://github.com/fsvreddit/bot-bouncer>. Posts read from open-index, *arctic* |
| The same monthly files of Arctic Shift on the server of PullPush (`seed.pullpush.io`, seen 2026-12-29 to 2027-01-01) | Comments of January 2026 (42.0 GB) and the first 6.9 GB of February, posts of the first days of February. The posts were compared with the closed archive below: 1,903 of 1,903 the same (docs/27, section 17) | None given | PullPush, with the files of Arctic Shift. <https://seed.pullpush.io> |
| **Closed since 2027-01-01:** Arctic on Hugging Face (`open-index/arctic`) | Was my source for June 2014, all posts and the ban lists. It now answers with "401", so it wants a login. I don't go around that. My ban lists end with February 2026 | "other" | As above |
| PullPush | Live search, down when last tested | Not stated | PullPush. <https://api.pullpush.io/reddit/search/> |
| Pushshift | Background: the earlier public Reddit archive | | Baumgartner, J., Zannettou, S., Keegan, B., Squire, M., Blackburn, J. (2020). *The Pushshift Reddit Dataset*. <https://arxiv.org/abs/2001.08435> |

---

## 2. Accounts labelled by other people

### With comments, used for testing

| Set | Accounts with 20+ comments | How the labels were made | Licence, version | Reference |
|---|---|---|---|---|
| **BotBouncer 2026** | 202 bots, 290 people (1,240 and 704 in all). September 2025 to August 2026, 15 news and politics subreddits | **Bot:** flagged by r/BotBouncer, and the profile shows a Reddit ban. **Person:** a verified author tag in subreddits such as r/science or r/AskDocs | MIT, `19d72d8c1b` | batrnak (2026). *Reddit Bot Detection Dataset*, v2. GitHub. <https://github.com/batrnak/Reddit-Bot-Detection-Dataset> |
| **BotSim-24** | 426 bots, 600 people (1,000 and 1,907 in all). June 2023 to June 2024 | **Bot:** made by the authors with GPT-4o-mini. They never posted on Reddit. **Person:** real Reddit accounts | No licence, `5c3558f4c8` | Qiao, B. et al. (2024). *BotSim: LLM-Powered Malicious Social Botnet Simulation*. <https://arxiv.org/abs/2412.13420>. Data: <https://github.com/QQQQQQBY/BotSim> |
| **Palmer 2020** | 315 bots, 110 people (366 and 114 in all) | **Bot:** a public list, the r/autowikibot wiki. **Person:** the author read their posts | No licence, `57b085a092` | Palmer, L. (2020). *Reddit Bot Classifier*. GitHub. <https://github.com/lanapalmer/Reddit_Bot_Classifier> |
| **June 2014 experts** | 120 people | Expert tags, approved by the moderators of r/askscience and r/AskHistorians | From the archive above | This project, `scripts/build_june.py` |
| **June 2014 listed bots** | 106 bots | On the lists below, with six accounts left out that read like people or are unclear | From the archive above | This project, `scripts/outside_labels.py` |
| **Suspected influence accounts, 2018** | 940 accounts, 6,711 comments | Published by Reddit as *suspected* links to the Internet Research Agency. Not proof of automation | CC0 "where applicable", `2bd20e438e` | ALCC01 (2018). *reddit-suspicious-accounts*. GitHub. <https://github.com/ALCC01/reddit-suspicious-accounts> |

### AI writing published by others (added 2026-12-27, tested in docs/23)

| Set | What is used | Licence, version | Reference |
|---|---|---|---|
| **CMV experiment** | 1,532 comments by 33 AI accounts of the University of Zurich on r/changemyview, November 2024 to March 2025. 23 accounts have enough comments. Only a test, never training | No licence, seen 2026-12-27 | Jaidka, K., Ahmed, S. (2026). *How Far Did They Go? The Persuasive Tactics of Covert LLM Agents in a Discontinued Field Experiment*. <https://arxiv.org/abs/2606.05256>. Data: <https://github.com/kokiljaidka/UnauthorizedRedditCMVPosts> |
| **MoltNet** (Moltbook) | 3,161,324 comments by 22,915 AI agents, without the details about their owners | CC BY 4.0, `fbb34f7eda` | Feng et al. (2026). *MoltNet: Understanding Social Behavior of AI Agents in the Agent-Native MoltBook*. <https://arxiv.org/abs/2602.13458>. Data: <https://huggingface.co/datasets/iNLP-Lab/Moltbook-MoltNet> |
| **AIGTBench**, the Reddit part | 255,725 texts by five AIs, 265,091 by people | Apache 2.0, `6f1557d800` | Sun, Z. et al. (2025). *Are We in the AI-Generated Text World Already?* ACL 2025. <https://arxiv.org/abs/2412.18148>. Data: <https://huggingface.co/datasets/tarryzhang/AIGTBench> |
| slop-score | List of 1,632 words AIs use too often | MIT, `289264ab2a` | Paech, S. (2025). <https://github.com/sam-paech/slop-score> |
| antislop-sampler | List of 2,000 words | Apache 2.0, `0ae330e98f` | Paech, S. (2025). <https://github.com/sam-paech/antislop-sampler> |

Worth reading: Li, Kang, De Bie (2026). *Current Data and Evaluation Practice Fail to Show Whether Content-Based Detection of LLM-Era Bots Works*. <https://arxiv.org/html/2612.16595>. It names BotSim-24 as one of the sets where the way of collecting already gives the label away, so my numbers on that set prove little.

*Behavior Change as a Signal for Identifying Social Media Manipulation* (2026). <https://arxiv.org/abs/2603.03128>, code: <https://github.com/wm-newslab/behavior-change>. I used the idea and wrote my own code (docs/23, section 8).

Trokhymovych, M. et al. (2026). *Adversarial Creation and Detection of AI-Generated Social Bot Content*. <https://arxiv.org/abs/2606.07219>. Bots with personas made from real Reddit and Telegram users. Idea for "copies a person" (docs/15, section 17). Their trained model, `trokhymovych/mbert-ai-bot-detector` (Apache 2.0, `7e276f5de9`, <https://huggingface.co/trokhymovych/mbert-ai-bot-detector>), was tested on my accounts (docs/23, section 10).

Rivera-Soto, R. et al. (2021). *Learning Universal Authorship Representations*. EMNLP. <https://aclanthology.org/2021.emnlp-main.70.pdf>. The model LUAR-MUD (Apache 2.0, `a811e5b7bc`, <https://huggingface.co/rrivera1849/LUAR-MUD>), trained on a million Reddit users, is used in docs/23, section 11. I load only its weights and wrote the code around them again.

*Attacks on Machine-Text Detectors Retain Stylistic Fingerprints* (2025, version 3 of June 2026). <https://arxiv.org/abs/2505.14608>, code: <https://github.com/rrivera1849/style-aware-paraphrasing>. Partly by the author of LUAR. Comparing the writing style with known machine texts holds up against all earlier disguises (AUC 0.87 to 0.99), and an attack made just for it gets weaker the more texts one has of an account. That supports docs/23, section 12, where I use up to 48.

Qwen Team, Alibaba. **Qwen 2.5 1.5B Instruct** (Apache 2.0, `989aa77`). <https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct>. A free language model that writes bots on my own graphics card, docs/15, section 19

Mistral AI. **Ministral 3 3B Instruct 2512**, quantised (Apache 2.0). <https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-GGUF>. And Qwen Team, **Qwen 3.5 4B**, quantised by Unsloth (Apache 2.0). <https://huggingface.co/unsloth/Qwen3.5-4B-GGUF>. Both run in **llama.cpp**, build b13743 (MIT). <https://github.com/ggml-org/llama.cpp>. docs/15, section 20

Saeed, M. H., Ali, S., Blackburn, J., De Cristofaro, E., Zannettou, S. and Stringhini, G. (2021). **TrollMagnifier: Detecting State-Sponsored Troll Accounts on Reddit.** arXiv:2112.00443. <https://arxiv.org/abs/2112.00443>. 335 known troll accounts, 1,248 more found. Used for the idea of identical post titles (docs/22, section 20).

Katyal, G. (2026). **Account-History Features for Social Bot Detection in the Era of Large Language Models.** arXiv:2606.26127. <https://arxiv.org/abs/2606.26127>. 2,432 old Twitter accounts; very quiet ones are the hardest for every classifier there.

Floam, M. (2025). **Karma Chameleons: Data Collection Techniques and Account Characterization for Bot Detection on Reddit.** Master's thesis, University of Nevada, Reno. <https://scholarwolf.unr.edu/handle/11714/11368>. About building datasets of Reddit bots and people. Only the summary read so far.

*Positive Unlabeled Learning Selected Not At Random (PULSNAR): class proportion estimation when the SCAR assumption does not hold* (2023). <https://arxiv.org/abs/2303.08269>. How large is a hidden group, when only some of it is labelled? The idea behind docs/10, section 7. My calculation is a simpler one, and it assumes that hidden bots look like the known ones.

Kong, F. et al. (2025). *Enhancing LLM-Based Social Bot via an Adversarial Learning Framework*. <https://arxiv.org/abs/2508.17711>, code: <https://github.com/kfq20/EvoBot>. Idea for "told what gave it away" (docs/15, section 17).

*Mapping the Reddit Bot Ecosystem: Taxonomy and Evolution* (2026). <https://arxiv.org/abs/2607.23941>. 3,389 bots that users voted on at <https://botrank.net>, 2005 to 2025. Mostly open, declared bots, and the authors say hidden ones are likely missing. Read for the second question of this study, not used yet.

### Lists of names

| List | Names used | Licence, version | Reference |
|---|:---:|---|---|
| r/autowikibot wiki, through Palmer 2020 | 366 | None | <https://www.reddit.com/r/autowikibot/wiki/redditbots> |
| reddit-mods-dataset | 1,495 | "other", `2d37f07b01` | almayor (2024). <https://github.com/almayor/reddit-mods-dataset>. Picked mostly by name, not proof |
| RedditBotList | 22 | None, `24ec5d0e9b` | Davis-3450 (2025). <https://github.com/Davis-3450/RedditBotList> |
| Reddit-Bot-List | 14 | None, `20818ac612` | eliassjogreen (2017 to 2021). <https://github.com/eliassjogreen/Reddit-Bot-List> |

### What to be careful about

A label is only as good as the way it was made. So before any number gets believed, these are the known sources of label noise:

- **How BotBouncer decides** (README and source code, version `10b56d778f`, read 2026-12-26). I wanted to know who is actually behind those bans. It's a program that moderators install in their subreddits, the follower of BotDefense. Accounts are reported by moderators, by users, or by the program itself. The README calls the decision "a mix of automated and human classification". In the code, some automatic checks may ban at once, and accounts that no such check bans stay pending. The data doesn't show which bans were made by a person.
- **Its scope:** any bot that comments without being asked, and some accounts with fake promotion. Useful service bots are out, and so are people who promote something "in a human manner". Wrong bans can be appealed, and then the account is marked organic (human).
- **The people of BotBouncer 2026 were not judged by BotBouncer.** They have a verified tag in subreddits such as r/science. Only the 134 "organic" accounts of the new list were judged human by it.
- **A ban is not proof of a program.** The BotBouncer authors say so themselves. Some of their bots may be people banned for spam, who are HUMAN by my definition.
- **BotBouncer 2026 is cut short.** Each bot's history stops when it was reported, and only 15 subreddits are kept. So sleep and speed can't be measured well there.
- **BotSim-24 bots are simulated,** and their posting times are made up.
- **Labels contain mistakes.** BotSim-24 lists `PoliticsModeratorBot` as a person, which is kinda funny. Public bot lists contain ordinary people who just have "bot" in their name (docs/12, section 9).
- Experts and verified professionals aren't typical users.

---

### Homemade: the bot lab

| Set | Size | Made by | Where |
|---|:---:|---|---|
| Lab bots, Claude | 64 accounts, 5,393 comments | Claude Opus 5.6 (Anthropic), 2026-12-26 | `data/external/bot_lab/`, not public, since it holds the real posts that are answered |
| Lab bots, Gemini | 40 accounts, 3,072 comments | "Gemini Helium (High)", as it names itself, in Antigravity, 2026-12-26 | `data/external/other_ai/`, not public |

Nothing was ever posted. Method and limits: docs/15. Prompts: docs/16. The places come from `open-index/arctic` and the BotBouncer list.

---

## 3. Found, not used yet

| Source | Why it matters | Reference |
|---|---|---|
| Botrank and Botranks | The largest lists of Reddit bots, from "good bot" and "bad bot" replies. 3,389 bots were studied with them in 2026. The paper gives no download link that I could find | <https://botrank.pastimes.eu/>, <https://github.com/Brandawg93/Botranks> |
| Mapping the Reddit Bot Ecosystem | Describes 18 types of Reddit bots. Should be read in full, and the authors could be asked for their list | Sun, Q., Gaskin, T., Blagojevic, B., Tsvetkova, M. (2026). <https://arxiv.org/abs/2607.23941> |
| Share of Reddit written by known bots | For the dead internet question. October 2025 to September 2026: 4.5% of comments and 7.8% of posts come from known bots. 69% of those comments are AutoModerator. Hidden bots are not counted. From a company's study, not peer reviewed | Krutytskyi, D. (2026). CC BY 4.0. <https://doi.org/10.5281/zenodo.24141580> |
| Comments that call someone a bot or AI, by month | Shows how suspicion changes over time | Krutytskyi, D. (2026). CC BY 4.0. <https://doi.org/10.5281/zenodo.24776206> |
| Bot and human account details, English and German | Has no usernames or comment histories, so of little use here | <https://github.com/ulyavedenina/AI-Generated-German-Hate-Speech-Detector> |
| Polish subreddits: 40,791 comments by 1,418 users, labelled by hand | Another language. The paper would not open, so this is known only from a search summary | EACL 2026 student workshop, paper 65 |

---

## 4. Get the data again

```bash
python scripts/labelled_sets.py download     # BotBouncer 2026, BotSim-24, Palmer 2020 (about 140 MB)
python scripts/build_june.py FOLDER          # June 2014 (downloads 3.8 GB, keeps about 0.3 GB)
python scripts/all_sets.py --june FOLDER     # runs the detector on all of them
```

The data itself stays out of this repository, because it holds real people's names and comments.

## Where the data lives, and the plan for Kaggle

**Decided 2026-12-26.** Until now each month was read, analysed and mostly deleted again, because my Linux disk is tiny. That always felt wrong for a project that worries about losing history! Now there's a separate folder on a second disk (40 GB free), called `reddit-bot-data`:

| Folder | Content |
|---|---|
| `months/` | One folder per month. **All comments are kept** from now on: reported accounts, 1 in 100 other accounts, what they answered, and the answers they got |
| `other_sets/` | Copies of datasets made by others |
| `tables/` | Tables of measurements without text, ready for training |

The repository links to the months from `data/external`, so all scripts work as before: `BIG_DISK=<folder>/months sh scripts/read_months.sh MONTH ...`. October and December 2025 were read before this and hold only a fifth of the random accounts. They have to be read again to be complete.

**Plan:** upload the collection to Kaggle, so it never gets lost and can be used any time. Then the copy on the disk can go. The upload began on 2027-01-01, see "The move to Kaggle" below.

### How much there is, and what I really need (measured on 2027-01-01)

63 GB lie on the second disk, and I can't keep that forever. So what of it would really be lost?

| What | Size | Can I get it back? | Plan |
|---|:---:|---|---|
| The months (comments, posts, ban labels) | 40 GB | **Hardly.** About 342 GB would have to be read again, and the archive with the ban lists is closed | Keep, this is the treasure |
| Scores, writing styles and frozen detectors (`pytorch/net`) | 3.5 GB | Only from the months, with days of computing | Keep |
| Bot lab, ban lists, work scripts (copy of the laptop) | 0.2 GB | No | Keep |
| Free language models for the lab and for tests (Qwen twice, Ministral, llama.cpp, a ready-made detector) | about 10 GB | Yes, any time | Can go |
| PyTorch | 6.7 GB | Yes, any time | Can go after question 2, new months need it |
| GPT-2, LUAR and small sets by others | about 2.5 GB | Mostly | Keep as long as the detector is used |

So about 44 GB have to be saved somewhere. Kaggle allows 200 GB of private datasets for free ([docs](https://www.kaggle.com/docs/datasets), seen only as a search result on 2027-01-01, so to be checked again on the day of the upload).

### The move to Kaggle (began on 2027-01-01)

So whatever I don't need right now moves to Kaggle, and my laptop keeps only what question 2 needs. If something is missing later, I download it from there again. Redundancy comes first: no original is removed before its copy has been verified.

**Procedure.** Fifteen private datasets, `scripts/to_kaggle.sh`, Kaggle CLI 2.2.6. Every part is packed (tar, zstd), encrypted (age), cut into pieces of 1,900 MB, uploaded, **downloaded again and compared by SHA-256** ([checksums](results/backup)). The encryption is there because the months hold names and words of real people, so not even Kaggle can read them. A first part of 800 files was unpacked again completely and was identical. Kaggle gives 214.75 GB of private space, read on my own account page on 2027-01-01.

| Stays here for question 2 | Lives on Kaggle |
|---|---|
| Comments of the sample, replies, parents, posts and measurements of every month | A copy of all that, plus the `crowd_*` files: who wrote how much and where, over everybody, without names. About 32 GB |
| One small table per month with the comments of every community (`places.parquet`) | Free language models, llama.cpp, GPT-2 and the sets made by others |
| LUAR, because the detector needs it for every new month, and all of February 2026, because reading it can only go on with these files | A copy of both |
| The frozen detectors with their scores, and PyTorch | A copy of the detectors. PyTorch isn't uploaded, it can be downloaded by anybody |
| The ban lists, the bot lab and the survey | A copy of the whole project folder |

**Why the crowd files can go.** Question 2 takes a single quantity from them, the number of comments per community. `scripts/month_places.py` computes it once per month and checks that no comment is lost ([output](results/goal2/places_per_month.txt)). For July 2022 the small table (3.9 MB) and the original files (2.8 GB) were compared community by community: 314,058 communities, 0 differences. Only the search for bot factories (docs/18, sections 14 to 18) needs the originals.

**When a file may be deleted here.** Three conditions, and a small program checks them for every single file:

1. It belongs to the groups I allowed on 2027-01-01: the `crowd_*` files of finished months, the free models and sets by others (without LUAR), and the old August list.
2. The packed copy was opened again and is identical to the original, byte by byte.
3. The copy downloaded from Kaggle has the same SHA-256 as the packed one.

A file that changed since the packing stays. The program was tried on made-up folders first, and the comparison on a damaged copy, which it rejected.

**Speed:** 1 to 3.5 MB/s, so several hours for everything. It may be interrupted at any time: finished parts are skipped after a restart, and only the running one may have to start again. This happened on 2027-01-01 after three of fifteen parts, and the upload went on the next day.

**Where the limit is** (measured on 2027-01-02, 22:25). I wanted it faster, so the cause was examined first. One connection sent 0.8 MB/s, and three additional ones at the same time raised the total only to 0.9 MB/s. The router answered in 3 ms, a server on the internet in about 900 ms. So the bottleneck is the internet line behind the router, and neither the Wi-Fi nor Kaggle. More connections don't help. In the afternoon the day before it was up to 4.4 MB/s, so the speed varies a lot.

**What did improve:** Kaggle's program remembers how far a file has got, but in `/tmp`, which is emptied at every shutdown. Now that note lies in a permanent folder (`TMPDIR`), so a half-sent piece should survive a shutdown too, for up to six days. Tested with a stop and a restart of the upload, not yet with a shutdown: it went on at about 1,200 of 1,992 MB.

**A mistake on the way:** after an upload, Kaggle needs a moment until it shows the new dataset. My script asked after 20 seconds, took "not there" for a failure, and began to send 3 GB a second time. Now it waits at least five minutes.

### Before an upload

1. **Private first.** The months hold real user names, their words, and the label "banned as a bot", which isn't proof. In public that could hurt people, and comments they deleted since would stay online. A private Kaggle dataset does what's needed: a backup.
2. **A public version only without people:** the tables of measurements, no comments, no user names (random numbers instead, and the key is not published), no exact times.
3. **Sets made by others are not mine to publish.** Several have no licence (see the tables above). I link to them.
4. **Check** Kaggle's size limits and rules, and Reddit's terms for data, on the day of the upload.
5. **Test the copy:** download it again and compare, before anything gets deleted here.

### More papers, found along the way

- **"That's AI Slop, You Bot!"** (University of Oslo and American University of Sharjah, about 25 million comments of Hacker News and 18 subreddits, January 2023 to May 2026, data of Arctic Shift): accusations of being an AI rose tenfold, and work more as a way to keep people out than to recognise AI. By Jason Miklian and John E. Katsos, arXiv 2606.12073, June 2026. I know the abstract and a [report](https://www.unite.ai/the-rise-of-ai-slop-accusations-is-becoming-a-new-form-of-gatekeeping/), the full text is still to be read. Used as a warning in docs/22, section 23.
- **Detecting Changed-Hands Online Review Accounts** ([arXiv 2106.15352](https://arxiv.org/pdf/2106.15352)): accounts of reviewers that got sold, found by one point in time where the behaviour changes. The closest thing to bought Reddit accounts that I know of.
- **Chameleon Channels** ([arXiv 2507.16045](https://arxiv.org/abs/2507.16045)): YouTube channels that got sold or changed their identity. About 0.25% of 1.4 million channels within three months, the only share of this kind that I found (docs/27, section 11).
- **Exploration of the Dynamics of Buy and Sale of Social Media Accounts** ([arXiv 2412.14985](https://arxiv.org/abs/2412.14985)): 38,253 accounts for sale on 11 marketplaces in 2024. Five platforms, not Reddit.
- **Misleading Repurposing on Twitter** ([arXiv 2010.10600](https://arxiv.org/html/2010.10600v2)): about 106,000 of 1.57 million popular accounts changed their identity. Those from known campaigns had more often slept for a long time before (docs/27, section 13).
- **Characterizing Retweet Bots: The Case of Black Market Accounts** ([arXiv 2112.02366](https://arxiv.org/pdf/2112.02366)): bought accounts go from normal to bot and back or fall asleep, so judging the whole life of an account mixes things up.
- **Compromised account detection using authorship verification** ([arXiv 2206.03581](https://arxiv.org/pdf/2206.03581)): one account, two writers. It says itself that accounts with little text give many false alarms.
- **Stylometric Detection of AI-Generated Text in Twitter Timelines** ([arXiv 2303.03697](https://arxiv.org/pdf/2303.03697)): looks for the point in a timeline where a person ends and an AI begins. A change counts when enough signs of style agree on the same point.
  (These three were already used in docs/15, docs/18 and docs/22, section 16, and were only missing in this list. Added on 2026-12-28.) Now also for the plan in docs/22, section 27.

**All papers behind single ideas, and how closely each one was read, are in [docs/28](28_Every_Idea.md)** (added 2026-12-31). The clean exam uses the "BotBouncer 2026" set of section 2: only the names and labels, with their comments of January 2026 from my own data.

---

<sub>← [Signals and Weights](12_Signals_and_Weights.md) &nbsp;·&nbsp; [All pages](../README.md#read-more) &nbsp;·&nbsp; [Label Check](14_Label_Check.md) →</sub>
