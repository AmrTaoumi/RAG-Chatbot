# Answer review: prompt-v3-default-smoke

2026-12-11T11:16:19, commit 6178b1a-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 12.

Automatic verdicts come from the patterns in `eval/questions.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## P6 (paraphrase): My friend and I wrote our assignments together and handed them in separately, is that allowed?

**Likely cause:** llm: the expected page was in the context (at rank 2) but the answer misses points or says something it should not

**Automatic:** fail (answer wrong, cited expected page yes, 1 cited pages)

**Expected points:**
- [ ] This is collusion

**Expected source:** Academic Integrity Regulations p6

**Answer:**

> No. The Academic Integrity Regulations prohibit communicating with anyone about the content of an assessment, including another student, and also prohibit copying or attempting to copy from a fellow student [1]. Writing assignments together and submitting them separately would fall under these prohibited actions.

**Citations:** [1] Academic Integrity Regulations p6

**Your verdict:** 

## T1 (table): Under undergraduate percentage marking, what does a mark of 78% become after a late submission penalty?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] 65%

**Expected source:** General Regulations for Assessment & Award p8

**Answer:**

> Under GR 2.3.6 for undergraduate work assessed using percentages, a mark of 78% falls in the “74–86” band, which is reduced to 65% [1]. The same regulation continues on page 9, confirming Saturdays and Sundays count as days and that if the third day falls on a weekend the deadline moves to 10.00 a.m. on Monday [2].

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9

**Your verdict:** 

## T2 (table): What happens to a B+ grade if undergraduate work is handed in one day late?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] C+

**Expected source:** General Regulations for Assessment & Award p8

**Answer:**

> Under GR 2.3.6, for undergraduate work assessed using letter grades, work submitted up to three days late without an agreed extension receives a penalty of one full grade, and zero (non-submission) thereafter; the examples given are A- becoming B- and C+ becoming D+ [1]. One day late falls within the three-day window, so the one-full-grade penalty applies rather than non-submission. Applying the same one-letter-band drop while keeping the sign (as in the examples), a B+ becomes C+ [1]. Related conditions in the same regulation: Saturdays and Sundays count as days; if the third day falls on a weekend, the student has until 10.00 a.m. on Monday to hand in without further penalty; and if the late penalty results in a Fail mark, the work is treated under the standard failed-work procedures [2].

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9

**Your verdict:** 

## T8 (table): How much is a postgraduate assignment penalised if it is handed in late?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] 10 percentage points
- [x] Within three days, zero after

**Expected source:** General Regulations for Assessment & Award p9

**Answer:**

> For general postgraduate assessment, work submitted up to three days late without an agreed extension receives a penalty of 10 percentage points (for example, a mark of 62% becomes 52%); after three days it is recorded as zero (non-submission). Saturdays and Sundays count as days, but if the third day falls on a weekend the student has until 10.00 a.m. on Monday to hand in without further penalty. If the penalty results in a Fail mark, the assessment is treated under the standard procedures for failed work.[1]
>
> For Medical Degree programmes specifically, work submitted up to three days late without an agreed extension receives a deduction of one grade and one ranking point.[2]
>
> The context does not state a single universal late penalty covering every type of postgraduate assignment; it gives the 10-percentage-point rule for general postgraduate assessment and the one-grade/one-ranking-point rule for Medical Degree coursework.

**Citations:** [1] General Regulations for Assessment & Award p9; [2] Medical Degree Assessment Regulations p5

**Your verdict:** 

## M1 (multi): What is the late submission penalty?

**Automatic:** pass (answer correct, cited expected page yes, 4 cited pages)

**Expected points:**
- [x] UG: one full grade or the percentage table
- [x] PG: 10 percentage points
- [x] Within three days
- [x] Zero after three days

**Expected source:** General Regulations for Assessment & Award p8; General Regulations for Assessment & Award p9

**Answer:**

> The late submission penalty varies by programme and assessment type:
>
> - **Undergraduate coursework (General Regulations GR 2.3.6):** Work submitted up to three days late without an agreed extension receives a penalty of one full grade for letter-graded work, and zero (non-submission) thereafter [1]. For example, A- becomes B- and C+ becomes D+ [1]. A D grade (D+/D/D-) is reduced to F1, and F1 becomes F2, F2 becomes F3, and F3 becomes F4 [1]. For percentage-marked undergraduate work, marks between 50% and 69% are reduced by ten percentage points (e.g., 62% becomes 52%) [1]. Other marks are reduced according to the table: 87–100 → 68; 74–86 → 65; 70–73 → 62; 40–49 → 31; 31–39 → 18; 18–30 → 9; 0–17 → 0 [1].
>
> - **Postgraduate assessment (General Regulations GR 2.3.7):** Work submitted up to three days late without an agreed extension receives a penalty of 10 percentage points (e.g., 62% becomes 52%) and zero (non-submission) thereafter [2]. Saturdays and Sundays count as days; if the third day falls on a Saturday or Sunday, students have until 10.00 a.m. on Monday [2]. If the penalty results in a Fail mark, the assessment is treated under the standard procedures for failed work [2].
>
> - **Medical Degree coursework (MD 3.1):** Work submitted up to three days late without an agreed extension receives a deduction of one grade and one ranking point [3]. Where the penalty would take the mark below the grade of ‘pass’, the penalised mark is recorded as ‘pass’ [3].
>
> - **Remote examination papers (postgraduate):** Without ‘good cause’, late or non-submission by the deadline results in a mark of F4 (0% for PG students) [2]. Where good cause is established, the F4 is set aside and the paper is marked on merit, or a further assessment is allowed [4].
>
> Departments may also set their own penalties for work given a set number of marks (e.g., out of 30) if the system is consistent, faculty-approved, and students are informed in advance [2], and may shorten the three-day period for early-release components [2].

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9; [3] Medical Degree Assessment Regulations p5; [4] General Regulations for Assessment & Award p10

**Your verdict:** 

## M2 (multi): What do I need to pass first year, and can a failed module be compensated?

**Likely cause:** llm: the expected page was in the context (at rank 7) but the answer misses points or says something it should not

**Automatic:** fail (answer partly, cited expected page yes, 3 cited pages)

**Expected points:**
- [ ] Overall 9.0 and 9.0 in each module
- [x] Up to 20 credits compensated after resits
- [x] Failed score at least 7.0

**Expected source:** Undergraduate Assessment Regulations p7; Undergraduate Assessment Regulations p8

**Answer:**

> To progress from first year to the second year, you must pass all subjects with the required aggregation score after taking any required resits [1]. If you initially fail one or more subjects in your first year, you will be offered an opportunity to resit the failed subjects [2].
>
> A failed first-year module can be compensated only in limited circumstances: failure of up to 20 credits may be compensated where the aggregation score is at least 7.0 in the failed module(s); failures below 7.0 cannot normally be compensated [1]. Compensation is not considered until after reassessment [3].

**Citations:** [1] Undergraduate Assessment Regulations p8; [2] Undergraduate Assessment Regulations p7; [3] Undergraduate Assessment Regulations p13

**Your verdict:** 

## V1 (version): How many credits can be compensated on a taught Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Up to 30 credits (2026-27)

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p7

**Answer:**

> A taught Masters degree is a Level 7 postgraduate taught award [1]. Under the Postgraduate Taught Assessment Regulations 2026-27, the compensation limit for a Level 7 PG Masters programme is up to 30 credits [2]. Compensation may only be applied where the module is not designated as non-compensable, the student attempted all assessment elements, and the result after any required resits is a marginal fail of 40.0%–49.9% for Level 7 modules [2].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p3; [2] Postgraduate Taught Assessment Regulations 2026-27 p7

**Your verdict:** 

## N1 (partial): How many days of extension can I get on my coursework?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Points to the published extension guidelines or department procedure
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p8; General Regulations for Assessment & Award p17

**Answer:**

> The context does not specify a fixed number of days for a coursework extension. It states that clear guidelines will be provided for applying for deadline extensions and what generally constitutes fair and reasonable cause [1]. For work handed in late *without* an agreed extension, the regulations set a three‑day window: undergraduate letter‑graded work receives a one‑full‑grade penalty up to three days late and zero (non‑submission) thereafter [2]; postgraduate work receives a 10‑percentage‑point penalty up to three days late and zero thereafter [2]; and medical work submitted more than three days late without an agreed extension is not marked [3]. The length of any agreed extension itself is not given in the provided context.

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9; [3] Medical Degree Assessment Regulations p6

**Your verdict:** 

## N2 (partial): What is the late penalty for an assignment that is marked out of 30?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Departments set their own penalties
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p9

**Answer:**

> For work given a set number of marks (e.g., out of 30), the regulations do not set a fixed penalty. Under GR 2.3.9, departments determine their own penalties to be applied to the grade/percentage mark, provided that: (a) the system is consistent with and informed by the principles underpinning the late coursework regulation; (b) it is agreed by faculty committees as part of individual module approval; and (c) students are informed in advance in the module or programme-specific information [1]. The context gives no specific penalty figure or mark reduction for an assignment marked out of 30; that is left to the department under those conditions. (The fixed late‑penalty tables in GR 2.3.6 — one full grade then zero for letter‑graded undergraduate work, or a ten‑point reduction/table for percentage‑marked undergraduate work — apply to letter‑grade and percentage assessment, not to set‑mark work [2].)

**Citations:** [1] General Regulations for Assessment & Award p9; [2] General Regulations for Assessment & Award p8

**Your verdict:** 

## N3 (partial): How long does a department have to return my marked dissertation?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Dissertations are outside the four-week rule
- [x] The department states the expected time
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p16

**Answer:**

> The context does not give a specific time limit for a department to return a marked dissertation.  
>
> - GR 2.5.1 requires full feedback (including a mark or grade) on coursework to be available within no more than four weeks, excluding University closure periods, for all undergraduate and taught postgraduate work [1].  
> - GR 2.5.2 explicitly states that dissertations and extended projects are **not** subject to this four-week requirement because they are longer and more complex; instead, the expected time must be explicitly stated by the department in its published information for students at the start of the academic year [1].  
> - Separately, GR 5.3.7 requires that examination scripts and other assessed work not returned to the student be retained by the department for three years (36 months) after the mark has been confirmed [2], but this is a retention rule, not a return deadline.  
>
> Therefore, no exact deadline is provided for dissertations; the department must publish its own expected timeframe [1].

**Citations:** [1] General Regulations for Assessment & Award p16; [2] General Regulations for Assessment & Award p29

**Your verdict:** 
