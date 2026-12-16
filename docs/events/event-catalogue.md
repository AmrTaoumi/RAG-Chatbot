# Event Catalogue

**Status:** Agreed at the contract workshop (S1-02, 20 Oct 2026); approved by all three members at the Sprint 1 freeze (10 Nov 2026).

Update 1: `UserLoggedIn` and `UserLoggedOut` from auth (T1-8). 3rd of December, 2026.

Update 2: chat consumes `ChunksIndexed` to clear its semantic cache, and indexing publishes it with `mandatory=True` and publisher confirms (T2-5). 11th of December, 2026.

All events published on RabbitMQ. REST endpoints, database tables and shared conventions are in `docs/architecture/contracts.md`. The event flow diagram is in `docs/architecture/architecture-event-flow.md`.

Exchange: `rag.topic` (topic exchange, durable). All events are JSON with the envelope below.

## Routing

| Event               | Routing key           | Queue                 | Consumer            |
|---------------------|-----------------------|-----------------------|---------------------|
| DocumentDiscovered  | `document.discovered` | `ingestion.fetch`     | ingestion (fetcher) |
| DocumentFetched     | `document.fetched`    | `extraction.documents`| extraction          |
| DocumentExtracted   | `document.extracted`  | `indexing.documents`  | indexing            |
| ChunksIndexed       | `chunks.indexed`      | `chat.chunks-indexed` | chat                |
| RetrievalCompleted  | `retrieval.completed` | none yet              | none yet            |
| AnswerGenerated     | `answer.generated`    | none yet              | none yet            |
| UserLoggedIn        | `user.logged_in`      | none yet              | none yet            |
| UserLoggedOut       | `user.logged_out`     | none yet              | none yet            |

A consumer that wants both user events can bind one queue with `user.*`.

Rules:
- Queues are durable. Both the consuming service and the publishing service declare the queue and binding before they use it, using the names in the routing table (declaring is idempotent). Consumers do this on startup; ingestion's discovery does it just before publishing. This way an event published before its consumer has started is kept, not lost.
- Events with a consumer are published with `mandatory=True` and publisher confirms, so an unroutable message raises an error.
- `RetrievalCompleted`, `AnswerGenerated`, `UserLoggedIn` and `UserLoggedOut` have no consumer and no queue yet. They are published with `mandatory=False`, so RabbitMQ drops them without an error until a consumer binds a queue.
- Messages are persistent (`delivery_mode=2`) with `content_type: application/json`.
- Consumers ack manually, after processing succeeds. A message that can never be processed (for example invalid JSON, missing fields, or a PDF with no text) is logged and acked, so it is discarded instead of blocking the queue. Other errors (for example database or broker down, or the MARP site timing out or answering 429/5xx) leave it unacked, so it is redelivered.
- Delivery is at-least-once, so every consumer must be idempotent (key: `payload.doc_id`, or `payload.url` for `DocumentDiscovered`, or `eventId` for `UserLoggedIn` and `UserLoggedOut`, because one user logs in and out many times). Chat needs no key for `ChunksIndexed`: clearing the cache twice is the same as clearing it once.

## Envelope

Every event has the same envelope. Event-specific fields go in `payload`.

```json
{
  "eventType": "DocumentDiscovered",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a61",
  "timestamp": "2026-10-20T12:00:00Z",
  "correlationId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "payload": { }
}
```

| Field           | Meaning |
|-----------------|---------|
| `eventType`     | Event name, same as in the routing table |
| `eventId`       | UUID v4, new for every message |
| `timestamp`     | When the event was created, ISO 8601 UTC |
| `correlationId` | UUID v4 shared by every event in one journey, so they can be traced together |
| `payload`       | Event-specific fields, defined per event below |

