# Weights That Move

<img src="images/02.svg" alt="weights that move" width="100%">

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 02 | *Status:* finished, V2 took over  
> *Navigation:* [← 01 Data Pipeline](01_Data_Pipeline_and_Multi_Archive_OSINT.md) | **02 Dynamic Weighting** | [03 Four-Layer Forensics →](03_Four_Layer_Behavioral_Forensics.md)

---

## 1. What's wrong with a fixed sum

The obvious way to score an account is to add up the layers with fixed weights:

$$\text{Score}_{\text{bot}} = w_1 S_{\text{meta}} + w_2 S_{\text{temporal}} + w_3 S_{\text{linguistic}} + w_4 S_{\text{network}}$$

With weights that never change, like:

$$\vec{w}_{\text{static}} = [w_{\text{meta}}=0.25, \; w_{\text{temporal}}=0.25, \; w_{\text{linguistic}}=0.30, \; w_{\text{network}}=0.20]$$

### Good grammar as a disguise
I already guessed in my first notes that a plain weighted average won't be very accurate. Since language models like GPT-4 and Claude are everywhere (2024 and later), here's why:
- Bot operators, propaganda farms and hidden advertisers let a model write varied, fluent, clean English.
- So their text score drops to nearly nothing ($S_{\text{linguistic}} \approx 0.05$).
- And in a fixed sum that lovely text **waters down** everything else that screams bot.

#### An example
Take a sleeper account used for propaganda:
- $S_{\text{meta}} = 0.85$ (made 2 years ago, 0 activity for 700 days, woke up 3 days ago, name like `Adjective_Noun_1234`).
- $S_{\text{temporal}} = 0.90$ (posts 24/7, never sleeps, 80% of it in `r/politics`).
- $S_{\text{linguistic}} = 0.05$ (a model writes: *"I respectfully disagree with this policy because..."*).
- $S_{\text{network}} = 0.00$ (nothing known about its friends yet).

With fixed weights:
$$\text{Score} = (0.25 \times 0.85) + (0.25 \times 0.90) + (0.30 \times 0.05) + (0.20 \times 0.00) = 0.2125 + 0.2250 + 0.0150 + 0.0000 = \mathbf{0.4525}$$

**Result:** **0.45**. That's **SUSPECT at most**, far from the bot limit ($\ge 0.65$). It never sleeps and still walks free, because it writes nicely!

---

## 2. The idea: let the account decide the weights

