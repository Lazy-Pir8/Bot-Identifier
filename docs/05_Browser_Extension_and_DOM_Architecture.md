# The Browser Extension

<img src="images/05.svg" alt="a score next to every name" width="100%">

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 05 | *Status:* finished, V2 took over  
> *Navigation:* [← 04 Evidence Hierarchy](04_Three_Tier_Evidence_Hierarchy_and_Latency.md) | **05 Extension UI** | [06 Benchmark Validation →](06_Benchmark_Methodology_and_Validation.md)

---

## 1. A label next to every name

This is the part you actually see. The first version wanted a username typed in, one at a time. I wanted it to work on the page itself: scan everybody there and put a small label next to each name. A browser extension (`extension/`, for Chrome, Brave and Edge, **Manifest V3**) fits best, since it only needs to see the page and not the whole screen.

Four rules for it:
1. **Don't mess up the page.** Nothing jumps, nothing covers flairs, awards or pictures.
2. **One badge per comment,** always right after the name.
3. **The info card must never be cut off** by Reddit's nested boxes (`overflow: hidden`).
4. **Work on every Reddit:** Old, New, and the newest one (Shreddit).

---

## 2. Three Reddits in one

There isn't one Reddit page, there are three, and which one you get depends on your settings and on Reddit's experiments:

```mermaid
graph TD
    Reddit[Reddit Web Page] --> OldReddit[Old Reddit: Classic HTML / Table]
    Reddit --> NewReddit[New Reddit: React Single-Page App]
    Reddit --> Shreddit[Modern Shreddit: Custom Web Components]

    OldReddit --> OldSelector["a.author, tr.thing a.author"]
    NewReddit --> NewSelector["a[data-testid='comment_author'], a[data-testid='post_author']"]
    Shreddit --> ShredditSelector["[slot='authorName'], faceplate-tracker a[href*='/user/']"]

    OldSelector & NewSelector & ShredditSelector --> Validator["Validation Engine: isValidAuthorElement()"]
    Validator --> BatchQueue["Pending Batch Queue (Debounced)"]
```

### Where to look for names ([`extension/content.js`](../extension/content.js#L274-L290)):
```javascript
const selectors = [
  '[slot="authorName"]:not([data-rbi-checked])',                     // Shreddit comments & posts
  'a[data-testid="comment_author"]:not([data-rbi-checked])',          // New Reddit comments
  'a[data-testid="post_author"]:not([data-rbi-checked])',             // New Reddit posts
  'a[data-testid="author-link"]:not([data-rbi-checked])',             // Web author links
  'a[href*="/user/"]:not([data-rbi-checked])',                        // General author anchors
  'a[href*="/u/"]:not([data-rbi-checked])',                           // Shortform user anchors
  'a.author:not([data-rbi-checked])',                                 // Old Reddit author anchors
  'faceplate-tracker[source="post_author"] a:not([data-rbi-checked])' // Shreddit feed post authors
];
```

---

## 3. Is this really the author?

User links are everywhere: on pictures, in menus, inside comments (*"talk to u/someone"*). Grab them all and one comment ends up with three badges, or a quoted person gets one.

