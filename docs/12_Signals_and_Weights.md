# Signals and Weights

Started 2026-12-23. The definition is in [docs/10](10_Definition_and_Dead_Internet_Plan.md). This file decides what we measure and how much each part counts. No scoring code has changed yet.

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

## 3. Discussion log

Question numbers continue from docs/10.

| No. | Question | Answer |
|---|---|---|
| 7 | Which mistake is worse: calling a person a bot, or missing a bot? | **Calling a person a bot is worse. Defensive for now.** Much human behaviour can look like a bot's, and those people must still be HUMAN. The owner first leaned towards an aggressive approach, so as not to miss smart bots, and may revisit this once signals and weights are decided (owner, 2026-12-23) |
| 8 | Which kind of bot first? | **Automated single accounts.** Groups working together come later (owner, 2026-12-23) |
| 9 | Which years? | **Every useful source and year.** Storage is not a limit, because the owner will free up space (owner, 2026-12-23) |
