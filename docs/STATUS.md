# Where We Are

Last updated: 2026-12-23, end of day. **Start here.** Update this file at the end of each working day.

---

## Goal

A research study, possibly a paper, on two questions:

1. Can a bot be told from a human on Reddit, and how accurately?
2. How much interaction on Reddit is human with human? Does the dead internet theory hold there?

## Done so far

- V1 audited, and most of its faults fixed ([docs/08](08_V1_Audit_and_V2_Research_Log.md)).
- Offline benchmark built: 96 automated bots and 209 humans, 11 days of June 2014 ([docs/09](09_Data_Sources_and_Benchmark_V2.md)).
- Definition of a bot agreed after six questions ([docs/10](10_Definition_and_Dead_Internet_Plan.md), section 2).
- Each current signal measured alone ([docs/12](12_Signals_and_Weights.md), section 2).
- Datasets, earlier studies and news recorded for a paper ([docs/11](11_Research_Evidence.md)).

## Decisions in force

| Topic | Decision |
|---|---|
| Bot | Automated accounts always. People typing by hand only when several accounts act as one will |
| Mistakes | Defensive for now: avoid calling people bots, but always report bots missed too |
| Build order | Automated single accounts first, groups working together later |
| Data | Use every useful source and year. The owner will free up storage |
| Live collection | Paused |
| Scoring weights | **Not changed yet** |

## Start here next time

1. **Agree on signals**, one question at a time: which to keep, rebuild or drop. Begin with the table in docs/12.
2. **Agree on weights**, using the `dev` half only.
3. **Get newer data.** Arctic Shift has monthly downloads up to November 2026 (docs/11, section 2). Choose months and check free space first.
4. Rebuild the automated score, then test it on new accounts.

## Known open problems

- The detector finds only 6 of 225 influence accounts.
- Benchmark labels come from one reviewer. A second person should check them.
- The benchmark is old, short, and has only easy bots.
- Live sources were down when last checked on 2026-12-23.

## What is not in the repository

These stay on the owner's computer, because they contain real people's names and comments:

| File | How to get it back |
|---|---|
| `data/archive.sqlite` | `botid build-archive` |
| `data/external/reddit_ira_2018/` | [Download link](https://github.com/ALCC01/reddit-suspicious-accounts) |
| Full June 2014 window | `python scripts/population_2014.py build FILE` |
