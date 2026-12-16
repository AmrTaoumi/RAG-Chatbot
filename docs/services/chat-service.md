Service Name: chat (port 8004)

Responsibility:
  Answers a logged-in user's question from the retrieved chunks and saves it in the user's conversation history. First checks the semantic cache: a question with cosine similarity of at least `CACHE_SIMILARITY` (default `0.92`) to an unexpired cached question gets the saved answer without calling retrieval or the LLM. Asks retrieval for the top `TOP_K` chunks (default 15, 1–20); if none are returned or the best `score` is below `SCORE_THRESHOLD` (default `0.58`), returns the fallback "not certain / no source found" without calling the LLM. Otherwise builds a numbered prompt with each chunk's document and page, asking for at least two sources from different pages, the most recent version of a regulation, the exact figures the context gives, and for rules to be applied like the context's worked examples, calls the LLM, keeps only citations `[n]` that point to a retrieved chunk, and renumbers them. An answer with no valid citation also becomes the fallback.

Data Owned:
  - `conversations` table (`id`, `user_id`, `title` = first 100 characters of the first question, `created_at`; one row per conversation)
  - `messages` table (`conversation_id`, `role` user or assistant, `content`, `citations`, `created_at`; the question and the answer are saved as two messages)
  - `semantic_cache` table (Tier 2, `docs/features/design-tier2-rate-limit-cache.md`; `question`, `embedding`, `answer`, `citations`, `expires_at`). Shared by all users and holds no user data. LLM answers are kept for `CACHE_TTL_HOURS` (default 24); fallback answers are never saved
  - `rate_limits` table (Tier 2; `key`, `window_start`, `count`). Counts each user's `/chat` requests per minute, and all LLM calls per minute and per day
  - Cleanup: a background thread deletes `rate_limits` rows whose window started more than 24 hours ago, and expired `semantic_cache` rows, once at startup and then every `CLEANUP_INTERVAL_SECONDS` (default 3600). It uses its own connection and only touches old rows, so `/chat` never waits on it; a failed run is logged and tried again next time
  - All tables are created on startup with `CREATE TABLE IF NOT EXISTS`

API Endpoints:
  - [GET] /health - checks Postgres (`503` when down); `consumer` is `connected` while the `ChunksIndexed` consumer listens, `reconnecting` otherwise (still `200`)
  - [GET] / - serves the web UI (static page bundled with this service, assets under `/static/`; it calls `POST /chat` and the `/conversations` endpoints on the same origin, and logs in through auth)
  - [POST] /chat - needs `Authorization: Bearer <access token>`. Answer a `question`, with an optional `conversation_id` to continue a conversation; returns `answer` plus `citations` (title, url, page), `conversation_id` and `cached` (true when answered from the semantic cache), or "not certain / no source found" with empty citations. Errors: `401` no token or invalid or expired token, `404` conversation not found or belongs to another user, `422` empty question, `429` the user sent more than `USER_LIMIT_PER_MINUTE` requests (default 5) this minute, `503` retrieval unavailable, LLM budget exhausted or database unavailable, `502` language model unavailable. The `429` and the LLM budget `503` send `Retry-After`
  - [GET] /conversations - needs a token. The user's own conversations, newest first
  - [GET] /conversations/{id}/messages - needs a token. The messages of one of the user's conversations, oldest first. Errors: `404` conversation not found or belongs to another user
  - [DELETE] /conversations/{id} - needs a token. Deletes one of the user's conversations and its messages; `204`. Errors: `404` conversation not found or belongs to another user

Communicates With:
  - Web UI (REST, the browser loads `GET /` and calls `POST /chat` and the `/conversations` endpoints with the access token)
  - auth (no network call; chat checks every access token with auth's public key, Docker secret `jwt_public_key` mounted at `JWT_PUBLIC_KEY_PATH`. The user ID comes only from the token's `sub` claim)
  - postgres (SQL, reads and writes `conversations`, `messages`, `semantic_cache` and `rate_limits`; `DATABASE_URL`)
  - retrieval (REST, only on a cache miss, `GET /search` with `k=TOP_K` (default 15) and an `X-Correlation-ID` header; URL set by `RETRIEVAL_URL`)
  - OpenRouter LLM (REST, generates the answer from the prompt; model set by `OPENROUTER_MODEL`, default `nvidia/nemotron-3.5-super-vl:free`; URL set by `OPENROUTER_URL`, default OpenRouter's; up to 5 attempts with 1, 2, 4, 8 s backoff on network errors, 429 and 5xx. Only the question and the retrieved MARP chunks are sent: no user id, email or conversation history)
  - RabbitMQ (Events, publishes `AnswerGenerated`, which has no consumer yet; consumes `ChunksIndexed` from queue `chat.chunks-indexed` and deletes every `semantic_cache` row, then again `RECLEAR_DELAY` seconds later (default 300))