So the weights ([`src/models/bot_classifier.py`](../src/models/bot_classifier.py#L66-L179)) aren't fixed numbers any more. They're a function $\vec{w}(x)$ of how the account behaves:

$$\text{Score}_{\text{bot}} = \vec{w}(x) \cdot \vec{S} = w_{\text{meta}}(x) S_{\text{meta}} + w_{\text{temp}}(x) S_{\text{temp}} + w_{\text{ling}}(x) S_{\text{ling}} + w_{\text{net}}(x) S_{\text{net}}$$

```mermaid
flowchart TD
    RawScores["Raw Feature Scores: S_meta, S_temp, S_ling, S_net"] --> CheckSparse{Sparse History? < 5 comments}
    
    CheckSparse -->|Yes| ApplySparse["Sparsity Mode:
    w_meta = 0.40
    w_ling = 0.45
    w_temp = 0.05
    w_net = 0.10"]
    
    CheckSparse -->|No| CheckDecoupling{"Linguistic Decoupling?
    S_ling < 0.25 AND max(non_ling) >= 0.50"}
    
    CheckDecoupling -->|Yes: Clean Grammar Shield| ApplyDecoupling["Linguistic Decoupling:
    w_ling = 0.08 (slashed)
    w_temp = 0.45 (boosted)
    w_meta = 0.32 (boosted)
    w_net = 0.15"]
    
    CheckDecoupling -->|No: Standard Flow| CheckTopological["Topological Adjustments:
    • Monomania/Propaganda? (w_temp +0.12, w_meta +0.08)
    • Random Scatter? (w_temp +0.10, w_meta +0.05)
    • 24/7 Sleep Absence? (w_temp +0.10)
    • Network Ring? (w_net +0.15)"]
    
    ApplySparse --> CheckNet{Has Network Data?}
    ApplyDecoupling --> CheckNet
    CheckTopological --> CheckNet
    
    CheckNet -->|No| ZeroNet["w_net = 0.0"]
    CheckNet -->|Yes| Normalize
    ZeroNet --> Normalize["Strict Normalization:
    w_i = w_i / sum(w)
    sum(w_i) = 1.000"]
    
    Normalize --> FinalDot["Compute Final Score = w • S"]
```

---

## 3. The six rules

### Rule 1: Don't be fooled by clean grammar
When the text looks human ($S_{\text{ling}} < 0.25$) but something else is clearly odd ($\max(S_{\text{temp}}, S_{\text{meta}}, S_{\text{net}}) \ge 0.50$):

```python
if s_ling < 0.25 and non_ling_max >= 0.50:
    w_linguistic = 0.08
    w_temporal = 0.45
    w_meta = 0.32
    w_network = 0.15 if has_network_data else 0.0
```

#### The same sleeper again
- With $w_{\text{net}} = 0.0$, scale the weights so they add up to one:
  - $\sum w = 0.08 + 0.45 + 0.32 = 0.85$
  - Normalized $w_{\text{temp}} = 0.45 / 0.85 = \mathbf{0.529}$
  - Normalized $w_{\text{meta}} = 0.32 / 0.85 = \mathbf{0.376}$
  - Normalized $w_{\text{ling}} = 0.08 / 0.85 = \mathbf{0.094}$

$$\text{Score} = (0.376 \times 0.85) + (0.529 \times 0.90) + (0.094 \times 0.05) = 0.3196 + 0.4761 + 0.0047 = \mathbf{0.8004}$$

**Result:** from **0.45** to **0.80**, **BOT**. Got you. The nice text can't cover for the rest any more.

---

### Rule 2: One topic and nothing else, or only politics
When an account lives in one subreddit, or only in heated political ones:

$$\text{Condition: } \text{monomania\_score} \ge 0.60 \quad \lor \quad \text{propaganda\_risk\_score} \ge 0.60$$

- $w_{\text{temporal}} \leftarrow w_{\text{temporal}} + 0.12$
- $w_{\text{meta}} \leftarrow w_{\text{meta}} + 0.08$
- $w_{\text{linguistic}} \leftarrow \max(w_{\text{linguistic}} - 0.15, 0.10)$

*Why:* troll accounts and company accounts change their wording to slip past text filters. Their obsession with one place and their missing sleep are harder to hide. (Careful: many real people are like that too. V2 looks at this again.)

---

### Rule 3: Everywhere at once
When an account jumps between dozens of unrelated communities ($>80\%$ unique subreddits):

$$\text{Condition: } \text{randomness\_score} \ge 0.65$$

- $w_{\text{temporal}} \leftarrow w_{\text{temporal}} + 0.10$
- $w_{\text{meta}} \leftarrow w_{\text{meta}} + 0.05$
- $w_{\text{linguistic}} \leftarrow \max(w_{\text{linguistic}} - 0.10, 0.12)$

*Why:* a crawler goes from `r/AskReddit` to `r/aww` to `r/gaming` within seconds. Speed and spread say more than the words.

---

### Rule 4: Never sleeps
When an account posts in 20+ different hours of the day and never rests ($<4\text{h}$ at most):

$$\text{Condition: } \text{shift\_pattern\_score} \ge 0.65$$

- $w_{\text{temporal}} \leftarrow w_{\text{temporal}} + 0.10$
- $w_{\text{linguistic}} \leftarrow \max(w_{\text{linguistic}} - 0.08, 0.10)$

---

### Rule 5: Always with the same friends
When an account keeps turning up in the same threads as known bots, or they keep replying to each other:

$$\text{Condition: } S_{\text{network}} \ge 0.50 \quad \land \quad \text{has\_network\_data} = \text{True}$$

- $w_{\text{network}} \leftarrow w_{\text{network}} + 0.15$
- $w_{\text{linguistic}} \leftarrow \max(w_{\text{linguistic}} - 0.10, 0.10)$

---

### Rule 6: Hardly any history
When the history is hidden and there are fewer than 5 comments:

$$\text{Condition: } \text{history\_hidden} = \text{True} \quad \land \quad \text{comment\_count} < 5$$

- $w_{\text{meta}} = 0.40$
- $w_{\text{temporal}} = 0.05$ (with $<5$ comments, time tells you nothing)
- $w_{\text{linguistic}} = 0.45$ (mostly the comment on the page)
- $w_{\text{network}} = 0.10 \text{ if network data exists, else } 0.00$

---

## 4. The weights must add up to one

If you move weights around, one thing must stay true:

$$\sum_{i \in \{\text{meta}, \text{temporal}, \text{linguistic}, \text{network}\}} w_i = 1.000$$

Otherwise the score could:
1. Go above $1.0$, which makes no sense for a probability.
2. Come out too low, so bots slip through.

So the last step in [`src/models/bot_classifier.py`](../src/models/bot_classifier.py#L168-L178) always scales them back:

```python
total = w_meta + w_temporal + w_linguistic + w_network
if total > 0:
    w_meta /= total
    w_temporal /= total
    w_linguistic /= total
    w_network /= total
else:
    w_meta, w_temporal, w_linguistic, w_network = 0.25, 0.25, 0.30, 0.20

return round(w_meta, 4), round(w_temporal, 4), round(w_linguistic, 4), round(w_network, 4), dynamic_notes
```

---

## 5. Fixed against moving weights

| Target Persona | Layer Scores $[S_m, S_t, S_l, S_n]$ | Static Score | Dynamic Weights Applied | Dynamic Score | Verdict |
|---|---|---|---|---|---|
| **Human Gamer** | $[0.10, 0.15, 0.10, 0.00]$ | $0.09$ | Default Normalized: $[0.31, 0.31, 0.38, 0.00]$ | **$0.11$** | **HUMAN** |
| **LLM Astroturfer** | $[0.85, 0.90, 0.05, 0.00]$ | $0.45$ (Miss) | Linguistic Decoupling: $[0.38, 0.53, 0.09, 0.00]$ | **$0.80$** | **BOT** |
| **Propaganda Sockpuppet** | $[0.75, 0.85, 0.30, 0.00]$ | $0.49$ (Miss) | Monomania Boost: $[0.35, 0.48, 0.17, 0.00]$ | **$0.72$** | **BOT** |
| **Crypto Tipper (`tippr`)** | $[0.20, 0.85, 0.90, 0.00]$ | $0.53$ | Multi-Sub Scatter: $[0.27, 0.37, 0.36, 0.00]$ | **$0.69$** | **BOT** |
| **Private Sleeper Account** | $[0.80, 0.00, 0.90, 0.00]$ | $0.47$ (Miss) | Sparsity Mode: $[0.47, 0.00, 0.53, 0.00]$ | **$0.85$** | **BOT** |

---

> [!TIP]
> **Next:** where the four scores ($S_{\text{meta}}, S_{\text{temporal}}, S_{\text{linguistic}}, S_{\text{network}}$) come from: **[03 Four-Layer Behavioral Forensics](03_Four_Layer_Behavioral_Forensics.md)**.

