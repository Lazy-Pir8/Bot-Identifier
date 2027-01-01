# The Four Layers

<img src="images/03.svg" alt="four ways to look at an account" width="100%">

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 03 | *Status:* finished, V2 took over  
> *Navigation:* [← 02 Dynamic Weighting](02_Context_Aware_Dynamic_Weighting_Engine.md) | **03 Four-Layer Forensics** | [04 Evidence Hierarchy →](04_Three_Tier_Evidence_Hierarchy_and_Latency.md)

---

## 1. Four ways to look at an account

One sign alone fools you easily. So V1 looks at an account from four sides:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Composite Threat Evaluation Vector                   │
├──────────────────┬──────────────────┬──────────────────┬───────────────┤
│ Layer 1: S_meta  │ Layer 2: S_temp  │ Layer 3: S_ling  │ Layer 4: S_net│
│ Account Metadata │ Temporal Dynamics│ Text Forensics   │ Network Graph │
└──────────────────┴──────────────────┴──────────────────┴───────────────┘
```

Each layer gives a number in $[0.0, 1.0]$, and says in plain words why.

---

## 2. Layer 1: the account itself ($S_{\text{meta}}$)

What the account looks like before reading a single comment ([`src/features/metadata_extractor.py`](../src/features/metadata_extractor.py)).

```python
detail.final_score = (
    0.25 * detail.username_score
    + 0.25 * detail.dormancy_score
    + 0.20 * detail.karma_score
    + 0.15 * detail.age_score
    + 0.15 * detail.flag_score
)
```

### Key Sub-Metrics & Algorithmic Rules:

1. **The username:**
   - Names that Reddit suggests by itself, found with this pattern:
     ```python
     _DEFAULT_NAME_RE = re.compile(r"^[A-Z][a-z]+[_-][A-Z][a-z]+[_-]\d{3,5}$")
     ```
     *Score:* $0.85$ (e.g. `Adjective_Noun_1234`).
   - Throwaway names (`(?i)(throwaway|burner|anon)\d*`) $\to 0.50$.
   - Random strings ($\ge 12$ letters and digits) $\to 0.35$.
   - Names that simply say bot (`(?i)(_bot$|^bot_|-bot$)`) $\to 1.00$.

2. **The long sleep before the first comment:**
   - Bot farms make thousands of accounts and let them get old, because many filters only distrust new ones. Sneaky.
   - If the account is $>90$ days old and was silent for $>60$ days before its first known comment:
     $$S_{\text{dormancy}} = \min\left(\frac{\text{dormancy\_days}}{365}, 1.0\right) \times 0.90$$

3. **Odd karma:**
   - **Nearly all from links:** link karma $> 0.95$ of the total, and $> 5,000$ of it, smells like a reposter $\to 0.80$.
   - **Too fast:** more than $200 \text{ karma/day}$ since the account was made $\to 0.75$.

4. **Flags:**
   - `is_suspended = True` $\to 1.00$.
   - `history_hidden = True` $\to 0.30$.
   - `has_verified_email = False` $\to +0.10$.

---

## 3. Layer 2: time ($S_{\text{temporal}}$)

When does the account post? Everybody has to sleep, and that makes this layer so interesting ([`src/features/temporal_analyzer.py`](../src/features/temporal_analyzer.py)).

```mermaid
flowchart LR
    Timestamps[Comment & Post Timestamps] --> Circadian[24-Hour Circadian Bucket]
    Timestamps --> IAT[Inter-Arrival Time std/mean]
    Timestamps --> Burst[5-Minute Sliding Density]
    Timestamps --> Subreddit[Subreddit Distribution]
    
    Circadian --> SleepCheck[Sleep Trough Absence Check]
    Subreddit --> Monomania[Hyper-focus vs Scatter]
    Subreddit --> Propaganda[Political Cluster Check]
