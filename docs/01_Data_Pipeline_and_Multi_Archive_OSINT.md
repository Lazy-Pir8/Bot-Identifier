# Getting the Data, Even When It's Hidden

$`\color{#7a8096}{\large\mathsf{getting\ the\ data,\ even\ when\ it\textsf{'}s\ hidden}}`$

> **V1 document.** Kept as a record of the V1 design. Some behaviour has changed since. See [docs/08](08_V1_Audit_and_V2_Research_Log.md) and [docs/09](09_Data_Sources_and_Benchmark_V2.md).

> **Reddit Bot Identifier, the V1 docs**  
> *Module:* 01 | *Status:* finished, V2 took over  
> *Navigation:* [← Overview](00_Architecture_and_System_Overview.md) | **01 Data Pipeline** | [02 Dynamic Weighting →](02_Context_Aware_Dynamic_Weighting_Engine.md)

---

## 1. The problem: history that isn't there

To judge an account you need its past: when it posted, where, how its karma grew, how it writes. Getting that is harder than it sounds:

1. **Hidden profiles.** Reddit lets users hide their posts and comments. Then `/user/<username>/comments.json` gives an empty list or HTTP 403 Forbidden.
2. **Deleted and shadowbanned accounts.** The profile can't be found at all (`asyncpraw.exceptions.NotFound`).
3. **Limits and outages.** Reddit allows 60–100 requests per minute. Scan one busy page and you get HTTP 429, slow down.
4. **Posts, not only comments.** Many spam accounts only post links and never comment. Look at comments alone and you miss them completely.

---

## 2. If one source fails, ask the next

The collector ([`src/collectors/reddit_collector.py`](../src/collectors/reddit_collector.py#L67-L174)) goes down a list until somebody answers:

```mermaid
sequenceDiagram
    autonumber
    participant App as Classifier Pipeline
    participant Reddit as AsyncPRAW (Official API)
    participant Arctic as Arctic Shift API
    participant PullPush as PullPush API
    participant DOM as Local DOM / Cache

    App->>Reddit: Fetch profile & comments (AsyncPRAW)
    alt Official API Success (History Visible)
        Reddit-->>App: Return profile + recent comments & posts
    else History Hidden (403/Empty) or API Down
        Reddit-->>App: History Hidden / NotFound / RateLimit
        App->>Arctic: GET /api/comments/search & /api/posts/search
        alt Arctic Shift Returns Data
            Arctic-->>App: Recovered Comments & Posts
        else Arctic Shift Timeout / Failure
            App->>PullPush: GET /reddit/search/comment/ & /submission/
            alt PullPush Returns Data
                PullPush-->>App: Recovered Comments & Posts
            else All External OSINT Fails
                App->>DOM: Extract visible on-page comment from DOM
                DOM-->>App: On-page comment snippet & metadata
            end
        end
    end
```

### The sources

| Ingestion Tier | Primary Endpoint / Mechanism | Data Retrieved | Failure Triggers |
|---|---|---|---|
| **Tier 1: Official API** | `asyncpraw.Reddit.redditor()` | Live karma, account age, verified email, recent comments/submissions | Profile set to private, suspended, shadowbanned, or HTTP 429 rate limit |
| **Tier 2: Arctic Shift OSINT** | `https://arctic-shift.photon-reddit.com/api/` | Historical comments and submissions from Reddit's firehose archive | Archive lag, network timeout ($>8\text{s}$) |
| **Tier 3: PullPush Archive** | `https://api.pullpush.io/reddit/search/` | Independent Pushshift mirror archive | Server throttling, network timeout ($>8\text{s}$) |
| **Tier 4: On-Page Context** | Client-Side Content Script (`content.js`) | Visible comment body and ID currently rendered on the browser page | Comment text omitted in DOM |

---

## 3. Comments and posts together

V1 first read only comments (`comment.body`). That's why it was blind to `r2tg_bot`, which only cross-posts images for Telegram, and to crypto tip bots that write their summaries in posts. So now both are fetched and put together:

The updated pipeline explicitly fetches, normalizes, and unifies both entities:

```python
# src/collectors/reddit_collector.py
profile.recent_comments = comments

# Also fetch submissions / posts
posts = []
async for sub in redditor.submissions.new(limit=min(max_comments // 2, 50)):
    posts.append({
        "id": sub.id,
        "title": sub.title,
        "body": f"{sub.title}\n{sub.selftext}".strip() if getattr(sub, "selftext", None) else sub.title,
        "subreddit": str(sub.subreddit),
        "created_utc": sub.created_utc,
        "score": sub.score,
        "permalink": sub.permalink,
        "submission_id": sub.id,
        "parent_id": "",
        "is_post": True,
    })
profile.recent_posts = posts
```

### One timeline, nothing twice
[`src/models/bot_classifier.py`](../src/models/bot_classifier.py#L284-L327) merges everything:
1. Comments already in the local database are loaded.
2. Posts become text like any comment: `body = title + "\n" + selftext`.
3. A list of seen IDs (`known_ids`) makes sure nothing counts twice, whichever archive it came from.
4. If the extension saw a comment on the page, it goes first.

So the time signals see when the account was **really** active, posting and commenting.

---

## 4. Remembering what was already seen

Asking the internet again for the same account is slow and a waste. So there are several layers of memory:

```
[Incoming Request]
       │
       ▼
[In-Memory LRU Cache] ────(Hit: <0.1ms)────► Return cached JSON
       │
      Miss
       ▼
[SQLite DB (users table)] ──(Hit: <5ms)─────► Return cached record (if age < TTL)
       │
      Miss
       ▼
[Network OSINT Pipeline] ──(1-3 seconds)───► Compute, Upsert SQLite, Update RAM Cache
```

### The database ([`src/db/database.py`](../src/db/database.py))
It's **SQLite in WAL (Write-Ahead Logging) mode**, so the server can read while the stream monitor writes:

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
```

#### The tables
- `users`: accounts seen, their latest scores ($S_{\text{meta}}, S_{\text{temporal}}, S_{\text{linguistic}}, S_{\text{network}}$), creation date, karma, and whether the history is hidden.
- `comments`: comments and posts with text, time, subreddit and any bot phrase found.
- `analysis_log`: a diary of every scan, with scores, weights and signals.
- `watchlists`: known bots and known people, for the $O(1)$ shortcut.

---

## 5. When there's almost nothing to go on

A brand new account ($<7\text{ days}$), or one with no history anywhere, gets `history_hidden = True` and `sample_size = 0`.

It shouldn't crash, and it shouldn't call somebody a bot just for being new. So the weights shift to what can be seen:
- Time counts less, $0.25 \to 0.05$.
- The network counts nothing ($w_{\text{network}} \to 0.00$).
- The account itself ($w_{\text{meta}} = 0.40$) and the comment on the page ($w_{\text{linguistic}} = 0.45$) carry the rest.

---

> [!NOTE]
> Setting a profile to private doesn't erase what public archives already hold. For catching bots that's a gift. For real people it's a reason to be careful with what gets published.

---

> [!TIP]
> **Next:** how exactly the weights move: **[02 Context-Aware Dynamic Weighting Engine](02_Context_Aware_Dynamic_Weighting_Engine.md)**.

