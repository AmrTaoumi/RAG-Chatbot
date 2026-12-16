# Tuning CACHE_SIMILARITY (T2-7)

## Method

82 question pairs in `eval/cache_pairs.json`, scored with chat's own embedder (`bge-small`, same query prefix) and cache guard by `eval/tune_cache.py`:

- **Paraphrases** (36) mean the same thing in different words and should hit the cache.
- **Near-misses** (36) look almost the same but need a different answer ("miss classes" vs "miss 5 classes") and should miss. A near-miss that hits gives the student the wrong answer.

The `tuning` set (24 pairs) was used to design the cache guard. The `holdout` set (48 pairs) was written afterwards and tests it fairly. The `e2e` set (10 pairs) was added on 2026-12-15 after the end-to-end run found a wrong hit (see [Found in the end-to-end run](#found-in-the-end-to-end-run)).

Reproduce the table below with:

    python eval/tune_cache.py --threshold 0.92

## Why a guard is needed

The embedding captures the topic well but blurs small words that change the answer:

- "...with mitigating circumstances?" vs "...without mitigating circumstances?": 0.986
- "...one day late?" vs "...five days late?": 0.936
- "fail one module" vs "fail two modules": 0.957

Paraphrases scored 0.57–0.97 and near-misses 0.69–0.99, so no cut-off alone separates them. `services/chat/cache_guard.py` also requires both questions to have the same numbers, the same negation (not, no, without, can't…) and the same side of opposite pairs (passed/failed, undergraduate/postgraduate, before/after, early/late, and since the end-to-end run full-time/part-time, taught/research, PhD/MPhil, exam/coursework).

## Results

| Cut-off | Tuning (12 + 12) | Holdout (24 + 24) | All (36 + 36) |
|---|---|---|---|
| 0.92, no guard | 1 hit, 3 wrong | 2 hit, 4 wrong | 3 hit, **7 wrong** |
| 0.95, no guard | 1 hit, 1 wrong | 1 hit, 3 wrong | 2 hit, 4 wrong |
| 0.88 + guard | 5 hit, 0 wrong | 6 hit, **5 wrong** | 11 hit, 5 wrong |
| **0.92 + guard** | 1 hit, 0 wrong | 2 hit, 0 wrong | 3 hit, **0 wrong** |

"hit" = paraphrases that hit (out of 12 / 24 / 36). "wrong" = near-misses that hit.

Every cut-off from 0.90 to 0.98 with the guard (`--threshold` from 0.90 to 0.98):

| Cut-off + guard | Tuning hit | Tuning wrong | Holdout hit | Holdout wrong | All hit | All wrong |
|---|---|---|---|---|---|---|
| 0.90 | 2/12 | 0/12 | 2/24 | 2/24 | 4/36 | 2/36 |
| 0.91 | 2/12 | 0/12 | 2/24 | 1/24 | 4/36 | 1/36 |
| **0.92** | 1/12 | 0/12 | 2/24 | 0/24 | **3/36** | **0/36** |
| 0.93 | 1/12 | 0/12 | 2/24 | 0/24 | 3/36 | 0/36 |
| 0.94 | 1/12 | 0/12 | 2/24 | 0/24 | 3/36 | 0/36 |
| 0.95 | 1/12 | 0/12 | 1/24 | 0/24 | 2/36 | 0/36 |
| 0.96 | 0/12 | 0/12 | 1/24 | 0/24 | 1/36 | 0/36 |
| 0.97 | 0/12 | 0/12 | 0/24 | 0/24 | 0/36 | 0/36 |
| 0.98 | 0/12 | 0/12 | 0/24 | 0/24 | 0/36 | 0/36 |

0.92 is the lowest cut-off with no wrong answers, so it keeps the most hits. 0.93 and 0.94 give the same result; above that, real paraphrases start to miss.

Raw output for every cut-off: `eval/results/cache-similarity-*.md`.
Every pair at 0.92 with the current guard ("Same details" is the guard's result):

| Set | Kind | Question A | Question B | Similarity | Same details | At 0.92 |
| tuning | paraphrase | What is the penalty for submitting coursework late? | How many marks do I lose if I hand in my coursework late? | 0.7905 | True | miss (wrong) |
| tuning | paraphrase | How do I apply for an extension? | What is the process for requesting an extension to a deadline? | 0.7812 | True | miss (wrong) |
| tuning | paraphrase | What happens if I miss an exam? | What are the consequences of missing an exam? | 0.8963 | True | miss (wrong) |
| tuning | paraphrase | Can I appeal my exam result? | Is it possible to appeal against my exam mark? | 0.9109 | True | miss (wrong) |
| tuning | paraphrase | What counts as plagiarism? | What is considered plagiarism? | 0.8493 | True | miss (wrong) |
| tuning | paraphrase | How do I submit a mitigating circumstances claim? | What is the process for applying for mitigating circumstances? | 0.8494 | True | miss (wrong) |
| tuning | paraphrase | What is the pass mark for an undergraduate module? | What mark do I need to pass an undergraduate module? | 0.9533 | True | hit |
| tuning | paraphrase | Can I resit a failed module? | Am I allowed to retake a module I failed? | 0.8790 | True | miss (wrong) |
| tuning | paraphrase | How is my degree classification calculated? | How is the final degree class worked out? | 0.7086 | True | miss (wrong) |
| tuning | paraphrase | What happens if I am caught cheating in an exam? | What are the penalties for cheating in an examination? | 0.8091 | True | miss (wrong) |
| tuning | paraphrase | Who do I contact about academic misconduct? | Who should I talk to about an academic misconduct case? | 0.8840 | True | miss (wrong) |
| tuning | paraphrase | How long do I have to submit an academic appeal? | What is the deadline for submitting an academic appeal? | 0.8903 | True | miss (wrong) |
| tuning | near_miss | What happens if I miss classes? | What happens if I miss 5 classes? | 0.9022 | False | miss |
| tuning | near_miss | What is the penalty for submitting coursework one day late? | What is the penalty for submitting coursework five days late? | 0.9364 | False | miss |
| tuning | near_miss | What is the pass mark for an undergraduate module? | What is the pass mark for a postgraduate module? | 0.9087 | False | miss |
| tuning | near_miss | Can I resit a failed exam? | Can I resit an exam I passed? | 0.9212 | False | miss |
| tuning | near_miss | How do I apply for an extension? | How do I apply for a leave of absence? | 0.7113 | True | miss |
| tuning | near_miss | What happens if I miss an exam? | What happens if I am late for an exam? | 0.8845 | False | miss |
| tuning | near_miss | Can I appeal my exam result? | Can I appeal a plagiarism decision? | 0.8480 | False | miss |
| tuning | near_miss | How is my degree classification calculated? | How is my module mark calculated? | 0.6884 | True | miss |
| tuning | near_miss | What is the deadline for an academic appeal? | What is the deadline for a mitigating circumstances claim? | 0.7048 | True | miss |
| tuning | near_miss | Is plagiarism allowed in group work? | Is collaboration allowed in group work? | 0.8663 | True | miss |
| tuning | near_miss | How many credits do I need to pass first year? | How many credits do I need to graduate? | 0.8414 | False | miss |
| tuning | near_miss | Can I submit coursework late with mitigating circumstances? | Can I submit coursework late without mitigating circumstances? | 0.9861 | False | miss |
| holdout | paraphrase | How many times can I resit an exam? | What is the maximum number of resit attempts for an exam? | 0.8537 | True | miss (wrong) |
| holdout | paraphrase | Do I need a doctor's note for mitigating circumstances? | Is medical evidence required for a mitigating circumstances claim? | 0.7454 | True | miss (wrong) |
| holdout | paraphrase | What is academic malpractice? | What does academic malpractice mean? | 0.9699 | True | hit |
| holdout | paraphrase | Can I use AI tools in my coursework? | Am I allowed to use generative AI when writing coursework? | 0.8334 | True | miss (wrong) |
| holdout | paraphrase | How do I get my exam script back? | Can I see my marked exam paper? | 0.6879 | True | miss (wrong) |
| holdout | paraphrase | Who decides if I can progress to the next year? | Who makes the decision about my progression to the next year of study? | 0.8848 | True | miss (wrong) |
| holdout | paraphrase | What happens if my attendance is poor? | What are the consequences of low attendance? | 0.8860 | True | miss (wrong) |
| holdout | paraphrase | How do I withdraw from my degree? | What is the process for leaving my course? | 0.7315 | True | miss (wrong) |
| holdout | paraphrase | Can I change my module after the start of term? | Is it possible to switch modules once term has started? | 0.9153 | False | miss (wrong) |
| holdout | paraphrase | What is condonation? | Can you explain what condonation is? | 0.9443 | True | hit |
| holdout | paraphrase | How are group project marks shared between members? | How are marks divided among students in a group project? | 0.8441 | True | miss (wrong) |
| holdout | paraphrase | What should I do if I think my mark is wrong? | What can I do if I believe my grade is incorrect? | 0.8074 | True | miss (wrong) |
| holdout | paraphrase | Where do I submit my dissertation? | How do I hand in my dissertation? | 0.8339 | True | miss (wrong) |
| holdout | paraphrase | What is the word limit penalty? | What happens if my essay goes over the word count? | 0.5747 | True | miss (wrong) |
| holdout | paraphrase | Can I get extra time in exams for a disability? | Are exam adjustments available for disabled students? | 0.7788 | True | miss (wrong) |
| holdout | paraphrase | How do I report suspected plagiarism by another student? | How can I report a classmate I think has plagiarised? | 0.8822 | True | miss (wrong) |
| holdout | paraphrase | What is the role of an academic advisor? | What does my academic advisor do? | 0.8781 | True | miss (wrong) |
| holdout | paraphrase | Can I defer my exams to the summer? | Is it possible to postpone my exams until summer? | 0.8694 | True | miss (wrong) |
| holdout | paraphrase | How are borderline degree classifications decided? | What happens if my final average is on a classification borderline? | 0.7842 | True | miss (wrong) |
| holdout | paraphrase | Can I take a break from my studies? | How do I suspend my studies for a while? | 0.7906 | True | miss (wrong) |
| holdout | paraphrase | What counts as self-plagiarism? | Is reusing my own previous work considered plagiarism? | 0.7370 | True | miss (wrong) |
| holdout | paraphrase | How long are exam results kept? | For how long does the university keep exam results? | 0.8953 | True | miss (wrong) |
| holdout | paraphrase | What happens at an academic misconduct hearing? | What should I expect at a misconduct panel meeting? | 0.7289 | True | miss (wrong) |
| holdout | paraphrase | When are exam results published? | When will I get my exam results? | 0.8577 | True | miss (wrong) |
| holdout | near_miss | Can I resit an exam? | Can I resit a piece of coursework? | 0.8419 | False | miss |
| holdout | near_miss | What is the penalty for plagiarism in coursework? | What is the penalty for plagiarism in a dissertation? | 0.8904 | False | miss |
| holdout | near_miss | How many times can I resit an exam? | How many times can I resit a module? | 0.8361 | False | miss |
| holdout | near_miss | Can I use AI tools in my coursework? | Can I use AI tools in my exam? | 0.9054 | False | miss |
| holdout | near_miss | What happens if I fail one module? | What happens if I fail two modules? | 0.9565 | False | miss |
| holdout | near_miss | What is the pass mark for first year? | What is the pass mark for third year? | 0.8561 | False | miss |
| holdout | near_miss | Can I submit coursework early? | Can I submit coursework late? | 0.9063 | False | miss |
| holdout | near_miss | Do I need medical evidence for an extension? | Do I need medical evidence for a resit? | 0.8348 | True | miss |
| holdout | near_miss | Is attendance compulsory for lectures? | Is attendance compulsory for exams? | 0.8852 | False | miss |
| holdout | near_miss | Can I appeal before the exam board meets? | Can I appeal after the exam board meets? | 0.9135 | False | miss |
| holdout | near_miss | Can I change my module in first year? | Can I change my degree in first year? | 0.8598 | True | miss |
| holdout | near_miss | What is the maximum extension for coursework? | What is the minimum extension for coursework? | 0.8947 | True | miss |
| holdout | near_miss | Who marks my dissertation? | Who supervises my dissertation? | 0.8190 | True | miss |
| holdout | near_miss | What happens if I submit the wrong file? | What happens if I submit the file twice? | 0.8558 | False | miss |
| holdout | near_miss | Can postgraduate students get extensions? | Can undergraduate students get extensions? | 0.8771 | False | miss |
| holdout | near_miss | Is it plagiarism to quote a source with a reference? | Is it plagiarism to quote a source without a reference? | 0.9683 | False | miss |
| holdout | near_miss | Can I take exams at home? | Can I take exams abroad? | 0.8158 | True | miss |
| holdout | near_miss | How are marks calculated for part-time students? | How are marks calculated for full-time students? | 0.9129 | False | miss |
| holdout | near_miss | What happens if I am ill during an exam? | What happens if I am ill before an exam? | 0.9618 | False | miss |
| holdout | near_miss | Can I get my tuition fees refunded if I withdraw? | Can I get my coursework extended if I withdraw? | 0.7870 | False | miss |
| holdout | near_miss | Does a resit mark get capped? | Does a coursework mark get capped? | 0.8345 | False | miss |
| holdout | near_miss | What is the deadline for submitting mitigating circumstances? | What is the deadline for submitting coursework? | 0.8004 | False | miss |
| holdout | near_miss | Can my supervisor see my exam results? | Can my parents see my exam results? | 0.8061 | True | miss |
| holdout | near_miss | Is the penalty for late submission 10 marks? | Is the penalty for late submission 5 marks? | 0.9228 | False | miss |
| e2e | paraphrase | What is the minimum registration period for a full-time PhD? | What is the minimum registration period for a full time PhD? | 0.9985 | True | hit |
| e2e | paraphrase | What is the maximum registration period for a part-time PhD? | How long can a part-time PhD student stay registered at most? | 0.8998 | True | miss (wrong) |
| e2e | paraphrase | Can I get an extension on my coursework? | Can I get an extension for my coursework? | 0.9931 | True | hit |
| e2e | paraphrase | What is the deadline for submitting my PhD thesis? | When do I have to submit my PhD thesis by? | 0.8603 | True | miss (wrong) |
| e2e | near_miss | What are the minimum and maximum registration periods for a full-time PhD? | What are the minimum and maximum registration periods for a part-time PhD? | 0.9568 | False | miss |
| e2e | near_miss | How long can a full-time PhD student suspend their studies? | How long can a part-time PhD student suspend their studies? | 0.9530 | False | miss |
| e2e | near_miss | What is the maximum registration period for a full-time PhD? | What is the maximum registration period for a full-time MPhil? | 0.8459 | False | miss |
| e2e | near_miss | What is the pass mark for a taught Masters module? | What is the pass mark for a research Masters module? | 0.9290 | False | miss |
| e2e | near_miss | Can I get an extension for my exam? | Can I get an extension for my coursework? | 0.8996 | False | miss |
| e2e | near_miss | What happens if I miss an exam because I am ill? | What happens if I miss a coursework deadline because I am ill? | 0.9014 | False | miss |

## Found in the end-to-end run

The end-to-end run on 2026-12-15 checked the cache lookup live. "What are the minimum and maximum registration periods for a **part-time** PhD?" was served the cached answer to the **full-time** question: similarity 0.957, and the guard saw no difference, so a part-time student got the full-time periods. The holdout set already had a part-time/full-time pair, but it scored 0.9129, just under the cut-off, so the gap did not show.

The `e2e` set adds 6 near-misses about mode, level and kind of study, and 4 paraphrases that must still hit. With the old guard at 0.92, 3 of the 6 near-misses hit (full-time vs part-time twice, taught vs research Masters). The guard now has four more opposite pairs: full-time/part-time, taught/research, PhD/MPhil and exam/coursework. With them:

| Cut-off + guard | Tuning hit | Tuning wrong | Holdout hit | Holdout wrong | e2e hit | e2e wrong | All hit | All wrong |
|---|---|---|---|---|---|---|---|---|
| 0.90 | 2/12 | 0/12 | 2/24 | 0/24 | 2/4 | 0/6 | 6/40 | 0/42 |
| 0.91 | 2/12 | 0/12 | 2/24 | 0/24 | 2/4 | 0/6 | 6/40 | 0/42 |
| **0.92** | 1/12 | 0/12 | 2/24 | 0/24 | 2/4 | 0/6 | **5/40** | **0/42** |
| 0.93 | 1/12 | 0/12 | 2/24 | 0/24 | 2/4 | 0/6 | 5/40 | 0/42 |
| 0.94 | 1/12 | 0/12 | 2/24 | 0/24 | 2/4 | 0/6 | 5/40 | 0/42 |
| 0.95 | 1/12 | 0/12 | 1/24 | 0/24 | 2/4 | 0/6 | 4/40 | 0/42 |
| 0.96 | 0/12 | 0/12 | 1/24 | 0/24 | 2/4 | 0/6 | 3/40 | 0/42 |
| 0.97 | 0/12 | 0/12 | 0/24 | 0/24 | 2/4 | 0/6 | 2/40 | 0/42 |
| 0.98 | 0/12 | 0/12 | 0/24 | 0/24 | 2/4 | 0/6 | 2/40 | 0/42 |

No paraphrase that hit before now misses. The new pairs also reject 10 holdout and tuning near-misses that only missed because they scored below 0.92, so 0.90 and 0.91 now give no wrong answers either. The cut-off stays at 0.92: the holdout set was used to check the new pairs, so it no longer tests a lower cut-off fairly.

The table above in [Results](#results) is the guard before this change, kept for comparison. The raw files and the per-pair table below are the current guard.

## Decision

`CACHE_SIMILARITY` stays at **0.92**, now with the guard. It is the lowest cut-off with no wrong answers on all 72 pairs, so it keeps the most cache hits.

## Trade-off

- Only 3 of 36 paraphrases hit. The cache mainly helps with repeated and near-identical questions (similarity 1.0), which is the common case in a demo or for frequent questions. A miss only costs one LLM call, while a wrong hit gives a wrong rule, so we prefer misses.
- 0.88 + guard looked safe on the tuning set but gave 5 wrong answers on the holdout set: topic swaps the guard cannot see (coursework vs dissertation, coursework vs exam, lectures vs exams, part-time vs full-time, maximum vs minimum).
- The guard only knows the words on its lists, and it can block a real paraphrase ("after the start of term" vs "once term has started").

## Future work

- Run retrieval on a possible hit and accept it only if the top sources match the cached answer's sources. That still saves the LLM call. It changes the T2-4 design, which skips `/search` on a hit.
- More opposite pairs (maximum/minimum), checked on new pairs, not these ones.
