# Architecture

This diagram shows every service, how they communicate, and the order of the three main flows:

- **Flow B — loading documents (green):** runs first. It fills the database with searchable chunks from the MARP PDFs.
- **Flow C — signing in (orange):** runs before a user asks anything. It gives the user an access token (Tier 1).
- **Flow A — answering a question (blue):** runs for every user question. It needs the access token from flow C, reads the chunks that flow B stored, and saves the question and answer in the user's conversation.

```mermaid
flowchart LR
    OP([Operator])
    UI([Web UI<br/>browser, served by chat])
    AUTH[auth-service]
    CHAT[chat-service]
    RET[retrieval-service]
    ING[ingestion-service]
    EXT[extraction-service]
    IDX[indexing-service]
    MQ_A{{RabbitMQ<br/>exchange rag.topic}}
    MQ_B{{RabbitMQ<br/>exchange rag.topic}}
    MQ_C{{RabbitMQ<br/>exchange rag.topic}}
    DB_A[(Postgres + pgvector)]
    DB_B[(Postgres + pgvector)]
    DB_C[(Postgres + pgvector)]
    LLM[OpenRouter LLM]
    MARP[MARP website<br/>index page + PDFs]

    %% A: answering a question
    UI <-->|"A1: GET / page, POST /chat with access token returns answer + citations"| CHAT
    CHAT <-->|"A1: check user rate limit + look up semantic cache, A5: check LLM budget"| DB_A
    CHAT <-->|"A2: GET /search returns top-k chunks"| RET
    RET <-->|"A3: read nearest chunks"| DB_A
    RET -.->|"A4: RetrievalCompleted"| MQ_A
    CHAT <-->|"A5: prompt returns generated answer"| LLM
    CHAT <-->|"A6: save question + answer in the user's conversation (+ semantic cache on a miss)"| DB_A
    CHAT -.->|"A7: AnswerGenerated"| MQ_A

    %% B: loading documents
    OP -->|"B1: POST /discover"| ING
    ING <-->|"B2: get index page (finder), B5: get PDF file (downloader)"| MARP
    ING <-->|"B3: check and save discovered URLs"| DB_B
    ING <-.->|"B4: DocumentDiscovered (published, delivered back)"| MQ_B
    ING -->|"B6: write PDF to shared pdfs volume"| EXT
    ING -.->|"B7: DocumentFetched"| MQ_B
    MQ_B -.->|"B7: DocumentFetched"| EXT
    EXT -->|"B8: save extracted documents"| DB_B
    EXT -.->|"B9: DocumentExtracted"| MQ_B
    MQ_B -.->|"B9: DocumentExtracted"| IDX
    IDX -->|"B10: write chunks + embeddings"| DB_B
    IDX -.->|"B11: ChunksIndexed"| MQ_B
    MQ_B -.->|"B11: ChunksIndexed (chat clears semantic cache)"| CHAT

    %% C: signing in
    UI <-->|"C1: register, login, refresh, logout"| AUTH
    AUTH <-->|"C2: check and save users + refresh token hashes"| DB_C
    AUTH -.->|"C3: UserLoggedIn, UserLoggedOut"| MQ_C
    AUTH -->|"C4: JWT key pair, chat checks tokens with the public key"| CHAT

    linkStyle 0,1,2,3,4,5,6,7 stroke:#2563eb,stroke-width:2px
    linkStyle 8,9,10,11,12,13,14,15,16,17,18,19,20 stroke:#16a34a,stroke-width:2px
    linkStyle 21,22,23,24 stroke:#ea580c,stroke-width:2px
```

## Legend

- **Solid double arrow:** synchronous call (REST or SQL). The caller is the left-hand node and waits for the reply; the label says what is asked and what comes back.
- **Solid one-way arrow:** a write with no meaningful reply, or a file shared between services (the `pdfs` volume, or the JWT key pair as Docker secrets). Not a network call.
- **Dotted arrow:** asynchronous event through RabbitMQ (exchange `rag.topic`). The publisher does not wait. Publishing and delivering an event share one step number.
- **Colours:** blue = flow A, green = flow B, orange = flow C.
- **Postgres and RabbitMQ** are drawn once per flow to keep the diagram readable. All copies are the same single database and the same exchange.

