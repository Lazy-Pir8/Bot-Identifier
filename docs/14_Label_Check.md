# Label Check: 50 Accounts

Many labels in this project were made by a language model, **Claude Opus 5.6**, which read comments with names hidden. This page lets a person check them.

**Status:** prepared 2026-12-24. No person has labelled them yet.

## How it works

1. Make the page: `python scripts/own_labels.py FOLDER sheet` (FOLDER is made by `scripts/build_june.py`).
2. Open `data/external/label_check.html` in a browser. It shows 50 accounts in random order, eight random comments each, without names.
3. Choose **Bot**, **Person** or **Cannot tell** for each, and press Save. This gives `my_labels.csv`.
4. **Only then** open `data/label_check_answers.csv`, which holds the model's labels.
5. Report how often the two agree, and Cohen's kappa, which corrects for agreement by luck.

## What is in it

| Model's label | Accounts |
|---|---|
| Bot | 20 |
| Looks like a person | 25 |
| Unclear | 5 |

- Drawn from the 304 accounts we labelled in `data/review_*.csv` that have 20 or more comments. These are **hard cases**, chosen because they post fast or rarely sleep, so agreement will be lower than on ordinary accounts.
- The page is not in the repository, because it quotes real people. The accounts are identified by hash, so anyone with the public archive can rebuild it.
- The model sometimes saw five comments, and sometimes more with the replies around them. The page shows eight, so both sides did not see exactly the same.
- Two or more people should label them, for a paper.
