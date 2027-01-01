# How Strong Is the Evidence, and How It Got Fast

<img src="images/04.svg" alt="how strong is the evidence" width="100%">

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 04 | *Status:* finished, V2 took over  
> *Navigation:* [← 03 Four-Layer Forensics](03_Four_Layer_Behavioral_Forensics.md) | **04 Evidence Hierarchy & Latency** | [05 Extension UI →](05_Browser_Extension_and_DOM_Architecture.md)

---

## 1. It was really slow

A normal thread shows 50 to 300 comments. The first version handled that badly:
1. Every single name sent its own request to the local server.
2. The server asked Reddit and the archives for one user after the other.
3. The badges took **10 to 18 seconds** to appear, and the page jumped around. Nobody waits for that.

And why study `AutoModerator` or `RemindMeBot` every time? Everybody knows they're bots.

So two things were added: a **Three-Tier Evidence Hierarchy**, and a list of known accounts in memory that answers in **$O(1)$**.

---

## 2. Three tiers of evidence

```mermaid
graph TD
    User([Target Username u/User]) --> FastStep1{1. In-Memory LRU Cache?}
    FastStep1 -->|Hit < 0.1ms| RetCache[Return Cached Result]
    
    FastStep1 -->|Miss| Tier2Check{2. Tier 2: Watchlist Registry?}
    Tier2Check -->|Hit < 1ms| RetTier2[Return Tier 2 Watchlist Result]
    
    Tier2Check -->|Miss| Tier1Check{3. Tier 1: On-Page Bot Disclaimer?}
    Tier1Check -->|Hit < 1ms| RetTier1[Return Tier 1 Deterministic Result]
    
    Tier1Check -->|Miss| Tier3Pipeline[4. Tier 3: Probabilistic Forensics]
    Tier3Pipeline --> ProfileFetch[Multi-Source Archive Fetch]
    ProfileFetch --> LayerAnalysis[4-Layer Feature Engineering]
    LayerAnalysis --> DynWeight[Dynamic Weight Redistribution]
    DynWeight --> BayesianBoost[Bayesian Calibration]
    BayesianBoost --> RetTier3[Return Tier 3 Result]
```

### What each tier means

| Tier | Tier Classification | Trigger Conditions | Resolution Speed | Expected Output |
|---|---|---|---|---|
| **Tier 1** | **Deterministic Ground Truth** | Explicit self-identification disclaimers in visible comment (*"I am a bot"*, *"performed automatically"*), or superhuman burst ($\ge 15\text{ comments}/5\text{min}$ across different subreddits). | $<1\text{ ms}$ | $S_{\text{bot}} \ge 0.98$, Label: `BOT`, Tag: `TIER_1_DETERMINISTIC` |
| **Tier 2** | **Community Consensus & Watchlists** | Username present in the curated in-memory registry of 60+ known official bots, financial tip bots, utility bots, and verified humans. | $<1\text{ ms}$ | $S_{\text{bot}} = 0.99$ (Bot) or $0.02$ (Human), Tag: `TIER_2_COMMUNITY_WATCHLIST` |
| **Tier 3** | **Behavioral Forensics** | Uncataloged, unknown accounts requiring deep metadata, temporal, linguistic, and network graph analysis. | $1\text{ to }3\text{ seconds}$ | Continuous $S_{\text{bot}} \in [0.0, 1.0]$, Label: `HUMAN` / `SUSPECT` / `BOT`, Tag: `TIER_3_BEHAVIORAL_FORENSICS` |

---

## 3. Three tricks that made it fast

The badge should be there before you notice it's missing. Three things help:

### A. Known accounts in memory, O(1)
When [`src/server.py`](../src/server.py#L35-L36) starts, all known bots and people go from SQLite into a Python dictionary (`_WATCHLIST_MAP`):

```python
# Server initialization
_WATCHLIST_MAP: Dict[str, Dict[str, Any]] = await db.load_all_watchlists()

# Request resolution (O(1) hash lookup)
if u_lower in _WATCHLIST_MAP:
    wl = _WATCHLIST_MAP[u_lower]
    return format_watchlist_response(wl)  # Execution time: 0.04 milliseconds
```

After that the usual suspects (`AutoModerator`, `SaveVideo`, `RemindMeBot`, `tippr`) are answered instantly.

### B. Everybody at once
The extension collects all new names and sends them in one request to `/api/scan-users`.

Then [`src/server.py`](../src/server.py#L148-L240) does this:
1. Splits the batch (up to 50 users) into those already known and those that need a look.
2. Checks the unknown ones side by side with `asyncio.gather()`, not too many at a time.
3. Sends back one answer for all, so connections don't run out.

### C. Tier 1, read straight from the page
Some bots politely say so in the comment you're looking at. The extension sends that text along.

The server reads `comment_body` before it asks the internet anything. If the text clearly says "I am a bot", that's **Tier 1**, done, no network needed.

---

## 4. Why was it always 0.98?

### The mystery
Something odd caught my eye: whenever the verdict was BOT, the score was exactly `0.98`. Coincidence, or a bug?

A bug, in the design:
- The first version had hard overrides:
  ```python
  # Old code (flawed rigid veto)
  if "bot" in username or has_phrase:
      return 0.98  # Hardcoded override
  ```
- They threw the whole weighted score away. A friendly reminder bot and a state propaganda ring got the very same number.

### The fix: push the score up instead of replacing it
Now a strong sign in [`src/models/bot_classifier.py`](../src/models/bot_classifier.py#L360-L393) closes part of the distance to 1. V1 called this a **"Bayesian boost"**, a big name for a simple formula:

$$\text{Score}_{\text{calibrated}} = \text{Score}_{\text{raw}} + (1.0 - \text{Score}_{\text{raw}}) \times \beta$$

$\beta \in [0.0, 0.85]$ says how convincing the sign is:
- Says it's a bot: $\beta = 0.85$
- Posts faster than any human: $\beta = 0.80$
- Fills in a template: $\beta = 0.70$
- Has "bot" in the name and is active: $\beta = 0.55$

#### What it does to the numbers
1. **High scores stay different from each other.** An account at $\text{Score}_{\text{raw}} = 0.82$ that also says it's a bot gets:
   $$0.82 + (1.0 - 0.82) \times 0.85 = 0.82 + 0.153 = \mathbf{0.973}$$
2. **Low scores get lifted.** An account at $\text{Score}_{\text{raw}} = 0.35$ with a template gets:
   $$0.35 + (1.0 - 0.35) \times 0.70 = 0.35 + 0.455 = \mathbf{0.805}$$

So the numbers mean something again, and strong evidence still ends in BOT.

---

> [!TIP]
> **Next:** how all this looks in the browser: **[05 Browser Extension & DOM Architecture](05_Browser_Extension_and_DOM_Architecture.md)**.