## Flow B — loading documents

1. **B1** An operator calls `POST /discover` on ingestion.
2. **B2** Ingestion downloads the MARP index page and collects every PDF link on it. This is the "discover" step; links are not hardcoded, so new or renamed PDFs are found automatically.
3. **B3** Ingestion checks `discovered_documents` and keeps only new URLs, so each PDF is processed once.
4. **B4** For each new URL, ingestion publishes `DocumentDiscovered`. RabbitMQ delivers it back to ingestion's downloader (queue `ingestion.fetch`). Splitting finding from downloading means `POST /discover` returns quickly, and an interrupted download is not lost because the event stays in the queue.
5. **B5** The downloader fetches the PDF from MARP, waiting 5 seconds between requests (`robots.txt` crawl delay).
6. **B6** Ingestion writes the PDF to the shared `pdfs` volume as `/data/pdfs/{doc_id}.pdf`.
7. **B7** Ingestion publishes `DocumentFetched` with the file path. RabbitMQ delivers it to extraction (queue `extraction.documents`). The PDF itself never travels through RabbitMQ.
8. **B8** Extraction reads the PDF, extracts the text page by page, and saves it in `documents`.
9. **B9** Extraction publishes `DocumentExtracted` with the page texts. RabbitMQ delivers it to indexing (queue `indexing.documents`).
10. **B10** Indexing splits each page into ~200-token chunks with 40-token overlap, embeds them with `BAAI/bge-small-en-v1.5` (384 dimensions, normalised), and writes them to `chunks`.
11. **B11** Indexing publishes `ChunksIndexed`. RabbitMQ delivers it to chat (queue `chat.chunks-indexed`), which empties `semantic_cache` so no answer is based on the old chunks. Chat clears it again `RECLEAR_DELAY` (default 300) seconds later, in case a request that was already waiting on the LLM saved an answer built from the old chunks.

## Flow A — answering a question

