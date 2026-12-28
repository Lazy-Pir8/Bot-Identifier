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

---

## The second check: are the old "bots" bots at all? (prepared 2026-12-28)

In July 2022 I found that the old banned accounts Deckard misses still write like the same person as three years ago (docs/22, section 38). So maybe they're real people. The ban list can't tell me: BotBouncer hunts only bots, but it gives **no reason** for a single account, and part of its verdicts are automatic. Of the reports I have, 260,155 are marked banned and only 238 organic or declined. The authors themselves say a ban is no proof (docs/13).

So I read them myself. `python scripts/old_accounts_page.py FOLDER next_1 2022-07` makes `data/external/old_accounts.html`:

| Group (hidden while reading) | Accounts |
|---|---|
| Banned, missed by Deckard | 14 |
| Banned, found by Deckard | 8 |
| Random people | 10 |

All 32 were already writing in July 2022, and all are from half B. Each one shows up to 6 comments of 2022, 9 of 2025 and 6 titles of its posts, in random order and without names. There's a fourth answer this time, **"Person who advertises or spams"**, because that's exactly the kind I suspect. Accounts with more than 20% over 18 posts were left out, so this check says nothing about those. Page and answers stay on my laptop.

**How big is the problem at most?** Of 17,896 banned accounts of half B, 8,221 are missed in every month. 792 of those were writing in July 2022 already, so that's **4% of all banned and 10% of the missed ones**. There can be more of this kind that just weren't active enough in that one month.

**What I expect, written before:** at least 9 of the 14 missed ones look like persons to me, spammers included, and at most 3 of the 8 found ones.

**What I do with it:** 14 accounts can't clean a list. If most of them are people, the next step is a bigger sample, and every result gets a second number without this group. The labels for training only change after that, and only by a rule that's written down first.
