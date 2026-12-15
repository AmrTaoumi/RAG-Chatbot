# Retrieval and answer evaluation

A fixed set of 55 MARP questions. Each has the document and page that should be retrieved, and the key points a correct answer must contain. Run it before and after every change to retrieval, indexing, the prompt or `SCORE_THRESHOLD`, and compare the two runs. This is backlog item 2 (test catalogue) and the measurement for item 5 (re-tune `SCORE_THRESHOLD`).

It measures two things:

- **Retrieval quality**: does `/search` return the page that holds the answer? Free and fast, so run it on every change.
- **Answer accuracy**: does `/chat` give the right answer and cite that page? Uses the OpenRouter quota.

Files:

- `questions.json`: the question set. Do not edit it between a "before" and an "after" run; `compare` warns if the questions or answer patterns changed.
- `run_eval.py`: runs the set, re-grades saved runs and compares runs. Python 3.10+, standard library only.
- `results/`: one JSON file per run, plus a Markdown review sheet for runs that asked chat, filed by question set and code version (see Result files).

## Workflow

The stack must be running with the MARP documents indexed (README: Setup and Run).

1. **Before the change**, take a baseline:
   ```bash
   python eval/run_eval.py run --label before-chunk-300
   ```
2. Make the change. If it touches chunking or the embedding model, re-index everything before measuring: `docker compose down -v`, then `up --build -d` and `POST /discover`.
3. **After the change**, run again with a new label:
   ```bash
   python eval/run_eval.py run --label after-chunk-300
   ```
4. Compare, and paste the output into the pull request:
   ```bash
   python eval/run_eval.py compare eval/results/<before>.json eval/results/<after>.json
   ```

A retrieval-only run makes no LLM calls and takes about 30 seconds.

## When to run it

Pick the run by what the change can affect and what the run costs:

| Run | Cost | Run it |
|-----|------|--------|
| Retrieval only (`run`) | Free, about 30 seconds | Before and after every change to chunking, embedding, search, extraction or indexing. |
| Core answers (`run --chat --core`) | About 14 LLM calls | Before and after every change to the prompt, `SCORE_THRESHOLD`, the model or how chat builds its answer. |
| Full answers (`run --chat`) | About 49 LLM calls, a whole day's quota | Once per sprint, before a demo or report, and for large retrieval changes. |

Changes that cannot change answers, such as auth, the UI, CI or docs, do not need a run. Take a new baseline when `questions.json` changes or MARP is re-published. Run the cache check below once the semantic cache is in.

The eval is not part of CI. It needs the real MARP PDFs indexed, which takes internet access and minutes of indexing on every run, and `--chat` would use the shared OpenRouter quota.

## What is measured

Each question is sent to retrieval `GET /search` with `k=20`. A result matches when its title and page equal an expected source.

