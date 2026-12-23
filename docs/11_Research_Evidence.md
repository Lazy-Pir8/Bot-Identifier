# Research Evidence

Started 2026-12-23. Everything a paper would need to cite or reproduce: datasets, experiments, earlier studies, platform news and known gaps. Add to it with each piece of work.

**How far each source was checked** is stated, because a citation should not rest on a summary:

- **Full text:** we read the relevant parts.
- **Abstract:** we read only the abstract.
- **Record:** we confirmed only that it exists, its authors and its DOI.
- **News summary:** we saw search summaries, not the article.

---

## 1. Where each part of the paper is recorded

| Part | Where |
|---|---|
| Questions and definition of a bot | [docs/10](10_Definition_and_Dead_Internet_Plan.md), sections 1, 2 and 6 |
| Detector design (V1) | docs 00 to 07 |
| Faults found and fixed | [docs/08](08_V1_Audit_and_V2_Research_Log.md) |
| Benchmark, results, limits | [docs/09](09_Data_Sources_and_Benchmark_V2.md) |
| Signals and weights | [docs/12](12_Signals_and_Weights.md) |
| Population measurements | docs/10, section 4 |
| Data, literature, news | This file |
| Order of events and decisions | docs/08, section 7 |

---

## 2. Datasets

### Used

