# Sprint 2 Weekly Log

Week-by-week log of Sprint 2 (16 Nov – 17 Dec 2026) for MARP-Guide.

Snapshot taken on **7 Dec 2026** from the GitHub issues, the *Sprint 2* milestone, pull requests and commit history. It covers the first three weeks, 16 Nov – 6 Dec. The sprint goal and the full sprint backlog are in [sprint-2-backlog.md](sprint-2-backlog.md).

**After three weeks:** T1-1 … T1-4 are done (5.5 of 19.5 estimated days). T1-5 … T1-8 are in review. No Tier 2 issue has started. Two end-to-end runs through `/chat` ran on 6 Dec with 0 errors. Work on the test catalogue and the `SCORE_THRESHOLD` re-tune ([Product Backlog 4.2](scrum-artefacts.md#42-sprint-2-candidates-in-priority-order), rows 2 and 5) started outside the milestone on 6 Dec. The test catalogue is still being worked on, and an issue for it will be opened in the milestone.

---

## Weekly log

| Week | Events |
|---|---|
| 16–22 Nov | Auth service scaffolded on port 8006 with `/health`, CORS from `CORS_ALLOWED_ORIGINS` and a CI matrix entry (T1-1, PR #60). Auth and chat create their Tier 1 tables on startup; chat gets `DATABASE_URL` (T1-2, PR #61). Both PRs merged 22 Nov. **Sprint planning (22 Nov):** 17 issues created in the *Sprint 2* milestone, each with owner, estimate in days, dependencies and acceptance criteria. |
| 23–29 Nov | T2-2 (#79, per-user rate limit) and T2-6 (#80, `rate_limits` cleanup) added on 23 Nov, making 19 issues and 19.5 days. RS256 key pair: `scripts/gen-keys.sh`, keys passed to auth and chat as compose secrets, auth loads the private key and chat the public key (PR #81, merged 24 Nov). **T1-1 and T1-2 done (24 Nov).** Register, login and `/auth/me` with Argon2 and RS256 JWT, plus `kid` in the token header (T1-3, PR #82 opened 28 Nov). |
| 30 Nov – 6 Dec | PR #82 merged 1 Dec after email normalising and bad-hash handling; contracts updated. **T1-3 done (1 Dec).** Refresh token rotation and logout revocation, contracts updated (T1-4, PR #83). **T1-4 done (2 Dec).** Four Tier 1 PRs opened: JWT verification in chat (T1-5, Walid's work, PR #84 opened by Amr, changes requested 2 Dec); save conversations per user (T1-6, PR #85, approved 5 Dec); conversation list, get and delete (T1-7, PR #86, changes requested 5 Dec); `UserLoggedIn` / `UserLoggedOut` with contracts and event catalogue (T1-8, PR #87, approved 5 Dec). #86 is stacked on #85, which is stacked on #84, so they merge in that order. **Evaluation (6 Dec):** 55 MARP questions (16 marked core) with an evaluation runner on `feature/eval-question-set`. **Retrieval (6 Dec, PR #88):** chunk title embedded with the chunk text, neighbouring chunks merged into one snippet, `SCORE_THRESHOLD` 0.6 → 0.58 from the evaluation sweep. **End-to-end runs (6 Dec):** two runs sent the questions through `/chat` on the full compose stack, with 0 errors; answers and review sheets are in `eval/results/`. Run 1, before PR #88 (commit `f9c5ded`): 12 of 16 core questions correct (0.75). Run 2, on PR #88 after a fresh re-index (18 documents, 1076 chunks): 15 of 16 core questions correct (0.938) and 47 of 54 graded questions correct (0.870). Retrieval hit@8 on the 48 in-scope questions rose from 0.729 to 0.875. |
