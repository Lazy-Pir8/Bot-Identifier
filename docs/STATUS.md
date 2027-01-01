# Where It Stands

<samp>where am I right now, and what comes next</samp>

So this is the page to start with. If I come back after a few days and forgot everything, I read this one and I know where I am, what is done, what is still bugging me and what comes next.

Last updated: 2027-01-01. The old plans that used to stand here are in the diary now ([docs/08](08_V1_Audit_and_V2_Research_Log.md), section 8).

> **Abstract.** This document summarises the current state of the study. The detection problem is considered closed for the data at hand: the best detector, Rhadamanthys, identifies 59.9% of banned accounts at a false positive rate of 1.19% on a month outside its training period. The prevalence of automated accounts has been estimated once and remains the subject of ongoing work.

<details>
<summary><b>Contents</b></summary>

- [The two questions](#the-two-questions)
- [How far the detector has come](#how-far-the-detector-has-come)
- [What still bugs me](#what-still-bugs-me)
- [What's next](#whats-next)
- [What I want, always](#what-i-want-always)
- [Decisions in force](#decisions-in-force)
- [What is not in the repository](#what-is-not-in-the-repository)
- [The names](#the-names)
- [How to check that all is well](#how-to-check-that-all-is-well)

</details>

---

## The two questions

| $`\Huge\mathbf{60\ of\ 100}`$ | $`\Huge\mathbf{1.2\ of\ 100}`$ | $`\Huge\mathbf{1.7\%}`$ |
|:---:|:---:|:---:|
| banned bots found | random accounts hit | of comments by hidden bots |

| | Answer so far | Where |
|---|---|---|
| **1. Can a bot be told from a human on Reddit, and how accurately?** | **Yes, often, but far from always.** My best detector, Rhadamanthys, says "almost surely" for 60 of 100 banned accounts and for 1.2 of 100 random ones. With "maybe" it's 77 and 6.2. In January 2026, a month he never learned from | [docs/27](27_The_Team.md), sections 17 and 18 |
| **2. How much of Reddit is humans talking to humans?** | **First answer: most of it, by what I can see.** Hidden bots write about 1.7% of the comments (0.9 to 2.6), known ones about 0.6% more. If the hidden ones are mostly old accounts, it could be up to 10%. An AI that nobody has ever caught isn't in there | [docs/10](10_Definition_and_Dead_Internet_Plan.md), sections 10 to 12 |

**Question 1 is finished with the data I have.** Sixteen ideas in a row yielded no further improvement from the comments of a single account. Question 2 goes on next.

## How far the detector has come

```text
BANNED ACCOUNTS FOUND, "ALMOST SURELY"             January 2026, a month no detector learned from

Basanos        ██████████████████████░░░░░░░░░░░░░░░░░░   54.1%
Rhadamanthys   ████████████████████████░░░░░░░░░░░░░░░░   59.9%
  with maybe   ███████████████████████████████░░░░░░░░░   76.6%

RANDOM ACCOUNTS HIT, WHICH SHOULD STAY SHORT

Basanos        ▏                                           1.2%
Rhadamanthys   ▏                                           1.2%
  with maybe   ██                                          6.2%
```

| When | Detector | Banned accounts found | Random accounts hit | Month |
|---|---|:---:|:---:|---|
| 2026-12-25 | The very first try on modern bots | 8.9% | 1.8% | October 2025, four days |
| 2026-12-28 | The detector before, in the extension today | 45.1% | 6.9% | September 2025, unseen |
| 2026-12-31 | The detector before, the same one | 62.3% | 3.7% | January 2026, unseen |
| 2026-12-31 | Basanos, "almost surely" | 54.1% | 1.2% | January 2026, unseen |
| **2027-01-01** | **Rhadamanthys, "almost surely"** | **59.9%** | **1.2%** | January 2026, the same accounts |
| **2027-01-01** | **Rhadamanthys, with "maybe"** | **76.6%** | **6.2%** | the same |

Different months are differently hard, so only lines with the same month can be compared. And the old school bots of 2014: 87.5% found, 0 of 209 people hit ([docs/09](09_Data_Sources_and_Benchmark_V2.md)).

## What still bugs me

- **Old accounts.** Seven of ten banned accounts over two years old don't get an "almost surely".
- **Strangers get hit more often.** Of random accounts that weren't in my data before, 2.3% instead of 1.2%.
- **People who mostly post over 18 stuff** get an "almost surely" in 3.3% of the cases, heavy posters in 5.9%. That's why it's never a verdict.
- **"Maybe" is wrong for about 6 of 100 real people.** A hint, nothing more.
- **Banned doesn't always mean bot.** My labels come from BotBouncer, and nobody can check them all.
- **Rhadamanthys isn't in the browser extension.** He's too large and knows real accounts' writing. The live scan still uses the older detector.

## What's next

1. **Knowing all of this by heart.** Going through the project page by page, until I can answer any question on it, and my own words get into the texts on the way.
2. **Question 2:** go on with the dead internet, when I say so.
3. **The survey:** three sealed lists are ready ([docs/14](14_Label_Check.md)). I give them to people myself. Answers go into `data/external/survey/answers`, then `scripts/survey.py read`. Under 20 readers there's no conclusion.
4. **Later:** the big run over all months, maybe a light version for the extension that only gives hints (or I discontinue it), and whole networks instead of 1 in 100 accounts. The private copy of the data on Kaggle is being made right now ([docs/13](13_Datasets_and_References.md)).

**Open ends, on purpose:** February 2026 is read up to 6.9 of 42.5 GB and can go on (docs/27, section 17). The archive with the ban lists now asks for a login, so I have no labels for months after February 2026.

## What I want, always

- **Leave something behind for the open internet:** an open count of bots on Reddit with an honest range, an open detector, and data without names (docs/19, and as a story docs/20).
- New signals and new weights from data, all the time.
- New behaviours for my own lab bots, and then a good look at what they do. Plan: docs/15, section 12.
- After every result, it should be clear where it's saved.
- **Every detector version gets its own cool name, and I choose it.** No numbers in a row, that's monotonous (2026-12-28).
- **Every exact detail goes into the records, at the same time as the work:** settings, versions, seeds, hardware, prompts, steps, sources, and mistakes. Whatever gets said or built is written down too. For research that's the important part (2026-12-28). The shared settings are in [docs/26](26_Methods_in_Detail.md).

## Decisions in force

| Topic | Decision |
|---|---|
| Free local models as bots | **Yes, a good trick.** Try several, better ones too, made smaller (quantised) so that they run on my 4 GB card (2026-12-28, docs/15, section 19) |
| Research or extension | **Research first.** The best detector may be large, as long as it runs on my laptop. A light version for the extension can follow (2026-12-28) |
| Storage | Months are kept whole in a separate folder on a second disk. Plan: a private Kaggle dataset as backup, public only without names and text (docs/13, last section) |
| Batches (same creation hour, same place) | **Goes into the detector.** Not by size alone: the accounts must also behave alike (docs/18, sections 14 and 16) |
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | A few people wrongly flagged are acceptable if many more bots are caught. Always report both |
| Very even comment length | Medium signal, in the code. Can decide alone |
| Agreeing, rarely saying "I" | Weak signal, in the code. Only supports fairly even length |
| Human words (I, was, would, you, numbers, swearing ...) | In the code. Only protect people, in the agreeing rule. Never label a bot |
| Plain style: never does what people do now and then | Medium signal, in the code. Can decide alone (docs/15, section 8) |
| Learned model | In the code, decides alone. Trained on half A of October to December 2025 and the bot lab (docs/18, sections 21 and 22). Limits: 3% of random accounts for BOT, 5% for SUSPECT (question 31, docs/17) |
| Where an account writes | Only support, never BOT alone (question 30, docs/17) |
| Build order | Automated single accounts first, groups working together later |
| Data | Use every useful source and year. I will free up storage |
| Live collection | Paused |
| Same comment every time, for 7 or more days | BOT, hard rule, in the code. Erased comments do not count |
| 48 hours without a 3-hour break, or 96 hours without a 5-hour break | BOT, hard rule, in the code |
| Comments that resemble each other | Strong signal, in the code. BOT only with a second sign |
| Bot-like name | Small signal, never enough |
| New data | Use every bot list and dataset I can find, and reference it in docs/13 |
| Template comments | Signal only. Moderators are HUMAN if they also write ordinary comments |
| Comments read per account | All available |
| Messages of games and apps | Ignored, like erased comments (`data/platform_messages.csv`) |
| Replies: whether and how fast | Only add to a score of 0.25 or more. Never lower one |
| Erased comments | Ignored. Use the conversation around them |
| Scoring weights | The four layer weights are **not changed yet**. Single signals have changed, see docs/12, section 10 |

## What is not in the repository

These files stay on my laptop, because they contain real people's names and comments:

| File | How to get it back |
|---|---|
| `data/archive.sqlite` | `botid build-archive` |
| `data/external/june_2014/` (325 MB) | `python scripts/build_june.py`, see the top of the script |
| `data/external/june_11days/` (1.1 GB) | `python scripts/identical_comments.py build FOLDER`. Run it again if the download breaks off |
| `data/external/reddit_ira_2018/` | [Download link](https://github.com/ALCC01/reddit-suspicious-accounts) |
| Full June 2014 window | `python scripts/population_2014.py build FILE` |

## The names

I like my projects alive, so the detectors have real names, and I pick them.

| Name | What it is | Where the name comes from |
|---|---|---|
| **Deckard** | Frozen on 2026-12-28. Reads comments: habits, writing style, phrase book. File `next_1.joblib` (docs/22, section 18) | Rick Deckard from *Blade Runner* (1982), who has to tell artificial humans from real ones. The film never quite says if he is one himself |
| **Argus** | Deckard plus the posts and their titles (docs/22, sections 22 and 33) | Argus Panoptes, the giant with a hundred eyes from the Greek myths. Some of them are always awake |
| **Basanos** | Frozen on 2026-12-29. Argus and the detector before, as a team: both say yes, or only one. File `best_team.joblib` (docs/27, sections 3 and 4) | The touchstone of the ancient Greeks. Rub gold on it, and the streak shows whether it's real |
| **Rhadamanthys** | **The best one, since 2027-01-01.** Argus alone, asked how sure he is, with two strict limits for each of 12 crowds. File `strict_argus.joblib`, on top of the judges in `best_team.joblib` (docs/27, sections 16 to 18) | The strict judge of the dead in the Greek myths |

For a few hours Basanos was called Gom Jabbar. The older versions never got a name. In the docs they're "the frozen detector", "the detector before" or "the trees now".

**Fingerprints** (sha256): Deckard `61bc25618edc…`, Basanos `00045a45ce1c…`, Rhadamanthys `f8ba495ba1fe…`.

## How to check that all is well

```
.venv/bin/python -m pytest -q                       # 172 tests
.venv/bin/botid benchmark                           # the 305 accounts of 2014
BOUNCER_LIST=bouncer_list_2026 .venv/bin/python scripts/check_strict.py FOLDER next_1 2026-01     # Rhadamanthys, needs New Volume
```

After a restart, New Volume has to be connected first (click it in the file manager). Heavy jobs only run through `scripts/keep_cool.py`, one after the other (docs/26). Nothing starts by itself.

---

<sub>[All pages](../README.md#read-more) &nbsp;·&nbsp; [V1 Audit and V2 Research Diary](08_V1_Audit_and_V2_Research_Log.md) →</sub>