`correlationId` rules:
- **Document flow:** ingestion creates one per document in `DocumentDiscovered`. `DocumentFetched`, `DocumentExtracted` and `ChunksIndexed` copy it.
- **Chat flow:** chat creates one per `POST /chat`. It sends it to retrieval in the `X-Correlation-ID` request header, and retrieval uses it in `RetrievalCompleted`. If the header is missing, retrieval creates one. `AnswerGenerated` uses the same ID.
- **Auth:** auth creates a new one for every `UserLoggedIn` and `UserLoggedOut`. A login and the logout that ends it are not linked.
- Services include the `correlationId` in their log lines, except retrieval, which logs only errors and leaves it out, and auth, which logs the `user_id` on login and logout and the `correlationId` only when a publish fails.

## DocumentDiscovered
Triggered by: ingestion  
Consumed by: ingestion (fetcher)  
Purpose: Tell the fetcher that a new MARP PDF link exists, so it is downloaded exactly once.

`doc_id` is not in the payload. It is derived from `url` (MD5, see Shared Conventions in `docs/architecture/contracts.md`). A new `correlationId` is created here for each document.

```json
{
  "eventType": "DocumentDiscovered",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a61",
  "timestamp": "2026-10-20T12:00:00Z",
  "correlationId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "payload": {
    "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
    "title": "Academic Integrity Regulations"
  }
}
```

## DocumentFetched
Triggered by: ingestion (after downloading the PDF)  
Consumed by: extraction  
Purpose: Tell extraction that a PDF is on the shared volume and ready to read.

The PDF is not carried in the event. It is written to the shared `pdfs` volume and the payload gives its path.

```json
{
  "eventType": "DocumentFetched",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a62",
  "timestamp": "2026-10-20T12:00:30Z",
  "correlationId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "payload": {
    "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
    "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
    "title": "Academic Integrity Regulations",
    "path": "/data/pdfs/9e107d9d372bb6826bd81d3542a419d6.pdf"
  }
}
```

## DocumentExtracted
Triggered by: extraction  
Consumed by: indexing  
Purpose: Hand the per-page text of a document to indexing for chunking and embedding.

`page_count` is the PDF's real length. Contents pages and pages with no text after cleanup are left out of `pages`, so `pages` can be shorter. Page numbers stay as in the PDF, so there can be gaps.

```json
{
  "eventType": "DocumentExtracted",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a63",
  "timestamp": "2026-10-20T12:01:00Z",
  "correlationId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "payload": {
    "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
    "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
    "title": "Academic Integrity Regulations",
    "page_count": 12,
    "pages": [
      {
        "page": 1,
        "text": "..."
      },
      {
        "page": 2,
        "text": "..."
      }
    ]
  }
}
```

## ChunksIndexed
Triggered by: indexing  
Consumed by: chat  
Purpose: Record that a document's chunks are stored and searchable, so chat can clear its semantic cache.

Chat deletes every `semantic_cache` row when it receives one, so no cached answer built from the old chunks survives. It clears the whole cache whatever the payload says, so even an unreadable message clears it. `RECLEAR_DELAY` seconds later (default 300, five minutes) it clears the cache again, because a request already waiting on the LLM can still save an answer built from the old chunks. Indexing publishes it with `mandatory=True` and publisher confirms, and acks the `DocumentExtracted` only after the confirm. Indexing also declares `chat.chunks-indexed` and its binding on startup, so an event sent before chat has started waits in the queue.

```json
{
  "eventType": "ChunksIndexed",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a64",
  "timestamp": "2026-10-20T12:02:00Z",
  "correlationId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "payload": {
    "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
    "chunk_count": 34
  }
}
```

## RetrievalCompleted
Triggered by: retrieval  
Consumed by: none yet  
Purpose: Record which chunks were returned for a query, for later analysis.