So each candidate has to pass [`isValidAuthorElement(el, username)`](../extension/content.js#L181-L228):

```javascript
function isValidAuthorElement(el, username) {
  // 1. Reject if element is an avatar, icon, or inside an avatar container
  if (el.closest('[slot*="Avatar"], [data-testid*="avatar" i], .avatar') ||
      el.matches('[slot*="Avatar"], [data-testid*="avatar" i]')) {
    return false;
  }

  // 2. Reject if element contains SVG/image with no visible text
  if (el.querySelector('faceplate-img, img, svg') && !el.innerText.trim()) {
    return false;
  }

  // 3. Reject if inside comment markdown body or paragraphs (user mentions)
  if (el.closest('[data-testid="comment-body"], .usertext-body, [slot="comment-body"], .md p, p')) {
    return false;
  }

  // 4. Reject navigation links (settings, messages)
  const href = el.getAttribute("href") || "";
  if (href.includes("/message/") || href.includes("/settings/")) {
    return false;
  }

  // 5. Parent container uniqueness: check if comment container already has a badge
  const parentContainer = el.closest('shreddit-comment, shreddit-post, div.comment, [data-testid="comment"], article');
  if (parentContainer && (parentContainer.dataset.rbiLabeled === "true" || parentContainer.querySelector('.rbi-badge'))) {
    return false;
  }

  return true;
}
```

What's left is **exactly one badge**, next to the real author.

---

## 4. Less is more

The first design was too much:
- One badge on the profile picture, which glitched and sat on top of Reddit's own flairs.
- A second one with words like `[BOT: 98%]` or `[HUMAN: 4%]`.

### Now
Just **one small percentage**:

```
[Profile Pic]   u/AutoModerator  [ 98% ]   •  2h ago
```

- **Only the number** (e.g. `98%`, `4%`).
- Put right behind the name with `insertAfter(authorElement, badgeElement)`.
- Works with the keyboard and with screen readers (ARIA):
  ```javascript
  badge.setAttribute("role", "status");
  badge.setAttribute("aria-label", `Bot likelihood: ${scorePct}%`);
  ```

---

## 5. Seven colours

Life isn't only BOT or HUMAN, so the colour goes from green to red in 7 steps ([`extension/styles.css`](../extension/styles.css#L31-L86)):

```
  0% ─────────── 30% ─────────── 60% ─────────── 85% ─────────── 100%
  [ Emerald ]   [ Sky Blue ]    [ Orange ]    [ Crimson ]    [ Hot Red ]
  (Pristine)     (Unverified)   (Suspicious)   (Likely Bot)   (Confirmed)
```

| Tier | Score Range | Color Hex | CSS Class | Rationale & Visual Semantics |
|---|---|---|---|---|
| **Tier 1** | $0\% - 14\%$ | `#10b981` | `.rbi-tier-1` | **Pure Emerald Green:** Normal human conversational rhythms. |
| **Tier 2** | $15\% - 29\%$ | `#14b8a6` | `.rbi-tier-2` | **Teal / Cyan-Green:** Organic human with mild automation or flairs. |
| **Tier 3** | $30\% - 44\%$ | `#06b6d4` | `.rbi-tier-3` | **Sky Blue:** Low sample size or unverified casual account. |
| **Tier 4** | $45\% - 59\%$ | `#eab308` | `.rbi-tier-4` | **Warm Amber / Gold:** Moderate irregularity, sleeper account, or brand rep. |
| **Tier 5** | $60\% - 74\%$ | `#f97316` | `.rbi-tier-5` | **Tangerine Orange:** High suspicion, hyper-monomania or rapid switching. |
| **Tier 6** | $75\% - 85\%$ | `#f43f5e` | `.rbi-tier-6` | **Coral Crimson:** Likely automated bot or commercial link farm. |
| **Tier 7** | $86\% - 100\%$ | `#ff1744` | `.rbi-tier-7` | **Neon Hot Red:** Confirmed bot (Tier 1/2 verified or superhuman 24/7). |

---

## 6. The card that floats

Put the info card inside a comment and Reddit's nested boxes (`overflow: hidden`) cut it in half. Annoying.

### One card for the whole page
So there's only one card, attached to `document.body`, and it moves to wherever you point ([`extension/content.js`](../extension/content.js#L19-L94)):

```javascript
// Singleton attached to document.body
let globalTooltip = document.getElementById("rbi-global-tooltip");
```

```
┌─────────────────────────────────────────────────────────────────┐
│ u/AutoModerator                         98% Bot Likelihood      │
│ [Tier 1: Deterministic]                                         │
├─────────────────────────────────────────────────────────────────┤
│ Meta: 0.25    Temporal: 0.85    Linguistic: 1.00    Network: 0.00│
├─────────────────────────────────────────────────────────────────┤
│ • Tier 1: Definitive automated bot disclaimer in comments       │
│ • Near-uniform 24h activity — no sleep trough detected          │
└─────────────────────────────────────────────────────────────────┘
```

### Staying on the screen
When you hover, `showTooltip(badgeEl, data)` works out where to put it:
1. Centred above the badge: `rect.left + (rect.width / 2) - (tooltipRect.width / 2)`.
2. Never closer than $10\text{px}$ to the left or right edge.
3. No room above (`rect.top - tooltipHeight < 0`)? Then it flips **below** the badge.

---

## 7. Hidden history? Read what's on the page

Somebody can hide their profile. But the comment they just wrote is **right there on the page**, so why not use it?

[`extractCommentBody(element)`](../extension/content.js#L109-L132) finds the text in:
- Shreddit slots: `[slot="comment"]` and `div[id*="-comment-rtjson-content"]`
- React test IDs: `div[data-testid="comment-body"]`
- Old Reddit markdown: `div.usertext-body, div.md`

It goes along with the request. Even with zero comments on file, Layer 3 has something to read.

---

> [!TIP]
> **Next:** the V1 benchmark, and please read the warning on top first: **[06 Benchmark Methodology & Real-World Validation](06_Benchmark_Methodology_and_Validation.md)**.

