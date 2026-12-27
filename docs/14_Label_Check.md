# Label Check: 50 Accounts

Here's an uncomfortable truth: many labels in this project were not made by a person. They were made by a language model, **Claude Opus 5.6**, which read comments with the names hidden. I decided to trust its reading for now, because otherwise nothing would move forward. But an AI deciding who is a bot really needs somebody checking it, so this page lets a person do exactly that.

**Status:** prepared 2026-12-24. No person has labelled them yet. That job is mine, and it's coming before the weights are final.

## How it works

1. Make the page: `python scripts/own_labels.py FOLDER sheet` (FOLDER is made by `scripts/build_june.py`).
2. Open `data/external/label_check.html` in a browser. It shows 50 accounts in random order, eight random comments each, without names.
3. Pick **Bot**, **Person** or **Cannot tell** for each, and press Save. You get `my_labels.csv`.
4. **Only then** open `data/label_check_answers.csv` with the model's labels. No peeking!
5. Report how often the two agree, and Cohen's kappa, which corrects for agreeing by luck.

## What is in it

| Model's label | Accounts |
|---|---|
| Bot | 20 |
| Looks like a person | 25 |
| Unclear | 5 |

- They come from the 304 labelled accounts in `data/review_*.csv` that have 20 or more comments. These are the **hard cases**, picked because they post fast or hardly sleep, so expect less agreement than on ordinary accounts.
- The page itself isn't in the repository, because it quotes real people. The accounts are identified by hash, so anyone with the public archive can rebuild it.
- The model sometimes saw five comments, sometimes more with the replies around them. The page shows eight, so both sides didn't see exactly the same.
- For a paper, two or more people should label them.