```json
{
  "eventType": "RetrievalCompleted",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a65",
  "timestamp": "2026-10-20T12:03:00Z",
  "correlationId": "b2a1c3d4-8e5f-4a6b-9c7d-0e1f2a3b4c5d",
  "payload": {
    "query": "what is the late submission penalty?",
    "k": 12,
    "results": [
      {
        "chunk_id": "9e107d9d372bb6826bd81d3542a419d6-p3-c0",
        "doc_id": "9e107d9d372bb6826bd81d3542a419d6",
        "title": "Academic Integrity Regulations",
        "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
        "page": 3,
        "score": 0.91
      }
    ]
  }
}
```

## AnswerGenerated
Triggered by: chat  
Consumed by: none yet  
Purpose: Record the question, answer and citations that were returned to the user, and which user and conversation they belong to.

```json
{
  "eventType": "AnswerGenerated",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a66",
  "timestamp": "2026-10-20T12:03:05Z",
  "correlationId": "b2a1c3d4-8e5f-4a6b-9c7d-0e1f2a3b4c5d",
  "payload": {
    "question": "what is the late submission penalty?",
    "answer": "A 5-mark deduction per day up to a maximum of 5 days...",
    "citations": [
      {
        "title": "Academic Integrity Regulations",
        "url": "https://www.lancaster.ac.uk/media/lancaster-university/content-assets/documents/student-based-services/asq/marp/Academic-Integrity-Regs.pdf",
        "page": 3
      }
    ],
    "user_id": "u123",
    "conversation_id": "c456",
    "cached": false
  }
}
```
`user_id` is the `sub` of the access token. `conversation_id` is the conversation the question and answer were saved in.

`cached` is `true` when the answer came from the semantic cache, so the cache hit rate can be measured from the events.

## UserLoggedIn
Triggered by: auth (after a successful `POST /auth/login`)  
Consumed by: none yet  
Purpose: Record that a user started a session, for later analysis or auditing.

`user_id` is the user's `users.id`, the same value as `sub` in the access token. The payload carries nothing else: never the email, password or tokens. A failed login publishes nothing.

Auth publishes only after the new refresh token is committed, so the event never announces a login that was not saved. Like the other events with no consumer, it can be lost: if RabbitMQ is down or slow, auth logs a warning and the login still succeeds. Auth waits for the broker for at most about 3 seconds (2 s socket timeout, 3 s to set up the connection, 2 s if RabbitMQ blocks publishers).

```json
{
  "eventType": "UserLoggedIn",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a67",
  "timestamp": "2026-12-03T10:00:00Z",
  "correlationId": "d4e5f6a7-2b3c-4d5e-8f9a-1b2c3d4e5f60",
  "payload": {
    "user_id": "0b6f3c2e-1d4a-4f6b-9c8d-7e5a4b3c2d1e"
  }
}
```

## UserLoggedOut
Triggered by: auth (when `POST /auth/logout` revokes a refresh token)  
Consumed by: none yet  
Purpose: Record that a user ended a session, for later analysis or auditing.

Same payload, commit order and broker timeouts as `UserLoggedIn`. The event means that one refresh token was revoked by a logout. It does not mean the user is offline:
- It ends one session, not all of them. A user logged in on a laptop and a phone who logs out on the laptop is still logged in on the phone.
- The access token stays valid until it expires (at most 15 minutes).
- Only a logout that revokes a token publishes it. A logout with no cookie, or with a token that is unknown or already revoked, publishes nothing (it still returns 204).
- Sessions that end another way publish nothing: a refresh token that expires, or the reuse rule revoking all of a user's tokens (see `POST /auth/refresh` in `docs/architecture/contracts.md`).

```json
{
  "eventType": "UserLoggedOut",
  "eventId": "3f2b8c1e-5d0a-4c1e-9a7b-1e2d3c4b5a68",
  "timestamp": "2026-12-03T10:45:00Z",
  "correlationId": "e5f6a7b8-3c4d-4e5f-9a0b-2c3d4e5f6a71",
  "payload": {
    "user_id": "0b6f3c2e-1d4a-4f6b-9c8d-7e5a4b3c2d1e"
  }
}
```
