# Sprint 2 Scrum Artefacts

Sprint goal, team, Definition of Done, sprint backlog, sprint log, review and retrospective for Sprint 2 of MARP-Guide. The product goal, product backlog and the Sprint 1 record are in the [Sprint 1 scrum artefacts](../sprint-1/scrum-artefacts.md).

Final snapshot taken on **16 Dec 2026** from the GitHub issues, the *Sprint 2* milestone, pull requests and commit history. The sprint backlog and weekly log were kept during the sprint (7, 13 and 16 Dec) in [sprint-backlog.md](sprint-backlog.md) and [weekly-log.md](weekly-log.md); this file brings them together with the review and retrospective.

**At freeze:** all 25 Sprint 2 issues and all 19.5 estimated days are done. Tier 1 and Tier 2 are implemented, tested in CI and documented, and the final end-to-end evaluation scored answer accuracy 0.909 and citation accuracy 0.927.

**Contents**

1. [Sprint Goal](#1-sprint-goal)
2. [Team](#2-team)
3. [Definition of Done](#3-definition-of-done)
4. [Sprint Backlog](#4-sprint-backlog)
5. [Sprint Log](#5-sprint-log)
6. [Sprint 2 Retrospective](#6-sprint-2-retrospective)
7. [Lessons Learnt](#7-lessons-learnt)
8. [Final Retrospective](#8-final-retrospective)

---

## 1. Sprint Goal

> Implement Tier 1 (Auth & Sessions) and Tier 2 (Rate Limiting & Caching), and complete the MVP with at least 2 citations, a test catalogue and integration tests in CI.

**Sprint:** 16 Nov – 17 Dec 2026. **Milestone:** *Sprint 2*, due 16 Dec; freeze and tag `assessment-2` on 16 Dec; review/presentation 17 Dec.

**Increment 2:** full MVP plus both features, as planned in the [product goal](../sprint-1/scrum-artefacts.md#1-product-goal). Designs: [Tier 1](../../features/design-tier1-auth-sessions.md) and [Tier 2](../../features/design-tier2-rate-limit-cache.md).

## 2. Team

| Member | GitHub | Sprint 2 issues |
|---|---|---|
| Amr Khalil Taoumi | AmrTaoumi | Auth service and keys (T1-1), Tier 1 tables (T1-2), refresh and logout (T1-4), user events (T1-8), Tier 2 groundwork (T2-1), cache invalidation (T2-5), cleanup (T2-6), PDF dates and health checks (S2-1), test catalogue (MVP-2), CI pipeline (MVP-3), Tier 2 tests and end-to-end eval (T2-9) |
| Layla Alwahabi | layla-alw | Register and login (T1-3), saving conversations (T1-6), conversation endpoints (T1-7), Tier 1 tests and docs (T1-10), semantic cache (T2-4), cache threshold tuning (T2-7), retrieval improvements (MVP-5), RabbitMQ resilience (S2-2) |
| Walid Alwahabi | Walid-Alwahabi | JWT verification in chat (T1-5), web UI login and history (T1-9), per-user rate limit (T2-2), LLM budget (T2-3), UI limit messages (T2-8) |

Owners are the issue assignees; several PRs had commits from more than one member (see the as-built sections of the design docs).

## 3. Definition of Done

As practised in Sprint 2 (Sprint 1's, plus the stricter CI):

- [ ] Every acceptance criterion in the issue is ticked.
- [ ] Work is done on a `feature/<task-id>-…`, `fix/…` or `docs/…` branch and merged into `develop` through a reviewed pull request.
- [ ] CI is green: ruff, ruff format and mypy pass; each service's unit tests pass above its coverage minimum; the integration tests pass on the stub stack; the build check passes.
- [ ] Changes to retrieval, the prompt or a threshold are measured with the evaluation set before merging.
- [ ] Any change to an interface also updates `docs/architecture/contracts.md`, `docs/events/event-catalogue.md` or the service doc.
- [ ] The issue is closed and the board card is moved to *Done*.

---

## 4. Sprint Backlog

### 4.1 Sprint planning

Planning started from the prioritised candidates in [Product Backlog 4.2](../sprint-1/scrum-artefacts.md#42-sprint-2-candidates-in-priority-order) and the retrospective actions in [6.3](../sprint-1/scrum-artefacts.md#63-what-will-we-improve-in-sprint-2).

On 22 Nov, 17 issues (T1-1 … T1-10, T2-1, T2-3 … T2-5, T2-7 … T2-9) were created in the *Sprint 2* milestone. Each has an owner, an estimate in days, dependencies and checkbox acceptance criteria. T2-2 (#79) and T2-6 (#80) were added on 23 Nov, making 19 issues and 19.5 days.

Planning refined the candidates in 4.2:

- **Tier 1** grew from 9 to 10 issues. Saving conversations per user (T1-6) is now separate from the list, get and delete endpoints (T1-7). T1-1 now also sets up the RS256 key pair.
- **Tier 2** grew from 6 to 9 issues. The per-user limit (T2-2) and the global LLM budget (T2-3) are separate issues. Cleanup of old `rate_limits` rows (T2-6) is new. Tuning `CACHE_SIMILARITY` (T2-7) and the 429/503 UI messages (T2-8) are separate issues.
- **Work is split evenly:** 6.5 days each for Amr, Layla and Walid.
- **MVP rows 1–5 of 4.2** (2 citations, test catalogue, integration tests, sources panel, threshold re-tune) are not yet issues in the milestone. The test catalogue (row 2) is being worked on now on `feature/eval-question-set`, and an issue for it will be opened in the milestone.

On 7 Dec, five more issues were added to the milestone without estimates: S2-1 (#89, PDF dates and Compose health checks) and MVP-1, MVP-2, MVP-3 and MVP-5 (#91, #90, #92, #93), which turn rows 1, 2, 3 and 5 of [4.2](../sprint-1/scrum-artefacts.md#42-sprint-2-candidates-in-priority-order) into issues. The milestone now has 24 issues.

On 13 Dec, S2-2 (#109, RabbitMQ restart and persistent queues) was added: RabbitMQ had no restart policy and no volume, so a crash left it down and recreating the container lost every queued event ([rabbitmq-resilience.md](../../features/rabbitmq-resilience.md)). The milestone now has 25 issues.

### 4.2 Sprint backlog

Final status on 16 Dec 2026. Dates are when the issue was closed.

| ID | Issue | Item | Epic | Assignee | Est. | Status |
|---|---|---|---|---|---|---|
| T1-1 | #62 | Scaffold auth service, compose, CORS and RS256 keys | Tier 1 | Amr | 1d | Done 24 Nov (PRs #60, #81) |
| T1-2 | #63 | Chat DB connection and create Tier 1 tables on start | Tier 1 | Amr | 1.5d | Done 24 Nov (PR #61) |
| T1-3 | #64 | Register, login and JWT issuing | Tier 1 | Layla | 1.5d | Done 1 Dec (PR #82) |
| T1-4 | #65 | Refresh token rotation and logout revocation | Tier 1 | Amr | 1.5d | Done 2 Dec (PR #83) |
| T1-5 | #66 | Chat: JWT verification | Tier 1 | Walid | 1d | Done 8 Dec (PR #84) |
| T1-6 | #67 | Chat: save conversations and messages per user | Tier 1 | Layla | 1d | Done 8 Dec (PR #85) |
| T1-7 | #68 | Chat: conversation list, get and delete endpoints | Tier 1 | Layla | 1d | Done 8 Dec (PR #86) |
| T1-8 | #69 | Publish `UserLoggedIn` / `UserLoggedOut` | Tier 1 | Amr | 0.5d | Done 8 Dec (PR #87) |
| T1-9 | #70 | Web UI: login, token handling, history view | Tier 1 | Walid | 2d | Done 8 Dec (PR #94) |
| T1-10 | #71 | Tier 1 cross-service tests and docs | Tier 1 | Layla | 1d | Done 13 Dec (PR #103) |
| T2-1 | #72 | Create Tier 2 tables, env vars, load bge-small in chat | Tier 2 | Amr | 0.5d | Done 11 Dec (PR #102) |
| T2-2 | #79 | Per-user rate limit (429) *(added 23 Nov)* | Tier 2 | Walid | 1d | Done 14 Dec (PR #108) |
| T2-3 | #73 | Global LLM budget (503), counting every retry | Tier 2 | Walid | 1d | Done 14 Dec (PR #108) |
| T2-4 | #74 | Semantic cache: lookup, save, `cached` field | Tier 2 | Layla | 1.5d | Done 13 Dec (PR #104) |
| T2-5 | #75 | `ChunksIndexed` clears the cache | Tier 2 | Amr | 1d | Done 14 Dec (PR #105) |
| T2-6 | #80 | Clean up old `rate_limits` rows *(added 23 Nov)* | Tier 2 | Amr | 0.5d | Done 15 Dec (PR #111) |
| T2-7 | #76 | Tune `CACHE_SIMILARITY` | Tier 2 | Layla | 0.5d | Done 14 Dec (PR #106) |
| T2-8 | #77 | UI messages for 429 / 503 | Tier 2 | Walid | 0.5d | Done 14 Dec (PR #95) |
| T2-9 | #78 | Tier 2 cross-cutting tests and docs | Tier 2 | Amr *(planned: Walid)* | 1d | Done 15 Dec (PR #114) |
| S2-1 | #89 | Save PDF dates and add Compose health checks *(added 7 Dec)* | MVP | Amr | – | Done 9 Dec (PR #97) |
| MVP-1 | #91 | Cite at least 2 sources per answer *(added 7 Dec)* | MVP | – (PR by Amr) | – | Done 14 Dec (PR #101) |
| MVP-2 | #90 | Test catalogue and evaluation runner *(added 7 Dec)* | MVP | Amr | – | Done 10 Dec (PR #98) |
| MVP-3 | #92 | Full CI pipeline: lint, coverage, integration tests, build check *(added 7 Dec)* | MVP | Amr | – | Done 10 Dec (PRs #99, #100) |
| MVP-5 | #93 | Retrieval improvements and `SCORE_THRESHOLD` re-tune *(added 7 Dec)* | MVP | Layla | – | Done 10 Dec (PRs #88, #96) |
| S2-2 | #109 | RabbitMQ restart and persistent queues *(added 13 Dec)* | Ops | Layla | – | Done 14 Dec (PR #110) |

T1-5 is Walid's work; Amr opened PR #84 for it. T2-9 was planned for Walid; Amr did it (PR #114). The issues added on 7 and 13 Dec have no estimate, so they are not counted in the estimated days below. MVP-1 asks the prompt for at least 2 sources; chat does not force a second citation in code, because a one-page answer would then cite a page that does not support it (see [docs/testing](../../testing/README.md#acceptance-criteria)).

### 4.3 Progress

| Measure | 6 Dec | 13 Dec | 16 Dec (final) |
|---|---|---|---|
| Planned issues done | 4 of 19 | 12 of 19 (T1-1 … T1-10, T2-1, T2-4) | 19 of 19 |
| Estimated days done | 5.5 of 19.5 (28%) | 14 of 19.5 (72%) | 19.5 of 19.5 (100%) |
| In review | 4 issues, 3.5 days | 3 issues, 2 days (T2-5, T2-7, T2-8) | 0 |
| To do | 11 issues, 10.5 days | 4 issues, 3.5 days (T2-2, T2-3, T2-6, T2-9) | 0 |
| Issues added after planning | – | 4 of 5 done, MVP-1 in review | 6 of 6 done (5 on 7 Dec, S2-2 on 13 Dec) |
| Milestone issues closed | – | 16 of 24 | 25 of 25 |
| Pull requests merged | 5 | 19 (14 this week) | 33 (14 since 13 Dec, incl. #107 and #115–#117 from the final audit) |

**After the milestone (16 Dec):** we audited the whole system once more and merged four more PRs before the freeze. PR #115 hardens the services: LLM error handling, database and broker timeouts, a `/health` that checks Postgres and the consumer, internal ports bound to localhost, restart policies, web UI error handling, auth 503 when the database is down and a pinned `torch`. It also makes chat and retrieval reuse one RabbitMQ connection per worker thread instead of opening one for every request, the last open point from the Assessment 1 feedback. PR #116 adds the Tier 2 architecture diagram. PR #117 adds the testing docs, the changes since Assessment 1, the as-built feature sections and a `.mailmap` that counts each member's commits under one name. PR #107 holds these final Scrum artefacts, split into `sprint-1/` and `sprint-2/` with fresh PDFs. Velocity: 19.5 estimated days in 4.5 weeks.

---

## 5. Sprint Log

### Weekly log

| Week | Events |
|---|---|
| 16–22 Nov | Auth service scaffolded on port 8006 with `/health`, CORS from `CORS_ALLOWED_ORIGINS` and a CI matrix entry (T1-1, PR #60). Auth and chat create their Tier 1 tables on startup; chat gets `DATABASE_URL` (T1-2, PR #61). Both PRs merged 22 Nov. **Sprint planning (22 Nov):** 17 issues created in the *Sprint 2* milestone, each with owner, estimate in days, dependencies and acceptance criteria. |
| 23–29 Nov | T2-2 (#79, per-user rate limit) and T2-6 (#80, `rate_limits` cleanup) added on 23 Nov, making 19 issues and 19.5 days. RS256 key pair: `scripts/gen-keys.sh`, keys passed to auth and chat as compose secrets, auth loads the private key and chat the public key (PR #81, merged 24 Nov). **T1-1 and T1-2 done (24 Nov).** Register, login and `/auth/me` with Argon2 and RS256 JWT, plus `kid` in the token header (T1-3, PR #82 opened 28 Nov). |
| 30 Nov – 6 Dec | PR #82 merged 1 Dec after email normalising and bad-hash handling; contracts updated. **T1-3 done (1 Dec).** Refresh token rotation and logout revocation, contracts updated (T1-4, PR #83). **T1-4 done (2 Dec).** Four Tier 1 PRs opened: JWT verification in chat (T1-5, Walid's work, PR #84 opened by Amr, changes requested 2 Dec); save conversations per user (T1-6, PR #85, approved 5 Dec); conversation list, get and delete (T1-7, PR #86, changes requested 5 Dec); `UserLoggedIn` / `UserLoggedOut` with contracts and event catalogue (T1-8, PR #87, approved 5 Dec). #86 is stacked on #85, which is stacked on #84, so they merge in that order. **Evaluation (6 Dec):** 55 MARP questions (16 marked core) with an evaluation runner on `feature/eval-question-set`. **Retrieval (6 Dec, PR #88):** chunk title embedded with the chunk text, neighbouring chunks merged into one snippet, `SCORE_THRESHOLD` 0.6 → 0.58 from the evaluation sweep. **End-to-end runs (6 Dec):** two runs sent the questions through `/chat` on the full compose stack, with 0 errors; answers and review sheets are in `eval/results/`. Run 1, before PR #88 (commit `f9c5ded`): 12 of 16 core questions correct (0.75). Run 2, on PR #88 after a fresh re-index (18 documents, 1076 chunks): 15 of 16 core questions correct (0.938) and 47 of 54 graded questions correct (0.870). Retrieval hit@8 on the 48 in-scope questions rose from 0.729 to 0.875. |
| 7–13 Dec | **Issues added (7 Dec):** S2-1 (#89), MVP-1 (#91), MVP-2 (#90), MVP-3 (#92) and MVP-5 (#93), making 24 issues in the milestone. **Tier 1 done:** the stacked PRs #84, #85 and #86 merged in order on 8 Dec with #87 (T1-5 … T1-8), and the web UI login, register, logout and history (T1-9, PR #94) merged the same day. PDF dates and Compose health checks (S2-1, PR #97, merged 9 Dec). **10 Dec:** retrieval improvements (PR #88) and `TOP_K` 8 → 12 (PR #96) merged (MVP-5); the full evaluation on PR #96 scored answer accuracy 0.925 and citation accuracy 0.887, with 2 LLM errors (502). The test catalogue and evaluation runner (MVP-2, PR #98) and the full CI pipeline (MVP-3, PRs #99, #100: ruff, mypy, coverage minimums, integration tests on a stub stack, build check) merged the same day. PR #101 (MVP-1) asks for at least 2 citations: 47 instead of 49 correct in the evaluation, and `MAX_TOKENS` 4000 → 8000 to stop truncated answers. **Tier 2:** tables, settings and bge-small in chat (T2-1, PR #102, merged 11 Dec). Tier 1 cross-service tests (isolation, auth errors, password and token hashing, cookie flags, no tokens in logs, CORS) and the auth service docs with sign-in as flow C (T1-10, PR #103, merged 13 Dec). Semantic cache with the `cached` field (T2-4, PR #104, merged 13 Dec). In review: `ChunksIndexed` clears the cache (T2-5, PR #105), UI messages for 429/503 (T2-8, PR #95), and `CACHE_SIMILARITY` tuning (T2-7, PR #106): on 72 question pairs, 0.92 plus a guard for numbers, negations and opposites gave no wrong cached answers, so 0.92 is kept. |
| 14–16 Dec | **14 Dec:** per-user rate limit (429) and the shared LLM budget (503), counting every retry (T2-2, T2-3, PR #108); `ChunksIndexed` clears the cache (T2-5, PR #105); `CACHE_SIMILARITY` 0.92 with the guard for numbers, negations and opposites (T2-7, PR #106); UI messages for 429/503 (T2-8, PR #95); the prompt that asks for at least 2 sources (MVP-1, PR #101); RabbitMQ restart policy and queue volume (S2-2, PR #110). **15 Dec:** cleanup of old `rate_limits` and cache rows, and 503 instead of 500 when the database is down (T2-6, PR #111); full-time and part-time questions kept apart in the cache (PR #112). **End-to-end run (15 Dec, T2-9, PR #114):** fresh stack and index with every Tier 2 change: answer accuracy 0.909 (50/55), citation accuracy 0.927, held-out set 36/37 correct, out-of-scope 16/16 fall back, no stale cache answers. Milestone closed: 25 of 25 issues. **16 Dec:** final audit of code, docs, tests and the brief, run on all open branches merged together. Fixes in PR #115: a malformed LLM reply gives 502 instead of 500, timeouts on database and broker connections, `/health` checks Postgres and reports the consumer, internal ports bound to localhost, every service restarts after a crash, clearer web UI errors, auth answers 503 when the database is down, `torch` pinned in every image. Also in PR #115: chat and retrieval reuse one RabbitMQ connection per worker thread instead of opening one per request, and reconnect once if the broker dropped it (18 new unit tests, checked against a real broker restart). Docs in PRs #116 and #117: Tier 2 architecture diagram, testing docs (coverage, 15-question demo catalogue, acceptance results), changes since Assessment 1, as-built sections for both features, and a `.mailmap` that merges each member's git identities. Final Scrum artefacts and PDFs in PR #107. All four PRs merged; all 73 integration tests and 494 unit tests pass on the merged result. |

### Sprint 2 outcome

**Sprint goal:** implement Tier 1 (Auth & Sessions) and Tier 2 (Rate Limiting & Caching), and complete the MVP with at least 2 citations, a test catalogue and integration tests in CI. **Met.**

| Measure | Result |
|---|---|
| Milestone issues closed | 25 of 25 (19 planned, 6 added during the sprint) |
| Estimated days done (velocity) | 19.5 of 19.5 (100%) |
| Pull requests merged | 33: 29 for milestone issues, plus #107 and #115–#117 from the final audit |
| Services | 6: ingestion, extraction, indexing, retrieval, chat, **auth** (new) |
| Events | 8: the 6 from Sprint 1 plus **`UserLoggedIn`, `UserLoggedOut`**; chat now consumes `ChunksIndexed` |
| Tests | 494 unit tests (coverage minimum per service in CI), 73 integration tests against the whole stack |
| Answer quality | dev set (55 questions): answer accuracy 0.909, citation accuracy 0.927; out-of-scope questions fall back 6/6 (dev) and 16/16 (held-out) |
| Carried over | None |

### Sprint 2 review

**Increment:** a student registers and logs in, asks a MARP question in the web chat and gets an answer that cites the title, page and link of each source, or "not certain / no source found". Conversations are saved per user and can be reopened or deleted. A repeated or reworded question is answered from the semantic cache without calling the LLM; a user who asks more than 5 questions a minute gets 429, and when the shared LLM budget is used up chat answers 503 with `Retry-After`. Re-indexing the documents clears the cache.

**Review:** Assessment 2 presentation, 17 Dec 2026.

**Feedback from the Sprint 1 review (12 Nov):** the Scrum artefacts looked as if they had been written in one day. In Sprint 2 the sprint backlog and the weekly log were kept as the sprint went: snapshots on 7, 13 and 16 Dec, each based on the GitHub issues, pull requests and commits of that week, and every issue was closed when its PR merged.

---

## 6. Sprint 2 Retrospective

**Format:** what went well? / what didn't go well? / did the Sprint 1 actions work? Held at the end of Sprint 2, before the freeze.

### 6.1 What went well?

- **Planning produced small, owned issues.** Both feature designs were split into one issue per PR (Tier 1 into 10, Tier 2 into 9), each with an owner, an estimate and acceptance criteria. All 19 were done.
- **The evaluation set changed how we tuned.** Every change to retrieval, the prompt, `TOP_K` or the cache threshold was measured before it merged. Answer accuracy on the core questions went from 0.75 (6 Dec) to 0.909 on the full set (15 Dec), and a held-out set checked that the gains were not overfit.
- **CI caught problems before review.** Lint, type checks, coverage minimums, integration tests on a stub stack and a build check ran on every push, and no PR merged on red.
- **Design before code again.** The Tier 1 and Tier 2 designs from Sprint 1 held up: the as-built sections list what changed, and most of it was additions (cache guard, second cache clear, cleanup job), not rework.

### 6.2 What didn't go well?

- **Tier 2 landed at the end.** On 13 Dec four Tier 2 issues were still *To do*; they merged on 14–15 Dec. That left little time to use the finished system before the freeze.
- **Stacked pull requests waited on each other.** T1-5, T1-6 and T1-7 (#84 → #85 → #86) depended on each other, so changes requested on the first held up all three until 8 Dec.
- **The free LLM quota limited testing.** Chat's budget of 45 LLM calls a day (OpenRouter's free tier allows 50) meant a full evaluation used a day's budget, so answer runs had to be planned.

### 6.3 Did the Sprint 1 actions work?

| # | Action | Result |
|---|---|---|
| A1 | Run the end-to-end flow weekly | **Partly.** End-to-end runs on 6, 10 and 15 Dec, recorded in the weekly log, but none in the first two weeks, when the work was auth and the chat side was not changing. |
| A2 | Build the test catalogue before further threshold or embedding changes | **Done, later than planned.** The catalogue and runner (MVP-2) were on a branch on 6 Dec and merged on 10 Dec (PR #98) instead of week 7, but every later change to retrieval and the threshold was measured against it. |

## 7. Lessons Learnt

1. **Measure before tuning.** A fixed question set with expected pages turned guesses into comparisons, and the held-out set showed whether a gain carried over to questions we had not tuned on.
2. **Finish risky features early.** Features that touch every request (rate limits, cache) should land in the middle of the sprint, not in its last days.
3. **Production checks belong in the Definition of Done.** Real health checks, timeouts, restart policies and closed internal ports are cheap when written with the service and expensive to add at the end.
4. **Avoid stacked PRs where possible.** Merge small independent PRs, or merge the base early.
5. **Keep Scrum artefacts as you go.** A snapshot each week, taken from the issues and PRs, gives a record that matches the git history.

## 8. Final Retrospective

Across both sprints.

| | |
|---|---|
| **Keep** | Contracts and designs before code; one issue per PR with acceptance criteria; CI on every push; measuring answer quality with a fixed question set. |
| **Change** | Plan the riskiest work first; add operational checks (health, timeouts, ports, restarts) to the Definition of Done; avoid stacked PRs; spread commits and PR ownership so each member's work is visible. |
| **Next steps for the product** | Brute-force protection on login, revoking access tokens on logout, re-checking known PDFs for changes, and a dead-letter queue for events that keep failing (see the as-built sections of the [Tier 1](../../features/design-tier1-auth-sessions.md) and [Tier 2](../../features/design-tier2-rate-limit-cache.md) designs). |
