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
| hit@1, hit@3, hit@8, hit@12 | Share of questions whose rank is at most 1, 3, 8 or 12. **hit@`TOP_K` is the one that matters for answers**: chat sends only the top `TOP_K` chunks to the LLM (12 by default, 8 before `TOP_K` became a setting). Every run keeps hit@8, so runs made with different `TOP_K` values can still be compared. |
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

The rank comes from the eval's own `/search` call. It is the same search chat makes (same question, same index), so it shows what chat sent to the LLM. The run must grade with chat's `SCORE_THRESHOLD` and `TOP_K`, or the causes will be wrong. It reads both from the repo's `.env`, the file chat gets them from, and falls back to chat's defaults (0.58 and 12) when they are not set there. It prints the values it uses and where each came from, and saves them in the result. Pass `--threshold` or `--top-k` only when the stack runs with other values, for example a second stack started from another folder. After editing `.env`, run `docker compose up -d` so chat is recreated with the new values. The runner reads only these two keys from `.env`. A result without `top_k` is treated as `TOP_K` 8, chat's fixed value before it became a setting; `regrade --top-k` overrides the saved value.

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
      fallback.json/.md
```

The same file name in two version folders is a before-and-after pair, so compare those two.

| Name | Run |
|------|-----|
| `retrieval` | Retrieval only, no LLM calls. |
| `retrieval-recheck` | The same run repeated on a fresh index on 2026-12-10, to show the numbers reproduce. They came out identical. |
| `core-chat` | Answers to the 16 core questions. |
| `full-chat` | Answers to every question. |
| `chat-a`, `chat-b` | Answers to H1–H18 and H19–H37. The held-out answer test was split in two to fit the daily quota. |
| `fallback` | HO1–HO16 asked through chat. |

A new run is saved as `results/<date>-<time>-<label>.json`, plus a `.md` review sheet when it asked chat. Move a run worth keeping into its folder under one of the names above, and add a version folder for new code, for example `devset/prompt-v2/`. Keep a run's `.json` and `.md` together. The `label` field inside a file still holds the name it was run under.

Runs made before `TOP_K` became a setting used 8 chunks, except `devset/pr96`, which used 12. Their value was added to `config.top_k` afterwards. The `prompt-two-sources` runs used 12 and recorded it themselves. They ran with chat's `MAX_TOKENS` at 4000, before it was raised to 8000.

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
| `holdout/develop/retrieval.json` | hit@1 0.568, hit@8 0.946, MRR 0.692 |
| `holdout/pr88/retrieval.json` | hit@1 0.649, hit@8 0.919, MRR 0.748 |
| `holdout/develop/chat-a` + `chat-b` | 35/37 correct, 34/37 cite the expected page |
| `holdout/pr88/chat-a` + `chat-b` | 36/37 correct, 34/37 cite the expected page |
| `holdout/pr88/fallback.json` | 16/16 fall back |
| `holdout/prompt-two-sources/chat-a.json` | 16/17 correct and 1 LLM error, citation 0.882, 2 pages 0.765 (`holdout/pr88/chat-a`: 0.444) |
| `holdout/prompt-two-sources/fallback.json` | 15/16 fall back |

### Reading and comparing them

Compare a before and an after run with the same questions:

```bash
python eval/run_eval.py compare eval/results/devset/develop/retrieval.json eval/results/devset/pr88/retrieval.json
python eval/run_eval.py compare eval/results/holdout/develop/chat-a.json eval/results/holdout/pr88/chat-a.json
python eval/run_eval.py compare eval/results/devset/pr96/full-chat.json eval/results/devset/prompt-two-sources/full-chat.json
```

`holdout/prompt-two-sources/chat-a` compares with `holdout/pr88/chat-a`, but `TOP_K` also changed between them (8 to 12), so that comparison mixes two changes.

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
