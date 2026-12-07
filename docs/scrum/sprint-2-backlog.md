# Sprint 2 Backlog

Sprint goal, sprint backlog and progress for Sprint 2 of MARP-Guide.

Snapshot taken on **6 Dec 2026** from the GitHub issues, the *Sprint 2* milestone and pull requests. The live board is the GitHub Project for this repository. The product goal, Definition of Done, product backlog and Sprint 1 record are in [scrum-artefacts.md](scrum-artefacts.md).

**On 6 Dec:** 4 of 19 issues are done (5.5 of 19.5 estimated days). 4 more are in review.

---

## 1. Sprint 2: 16 Nov – 17 Dec 2026

**Sprint goal:** implement Tier 1 (Auth & Sessions) and Tier 2 (Rate Limiting & Caching), and complete the MVP with at least 2 citations, a test catalogue and integration tests in CI.

**Milestone:** *Sprint 2*, due 16 Dec; review 17 Dec.

**Designs:** [Tier 1: User Auth & Sessions](../features/design-tier1-auth-sessions.md) and [Tier 2: Rate Limiting & Caching](../features/design-tier2-rate-limit-cache.md). Each issue follows §E of its design.

## 2. Sprint planning

Planning started from the prioritised candidates in [Product Backlog 4.2](scrum-artefacts.md#42-sprint-2-candidates-in-priority-order) and the retrospective actions in [6.3](scrum-artefacts.md#63-what-will-we-improve-in-sprint-2).

On 22 Nov, 17 issues (T1-1 … T1-10, T2-1, T2-3 … T2-5, T2-7 … T2-9) were created in the *Sprint 2* milestone. Each has an owner, an estimate in days, dependencies and checkbox acceptance criteria. T2-2 (#79) and T2-6 (#80) were added on 23 Nov, making 19 issues and 19.5 days.

Planning refined the candidates in 4.2:

- **Tier 1** grew from 9 to 10 issues. Saving conversations per user (T1-6) is now separate from the list, get and delete endpoints (T1-7). T1-1 now also sets up the RS256 key pair.
- **Tier 2** grew from 6 to 9 issues. The per-user limit (T2-2) and the global LLM budget (T2-3) are separate issues. Cleanup of old `rate_limits` rows (T2-6) is new. Tuning `CACHE_SIMILARITY` (T2-7) and the 429/503 UI messages (T2-8) are separate issues.
- **Work is split evenly:** 6.5 days each for Amr, Layla and Walid.
- **MVP rows 1–5 of 4.2** (2 citations, test catalogue, integration tests, sources panel, threshold re-tune) are not yet issues in the milestone. The test catalogue (row 2) is being worked on now on `feature/eval-question-set`, and an issue for it will be opened in the milestone.

## 3. Sprint backlog

Status on 6 Dec 2026. *In review* means the issue has an open pull request into `develop`.

| ID | Issue | Item | Epic | Assignee | Est. | Status |
|---|---|---|---|---|---|---|
| T1-1 | #62 | Scaffold auth service, compose, CORS and RS256 keys | Tier 1 | Amr | 1d | Done 24 Nov (PRs #60, #81) |
| T1-2 | #63 | Chat DB connection and create Tier 1 tables on start | Tier 1 | Amr | 1.5d | Done 24 Nov (PR #61) |
| T1-3 | #64 | Register, login and JWT issuing | Tier 1 | Layla | 1.5d | Done 1 Dec (PR #82) |
| T1-4 | #65 | Refresh token rotation and logout revocation | Tier 1 | Amr | 1.5d | Done 2 Dec (PR #83) |
| T1-5 | #66 | Chat: JWT verification | Tier 1 | Walid | 1d | In review (PR #84) |
| T1-6 | #67 | Chat: save conversations and messages per user | Tier 1 | Layla | 1d | In review (PR #85) |
| T1-7 | #68 | Chat: conversation list, get and delete endpoints | Tier 1 | Layla | 1d | In review (PR #86) |
| T1-8 | #69 | Publish `UserLoggedIn` / `UserLoggedOut` | Tier 1 | Amr | 0.5d | In review (PR #87) |
| T1-9 | #70 | Web UI: login, token handling, history view | Tier 1 | Walid | 2d | To do |
| T1-10 | #71 | Tier 1 cross-service tests and docs | Tier 1 | Layla | 1d | To do |
| T2-1 | #72 | Create Tier 2 tables, env vars, load bge-small in chat | Tier 2 | Amr | 0.5d | To do |
| T2-2 | #79 | Per-user rate limit (429) *(added 23 Nov)* | Tier 2 | Walid | 1d | To do |
| T2-3 | #73 | Global LLM budget (503), counting every retry | Tier 2 | Walid | 1d | To do |
| T2-4 | #74 | Semantic cache: lookup, save, `cached` field | Tier 2 | Layla | 1.5d | To do |
| T2-5 | #75 | `ChunksIndexed` clears the cache | Tier 2 | Amr | 1d | To do |
| T2-6 | #80 | Clean up old `rate_limits` rows *(added 23 Nov)* | Tier 2 | Amr | 0.5d | To do |
| T2-7 | #76 | Tune `CACHE_SIMILARITY` | Tier 2 | Layla | 0.5d | To do |
| T2-8 | #77 | UI messages for 429 / 503 | Tier 2 | Walid | 0.5d | To do |
| T2-9 | #78 | Tier 2 cross-cutting tests and docs | Tier 2 | Walid | 1d | To do |

T1-5 is Walid's work; Amr opened PR #84 for it.

## 4. Progress on 6 Dec

| Measure | Result |
|---|---|
| Issues done | 4 of 19 (T1-1 … T1-4) |
| Estimated days done | 5.5 of 19.5 (28%) |
| In review | 4 issues, 3.5 days (PRs #84–#87) |
| To do | 11 issues, 10.5 days |
| Pull requests merged | 5 (#60, #61, #81, #82, #83) |
