# Can a Small Neural Network Read What the Counting Misses?

2026-12-27. Script: `scripts/text_net.py`. Raw output: [seed_1.txt](results/text_net/seed_1.txt).

My learned model never reads. It counts: gaps, lengths, places, words. So I tried the opposite: a small neural network that gets the comments themselves, letter by letter, and has to find out alone what a bot looks like. Trained on my own laptop, on an RTX 3050 with 4 GB.

**This is a study beside the detector.** The detector is frozen until September is tested, and nothing in it has changed.

## 1. How it's built

- **What it sees:** the newest 48 comments of an account, the first 128 bytes of each, the pause before each, and whether it answers a post. Links and usernames are masked, and it isn't told the subreddits.
- **How it reads:** one layer slides over the letters and makes a short summary of each comment. A second one (attention) looks at all comments of the account together.
- **Small:** 927,000 weights, written in PyTorch. No ready language model inside, it starts knowing nothing, not even what a word is.
- **Learning:** 41,555 account histories of half A from October, November and December (banned by BotBouncer against random accounts), 5 rounds, about 12 minutes. Every month's random accounts weigh as much as its banned ones, so the month can't give the answer away.
- **Test:** half B, 33,462 banned and 10,325 random histories. Neither the network nor the learned model trained on them.
- **Both together:** a simple weighted sum. The weights come from a tenth of half A that neither was trained on (that tenth also picked the network's best round).

**Trap test first:** with random numbers in place of the network, the sum gains between -0.1% and +0.1%. So the comparison doesn't hand out presents.

## 2. The result: it loses alone, but it helps

Banned accounts found when 3% of the random accounts of the same group are flagged, and AUC:

| Half B | Learned model | Network | Both |
|---|---|---|---|
| October | 56.0% (0.885) | 48.2% (0.853) | **57.7%** (0.887) |
| November | 65.1% (0.911) | 51.3% (0.875) | **65.9%** (0.912) |
| December | 67.3% (0.922) | 61.2% (0.897) | **69.2%** (0.925) |
| Short comments, all months | 45.8% (0.887) | 34.3% (0.835) | **47.7%** (0.891) |
| Longer comments, all months | 66.3% (0.884) | 61.6% (0.847) | **67.7%** (0.885) |

These are the scores of the learned model alone, without the hand rules and batches of the whole detector. So they aren't the numbers of docs/18.

**Is the gain real?** Both minus learned model, with 1,000 draws of whole accounts:

| | Gain | 95% interval |
|---|---|---|
| October | +1.7% | -1.4% to +3.6% |
| November | +0.8% | -0.1% to +2.0% |
| December | +1.9% | -0.3% to +5.7% |
| **Mean of the three** | **+1.5%** | **+0.3% to +3.0%** |

## 3. What this taught me

1. **Counting beats reading.** 300 small trees on 65 habits that I can explain are better than a network that gets the raw text. I didn't expect it to be this clear.
2. **But the network does see something of its own.** Small, about one and a half more bots in every hundred. No single month proves it, only the three together.
3. **It isn't the answer for short comments.** I hoped for the most there, and it's the network's weakest place. There's really little to read in "lol same", for a network too.
4. **It's the same picture as with Gemini** (docs/21): a completely different way of looking finds mostly the same bots. The ones left over are hard for everybody.

**What it can't tell yet:** it learned from the same three months it's tested on (other accounts, but the same time). Whether it keeps its value in a month it has never seen will show in September.
