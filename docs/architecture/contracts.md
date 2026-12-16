# Service Contracts

**Status:** Agreed at the contract workshop (S1-02, 20 Oct 2026); approved by all three members at the Sprint 1 freeze (10 Nov 2026).

Update 1: Changes added in Sprint 2 with the auth service, the JWT keys and the Tier 1 tables. 23rd of November, 2026.

Update 2: Auth register, login and `GET /auth/me`, and the access token format (T1-3). 30th of November, 2026.

Update 3: Auth refresh and logout, refresh token rotation and the reuse rule (T1-4). 1st of December, 2026.

Update 4: Auth publishes `UserLoggedIn` and `UserLoggedOut` (T1-8). 3rd of December, 2026.

Update 5: Ingestion stores each PDF's `Last-Modified` date and fetch time in `discovered_documents`; Compose health checks use `/health`. 6th of December, 2026.

Update 6: Tier 1 docs (T1-10): auth service description, chat service description with conversations, and auth (flow C) in the architecture diagrams. 11th of December, 2026.

Update 7: Tier 2 tables `semantic_cache` and `rate_limits` in the database schema, and `RECLEAR_DELAY` in the configuration. 15th of December, 2026.

See `docs/architecture/architecture-event-flow.md` for the diagram, `docs/events/event-catalogue.md` for the events and `docs/services/` for one description per service.

---

## Services and Ports

| Service    | Port  | Role                                                  |
|------------|-------|-------------------------------------------------------|
| ingestion  | 8001  | Scrape MARP index page, discover and fetch PDFs       |
| indexing   | 8002  | Consume events, chunk, embed, store                   |
| retrieval  | 8003  | Vector search over pgvector                           |
| chat       | 8004  | Score threshold, prompt + LLM, return answer + citations, conversations, serves the web UI |
| extraction | 8005  | Extract per-page text from fetched PDFs               |
| auth       | 8006  | Accounts, login, JWT and refresh tokens (Tier 1)      |
| postgres   | 5432  | pgvector store                                        |
| rabbitmq   | 5672  | AMQP broker                                           |
| rabbitmq   | 15672 | Management UI                                         |

Only chat (8004) and auth (8006) are published on all interfaces; the other ports bind to `127.0.0.1` for local debugging. Services reach each other over the Compose network. Every service restarts `unless-stopped`.

All backend services expose `GET /health → {"status": "ok", "database": "ok"}`. It runs `SELECT 1` on Postgres and answers `503` with `{"status": "unavailable", "database": "unavailable"}` when that fails. Ingestion, extraction, indexing and chat add `"consumer": "connected"` or `"reconnecting"` for their event consumer, and still answer `200` while it reconnects (queues are durable). Compose uses it as each app container's health check, and chat waits for retrieval to be healthy before it starts.

---

## Source

MARP index page (scraped by ingestion, configured as `MARP_URL`):
`https://www.lancaster.ac.uk/academic-standards-and-quality/regulations-and-policies/manual-of-academic-regulations-and-procedures/`

- PDF links on the page are relative (`/media/lancaster-university/...pdf`) and must be resolved against the page URL.
- `robots.txt` (`https://www.lancaster.ac.uk/robots.txt`) sets `Crawl-delay: 5`. Ingestion reads this value and waits 5 seconds between requests to the site.

---

## Events

Event definitions (routing, envelope, `correlationId` rules and one schema per event) are in `docs/events/event-catalogue.md`.

---

## HTTP Endpoints

### Ingestion (`localhost:8001`)

**POST /discover**  
Scrapes the MARP index page and publishes one `DocumentDiscovered` per new PDF. Runs synchronously.

Request: _(no body)_

Response `200 OK`:
```json
{"published": 3}
```

Errors:
- `403` — `robots.txt` disallows the index page.
- `409` — another discovery run is in progress.

---

### Extraction (`localhost:8005`)

**GET /documents**  
Lists extracted documents.

Response `200 OK`:
```json
[
  {
    "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
    "title": "Academic Integrity Regulations",
    "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
    "page_count": 12,
    "extracted_at": "2026-10-20T12:01:00Z"
  }
]
```

An empty database returns `[]`.

Errors:
- `503` with `{"detail": "database unavailable"}` — Postgres cannot be reached. `/health` answers `503` too.

---

### Retrieval (`localhost:8003`)

**GET /search**

Query params: `q` (string, required, non-empty), `k` (int, default 5, min 1, max 20)

