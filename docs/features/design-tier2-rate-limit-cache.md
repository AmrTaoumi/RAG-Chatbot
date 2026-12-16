# Tier 2 design: Rate Limiting & Intelligent Caching

## A. What

**Feature:** per-user and global request limits, plus a semantic cache for similar questions.

**Why:** All users share one OpenRouter key, and `:free` models allow 20 requests per minute and 50 per day, counting retries. Chat's client retries a failed call up to 5 times, so one question can use 5 of those 20. Once the cap is hit, every `/chat` returns 502 until it resets, possibly mid-demo. Per-user limits stop one user from using up the quota, and the cache answers repeated questions in milliseconds without calling the LLM.

**User stories**

1. As a student, I want common questions answered quickly so I don't wait for the LLM every time.
   - A question with similarity ≥ 0.92 to an unexpired cached question is answered from the cache in under 500 ms, without calling retrieval or the LLM.
   - Fallback answers are never cached. Entries expire after 24 hours or when `ChunksIndexed` is received.
2. As the team running the demo, I want chat to stay under OpenRouter's limits so the demo never fails with 502.
   - Chat makes at most 15 LLM requests per minute and 45 per day, counting every retry.
   - When this budget is used up, cache hits still get 200 and cache misses get 503 with `Retry-After`.
3. As a student, I want the chatbot to stay available when another user sends many questions.
   - A logged-in user (JWT `sub`) sending more than 5 requests per minute gets 429 with `Retry-After`. Requests without a valid token get 401 before this check.
   - Other users are not affected and still get 200.

## B. Where it fits

- **New:** no new service. Both parts live in chat, the only service that calls the LLM.
- **Changed:**
  - chat (8004) gets a database connection, embeds questions with `BAAI/bge-small-en-v1.5` (same model and query prefix as retrieval), checks both limits and consumes `ChunksIndexed`. The DB gets two tables (section C).
  - indexing publishes `ChunksIndexed` with `mandatory=True` and publisher confirms, now that chat consumes it, and declares chat's queue `chat.chunks-indexed` on startup.
- **Unchanged:** ingestion, extraction, retrieval.

```mermaid
flowchart LR
    UI([Web UI<br/>served by chat])
    CHAT[chat-service<br/>rate limits + semantic cache]
    RET[retrieval-service]
    PIPE[ingestion, extraction,<br/>indexing - only indexing changed]
    MQ{{RabbitMQ<br/>exchange rag.topic}}
    DB[(Postgres + pgvector<br/>+ semantic_cache, rate_limits)]
    LLM[OpenRouter LLM<br/>20/min, 50/day]

    UI <-->|"A1: POST /chat, now also 429 / 503 + Retry-After"| CHAT
    CHAT <-->|"A3: GET /search (cache miss only)"| RET
    RET <-->|"A4: read chunks"| DB
    CHAT <-->|"A6: prompt, answer"| LLM
    CHAT -.->|"A8: AnswerGenerated (+ cached)"| MQ
    CHAT <-->|"R1: per-user limit, R2: LLM budget"| DB
    CHAT <-->|"A2: cache lookup, A7: save answer"| DB
    PIPE <-.->|"B: document events, B11: ChunksIndexed"| MQ
    PIPE -->|"B: write documents, chunks"| DB
    MQ -.->|"C1: ChunksIndexed clears cache"| CHAT

    linkStyle 0,1,2,3,4 stroke:#2563eb,stroke-width:2px
    linkStyle 7,8 stroke:#16a34a,stroke-width:2px
    linkStyle 5,6,9 stroke:#ea580c,stroke-width:2px

    classDef changed stroke:#ca8a04,stroke-width:3px
    class CHAT,DB changed
```

Orange = new (rate limits R, cache A2/A7, cache invalidation C). Yellow border = changed (chat, DB). In the pipeline box only indexing changes, to publish `ChunksIndexed` with `mandatory=True`. Blue (A) and green (B) are the question and document flows as planned at design time, with the new cache steps (A2, A7) and the pipeline services collapsed into one box. On a cache hit, chat skips A3–A6. The step numbers here are the plan's own; the as-built flow, with its final numbering, is in `docs/architecture/architecture-event-flow.md`.