| Dataset | What we used | Licence | Notes |
|---|---|---|---|
| [open-index/arctic](https://huggingface.co/datasets/open-index/arctic), version `da567f94` seen 2026-12-23 | 28 comment files, 1 to 11 June 2014 | "other" | 14,000,000 comments. 1,772,302 have a deleted author, leaving 12,227,698 |
| [lanapalmer/Reddit_Bot_Classifier](https://github.com/lanapalmer/Reddit_Bot_Classifier) | 366 bot names | None given | Names only |
| [almayor/reddit-mods-dataset](https://github.com/almayor/reddit-mods-dataset) | 1,495 names | "other" | Picked mostly by name. Not proof |
| Davis-3450/RedditBotList | 22 names | Not checked | |
| [eliassjogreen/Reddit-Bot-List](https://github.com/eliassjogreen/Reddit-Bot-List) | 14 names | Not checked | |
| [ALCC01/reddit-suspicious-accounts](https://github.com/ALCC01/reddit-suspicious-accounts) | 940 accounts, 6,711 comments, 10,110 posts | CC0, "where applicable" | Reddit's 2018 list. Reddit *suspected* a link to the Internet Research Agency |

### Found, not used yet

| Dataset | Why it matters | Caution |
|---|---|---|
| [Arctic Shift monthly downloads](https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md) | Every month up to November 2026, comments and posts. Covers the ChatGPT era | 72.1 GB for November 2026, 58.7 GB for April 2024. Torrents. Not downloaded yet |
| [BotSim-24](https://github.com/QQQQQQBY/BotSim) | 1,907 human Reddit accounts and 1,000 language-model bots, June 2023 to June 2024 | The bots are **simulated**. They never ran on Reddit. We have not checked if the data can be downloaded |
| 114 human accounts in Reddit_Bot_Classifier | Labelled by hand | Mostly 2020, so a different period from the bots |
| Botrank, BotDefense | More bot names | Not retrieved |

### Made by this project

| File | Content |
|---|---|
| `data/benchmark_v2.json` | 305 labelled accounts |
| `data/bot_candidates.csv` | 1,864 names with check status |
| `data/review_simple_rule.csv` | Our labels for 60 random flagged accounts, by hash |
| `data/benchmark_history.json` | Every recorded benchmark run |

---

## 3. Experiments

| No. | Experiment | Main result | Reproduce |
|---|---|---|---|
| E1 | V1 benchmark check | The 100% claim was invalid: the watchlist held every answer | docs/08 |
| E2 | Detector on 305 accounts | 84 of 96 bots found, 2 of 209 humans called BOT | `botid benchmark` |
| E3 | Same, names and "bot" lines hidden | 58 of 94 bots found, 0 of 209 humans called BOT | `botid benchmark --blind` |
| E4 | Simple rules on the same accounts | "Same opening" rule: 84 of 96 found, 2 of 209 wrong | `python scripts/baselines.py` |
| E5 | V1 against V2 by history length | V1 called 208 of 209 humans BOT from 1 comment | Not scripted in the repo. Needs the V1 code |
| E6 | Known bots in the population | 0.85% of comments, 0.41% of replies | `python scripts/population_2014.py` |
| E7 | Simple rule on the population | 2,470 flagged. Of 60 checked: 4 bots, 54 humans, 2 unclear | Same script |
| E8 | Detector on influence accounts | 6 of 225 flagged | `python scripts/influence_accounts.py` |
| E9 | Subreddit variety by group | Median 1 for automated bots, 6 for humans, 6 for influence accounts | `python scripts/variety.py` |
| E10 | AI-like writing forced on 209 humans | BOT verdicts rose from 2 to 9 | `python scripts/ai_writing_stress.py tone` |
| E11 | Each signal alone, dev half | Templates 0.86 AUC, no rest gap 0.76, generic comments 0.12 | `python scripts/signal_strength.py` |

**Negative results worth reporting:** E1, E4, E7, E8, E9 and E11.

---

## 4. Earlier studies

| Study | What it says | Why it matters here | Checked |
|---|---|---|---|
| La Cava, Aiello, Tagarelli (2025), [Machines in the Crowd?](https://arxiv.org/abs/2510.07226) | See below | Closest study to our second question | Full text, in part |
| Im et al. (2019), [Still out there](https://arxiv.org/abs/1901.11162) | Russian trolls on Twitter "are not merely software-controlled bots". Trolls were told apart with 78.5% precision, AUC 98.9% | Supports treating them as a separate kind, and shows they can be detected | Abstract |
| Crothers, Japkowicz, Viktor (2019), [Towards Ethical Content-Based Detection](https://arxiv.org/abs/1908.11030) | Uses Reddit's 2018 list. Text models wrongly flag more English written by native Russian speakers | Warning about bias against non-native writers | Abstract, parts of text |
| Li, Kang, De Bie (2026), [Current Data and Evaluation Practice](https://arxiv.org/abs/2612.16595) | No existing dataset meets their four criteria for testing detection of language-model bots from text. Single posts are often too short for AI-text detectors | Very recent. Read in full before designing our next test | Abstract |
| Qiao et al. (2024), [BotSim](https://arxiv.org/abs/2412.13420) | Older detection methods do worse on language-model bots | Possible test set | Abstract, parts of text |
| Feng et al. (2024), [What Does the Bot Say?](https://arxiv.org/abs/2402.00371) | Language models help detection, but also cut detector performance by up to 29.6% when used to evade | Limits of any detector | Abstract |
| Ng, Carley (2025), [Are LLM-Powered Social Media Bots Realistic?](https://arxiv.org/abs/2508.00998) | Simulated bots differ from real bots and humans | Caution about BotSim-24 | Abstract |
| Muzumdar et al. (2025), [The Dead Internet Theory: A Survey](https://arxiv.org/abs/2502.00007) | Reviews the origin and claims of the theory | Background | Abstract |
| Baumgartner et al. (2020), [The Pushshift Reddit Dataset](https://arxiv.org/abs/2001.08435) | Describes a widely used Reddit archive | Cite for archive background | Abstract |
| Rauchfleisch, Kaiser (2020), [False positive problem of automatic bot detection](https://doi.org/10.1371/journal.pone.0241045) | Title matches our result E7 | Read next | Record |
| Pacheco et al. (2021), [Uncovering Coordinated Networks](https://doi.org/10.1609/icwsm.v15i1.18075) | Methods for finding coordinated accounts | Read before designing swarm detection | Record |
| Hurtado, Ray, Marculescu (2019), [Bot Detection in Reddit Political Discussion](https://doi.org/10.1145/3313294.3313386) | Same platform and topic | Read next | Record |
| Ferrara et al. (2016), [The rise of social bots](https://doi.org/10.1145/2818717) | Common reference | Compare definitions | Record |
| Cresci (2020), [A decade of social bot detection](https://doi.org/10.1145/3409116) | Overview of the field | Compare definitions | Record |

### The 51-subreddit study in detail

- **Data:** 38,074,021 comments and 4,073,586 submissions, 2022 to 2024, from 51 popular subreddits (totals from a search summary).
- **Method:** a statistical detector of machine-generated text, set to be conservative. It is more reliable on longer text.
- **Amount:** the monthly average peaked at about 2%, and the highest values reached 3%. Some communities reached up to 9% in some months.
- **By community:** `askscience` peaked at 6.33% (July 2023), `malefashionadvice` at 7.69% (July 2023), `teenagers` at 8.46%, `funny` at 3.13% (May 2023), `politics` at no more than 1.28% (September 2023).
- **Who:** about 2% of active users produced all of it.
- **Engagement:** similar to human text, and sometimes higher.
- **Difference from our study:** it measures AI-written *text*, not bots. A person who pastes AI text counts, and a template bot may not. It also does not measure human-to-human replies.

---

## 5. Platform news and events

| Date | Event | Source | Checked |
|---|---|---|---|
| 2018-04 | Reddit published 944 suspected influence accounts | [TechCrunch](https://techcrunch.com/2018/04/11/reddit-bans-944-accounts-linked-to-russian-internet-research-agency) | News summary, plus the dataset itself |
| 2022-11 | ChatGPT released | General knowledge | Not checked |
| 2023-04 | Reddit announced it would charge for its API | [Fortune](https://fortune.com/2023/04/19/reddit-charge-api-access-ceo-steve-huffman-artificial-intelligence-chatgpt) | News summary |
| 2023-05 | Reddit cut off Pushshift, the main research archive | [Forum post](https://reddit.rtrace.io/r/RedditAPIAdvocacy/comments/13esznz/reddit_has_cut_off_historical_data_access_help_us/jmccyzn/?context=3) | News summary, secondary source |
| 2023-07-01 | Paid API access began | [TechTarget](https://www.techtarget.com/whatis/feature/Reddit-pricing-API-charge-explained) | News summary |
| 2024-11 to 2025-03 | University of Zurich researchers secretly ran AI accounts in r/changemyview, posting over 1,700 comments. The results were not published | [404 Media](https://www.404media.co/researchers-secretly-ran-a-massive-unauthorized-ai-persuasion-experiment-on-reddit-users/), [The Register](https://www.theregister.com/2025/04/29/swiss_boffins_admit_to_secretly) | News summary |
| 2026-03-25 | Reddit announced human checks for suspected bots and an [App] label for approved ones. It said it removes about 100,000 accounts a day | [TechCrunch](https://techcrunch.com/2026/03/25/reddit-bots-new-human-verification-requirements), [Engadget](https://www.engadget.com/social-media/reddit-will-prompt-some-accounts-to-verify-humanness-in-latest-bot-crackdown-161000181.html) | News summary |
| 2026-12-22 to 23 | Arctic Shift live search outage. Its monthly downloads are separate. All our keyless sources failed | docs/09 | Tested by us |
| 2027-01 to 03 | Public Reddit API access reported to end | [Arctic Shift issue](https://github.com/ArthurHeitmann/arctic_shift/issues/76) | Not confirmed with Reddit |

The Zurich accounts would be real language-model bots on real Reddit, which is rare. We have not found a full list of them.

---

## 6. Points a reviewer will raise

1. **Our definition is wider than usual.** We count coordinated people typing by hand as bots. Im et al. treat such trolls as different from software bots. The paper must state our definition early and report the two kinds separately.
2. **Labels come from one reviewer.** Claude read samples. A second person should label the same accounts so agreement can be reported.
3. **The benchmark is old and easy.** 2014, openly automated bots.
4. **Presumed humans.** Random accounts may include hidden bots.
5. **The archive misses deleted accounts.** 12.7% of comments in the window have a deleted author. Removed bots may be over-represented among them.
6. **Privacy and ethics.** We study public posts of real people without asking them. Names of humans are not published, but the hashes can be matched to known names. Check your institution's ethics rules before publishing.
7. **AI assistance.** Claude wrote code, labelled accounts and drafted these notes. Many venues require this to be disclosed.