Optional header: `X-Correlation-ID` (UUID). Retrieval puts it in `RetrievalCompleted.correlationId`, or creates one if missing.

Response `200 OK`:
```json
{
  "query": "what is the late submission penalty?",
  "results": [
    {
      "chunk_id": "9e107d9d372bb6826bd81d3542a419d6-p3-c0",
      "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
      "title": "Academic Integrity Regulations",
      "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
      "page": 3,
      "text": "A 5-mark deduction per day...",
      "score": 0.91
    }
  ]
}
```

Results ordered by score descending, tie-break on `chunk_id` ascending. Ordering uses the exact distance; `score` in the response is rounded to 4 decimals, so two results can show the same score and not be in `chunk_id` order.

Errors:
- `422` — `q` missing or empty, or `k` outside 1–20.
- `503` with `{"detail": "database unavailable"}` — Postgres cannot be reached. `/health` answers `503` too.

---

### Chat (`localhost:8004`)

**GET /**  
Serves the web UI (static HTML and JS bundled with the chat service). The page calls `POST /chat` and the `/conversations` endpoints on the same origin, so no CORS is needed. It logs in through auth (`localhost:8006`) with `credentials: "include"`, so the refresh cookie is sent, and keeps the access token in memory only (not `localStorage` or `sessionStorage`). It sends the token to chat as `Authorization: Bearer`, calls `/auth/refresh` on page load, and after a `401` refreshes once and retries before it shows the login form.

Response `200 OK`: `text/html`

**POST /chat**

Header: `Authorization: Bearer <access_token>` (from `POST /auth/login`)

Chat checks the token with auth's public key before it calls retrieval or the LLM. It follows the access token rules in the Auth section, and also rejects a token whose `kid` header is missing or differs from the `kid` of its own public key. The user ID comes only from the token's `sub` claim, never from the request body.

Request, new conversation:
```json
{"question": "what is the late submission penalty?"}
```

Request, follow-up in an existing conversation:
```json
{"question": "is there an extension?", "conversation_id": "c456"}
```

Response `200 OK`:
```json
{
  "answer": "A 5-mark deduction per day up to a maximum of 5 days...",
  "citations": [
    {
      "title": "Academic Integrity Regulations",
      "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
      "page": 3
    }
  ],
  "conversation_id": "c456",
  "cached": false
}
```

Chat calls `GET /search` with `k=TOP_K` (default 15) and the request's correlation ID in `X-Correlation-ID`. Citation markers `[n]` in `answer` are renumbered to match the order of `citations`.

Fallback (no source found):
```json
{
  "answer": "not certain / no source found",
  "citations": [],
  "conversation_id": "c456",
  "cached": false
}
```

Chat returns the fallback without calling the LLM when retrieval returns no results or the top result's `score` is below `SCORE_THRESHOLD` (default `0.58`). It also returns the fallback when the LLM answer cites no valid source.

Without `conversation_id`, chat creates a new conversation for the user, titled with the first 100 characters of the question. With one, it adds to that conversation if it belongs to the user. Chat saves the question and the answer (with its citations) as two messages after the answer is ready, so nothing is saved when retrieval or the LLM fails. Fallback answers are saved too.

`cached` is `true` when the answer came from the semantic cache (Tier 2): a question with cosine similarity of at least `CACHE_SIMILARITY` (default `0.92`) to an unexpired cached question, with the same numbers, negation and opposite words (`services/chat/cache_guard.py`), gets the stored answer and citations without calling retrieval or the LLM. Answers from the LLM are cached for `CACHE_TTL_HOURS` (default 24). Fallback answers are never cached. A cached answer is still saved in the asking user's conversation.

Errors:
- `401` with `{"detail": "not authenticated"}` and the `WWW-Authenticate: Bearer` header — no `Authorization` header, or a scheme other than `Bearer`.
- `401` with `{"detail": "invalid or expired token"}` and the `WWW-Authenticate: Bearer` header — the token fails the checks above.
- `404` with `{"detail": "conversation not found"}` — `conversation_id` does not exist or belongs to another user. Nothing is saved and the LLM is not called.
- `422` — `question` missing or empty.
- `429` with `{"detail": "rate limit exceeded"}` and a `Retry-After` header — the user sent more than `USER_LIMIT_PER_MINUTE` requests this minute. `Retry-After` is the number of seconds until the minute ends. Requests refused with `401` or `422` are not counted.
- `503` with `{"detail": "retrieval unavailable"}` — the call to retrieval failed or returned an error.
- `503` with `{"detail": "LLM budget exhausted"}` and a `Retry-After` header — all users together used up the LLM calls for this minute or day (`LLM_LIMIT_PER_MINUTE`, `LLM_LIMIT_PER_DAY`), retries included. `Retry-After` is the number of seconds until the window resets. The other `503` errors have no `Retry-After`.
- `503` with `{"detail": "database unavailable"}` — chat cannot reach Postgres. The `/conversations` endpoints return it too.
- `502` with `{"detail": "language model unavailable"}` — OpenRouter failed after retries, returned an empty answer, or `OPENROUTER_API_KEY` is not set.

**GET /conversations**

Needs `Authorization: Bearer <access token>`. Returns the user's own conversations, newest first.

Response `200 OK`:
```json
{
  "conversations": [
    {"id": "c456", "title": "what is the late submission penalty?", "created_at": "2026-12-03T10:00:00Z"}
  ]
}
```

**GET /conversations/{id}/messages**

Needs `Authorization: Bearer <access token>`. Returns the messages of one of the user's conversations, oldest first.

Response `200 OK`:
```json
{
  "conversation_id": "c456",
  "messages": [
    {"role": "user", "content": "what is the late submission penalty?", "citations": [], "created_at": "2026-12-03T10:00:00Z"},
    {"role": "assistant", "content": "A 5-mark deduction per day up to a maximum of 5 days...", "citations": [{"title": "Academic Integrity Regulations", "url": "https://www.lancaster.ac.uk/.../Academic-Integrity-Regs.pdf", "page": 3}], "created_at": "2026-12-03T10:00:01Z"}
  ]
}
```

**DELETE /conversations/{id}**

Needs `Authorization: Bearer <access token>`. Deletes one of the user's conversations and all its messages. Response `204 No Content`.

Errors for all three:
- `401` — no token, or the token is invalid or expired.
- `404` with `{"detail": "conversation not found"}` — the conversation does not exist or belongs to another user (GET messages and DELETE).

---

### Auth (`localhost:8006`)

Register, login, refresh, logout and `GET /auth/me`.

Emails: register and login both validate the email with `email-validator` (no DNS lookup), take its normalised form and lowercase it. So `Student@Lancaster.AC.UK` and `student@lancaster.ac.uk` are the same account. Addresses with a display name (`Name <a@b.com>`) are not accepted.

**POST /auth/register**

Request:
```json
{"email": "student@example.com", "password": "correct horse"}
```

`password` is 8–128 characters and stored only as an Argon2 hash, never in plain text.

Response `201 Created`:
```json
{"user_id": "6f1c2a9e-4b7d-4c3e-9a51-2d8f0e7b3c10", "email": "student@example.com"}
```

Errors:
- `409` with `{"detail": "email already registered"}` — the email is already taken, in any letter case.
- `503` with `{"detail": "database unavailable"}` — Postgres cannot be reached. Every auth endpoint answers this way when the database is down.
- `422` — email not valid or over 254 characters, or password under 8 or over 128 characters.

**POST /auth/login**

Request: same body as register.

Response `200 OK`:
```json
{"access_token": "eyJhbGciOiJSUzI1NiIs...", "token_type": "bearer", "expires_in": 900}
```

Also sets the refresh token cookie: `refresh_token=<random opaque token>; HttpOnly; SameSite=Strict; Path=/auth; Max-Age=604800` (7 days). No `Secure` flag while the app runs on plain `http://localhost`. Only the SHA-256 hash of the refresh token is stored in `refresh_tokens`. The UI must call login with `credentials: "include"`, otherwise the browser drops the cookie.

After saving the refresh token, auth publishes `UserLoggedIn` (see `docs/events/event-catalogue.md`). A failed login publishes nothing. If RabbitMQ is down, the login still succeeds.

Errors:
- `401` with `{"detail": "invalid email or password"}` — wrong password, unknown email or an email that is not valid. All three get the same message, and an unknown email is still checked against a dummy hash, so the response takes the same time.
- `422` — a field missing, email over 254 or password over 128 characters.

No limit on login attempts in Sprint 2 (decision in #82).

**POST /auth/refresh**

No body. Reads the `refresh_token` cookie, so the UI must call it with `credentials: "include"`.

Response `200 OK`: same body as login, with a new access token. Also sets a new `refresh_token` cookie with the same flags as login. The old refresh token is revoked (rotation), so each refresh token works only once.

Errors:
- `401` with `{"detail": "invalid refresh token"}` — no cookie, or the token is unknown, expired, already rotated or logged out.

Reuse: if a revoked refresh token (rotated or logged out) is sent again, auth also revokes every active refresh token of that user, and all their sessions must log in again (decision in T1-4). A revoked token that comes back means someone copied it, and auth cannot tell the thief from the real user. Access tokens already issued stay valid until they expire. Two tabs that refresh with the same cookie at the same time count as reuse, so the UI must send only one refresh at a time.

**POST /auth/logout**

No body. Revokes the refresh token in the cookie and clears the cookie (`refresh_token=""; Max-Age=0; Path=/auth`).

Response `204 No Content`, also when the cookie is missing, unknown or already revoked. The access token stays valid until it expires (at most 15 minutes), so the UI must drop it from memory.

When the logout revokes a token, auth publishes `UserLoggedOut`. A logout that revokes nothing publishes nothing.

**GET /auth/me**

Header: `Authorization: Bearer <access_token>`

Response `200 OK`:
```json
{"user_id": "6f1c2a9e-4b7d-4c3e-9a51-2d8f0e7b3c10", "email": "student@example.com"}
```

Errors (all with the `WWW-Authenticate: Bearer` header):
- `401` with `{"detail": "not authorized"}` — no bearer token.
- `401` with `{"detail": "invalid token"}` — the token fails the checks below, or its user no longer exists.

**Access token** (JWT, signed by auth with the RS256 private key, valid 15 minutes)

- Header: `alg` is `RS256`, `kid` identifies the key (see below).
- Claims: `sub` (user ID), `email`, `iat`, `exp` (`iat` + 900), `jti` (random UUID, different for every token).
- `kid`: the first 16 hex characters of the SHA-256 of the public key in DER `SubjectPublicKeyInfo` form (`security.key_id` in auth). Chat can compute the same value from its public key, so a different `kid` means auth and chat have different keys.
- To accept a token, a service checks the signature with the public key, allows only `RS256` (never `none` or `HS256`), requires `sub`, `exp`, `iat` and `jti`, and rejects it once `exp` has passed.

CORS: auth accepts browser calls only from the origins in `CORS_ALLOWED_ORIGINS` (the chat UI, `http://localhost:8004`), with credentials, methods `GET` and `POST`, and the `Authorization` and `Content-Type` headers. Other origins get no `Access-Control-Allow-Origin`, so the browser blocks them.

---

## Shared Conventions

- Embedding model: `BAAI/bge-small-en-v1.5` (384 dimensions, normalised), loaded locally by indexing (chunks) and retrieval (the `q` param). Both must use the same model. Retrieval adds the query prefix `Represent this sentence for searching relevant passages: ` before embedding `q`; chunks are embedded without it.
- All timestamps: ISO 8601 UTC
- `doc_id`: MD5 of URL (32 hex characters)
- `chunk_id`: `{doc_id}-p{page}-c{index}`
- Content-Type: `application/json` on all endpoints, except `GET /` (`text/html`) and the UI files under `/static/` on chat
- Fetched PDFs: shared Docker volume `pdfs`, mounted at `/data/pdfs` (read-write in ingestion, read-only in extraction), file name `{doc_id}.pdf`
- JWT keys: one RS256 key pair. Auth gets the private key and chat only the public key, both as Docker secrets under `/run/secrets/`. Created with `./scripts/gen-keys.sh`, never committed.

---

## Configuration

| Variable             | Used by    | Notes                                              |
|----------------------|------------|----------------------------------------------------|
| `OPENROUTER_API_KEY` | chat       | Secret, `.env` only                                |
| `OPENROUTER_MODEL`   | chat       | Model slug, default `nvidia/nemotron-3.5-super-vl:free` |
| `OPENROUTER_URL`     | chat       | Chat completions URL, default `https://openrouter.ai/api/v1/chat/completions`. The integration tests point it at a stub LLM |
| `OPENROUTER_REASONING_EFFORT` | chat | Optional `low`, `medium` or `high`, sent as the LLM's reasoning effort. Unset uses the model's default, which the eval found works as well as `high` |
| `SCORE_THRESHOLD`    | chat       | Minimum top retrieval score before the LLM is called, default `0.58` |
| `TOP_K`              | chat       | Chunks chat asks retrieval for and sends to the LLM, 1–20, default `15` |
| `CACHE_SIMILARITY`   | chat       | Tier 2. Minimum cosine similarity to a cached question for a cache hit, above 0 and at most 1, default `0.92` |
| `CACHE_TTL_HOURS`    | chat       | Tier 2. Hours a cached answer is used before it expires, default `24` |
| `USER_LIMIT_PER_MINUTE` | chat    | Tier 2. `/chat` requests one user (JWT `sub`) may send per minute before 429, default `5` |
| `LLM_LIMIT_PER_MINUTE` | chat     | Tier 2. LLM calls per minute for all users together, retries included, before 503, default `15` |
| `LLM_LIMIT_PER_DAY`  | chat       | Tier 2. LLM calls per day for all users together, retries included, before 503, default `45` |
| `RECLEAR_DELAY`      | chat       | Tier 2. Seconds after a `ChunksIndexed` before chat empties `semantic_cache` a second time, default `300` |
| `CLEANUP_INTERVAL_SECONDS` | chat | Tier 2. Seconds between deletes of `rate_limits` rows older than a day and of expired `semantic_cache` rows; also runs once at startup. Default `3600` |
| `RETRIEVAL_URL`      | chat       | Set by compose to `http://retrieval:8000`          |
| `MARP_URL`           | ingestion  | MARP index page to scrape. The integration tests point it at a stub MARP site |
| `USER_AGENT`         | ingestion  | Sent on every request to the MARP site and checked against `robots.txt` |
| `PDF_DIR`            | ingestion, extraction | Default `/data/pdfs` (the `pdfs` volume) |
| `CORS_ALLOWED_ORIGINS` | auth     | Comma-separated origins allowed to call auth from the browser, `*` is not allowed. Auth won't start without it |
| `JWT_PRIVATE_KEY_PATH` | auth     | Set by compose to `/run/secrets/jwt_private_key`. Auth won't start without a valid RSA key (2048 bits or more) |
| `JWT_PUBLIC_KEY_PATH`  | chat     | Set by compose to `/run/secrets/jwt_public_key`. Chat won't start without a valid RSA key (2048 bits or more) |
| `JWT_PRIVATE_KEY_FILE`, `JWT_PUBLIC_KEY_FILE` | compose, `scripts/gen-keys.sh` | Key files on the host, default `./keys/jwt_private.pem` and `./keys/jwt_public.pem`. Never committed. The script reads them from the shell, not `.env` |
| `DATABASE_URL`       | ingestion, extraction, indexing, retrieval, chat, auth | Built by compose from `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` |
| `RABBITMQ_URL`       | all six services | Built by compose from `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS`. Auth only publishes (`UserLoggedIn`, `UserLoggedOut`) and consumes nothing |

---

## Database Schema

Each table has one owning service. Other services must not write to it. `chunks` is created by `db/init/001_chunks.sql`, which also enables the pgvector extension. The other tables are created by their owner with `CREATE TABLE IF NOT EXISTS`: `documents` by extraction when its consumer starts (or on the first `GET /documents`), `discovered_documents` by ingestion when its fetcher starts (or on the first `POST /discover`), `users` and `refresh_tokens` by auth on startup, `conversations`, `messages`, `semantic_cache` and `rate_limits` by chat on startup.

### `chunks` (owner: indexing; created by `db/init/001_chunks.sql`)

| Column      | Type          | Notes                                  |
|-------------|---------------|----------------------------------------|
| `chunk_id`  | `TEXT` PK     | `{doc_id}-p{page}-c{index}`            |
| `doc_id`    | `TEXT`        | MD5 of URL, indexed                    |
| `title`     | `TEXT`        |                                        |
| `url`       | `TEXT`        |                                        |
| `page`      | `INTEGER`     |                                        |
| `text`      | `TEXT`        | chunk content                          |
| `embedding` | `vector(384)` | HNSW index, cosine (`vector_cosine_ops`) |

Search must use the `<=>` operator for the index to be used.
`score = 1 - (embedding <=> query_vector)`.

Retrieval reads this table, read-only.

### `discovered_documents` (owner: ingestion)

| Column          | Type          | Notes                                   |
|-----------------|---------------|-----------------------------------------|
| `url`           | `TEXT` PK     | One row per PDF URL. Discovery writes it once the `DocumentDiscovered` event is confirmed, but the fetcher can create it first when it saves the dates. Both use `ON CONFLICT`, so whichever comes second does not fail |
| `last_modified` | `TIMESTAMPTZ` | The PDF's `Last-Modified` response header, saved when the fetcher downloads it. Null if the site sends none or it can't be parsed |
| `fetched_at`    | `TIMESTAMPTZ` | When the fetcher downloaded the PDF. Null until then |

The fetcher saves both dates before it writes the PDF file. A PDF already on the `pdfs` volume is not downloaded again, so it gets no dates; PDFs fetched before these columns existed stay null until they are fetched again. Ingestion adds the columns with `ADD COLUMN IF NOT EXISTS`, so an older table is upgraded in place.

### `documents` (owner: extraction)

| Column         | Type          | Notes                          |
|----------------|---------------|--------------------------------|
| `doc_id`       | `TEXT` PK     | MD5 of URL                     |
| `title`        | `TEXT`        |                                |
| `url`          | `TEXT`        |                                |
| `page_count`   | `INTEGER`     |                                |
| `pages`        | `JSONB`       | `[{"page": 1, "text": "..."}]` |
| `extracted_at` | `TIMESTAMPTZ` |                                |

### `users` (owner: auth)

| Column          | Type          | Notes                          |
|-----------------|---------------|--------------------------------|
| `id`            | `TEXT` PK     | UUID                           |
| `email`         | `TEXT`        | unique                         |
| `password_hash` | `TEXT`        | only the hash, never the password |
| `created_at`    | `TIMESTAMPTZ` | default `now()`                |

### `refresh_tokens` (owner: auth)

| Column       | Type          | Notes                                |
|--------------|---------------|--------------------------------------|
| `id`         | `TEXT` PK     | UUID                                 |
| `user_id`    | `TEXT`        | FK to `users(id)`, indexed           |
| `token_hash` | `TEXT`        | unique, only the hash is stored      |
| `expires_at` | `TIMESTAMPTZ` |                                      |
| `revoked_at` | `TIMESTAMPTZ` | null until the token is revoked      |
| `created_at` | `TIMESTAMPTZ` | default `now()`                      |

### `conversations` (owner: chat)

| Column       | Type          | Notes                                                       |
|--------------|---------------|-------------------------------------------------------------|
| `id`         | `TEXT` PK     | UUID                                                        |
| `user_id`    | `TEXT`        | JWT `sub`, no FK because `users` belongs to auth. Indexed with `created_at` |
| `title`      | `TEXT`        |                                                             |
| `created_at` | `TIMESTAMPTZ` | default `now()`                                             |

### `messages` (owner: chat)

| Column            | Type          | Notes                                                    |
|-------------------|---------------|----------------------------------------------------------|
| `id`              | `TEXT` PK     | UUID                                                     |
| `conversation_id` | `TEXT`        | FK to `conversations(id)`, `ON DELETE CASCADE`. Indexed with `created_at` |
| `role`            | `TEXT`        | `user` or `assistant`                                    |
| `content`         | `TEXT`        |                                                          |
| `citations`       | `JSONB`       | default `[]`                                             |
| `created_at`      | `TIMESTAMPTZ` | default `now()`                                          |

### `semantic_cache` (owner: chat)

Tier 2, see [`design-tier2-rate-limit-cache.md`](../features/design-tier2-rate-limit-cache.md). Shared by all users and holds no user data.

| Column       | Type          | Notes                                                       |
|--------------|---------------|-------------------------------------------------------------|
| `id`         | `TEXT` PK     | UUID                                                        |
| `question`   | `TEXT`        | the question as the user typed it                           |
| `embedding`  | `vector(384)` | the question embedded like retrieval's `q`. No vector index: the cache stays small, and an HNSW index filtered on `expires_at` could miss rows |
| `answer`     | `TEXT`        | LLM answer; fallback answers are never saved                |
| `citations`  | `JSONB`       | default `[]`                                                |
| `created_at` | `TIMESTAMPTZ` | default `now()`                                             |
| `expires_at` | `TIMESTAMPTZ` | `created_at` + `CACHE_TTL_HOURS`. Expired rows are ignored and deleted by the cleanup job |

Every `ChunksIndexed` empties the table, and chat empties it again `RECLEAR_DELAY` seconds later.

### `rate_limits` (owner: chat)

Tier 2. One counter per key and fixed window.

| Column         | Type          | Notes                                                    |
|----------------|---------------|----------------------------------------------------------|
| `key`          | `TEXT`        | `user:<sub>` (per-user minute), `llm:minute` or `llm:day` (shared LLM budget) |
| `window_start` | `TIMESTAMPTZ` | start of the window: the minute at `:00`, or midnight UTC for the day |
| `count`        | `INTEGER`     | default `0`                                              |

Primary key `(key, window_start)`, so each count is one atomic `INSERT ... ON CONFLICT DO UPDATE`. The cleanup job deletes rows whose window started more than 24 hours ago.