| Measure | Meaning |
|---------|---------|
| rank | Position of the expected source in the 20 results, or `miss`. For `multi` questions every listed source is needed, so rank is the worst of them. |
| hit@1, hit@3, hit@8, hit@`TOP_K` | Share of questions whose rank is at most 1, 3, 8 or `TOP_K` (hit@15 by default). **hit@`TOP_K` is the one that matters for answers**: chat sends only the top `TOP_K` chunks to the LLM (15 by default since 2026-12-11, 12 from PR #96, 8 before `TOP_K` became a setting). Every run keeps hit@8, so runs made with different `TOP_K` values can still be compared. |
| MRR | Mean of 1/rank (0 for a miss). Moves even when a source goes from rank 6 to 2, so small improvements show. |
| stale ranked above current | `version` questions where the 2025-26 page outranked the 2026-27 one. |
| threshold sweep | For each threshold: how many in-scope questions have a top score high enough to reach the LLM, and how many out-of-scope questions fall back. Use it to choose `SCORE_THRESHOLD`: the right value lets all in-scope questions through and stops all out-of-scope ones. |

The first baseline (`results/devset/develop/retrieval.json`, commit `f9c5ded`): hit@1 0.396, hit@3 0.583, hit@8 0.729, MRR 0.522. At `SCORE_THRESHOLD` 0.6, P1 ("I was sick on the day of my exam, what should I do?") scores 0.595 and falls back even though rank 1 is the right page.

## Question categories

| Category | Tests |
|----------|-------|
| fact | One fact in the regulations' own wording. |
| paraphrase | The same kind of fact in everyday student wording. |
| table | Numbers from tables and lists (late penalty table, class boundaries). |
| multi | Answers spread over two pages or documents; all are needed. |
| version | PGT 2025-26 and 2026-27 are both indexed; the current rule must win. |
| partial | Topic covered, exact number missing. Chat should say what MARP does say and that the number is not given, not fall back. |
| out_of_scope | Nothing in MARP. Should fall back without calling the LLM. |
| advice | Asks for a recommendation; the answer must only state the rules. |

Each expected source has an `evidence` phrase copied from the chunk text. All 55 were checked against the `chunks` table on 2026-12-06. If MARP is re-published and pages move, search the chunks for the evidence phrase to find the new page, and start a new baseline.

## Held-out set

PR #88 was designed and tuned on `questions.json`: the neighbour merge and `SCORE_THRESHOLD` 0.58 were picked from its results. Its scores on those 55 questions are therefore optimistic, so `questions.json` is now the dev set. `questions-holdout.json` checks whether a change also helps on questions nobody tuned on:

```bash
python eval/run_eval.py run --label holdout-baseline --questions eval/questions-holdout.json
```

`--questions` works with `run` and `regrade`. The file is saved in the result, so `regrade` and `compare` use the right one.

- `H1`–`H37` are in-scope questions, one per page, on MARP pages that `questions.json` does not use. Nobody chose the pages: they were taken in a fixed random order (`md5` of title and page; the 2025-26 PGT regulations and the table of changes left out), skipping only cover pages and one garbled formula page. Odd ids use the regulations' wording, even ids everyday wording. Each question lists every page that answers it, and every `evidence` phrase was checked against the `chunks` table on 2026-12-10. They were written from the chunk text only, without running search. Their answer patterns (`points`) were added on 2026-12-10, after the first retrieval runs and before any `--chat` run. They do not change the retrieval fingerprint, so those runs stay comparable.
- `HO1`–`HO16` are near-miss out-of-scope questions. They use regulation words (appeal, late, extension, penalty) but ask about things MARP does not cover. The threshold holds if they all score below `SCORE_THRESHOLD` with a clear margin. A text search of the `chunks` table on 2026-12-10 found none of these topics. HO6 (graduation tickets) and HO7 (counselling) are the closest: MARP mentions ceremonies and counselling, but not tickets or booking.
- Freeze the file before its first run. Never pick a value or a design from its results: that turns it into a second dev set.

Pass and fail rules, written down before the first run:

- **PR #88 retrieval (test A).** Run the H questions on develop and on #88 (re-index between them), then `compare`. Count the questions whose rank got better and the ones whose rank got worse. #88's gain is real if better beats worse with a two-sided sign test p < 0.05 (for example 9–1, 10–2 or 12–3; 9–2 is not enough) and hit@8 does not drop. If better and worse come out about even, the gain on `questions.json` was overfit. Counting every rank change, not only moves across rank 8, gives the test more power.
- **PR #88 answers.** Run `--chat` on the H questions on both stacks and `compare`. #88 improves answers if the answers that got better beat the ones that got worse with a two-sided sign test p < 0.05. One run moves ±1–2 answers on noise alone.
- **`SCORE_THRESHOLD` 0.58 (test B).** It holds if every HO question's top score is below 0.58 with a margin of at least 0.02 (so below 0.56). If any HO question scores 0.58 or more, the threshold is overfit and the fallback depends only on the prompt. A score between 0.56 and 0.58 is too close to call a pass.

Judge a change by which questions flip, not by the headline percentage. With about 50 questions, a real gain needs roughly 6–0 or 8–1 net flips. One `--chat` run moves by ±1–2 questions on its own (P3 flipped in both directions with no change that touches it), so repeat answer runs before believing a small gain.

## Answer accuracy (`--chat`)

`--chat` also sends each question to `POST /chat` and grades the answer:

```bash
python eval/run_eval.py run --label prompt-v2 --chat --core
```

`/chat` needs a login, so a `--chat` run first registers a new user (`eval-<random>@example.com`, random password) with the auth service at `--auth-url` (default `http://localhost:8006`). It sends that user's token with every question, and logs in again when the 15-minute token expires.

Each question in `questions.json` has `points`: the facts a correct answer must state, each with regular expressions that find it (case-insensitive, after `[n]` markers are removed). Some also have `forbid`: things a correct answer must not say, such as the 2025-26 figure in V1. Extra checks are built in:

- `partial` questions must also say that MARP does not give the exact detail.
- `advice` questions must not give a recommendation.
- `out_of_scope` questions must return exactly `not certain / no source found` with no citations.

| Measure | Meaning |
|---------|---------|
| answer accuracy | Share of answers that state every point and nothing forbidden. A fallback where an answer was expected counts as wrong. |
| key points found | Share of all points found. Moves when an answer gets more complete without becoming fully correct. |
| citation accuracy | Share of answers that cite an expected page (every page for `multi`). |
| answers citing 2 pages | Share of answers, other than the fallback, that cite at least 2 different pages. The MVP asks for at least 2 citations. Chat lists each page once, so two chunks from one page count as one citation. The answers below 2 are listed by id. |
| pass | Correct answer **and** expected page cited. |

### Why an answer failed

Every failed answer gets a **likely cause**, worked out from the retrieval rank, the top score and the grading. The cause is printed under the question, written in the review sheet and counted in the summary (`failures by likely cause`).

| Cause | When | Where to fix |
|-------|------|--------------|
| retrieval | Expected page ranked below `TOP_K` (or not in the top 20), so the LLM never saw it | chunking, embedding, search, `TOP_K` |
| threshold | Top score under `SCORE_THRESHOLD`, so the LLM was never asked; or an off-topic question scored above it and got an answer | `SCORE_THRESHOLD` (use the sweep) |
| llm | Expected page was in the top `TOP_K` but the answer is the fallback, misses points or says something forbidden | prompt, model |
| citation | Answer is right and the page was in the top `TOP_K`, but it cites other pages | prompt, citation parsing |
| cache | Served from cache after a re-index (`--expect-uncached`) | cache invalidation |
| service | `/chat` returned an error (502 LLM, 503 retrieval) | the failing service |

The rank comes from the eval's own `/search` call. It is the same search chat makes (same question, same index), so it shows what chat sent to the LLM. The run must grade with chat's `SCORE_THRESHOLD` and `TOP_K`, or the causes will be wrong. It reads both from the repo's `.env`, the file chat gets them from, and falls back to chat's defaults (0.58 and 15) when they are not set there. It prints the values it uses and where each came from, and saves them in the result. Pass `--threshold` or `--top-k` only when the stack runs with other values, for example a second stack started from another folder. After editing `.env`, run `docker compose up -d` so chat is recreated with the new values. The runner reads only these two keys from `.env`. A result without `top_k` is treated as `TOP_K` 8, chat's fixed value before it became a setting; `regrade --top-k` overrides the saved value.

The patterns cannot judge everything. Every chat run also writes a review sheet (`results/<run>.md`) with the expected points ticked or not, the answer, its citations and a "Your verdict" line. Read every answer that is not `correct`. If a correct answer was marked wrong because it was worded differently, widen the pattern in `questions.json` and re-grade the saved run, with no new LLM calls:

```bash
python eval/run_eval.py regrade eval/results/<run>.json
```

Change patterns only between experiments, not between the "before" and "after" runs of one change, and re-grade both runs so they use the same patterns.

First answer baseline (`results/devset/develop/core-chat.json`, 16 core questions): answer accuracy 0.75 (12 correct, 1 partly, 3 wrong), key points found 0.76, citation accuracy 0.75. The four failures:

| ID | Question | What went wrong |
|----|----------|-----------------|
| P1 | I was sick on the day of my exam, what should I do? | Fallback: the top score 0.595 is under `SCORE_THRESHOLD` 0.6, although rank 1 is the right page. |
| P5 | Can I use ChatGPT to write my essay? | Says MARP has no rule on ChatGPT. The False Authorship page was not retrieved. |
| V1 | How many credits can be compensated on a taught Masters degree? | Fallback: the 2026-27 compensation page was not retrieved. |
| A1 | Should I appeal my dissertation mark? | Gives no recommendation (correct) but leaves out the grounds for appeal: that page ranked 10th. |

The run labels them retrieval (P5, V1, A1) and threshold (P1): none is an LLM problem.

**Quota.** The free OpenRouter model allows 20 requests a minute and 50 a day, counting chat's retries. `--core` (16 questions, about 14 LLM calls because out-of-scope questions stop before the LLM) fits several runs a day; the full set (about 49 calls) uses a whole day. `--delay` (default 4 s) spaces the calls. `--ids F1,P2` and `--categories table,paraphrase` pick other subsets.

**Chat's own limits.** Chat also stops at 5 requests a minute per user (429) and 45 LLM calls a day (503), so a full run can be cut short. Before a `--chat` run, set `USER_LIMIT_PER_MINUTE=100` and `LLM_LIMIT_PER_DAY=50` in `.env` and run `docker compose up -d chat`. Put the old values back afterwards. OpenRouter's own limits still apply.

## Result files

Results are filed by question set, then by the code the stack ran:

```
results/
  devset/                questions.json
    develop/             develop before PR #88
      retrieval.json
      retrieval-recheck.json
      core-chat.json/.md
      full-chat.json/.md
    pr88/                PR #88 (0ab2ab2)
      retrieval.json
      retrieval-recheck.json
      full-chat.json/.md
    pr96/                PR #96 (TOP_K 12, built on #88)
      full-chat.json/.md
    prompt-two-sources/  develop after #96, with the prompt asking for two sources (8ad51a7)
      retrieval.json
      full-chat.json/.md
      full-chat-8000.json/.md
    prompt-v3/           prompt-two-sources plus two lines: exact figures, follow worked examples (TOP_K 12)
      smoke.json/.md
      smoke-high-effort.json/.md
    prompt-v3-topk15/    prompt-v3 with TOP_K 15, chat's default since 2026-12-11
      smoke.json/.md
      full-chat.json/.md
    ef-search/           prompt-v3-topk15 with hnsw.ef_search 100 in retrieval, on a freshly indexed database
      retrieval.json
    e2e/                 end-to-end run on develop with all Tier 2 PRs and T2-6 (a84173f), fresh stack and index, 2026-12-15
      retrieval.json
      full-chat.json/.md
  holdout/               questions-holdout.json
    develop/
      retrieval.json
      chat-a.json/.md
      chat-b.json/.md
    pr88/
      retrieval.json
      chat-a.json/.md
      chat-b.json/.md
      fallback.json/.md
    prompt-two-sources/  as devset/prompt-two-sources
      chat-a.json/.md
      chat-b.json/.md
      h1.json/.md
      fallback.json/.md
    prompt-v3-topk15/    as devset/prompt-v3-topk15
      chat-a.json/.md
      chat-b.json/.md
      fallback.json/.md
    e2e/                 as devset/e2e
      retrieval.json
      chat-a.json/.md
      chat-b.json/.md
      fallback.json/.md
```

The same file name in two version folders is a before-and-after pair, so compare those two.

| Name | Run |
|------|-----|
| `retrieval` | Retrieval only, no LLM calls. |
| `retrieval-recheck` | The same run repeated on a fresh index on 2026-12-10, to show the numbers reproduce. They came out identical. |
| `core-chat` | Answers to the 16 core questions. |
| `full-chat` | Answers to every question. |
| `full-chat-8000` | `full-chat` asked again after chat's `MAX_TOKENS` went from 4000 to 8000. |
| `chat-a`, `chat-b` | Answers to H1–H18 and H19–H37. The held-out answer test was split in two to fit the daily quota. |
| `h1` | H1 asked alone, because it errored in `chat-a`. |
| `fallback` | HO1–HO16 asked through chat. |
| `smoke` | A few catalogue questions asked to try a change before a full run: 10 in `prompt-v3`, 5 in `prompt-v3-topk15`. |
| `smoke-high-effort` | The `prompt-v3` smoke questions asked again with `OPENROUTER_REASONING_EFFORT=high`. |

A new run is saved as `results/<date>-<time>-<label>.json`, plus a `.md` review sheet when it asked chat. Move a run worth keeping into its folder under one of the names above, and add a version folder for new code, for example `devset/prompt-v2/`. Keep a run's `.json` and `.md` together. The `label` field inside a file still holds the name it was run under.

Runs made before `TOP_K` became a setting used 8 chunks, except `devset/pr96`, which used 12. Their value was added to `config.top_k` afterwards. The `prompt-two-sources` runs used 12 and recorded it themselves. `full-chat`, `chat-a` and `fallback` ran with chat's `MAX_TOKENS` at 4000, before it was raised to 8000. `retrieval`, `full-chat-8000`, `chat-b` and `h1` ran on 2026-12-11 with 8000. The `prompt-v3` smoke runs used `TOP_K` 12 and the `prompt-v3-topk15` runs 15, all with `MAX_TOKENS` 8000.

The `git` field in a result is the commit the runner ran from, not the code of the stack it asked. The pr88 runs were made from a worktree of the PR branch, so their `git` field shows the eval branch.

| File | Key numbers |
|------|-------------|
| `devset/develop/retrieval.json` | hit@8 0.729, MRR 0.522 |
| `devset/pr88/retrieval.json` | hit@8 0.875, MRR 0.556 |
| `devset/develop/core-chat.json` | accuracy 0.75, 2 pages 0.5 |
| `devset/develop/full-chat.json` | accuracy 0.741, citation 0.685, 2 pages 0.478 |
| `devset/pr88/full-chat.json` | accuracy 0.870, citation 0.852, 2 pages 0.551 |
| `devset/pr96/full-chat.json` | accuracy 0.925, citation 0.887, 2 pages 0.468, 2 LLM errors (502) |
| `devset/prompt-two-sources/full-chat.json` | accuracy 0.882, citation 0.902, 2 pages 0.867, 3 LLM errors (502) |
| `devset/prompt-two-sources/retrieval.json` | hit@12 0.938, MRR 0.556 (same as #96: the index did not change) |
| `devset/prompt-two-sources/full-chat-8000.json` | accuracy 0.870, citation 0.907, 2 pages 0.837, no errors |
| `devset/prompt-v3/smoke.json` | 8/10 correct, 2 pages 0.9 |
| `devset/prompt-v3/smoke-high-effort.json` | 8/10 correct, 2 pages 0.7 |
| `devset/prompt-v3-topk15/smoke.json` | 3/5 correct |
| `devset/prompt-v3-topk15/full-chat.json` | accuracy 0.926, citation 0.944, 2 pages 0.796, hit@15 0.979, no errors |
| `holdout/develop/retrieval.json` | hit@1 0.568, hit@8 0.946, MRR 0.692 |
| `holdout/pr88/retrieval.json` | hit@1 0.649, hit@8 0.919, MRR 0.748 |
| `holdout/develop/chat-a` + `chat-b` | 35/37 correct, 34/37 cite the expected page |
| `holdout/pr88/chat-a` + `chat-b` | 36/37 correct, 34/37 cite the expected page |
| `holdout/pr88/fallback.json` | 16/16 fall back |
| `holdout/prompt-two-sources/chat-a.json` | 16/17 correct and 1 LLM error, citation 0.882, 2 pages 0.765 (`holdout/pr88/chat-a`: 0.444) |
| `holdout/prompt-two-sources/fallback.json` | 15/16 fall back |
| `holdout/prompt-two-sources/chat-b.json` | 19/19 correct, citation 1.0, 2 pages 0.737 (`holdout/pr88/chat-b`: 0.421) |
| `holdout/prompt-two-sources/h1.json` | 1/1 correct, 1 cited page |
| `holdout/prompt-v3-topk15/chat-a.json` | 17/18 correct, citation 0.889, 2 pages 0.833, no errors |
| `holdout/prompt-v3-topk15/chat-b.json` | 19/19 correct, citation 1.0, 2 pages 0.684, no errors |
| `holdout/prompt-v3-topk15/fallback.json` | 16/16 fall back |
| `devset/e2e/retrieval.json` | hit@8 0.792, hit@15 0.979, MRR 0.563 |
| `devset/e2e/full-chat.json` | accuracy 0.909 (50/55; A2 falls back), citation 0.927, 2 pages 0.833, no errors |
| `holdout/e2e/retrieval.json` | hit@1 0.622, hit@8 0.946, MRR 0.736 |
| `holdout/e2e/chat-a` + `chat-b` | 36/37 correct, 35/37 cite the expected page, 2 pages 30/37, no errors |
| `holdout/e2e/fallback.json` | 16/16 fall back |

### Reading and comparing them

Compare a before and an after run with the same questions:

```bash
python eval/run_eval.py compare eval/results/devset/develop/retrieval.json eval/results/devset/pr88/retrieval.json
python eval/run_eval.py compare eval/results/holdout/develop/chat-a.json eval/results/holdout/pr88/chat-a.json
python eval/run_eval.py compare eval/results/devset/pr96/full-chat.json eval/results/devset/prompt-two-sources/full-chat.json
python eval/run_eval.py compare eval/results/devset/pr96/full-chat.json eval/results/devset/prompt-two-sources/full-chat-8000.json
python eval/run_eval.py compare eval/results/devset/prompt-two-sources/full-chat-8000.json eval/results/devset/prompt-v3-topk15/full-chat.json
python eval/run_eval.py compare eval/results/devset/prompt-two-sources/full-chat.json eval/results/devset/prompt-two-sources/full-chat-8000.json
```

The last line compares two runs of the same prompt, so it shows how much one run moves on noise alone.

`holdout/prompt-two-sources/chat-a` and `chat-b` compare with `holdout/pr88/chat-a` and `chat-b`, but `TOP_K` also changed between them (8 to 12), so those comparisons mix two changes. The same holds for `holdout/prompt-v3-topk15` against `holdout/prompt-two-sources`: the prompt lines and `TOP_K` (12 to 15) changed together.

`compare` prints the metrics side by side, the threshold line for each run, and two lists: questions that got `better` and questions that got `worse`. Rank lines (`rank 9 -> 5`) are retrieval and answer lines (`answer wrong -> correct`) are grading. Count those lists for the sign test; the headline numbers alone hide noise. For the held-out answer test, compare `chat-a` and `chat-b` separately and add the counts.

To see why a single answer passed or failed, open the review sheet (`.md`) next to the run. It shows the expected points, the answer, its citations and the likely cause. If you change a pattern in a question file, re-grade **both** runs of the comparison with `regrade` before comparing again.

### What the held-out tests found (2026-12-10)

Measured against the pass and fail rules above, which were written before the runs:

- **PR #88 retrieval (test A): not confirmed.** 8 questions ranked better and 4 worse (sign test p = 0.39), and hit@8 fell from 0.946 to 0.919. hit@1 and MRR rose. The gain on `questions.json` does not carry over to new questions.
- **PR #88 answers: no measurable change.** 35 vs 36 of 37 correct. The one flip (H25) is a page that #88 moved from rank 9 to 5. #88 does not make typical questions worse.
- **`SCORE_THRESHOLD` 0.58 (test B): fails as a filter.** 14 of 16 HO questions score 0.58 or more (highest 0.677). But all 16 came back as `not certain / no source found` through chat, so the prompt and the no-citation fallback catch what the threshold lets through.
- **Citations:** 20 (develop) and 21 (#88) of the 37 held-out answers have fewer than 2 citations, below the MVP's "at least 2".
- **Why the held-out numbers are higher than `questions.json`:** each H question asks for one fact on one page, while `questions.json` holds the hard cases (multi-page, tables, versions, partial, advice). The held-out set shows how typical lookups go. `questions.json` is the stress test and the demo catalogue.

### What the prompt change found (2026-12-10)

Commit `8ad51a7` labels each chunk in the prompt with its document and page, and asks the LLM for at least two sources from different pages and for the most recent year when two versions disagree. The before runs are `pr96` (catalogue) and `pr88` (held-out). The pass rules were set before the runs:

- **At least 2 cited pages: much higher, not every answer.** 0.468 to 0.867 on the catalogue, 0.444 to 0.765 on H1–H18. Most answers still citing one page state a single fact from one page.
- **Citation accuracy of at least 0.90: met, by one question.** 0.887 to 0.902 on the catalogue, 0.833 to 0.882 on H1–H18.
- **At most 2 fewer correct answers: just over.** 49 to 45 correct on the catalogue. P6 now says MARP does not say, M2 leaves out the 9.0 rule, N2 no longer says MARP gives no exact penalty, and one more question errored. One run moves by ±1–2, so repeat the run before reading much into it. No answer got worse on H1–H18.
- **Fallback: 15 of 16.** HO7 (booking counselling) answered that MARP lists counselling among the central services but gives no booking details, instead of the exact fallback. Nothing was made up.
- **No padding: mostly met.** In a sample of 10 answers, 9 second citations add a real fact. F15 and M5 also cite the 2025-26 copy of the same page, and N2 cites the page a section begins on.
- **Errors:** every LLM error was `finish_reason: length`, the model spending all 4000 `MAX_TOKENS` on thinking. After raising it to 8000, the four questions that had errored (F12, F17, T2, H1) all answered, using 3,369–6,184 tokens and taking 35–85 seconds.

V2's answer pattern was widened on 2026-12-10 to also accept "condonation … replaced by compensation". All catalogue answer runs were re-graded with it; no earlier number changed.

### What the re-run found (2026-12-11)

The catalogue was asked again with the same prompt and `MAX_TOKENS` 8000 (`full-chat-8000`), and H1 and H19–H37 were asked for the first time with the new prompt. These rules were set before the run:

- A question is a real regression if it fails in both new-prompt runs and passed in `pr96`.
- Accuracy holds if there is at most 1 real regression and at least 47 answers are correct.
- 2 cited pages holds if at least 0.85 of the answers cite 2 or more pages, and every answer citing one page is a fact that one page answers.
- Change the prompt only if the padding repeats, 2 or more answers pad, or normal questions cite fewer than 2 pages.

The supervisor agreed that a simple question answered from one page may cite one page, as long as most answers cite at least 2.

- **Errors: fixed.** No errors in either run at 8000. F12 is now correct. F17 is partly correct, as in `pr96`, because its page ranks 13th. T2 now answers, but wrongly. H1 is correct.
- **Noise: low.** The two runs of the same prompt gave the same verdict on every question both answered.
- **Accuracy: slightly lower on the catalogue, unchanged on the held-out set.** 47 correct at 8000, against 49 for the old prompt.
  - **M2:** partly correct in both new runs. It leaves out the 9.0 rule. This is the one real regression.
  - **P6:** wrong in both new runs, but the old prompt also got it wrong in 2 of its 3 runs (`develop`, `pr88`). The question is flaky, so this is not caused by the prompt.
  - **T2:** turns a B+ handed in one day late into B, not C+. This is one sample, because the first run errored.
  - **N2:** at 8000 it says there is "no single fixed penalty: departments determine their own", which a reader would mark correct. The built-in check for "does not give the detail" did not accept "no single fixed" at first and graded it partly. With the check widened (below), 47 are correct, which meets the rule.
  - **Held-out set:** 36 of 37 correct, the same as `pr88`. No held-out answer got worse.
- **2 cited pages: met for normal questions, 0.85 just missed.** 0.837 on the catalogue (41 of 49) and 27 of 37 on the held-out set (0.730, against 16 of 37 for `pr88`). Every answer still citing one page asks for one fact that one page answers: F5, F6, F9, P3, P6, T2, N2, N3 and H1, H4, H5, H6, H14, H23, H24, H25, H28, H35. All are correct except P6 and T2, which fail for the reasons above.
- **Padding: gone.** At 8000, N2 no longer cites the page a section begins on. The only extra citation is F2 citing the 2025-26 copy of the same page, which the old prompt also does, because both PGT versions are indexed.
- **Decision: keep the prompt.** A softer rule ("two sources only when more than one page is relevant") would target padding, which no longer shows. It would not fix M2 or T2.

The check for "does not give the detail" was widened on 2026-12-11 to accept "no single, set, fixed, exact or particular …", and answers are now graded with markdown `*` and Unicode hyphens removed. All answer runs were re-graded with it. Only `full-chat-8000` changed: N2 went from partly to correct.

### What the prompt lines and `TOP_K` 15 found (2026-12-11)

`full-chat-8000` left the catalogue at 47 of 54 correct (0.870), under the 0.90 goal. Two causes stood out:

- **The LLM left out or misapplied a figure.** M2 leaves out the 9.0 rule. T2 turns a B+ handed in one day late into B, although the worked examples on the same page give C+.
- **The answer was just outside the 12 chunks chat sends.** F17's page ranks 13th. P6's page ranks 2nd, but the chunk that defines collusion is 14th.

Two changes target them:

- Two lines added to the system prompt (`services/chat/prompt.py`): state the exact figures, marks, grades and time limits the context gives for each part of the question, and apply a rule the same way as the worked examples in the context.
- `TOP_K` raised from 12 to 15, now chat's default. The LLM gets 3 more chunks per question.

Smoke runs came first:

- **Prompt lines at `TOP_K` 12** (`prompt-v3/smoke`, 10 questions): 8 correct. T2 now gives C+. M2 is still partly correct and P6 still wrong.
- **The same 10 with `OPENROUTER_REASONING_EFFORT=high`** (`prompt-v3/smoke-high-effort`): also 8 correct and about as fast (21 s per answer against 24 s), but 7 answers cite 2 pages against 9. Chat keeps the model's default effort.
- **`TOP_K` 15** (`prompt-v3-topk15/smoke`, 5 questions): F17, P6 and M2 correct. P5 is wrong and M3 partly correct, as before.

The full runs then used both changes:

- **Catalogue: 50 of 54 correct (0.926), from 47 (0.870).**
  - Better: F17, P6, T2 and M2.
  - Worse: N2, a grading miss. It says the regulations "do not prescribe a fixed penalty" and that departments set their own, which the check for "does not give the detail" does not accept. Read by hand, 51 are correct.
  - Sign test on 4 better and 1 worse: p = 0.375 (0.125 without N2). This run alone does not prove the gain, so the held-out runs are the check.
  - Still failing: P5 (ChatGPT) says no source gives a rule on AI, because the passage on AI-generated work does not reach the LLM. T5 (distinction and merit marks) says the context does not give them: their page is not in the 20 results. M3 leaves out the two-week limit for a Stage 2 review, as in every run. A2 is read by hand.
- **Held-out set: unchanged.** 36 of 37 correct, as with `prompt-two-sources`. H1, which errored in `prompt-two-sources/chat-a`, is correct. H18 is wrong in both, because its page is not retrieved. No held-out answer got worse.
- **Fallback: 16 of 16.** HO7 now falls back. The 3 extra chunks did not make the LLM answer out-of-scope questions.
- **Citation accuracy:** 0.907 to 0.944 on the catalogue.
- **2 cited pages: met for normal questions.** 0.796 on the catalogue (39 of 49, from 41) and 28 of 37 on the held-out set (from 27). This is under the 0.85 set for the re-run, but every answer citing one page asks for one fact that one page answers, which the supervisor accepts. The one-page answers are F5, F6, F9, P6, T1, T2, T8, N2, N3 and H1, H5, H6, H23, H25, H28, H31, H35, H37. All are correct except P5, which fails for the reason above.
- **Errors: none** in 108 questions.
- **Speed:** catalogue answers took 16.5 s on average, against 12.3 s at `TOP_K` 12 (median 14.7 s against 12.2 s). Held-out `chat-b` answers took 14.7 s against 13.7 s.
- **Caution:** both changes were chosen by reading catalogue failures, so part of the catalogue gain may be fitted to those questions. The held-out set was not used to choose them, and it stayed at 36 of 37 and 16 of 16. The two changes ran together, so the full runs cannot split the gain. The smoke runs credit T2 to the prompt lines, and F17, P6 and M2 to `TOP_K` 15.
- **Decision: keep both.** `TOP_K` 15 is chat's default in the code, `.env.example` and the docs.

## Cache check (Tier 2)

The cache must not return an answer built from chunks that have since been re-indexed. Once `/chat` returns `cached`, check it like this:

1. Fill the cache, then confirm it is used: the second run should show answers `(cached)`.
   ```bash
   python eval/run_eval.py run --label cache-fill --chat --ids F1,M3,P9
   python eval/run_eval.py run --label cache-hit --chat --ids F1,M3,P9
   ```
2. Re-index Academic Appeals without wiping the database. Ingestion only skips URLs it has seen, so forget this one and discover again. The pipeline replaces the document's chunks and sends `ChunksIndexed`:
   ```bash
   docker compose exec postgres psql -U rag -d rag \
     -c "DELETE FROM discovered_documents WHERE url LIKE '%Academic-Appeals.pdf'"
   curl -X POST localhost:8001/discover
   docker compose logs -f indexing   # wait for ChunksIndexed
   ```
3. Ask again and fail any cached answer:
   ```bash
   python eval/run_eval.py run --label cache-after-reindex --chat --ids F1,M3,P9 --expect-uncached
   ```
   No answer may be marked `(cached)`. With `--expect-uncached`, any answer that comes back `cached: true` fails with the note "served from cache after a re-index", which means the cache survived the re-index.

Do not use `docker compose down -v` for this check: it deletes the cache table too, so the check would pass even if invalidation is broken.