```

### Key Sub-Metrics & Algorithmic Rules:

1. **Spread over the day:**
   - All comments go into 24 one-hour boxes (UTC). People leave a hole of 4–8 hours where they sleep.
   - Shannon entropy measures how evenly they're spread:
     $$H(X) = -\sum_{i=0}^{23} p(x_i) \log_2 p(x_i), \quad H_{\max} = \log_2(24) \approx 4.585$$
   - Scaled to 0 to 1:
     $$S_{\text{circadian}} = \frac{H(X)}{H_{\max}}$$
   - Above $S_{\text{circadian}} > 0.92$ the account is awake at practically all 24 hours, like a program on a server.

2. **No sleep at all (24/7):**
   - Sleep often crosses midnight (e.g. 22:00 to 06:00 UTC), and a simple list from 0 to 23 cuts it in half.
   - A neat trick: put the 24 hours twice in a row to get a **48-hour circle** (`extended_hours = hour_buckets + hour_buckets`), then look for the longest quiet stretch.
   - Active in $\ge 20$ of 24 hours, never quiet for $4\text{ hours}$ ($<4$), with $\ge 15$ comments:
     $$S_{\text{shift\_pattern}} = 0.90 \quad \text{(Flagged: Superhuman 24/7 Activity)}$$

3. **Gaps between comments (IAT):**
   - People read, think, go to work, so their gaps are all over the place. A program waits $N$ seconds $\pm \epsilon$, every time.
   - Measured by the coefficient of variation ($CV$) of the gaps ($\Delta t < 6\text{h}$):
     $$CV = \frac{\sigma_{\Delta t}}{\mu_{\Delta t}}$$
   - $CV < 0.15 \to S_{\text{iat}} = 0.95$ (like a clock).
   - $CV < 0.30 \to S_{\text{iat}} = 0.65$.

4. **Bursts:**
   - A window of 300 seconds (5 minutes) moves over all comments.
   - $\ge 15$ comments within 300 seconds $\to S_{\text{burst}} = 1.00$ (nobody types that fast).
   - $\ge 8$ comments in 300 seconds $\to S_{\text{burst}} = 0.60$.

5. **Where it posts:**
   - **One place only:** $\ge 80\%$ of comments in one subreddit, over $\ge 8$ actions $\to S_{\text{monomania}} = 0.90$.
   - **Heated topics only:** $\ge 80\%$ in political or money subreddits (`r/politics`, `r/worldnews`, `r/wallstreetbets`, `r/cryptocurrency`) $\to S_{\text{propaganda}} = 0.85$.
   - **All over the place:** $>80\%$ of subreddits visited only once, with high entropy $\to S_{\text{randomness}} = 0.90$ (a crawler).

---

## 4. Layer 3: the text ($S_{\text{linguistic}}$)

How does it write, in comments and in posts ([`src/features/text_forensics.py`](../src/features/text_forensics.py))?

### Key Sub-Metrics & Algorithmic Rules:

1. **Known bot phrases:**
   - Compared with the list in [`data/bot_phrases.py`](../data/bot_phrases.py).
   - Exact phrases need a Jaro-Winkler similarity of $\ge 0.92$ (e.g. *"I am a bot, and this action was performed automatically"*).
   - Looser ones need $\ge 0.88$ (e.g. *"beep boop", "good bot", "bad bot", "tip sent via"*).
   - Patterns catch tip commands, image descriptions and cross-post headers.

2. **New comments count more:**
   - An account can change hands, so older comments fade away:
     $$w_i = e^{-0.1 \cdot i}$$
     $i = 0$ is the newest comment, or the one on the page.

3. **AI manners:**
   - Careful both-sides phrases and customer service greetings:
     ```python
     _LLM_MARKERS = [
         r"(?i)great (question|insight|point|observation)",
         r"(?i)hope (this|that) helps",
         r"(?i)it'?s important to (remember|consider|note)",
         r"(?i)while (both|all) (sides?|parties?) (have|make)",
         r"(?i)i (completely |fully )?(understand|see) where you'?re coming from"
     ]
     ```
   - $\ge 2$ of these per comment, in more than $30\%$ of comments, raises the score.

4. **Always the same reading level:**
   - Flesch Reading Ease of every comment:
     $$\text{FRE} = 206.835 - 1.015 \left(\frac{\text{total words}}{\text{total sentences}}\right) - 84.6 \left(\frac{\text{total syllables}}{\text{total words}}\right)$$
   - People jump around: a rant here, two words there ($\sigma_{\text{FRE}} \in [20, 40]$). Models stay in a narrow band ($\sigma_{\text{FRE}} < 5$).
   - $\sigma_{\text{FRE}} < 5 \to S_{\text{readability}} = 0.90$.

5. **Templates:**
   - Every comment is compared with every other (Jaro-Winkler).
   - If $\ge 70\%$ of them are $\ge 0.75$ alike, it's filling in a template.

---

## 5. Layer 4: the company it keeps ($S_{\text{network}}$)

Who does this account hang around with ([`src/features/network_mapper.py`](../src/features/network_mapper.py))?

```python
detail.final_score = (
    0.45 * detail.cooccurrence_score
    + 0.30 * detail.reply_pair_score
    + 0.25 * detail.known_bot_association
)
```

### Key Sub-Metrics:
1. **The same threads:**
   - Looks for other accounts that keep appearing under the same `submission_id`.
   - In $>30\%$ of the same threads ($\ge 2$ times), they count as regular companions.
2. **Replying to each other:**
   - Accounts that keep answering this one within minutes ($\ge 2$ direct replies).
3. **Bad company:**
   - If the companions are known `BOT` or `SUSPECT` accounts, the score grows with their share:
     $$S_{\text{known\_bot}} = \min\left(\frac{N_{\text{bots}}}{N_{\text{associates}}}, 1.0\right)$$

---

> [!NOTE]
> This layer is careful on purpose. If nothing is known about an account's company, $S_{\text{network}} = 0.0$ and its weight goes to the other layers. Nobody is punished for being unknown.

---

> [!TIP]
> **Next:** how strong each kind of evidence is, the $O(1)$ shortcut for known accounts, and how it got fast: **[04 Three-Tier Evidence Hierarchy & Latency](04_Three_Tier_Evidence_Hierarchy_and_Latency.md)**.