## C. Interfaces

**Chat changes.** No new endpoints. `POST /chat` returns `cached: true|false` with every answer, and gains two errors:

| Status | When | Body |
|---|---|---|
| 429 | User sent more than 5 requests this minute | `{"detail": "rate limit exceeded"}` + `Retry-After` |
| 503 | LLM budget used up and question not cached | `{"detail": "LLM budget exhausted"}` + `Retry-After` |

`Retry-After` is the number of seconds until the current window resets.

**Events (draft).** None new. `AnswerGenerated` adds `cached` to its payload, so the cache hit rate can be measured from the events. Example of a cache hit (`user_id` and `conversation_id` come from Tier 1):

```json
{
  "eventType": "AnswerGenerated",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a71",
  "timestamp": "2026-11-12T10:00:00Z",
  "correlationId": "d4e5f6a7-2b3c-4d5e-9f0a-1b2c3d4e5f60",
  "payload": {
    "question": "what is the late submission penalty?",
    "answer": "A 5-mark deduction per day up to a maximum of 5 days...",
    "citations": [
      {
        "title": "Academic Integrity Regulations",
        "url": "https://www.lancaster.ac.uk/.../Academic-Integrity-Regs.pdf",
        "page": 3
      }
    ],
    "user_id": "u123",
    "conversation_id": "c456",
    "cached": true
  }
}
```

Chat binds queue `chat.chunks-indexed` to `chunks.indexed`, making it the first consumer of `ChunksIndexed`. The event catalogue changes `ChunksIndexed` to `mandatory=True` with publisher confirms, like the other consumed events.

**Data model.** Both tables are owned by chat and created on startup.
- `semantic_cache(id, question, embedding vector(384), answer, citations JSONB, created_at, expires_at)`. `expires_at` is `created_at` + 24 hours; expired rows are ignored.
- `rate_limits(key, window_start, count)`, where `key` is `user:<sub>`, `llm:minute` or `llm:day`. Rows older than a day are deleted.

## D. How

- **Order in `/chat`:** per-user limit → embed question → cache lookup → retrieval and score threshold → global budget → LLM → save to cache. The cache comes before the budget, so cached questions still work once the budget is used up.
- **Retries:** chat checks and counts the global budget before every LLM attempt, including retries, because OpenRouter counts each one. If the budget runs out mid-retry, chat stops and returns 503.
- **Counting:** fixed one-minute and one-day windows. Each count is one atomic upsert, so two concurrent requests cannot both slip under the limit.
- **Cleanup:** a background thread in chat deletes `rate_limits` rows whose window started more than 24 hours ago, and expired `semantic_cache` rows, at startup and then every hour (`CLEANUP_INTERVAL_SECONDS`). Today's day window started less than 24 hours ago, so live counters are never deleted. `/chat` only updates the current windows, so it never waits on the cleanup's row locks. There is no index on `window_start`: after cleanup the table holds about a day of rows, and an index would slow every count.
- **Similarity:** pgvector cosine distance on question embeddings, as in retrieval. 0.92, tuned on 72 question pairs, plus a guard for numbers, negations and opposites; see [`cache-similarity-tuning.md`](cache-similarity-tuning.md).
- **Invalidation:** every `ChunksIndexed` clears the cache, so no answer built from old documents survives. The 24-hour TTL is the safety net.
  - A request already waiting on the LLM when the cache is cleared can still save an answer built from the old chunks. Chat clears the cache a second time 5 minutes later, longer than the slowest request (about 195 s: 30 s retrieval, 5 LLM tries of 30 s and 15 s backoff).
  - **Note:** ingestion skips URLs it has already seen, so a PDF replaced at the same URL is not re-indexed and `ChunksIndexed` is not sent. The 24-hour TTL limits stale cache answers to one day. Re-checking known PDFs by content hash is future work.
- **Failure:** if Postgres is down, `/chat` returns 503. Retrieval cannot work without it either, so skipping the limits would not help.
- **Privacy:** the cache is shared and stores no user data, matching Tier 1.

**Alternatives considered**