1. **A1** The browser loads the web UI from chat (`GET /`) and sends the user's question (`POST /chat`) with the access token from flow C. Chat checks the token (C4) and answers `401` if it is missing, invalid or expired. A user who sends more than `USER_LIMIT_PER_MINUTE` (default 5) questions in a minute gets `429` with `Retry-After` (counted in `rate_limits`). Chat then embeds the question and looks for it in the semantic cache (`semantic_cache`, Tier 2). If a question with cosine similarity of at least `CACHE_SIMILARITY` (default `0.92`) was answered in the last `CACHE_TTL_HOURS` (default 24), and both questions have the same numbers, negations and opposite words (`cache_guard.py`), chat skips A2–A5 and goes to A6 with the cached answer and citations.
2. **A2** Chat calls retrieval `GET /search` with the question and an `X-Correlation-ID` header.
3. **A3** Retrieval embeds the question with the same model as indexing and returns the top-k nearest chunks by cosine similarity (chat asks for `k=TOP_K`, default 15), each with title, page and URL.
4. **A4** Retrieval publishes `RetrievalCompleted`.
5. **A5** If the best chunk scores below `SCORE_THRESHOLD` (default `0.58`), chat skips the LLM and returns the fallback `not certain / no source found` with no citations. Otherwise it builds a numbered prompt from the question and the chunks, each labelled with its document and page, and sends it to the OpenRouter LLM. The prompt asks for at least two sources from different pages, for the most recent year when two versions of the regulations disagree, for the exact figures, marks, grades and time limits the context gives, and for a rule to be applied the same way as any worked examples in the context. Every LLM attempt, retries included, counts against a budget shared by all users in `rate_limits` (`LLM_LIMIT_PER_MINUTE` 15, `LLM_LIMIT_PER_DAY` 45, below OpenRouter's free tier); when it is used up chat answers `503` with `Retry-After`. An answer that cites no valid source also becomes the fallback.
6. **A6** Chat saves the question and the answer (with its citations) as two messages in the user's conversation (`conversations`, `messages`). Without a `conversation_id` it starts a new conversation. The UI lists and reopens them with the `/conversations` endpoints. On a cache miss, chat also saves the answer in `semantic_cache`, unless it is the fallback.
7. **A7** Chat publishes `AnswerGenerated`, then returns the answer, citations (title, page, link), `conversation_id` and `cached` to the browser over the A1 connection.

## Flow C — signing in

1. **C1** The browser registers (`POST /auth/register`) and logs in (`POST /auth/login`) with auth. Auth returns a 15-minute access token (JWT, RS256) and sets a 7-day refresh token in an `HttpOnly` cookie. The UI keeps the access token in memory only, gets a new one with `POST /auth/refresh`, and ends the session with `POST /auth/logout`. CORS lets only the chat origin (`CORS_ALLOWED_ORIGINS`) call auth from the browser.
2. **C2** Auth checks and saves `users` (Argon2 password hashes) and `refresh_tokens` (SHA-256 hashes only). Every refresh rotates the refresh token; sending a revoked one again revokes all of that user's sessions.
3. **C3** Auth publishes `UserLoggedIn` after a login and `UserLoggedOut` after a logout that revokes a token.
4. **C4** Auth signs access tokens with its private key. Chat has the matching public key (both are Docker secrets from `keys/`) and checks every token itself, so it does not call auth for each question. The user ID comes only from the token's `sub` claim.

## Changes since Assessment 1

New since the Assessment 1 diagram (11 Nov), by step:

- **Flow C (new): signing in.** The auth service (C1–C2), the `UserLoggedIn` and `UserLoggedOut` events (C3), and the JWT key pair that lets chat check tokens without calling auth (C4).
- **A1:** `/chat` needs an access token; chat checks the per-user rate limit and looks the question up in the semantic cache before calling retrieval.
- **A5:** every LLM attempt counts against a budget shared by all users.
- **A6:** the question and answer are saved in the user's conversation, and new answers in the semantic cache.
- **B11:** `ChunksIndexed` now has a consumer: chat clears its semantic cache, so no answer built from old chunks is served.
- **Health and resilience (not drawn):** every service's `/health` checks Postgres, services restart after a crash, and RabbitMQ keeps its queues on a volume ([`rabbitmq-resilience.md`](../features/rabbitmq-resilience.md)).

## Notes

- Chat consumes `ChunksIndexed` from queue `chat.chunks-indexed` and clears its semantic cache (Tier 2, T2-5), so indexing publishes it with `mandatory=True`. `RetrievalCompleted`, `AnswerGenerated`, `UserLoggedIn` and `UserLoggedOut` have no consumer yet. They are published with `mandatory=False`, so RabbitMQ drops them until a consumer binds a queue. A consumer (for example logging or a monitoring dashboard) can be added later without changing the publishers.
- Every event uses the envelope in `docs/events/event-catalogue.md`. One `correlationId` follows each document through flow B and each question through flow A. In flow C, auth creates a new one for every `UserLoggedIn` and `UserLoggedOut`.
- Each table has one owning service: `discovered_documents` (ingestion), `documents` (extraction), `chunks` (indexing, read-only for retrieval), `users` and `refresh_tokens` (auth), `conversations` and `messages` (chat).
- Chat also owns the Tier 2 tables `semantic_cache` (steps A1 and A6) and `rate_limits` (counts each user's requests and all LLM calls), see [`design-tier2-rate-limit-cache.md`](../features/design-tier2-rate-limit-cache.md). A background job in chat deletes expired `semantic_cache` entries and old `rate_limits` rows every `CLEANUP_INTERVAL_SECONDS` (default 3600).
- The web UI is a static page served by chat, not a separate service.
- There are five core services: ingestion, extraction, indexing, retrieval and chat, plus auth for Tier 1.
- RabbitMQ restarts automatically after a crash and keeps durable queues and persistent messages on the `rabbitmq_data` volume, see [`rabbitmq-resilience.md`](../features/rabbitmq-resilience.md).

