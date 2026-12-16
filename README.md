# RAG-Chatbot

[![CI](https://github.com/AmrTaoumi/RAG-Chatbot/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/AmrTaoumi/RAG-Chatbot/actions/workflows/ci.yml)

A retrieval-augmented chatbot that answers questions using your own documents.

## Team

| Name              | GitHub            |
|-------------------|-------------------|
| Amr Khalil Taoumi | @AmrTaoumi        |
| Layla Alwahabi    | @layla-alw        |
| Walid Alwahabi    | @Walid-Alwahabi   |


## Architecture

Event-driven microservices. Services talk by REST (synchronous) and by RabbitMQ events (asynchronous, exchange `rag.topic`). PDFs move between services over a shared Docker volume, never through the broker. Full diagram, step-by-step flows and event schemas: [`docs/architecture/architecture-event-flow.md`](docs/architecture/architecture-event-flow.md), [`docs/events/event-catalogue.md`](docs/events/event-catalogue.md), [`docs/architecture/contracts.md`](docs/architecture/contracts.md).

Three flows:

- **Flow B, load documents:** scrape MARP index page, download PDFs, extract text, chunk, embed, store in pgvector.
- **Flow C, sign in:** register or log in with auth, get an access token (Tier 1).
- **Flow A, answer a question:** with the access token, embed question, vector search, LLM prompt, answer with citations, saved in the user's conversation.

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

**Legend**

- **Solid double arrow:** synchronous call (REST or SQL). The caller is the left-hand node and waits for the reply; the label says what is asked and what comes back.
- **Solid one-way arrow:** a write with no meaningful reply, or a file shared between services (the `pdfs` volume, or the JWT key pair as Docker secrets). Not a network call.
- **Dotted arrow:** asynchronous event through RabbitMQ (exchange `rag.topic`). The publisher does not wait. Publishing and delivering an event share one step number.
- **Colours:** blue = flow A, green = flow B, orange = flow C.
- **Postgres and RabbitMQ** are drawn once per flow to keep the diagram readable. All copies are the same single database and the same exchange.

### Flow B — loading documents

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

### Flow A — answering a question

1. **A1** The browser loads the web UI from chat (`GET /`) and sends the user's question (`POST /chat`) with the access token from flow C. Chat checks the token (C4) and answers `401` if it is missing, invalid or expired. A user who sends more than `USER_LIMIT_PER_MINUTE` (default 5) questions in a minute gets `429` with `Retry-After` (counted in `rate_limits`). Chat then embeds the question and looks for it in the semantic cache (`semantic_cache`, Tier 2). If a question with cosine similarity of at least `CACHE_SIMILARITY` (default `0.92`) was answered in the last `CACHE_TTL_HOURS` (default 24), and both questions have the same numbers, negations and opposite words (`cache_guard.py`), chat skips A2–A5 and goes to A6 with the cached answer and citations.
2. **A2** Chat calls retrieval `GET /search` with the question and an `X-Correlation-ID` header.
3. **A3** Retrieval embeds the question with the same model as indexing and returns the top-k nearest chunks by cosine similarity (chat asks for `k=TOP_K`, default 15), each with title, page and URL.
4. **A4** Retrieval publishes `RetrievalCompleted`.
5. **A5** If the best chunk scores below `SCORE_THRESHOLD` (default `0.58`), chat skips the LLM and returns the fallback `not certain / no source found` with no citations. Otherwise it builds a numbered prompt from the question and the chunks, each labelled with its document and page, and sends it to the OpenRouter LLM. The prompt asks for at least two sources from different pages, for the most recent year when two versions of the regulations disagree, for the exact figures, marks, grades and time limits the context gives, and for a rule to be applied the same way as any worked examples in the context. Every LLM attempt, retries included, counts against a budget shared by all users in `rate_limits` (`LLM_LIMIT_PER_MINUTE` 15, `LLM_LIMIT_PER_DAY` 45, below OpenRouter's free tier); when it is used up chat answers `503` with `Retry-After`. An answer that cites no valid source also becomes the fallback.
6. **A6** Chat saves the question and the answer (with its citations) as two messages in the user's conversation (`conversations`, `messages`). Without a `conversation_id` it starts a new conversation. The UI lists and reopens them with the `/conversations` endpoints. On a cache miss, chat also saves the answer in `semantic_cache`, unless it is the fallback.
7. **A7** Chat publishes `AnswerGenerated`, then returns the answer, citations (title, page, link), `conversation_id` and `cached` to the browser over the A1 connection.

### Flow C — signing in

1. **C1** The browser registers (`POST /auth/register`) and logs in (`POST /auth/login`) with auth. Auth returns a 15-minute access token (JWT, RS256) and sets a 7-day refresh token in an `HttpOnly` cookie. The UI keeps the access token in memory only, gets a new one with `POST /auth/refresh`, and ends the session with `POST /auth/logout`. CORS lets only the chat origin (`CORS_ALLOWED_ORIGINS`) call auth from the browser.
2. **C2** Auth checks and saves `users` (Argon2 password hashes) and `refresh_tokens` (SHA-256 hashes only). Every refresh rotates the refresh token; sending a revoked one again revokes all of that user's sessions.
3. **C3** Auth publishes `UserLoggedIn` after a login and `UserLoggedOut` after a logout that revokes a token.
4. **C4** Auth signs access tokens with its private key. Chat has the matching public key (both are Docker secrets from `keys/`) and checks every token itself, so it does not call auth for each question. The user ID comes only from the token's `sub` claim.

### Services

| Service    | Port | Role                                                        | Status in `docker compose` |
|------------|------|-------------------------------------------------------------|----------------------------|
| ingestion  | 8001 | Discover PDF links on MARP page, download PDFs              | running                    |
| extraction | 8005 | Extract per-page text from PDFs                             | running                    |
| indexing   | 8002 | Chunk (~200 tokens, 40 overlap), embed, store               | running                    |
| retrieval  | 8003 | Vector search over pgvector                                 | running                    |
| chat       | 8004 | Prompt + LLM, citations, conversations, serves web UI       | running                    |
| auth       | 8006 | Accounts, login, JWT and refresh tokens (Tier 1)            | running                    |
| postgres   | 5432 | Postgres 16 + pgvector                                      | running                    |
| rabbitmq   | 5672 / 15672 | AMQP broker / management UI                         | running                    |

Each table has one owning service: `discovered_documents` (ingestion), `documents` (extraction), `chunks` (indexing, read-only for retrieval), `users` and `refresh_tokens` (auth), `conversations`, `messages`, `semantic_cache` and `rate_limits` (chat). Chat consumes `ChunksIndexed` to clear its semantic cache. `RetrievalCompleted`, `AnswerGenerated`, `UserLoggedIn` and `UserLoggedOut` have no consumer yet; RabbitMQ drops them until one binds a queue.

Per-service details: [`docs/services/`](docs/services/).

Feature designs for Sprint 2: Tier 1 auth and sessions ([`docs/features/design-tier1-auth-sessions.md`](docs/features/design-tier1-auth-sessions.md)), Tier 2 rate limiting and caching ([`docs/features/design-tier2-rate-limit-cache.md`](docs/features/design-tier2-rate-limit-cache.md)).

Scrum artefacts (product goal, backlog, sprint log, review, retrospective): [Sprint 1](docs/scrum/sprint-1/scrum-artefacts.md) and [Sprint 2](docs/scrum/sprint-2/scrum-artefacts.md).

### Changes since Assessment 1

| Area | Assessment 1 (11 Nov) | Assessment 2 |
|------|-----------------------|--------------|
| Services | 5 (ingestion, extraction, indexing, retrieval, chat) | 6: **auth** added (Tier 1); the unused service template removed |
| Events | 6, `ChunksIndexed` had no consumer | 8: **`UserLoggedIn`, `UserLoggedOut`**; chat now **consumes `ChunksIndexed`** to clear its cache |
| Chat | anonymous `/chat`, at least 1 citation | login required (JWT), conversation history (`/conversations`), **per-user rate limit (429), shared LLM budget (503), semantic cache** (Tier 2), prompt asks for at least 2 sources from different pages |
| Retrieval | top 8 chunks, `SCORE_THRESHOLD` 0.6 | title in the embedding, neighbouring chunks merged, top 15, threshold 0.58 tuned on the eval set |
| Database | `chunks`, `documents`, `discovered_documents` | plus `users`, `refresh_tokens`, `conversations`, `messages`, `semantic_cache`, `rate_limits`; PDF dates saved |
| Operations | health checks on Postgres and RabbitMQ only | every service has a health check that tests Postgres (and its consumer), services restart after a crash, RabbitMQ keeps its queues on a volume, only chat and auth are reachable from outside the machine |
| Quality | unit tests and a Compose build in CI | lint and types, unit tests with a minimum coverage per service, 73 integration tests against the whole stack, an evaluation set of 55 + 53 questions ([`docs/testing/`](docs/testing/README.md)) |

The diagrams in [`docs/architecture/architecture-event-flow.md`](docs/architecture/architecture-event-flow.md) list the new steps per flow.

## Technology Stack

| Area            | Choice                                                         |
|-----------------|----------------------------------------------------------------|
| Language        | Python 3.12                                                    |
| API framework   | FastAPI + Uvicorn                                              |
| Messaging       | RabbitMQ 3.13 (topic exchange `rag.topic`), `pika`             |
| Database        | PostgreSQL 16 with `pgvector` (HNSW cosine index, 384 dims)    |
| DB driver       | `psycopg` 3                                                    |
| PDF extraction  | `pdfplumber`                                                   |
| Scraping / HTTP | `httpx`, `beautifulsoup4`                                      |
| Chunking        | `tiktoken`                                                     |
| Embeddings      | `BAAI/bge-small-en-v1.5` via `sentence-transformers` (local, CPU, shared by indexing and retrieval) |
| LLM             | OpenRouter (model set by `OPENROUTER_MODEL`, default `nvidia/nemotron-3.5-super-vl:free`) |
| JWT keys        | RS256 pair made with `openssl`, loaded with `cryptography`     |
| Packaging       | Docker, Docker Compose                                         |
| Testing / CI    | pytest, pytest-cov, ruff, mypy, pre-commit, jsonschema, GitHub Actions (lint, unit tests, integration tests, build check) |

## Setup and Run

### Prerequisites

- Docker with Compose v2 (Docker Desktop on Windows)
- Git
- OpenSSL, to generate the JWT key pair (included in Git Bash on Windows)
- Internet access and about 6 GB free disk (the first build downloads PyTorch and the embedding model)
- Free ports: 5432, 5672, 15672, 8001, 8002, 8003, 8004, 8005, 8006
- (Python 3.12 only if you run tests outside Docker)

On Windows, run the commands below in Git Bash or WSL.

### Installation

```bash
git clone https://github.com/AmrTaoumi/RAG-Chatbot.git
cd RAG-Chatbot
cp .env.example .env
```

Defaults in `.env.example` work for the pipeline. For chat, set `OPENROUTER_API_KEY` in `.env` (free key at https://openrouter.ai/keys). `OPENROUTER_MODEL` defaults to `nvidia/nemotron-3.5-super-vl:free`, `SCORE_THRESHOLD` (minimum retrieval score before the LLM is called) to `0.58`, and `TOP_K` (how many chunks chat sends to the LLM, 1–20) to `15`. `CORS_ALLOWED_ORIGINS` lists the origins allowed to call auth (`*` is not allowed).

Tier 2 settings, all optional: `USER_LIMIT_PER_MINUTE` (questions per user per minute, `5`), `LLM_LIMIT_PER_MINUTE` and `LLM_LIMIT_PER_DAY` (LLM calls for all users together, retries included, `15` and `45`), `CACHE_SIMILARITY` (cosine similarity for a cache hit, `0.92`), `CACHE_TTL_HOURS` (`24`), `CLEANUP_INTERVAL_SECONDS` (how often old counters and cache rows are deleted, `3600`) and `RECLEAR_DELAY` (seconds before the second cache clear after a re-index, `300`). Full list: [`contracts.md`](docs/architecture/contracts.md).

Create the JWT keys (once):

```bash
./scripts/gen-keys.sh
```

This makes `keys/jwt_private.pem` (auth uses it to sign tokens) and `keys/jwt_public.pem` (chat uses it to check them). Auth and chat won't start without them. Running it again keeps the existing keys, `--force` makes new ones: restart auth and chat afterwards (`docker compose restart auth chat`), and tokens issued before stop working. `keys/` is in `.gitignore`.

### Running

```bash
docker compose up --build -d
```

The first build takes several minutes. After start-up, give indexing and retrieval up to a minute to load the embedding model. Compose checks each app service's `/health` every 10 seconds: `docker compose ps` shows `healthy` once a service answers. Chat starts only after retrieval is healthy. Or check by hand:

```bash
curl localhost:8001/health      # ingestion  -> {"status":"ok","database":"ok","consumer":"connected"}
curl localhost:8002/health      # indexing   -> {"status":"ok","database":"ok","consumer":"connected"}
curl localhost:8003/health      # retrieval  -> {"status":"ok","database":"ok"}
curl localhost:8004/health      # chat       -> {"status":"ok","database":"ok","consumer":"connected"}
curl localhost:8005/health      # extraction -> {"status":"ok","database":"ok","consumer":"connected"}
curl localhost:8006/health      # auth       -> {"status":"ok","database":"ok"}
```

Optional: watch queues and events in the RabbitMQ UI at http://localhost:15672 (login from `.env`, default `guest` / `guest`). The login is set when the `rabbitmq_data` volume is first created; to change it later, remove that volume.

Load documents:

```bash
curl -X POST localhost:8001/discover
```

Ingestion finds PDF links on the MARP page and downloads them one every 5 seconds (site `robots.txt` crawl delay). Extraction, indexing and the rest of the pipeline pick each file up automatically. Watch progress with `docker compose logs -f ingestion extraction indexing`.

Ask a question in the web UI at http://localhost:8004 (register and log in on the page first), or with curl. `/chat` needs an access token from auth:

```bash
curl -X POST localhost:8006/auth/register -H 'Content-Type: application/json' \
  -d '{"email": "student@example.com", "password": "correct horse"}'
TOKEN=$(curl -s -X POST localhost:8006/auth/login -H 'Content-Type: application/json' \
  -d '{"email": "student@example.com", "password": "correct horse"}' \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
curl -X POST localhost:8004/chat -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"question": "what is the late submission penalty?"}'
```

The access token lasts 15 minutes; log in again to get a new one. Each user can ask 5 questions a minute (`429` after that).

Stop: `docker compose down` (add `-v` to also wipe the database, downloaded PDFs and queued RabbitMQ messages).

### Tests

Coverage per service, the integration test list, the demo catalogue and the acceptance results: [`docs/testing/`](docs/testing/README.md).

CI runs four jobs on every push to any branch, once; a pull request shows the checks from its branch's latest push. A pull request into `develop` or `main` can only be merged when all CI jobs pass. `lint` and `unit-tests` run first, then `integration-tests`, then `build`. You can run each one locally with Python 3.12. The tool versions are pinned in `requirements-dev.txt` and their settings are in `pyproject.toml`.

**Lint, format and types** (from the repo root):

```bash
pip install -r requirements-dev.txt
ruff check .                  # lint, import order and security checks
ruff format --check .         # format
for dir in services/*/ tests/integration/; do (cd "$dir" && mypy --config-file ../../pyproject.toml .); done
```

`ruff format .` then `ruff check --fix .` fixes most of what the first two find. Mypy runs in each folder on its own, like in CI.

To run ruff on your staged files before every commit, set up the pre-commit hook once: `pip install pre-commit && pre-commit install`.

**Unit tests with coverage** (one service at a time):

```bash
cd services/ingestion   # or extraction, indexing, retrieval, chat, auth
pip install -r requirements.txt -r ../../requirements-dev.txt
python -m pytest --cov=. --cov-config=../../pyproject.toml --cov-report=term
cd ../..
```

CI fails a service whose coverage drops below its minimum in `.github/workflows/ci.yml`.

**Integration tests** run against the whole stack with `docker-compose.test.yml`. It replaces OpenRouter with a stub LLM and the MARP website with a stub site, so you don't need an API key and the tests never call lancaster.ac.uk. It runs as a separate Compose project with its own database, but it uses the same ports, so stop the dev stack first. Run these from the repo root:

```bash
export COMPOSE_FILE=docker-compose.yml:docker-compose.test.yml
docker compose up -d --build --wait
pip install -r tests/integration/requirements.txt
python -m pytest tests/integration/ -v
docker compose down -v
unset COMPOSE_FILE
```

The tests publish events and read RabbitMQ and Postgres through their ports on localhost. Each test makes its own documents and user, and removes its documents afterwards. Runs with the real model stay manual, because they need an API key and the free tier has a daily limit.

## Branching & Workflow
- `main`: stable, release-ready code
- `develop`: integration branch, **all PRs target this**
- Feature branches: `feature/<task-id>-short-name`, e.g. `feature/S1-02-login`

## Contributing
1. Pick a task from the project board
2. Branch off `develop`
3. Open a PR into `develop` and request a review