| Alternative | Pro | Con | Decision |
|---|---|---|---|
| Separate rate-limit/cache service | Reusable, scales on its own | Extra network hop on every request, new point of failure | Inside chat, which already owns the question, answer and LLM call |
| Redis for counters and cache | Standard and fast | New container to run; our traffic is low enough for Postgres | Postgres, which is already running |
| Token bucket instead of fixed window | No burst at window edges | More logic per key | Fixed window: simple, edge burst acceptable |
| Exact-match cache | No embedding needed | Misses reworded questions | Semantic cache |

## E. Plan (Sprint 2 issues)

| # | Issue | Est. | Owner |
|---|---|---|---|
| 1 | Chat DB connection, create tables, env vars, load bge-small in chat | 0.5d | Amr |
| 2 | Per-user limit (429) and global LLM budget (503), counting retries | 2d | Walid |
| 3 | Semantic cache: lookup, save, `cached` field | 1.5d | Layla |
| 4 | `ChunksIndexed` consumer clears the cache; update event catalogue | 1d | Amr |
| 5 | Tune `CACHE_SIMILARITY`; UI messages for 429/503 | 1d | Walid |
| 6 | Tests (section F), update contracts.md (model, tables) and diagram | 1.5d | Layla |

## F. Verification

- **Unit:** window counting, `Retry-After`, similarity at the threshold, fallbacks not saved, each retry counted in the budget.
- **Integration** (TestClient + test Postgres, LLM mocked): the 6th request in a minute from one user gets 429 while another user gets 200; with the budget used up, a new question gets 503 with no LLM call and a cached one gets 200; asking twice calls the LLM once; `ChunksIndexed` empties the cache.
- **Done when** all section A criteria pass in CI.

## G. As built

All Tier 2 issues are closed (milestone Sprint 2). The plan's six items became nine issues (T2-1 to T2-9) so each could be one PR. "Commits by" lists everyone who committed to the PR's branch.

| Issue | Item | PR | Commits by |
|---|---|---|---|
| #72 T2-1 | Tier 2 tables, settings, bge-small in chat | #102 | Amr |
| #79 T2-2, #73 T2-3 | Per-user limit (429), shared LLM budget (503), every retry counted | #108 | Walid, Amr |
| #74 T2-4 | Semantic cache: lookup, save, `cached` | #104 | Layla, Amr |
| #75 T2-5 | `ChunksIndexed` clears the cache | #105 | Amr |
| #80 T2-6 | Clean up old `rate_limits` and cache rows | #111 | Amr |
| #76 T2-7 | Tune `CACHE_SIMILARITY` | #106 | Layla |
| #77 T2-8 | UI messages for 429 / 503 | #95 | Walid, Amr |
| #78 T2-9 | Cross-cutting tests and docs | #114 (end-to-end eval); tests and docs also in #104, #105, #108, #111 | Amr (#114) |

**What changed from the plan:**

- **Cache guard (#106, #112).** Tuning on 72 question pairs showed that cosine similarity alone matches questions that differ in a number, a negation or an opposite word ("full-time" and "part-time"). Chat now also requires these to match, and `CACHE_SIMILARITY` is 0.92. See [`cache-similarity-tuning.md`](cache-similarity-tuning.md).
- **Second cache clear (#105).** A request already waiting on the LLM during a re-index could save an answer built from old chunks, so chat clears the cache again after `RECLEAR_DELAY` (300 s).
- **Cleanup job (#111)** was not in the plan: a background thread deletes old counters and expired cache rows every `CLEANUP_INTERVAL_SECONDS`.
- **Database down (#111):** `/chat` answers 503 instead of 500.
- **RabbitMQ (#110):** restarts by itself and keeps its queues on a volume, so `ChunksIndexed` is not lost while chat is down. See [`rabbitmq-resilience.md`](rabbitmq-resilience.md).

**Verification:** section F's unit and integration cases are in the chat tests and in `tests/integration/test_limits.py`, `test_semantic_cache.py`, `test_cache_invalidation.py` and `test_tier2_setup.py`. The end-to-end eval on a fresh stack with all Tier 2 changes kept answer accuracy at 0.909 and served no stale cache answers. Coverage and the test list: [`docs/testing/`](../testing/README.md).
