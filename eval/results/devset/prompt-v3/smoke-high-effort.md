# Answer review: prompt-v3-high-smoke

2026-12-11T11:20:41, commit 6178b1a-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 12.

Automatic verdicts come from the patterns in `eval/questions.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## P6 (paraphrase): My friend and I wrote our assignments together and handed them in separately, is that allowed?

**Likely cause:** llm: the expected page was in the context (at rank 2) but the answer misses points or says something it should not

**Automatic:** fail (answer wrong, cited expected page yes, 2 cited pages)

**Expected points:**
- [ ] This is collusion

**Expected source:** Academic Integrity Regulations p6

**Answer:**

> The context does not give a specific rule on whether students may write assignments together and submit them separately. It does state that, for examinations or tests, students must not communicate with anyone about the assessment content, including another student, and must not copy or attempt to copy from a fellow student [1]. Separately, the Study Regulations note that academic support includes information on academic expectations such as plagiarism [2], but they do not set out rules for joint work on assignments. Therefore, the provided context does not state whether this is allowed.

**Citations:** [1] Academic Integrity Regulations p6; [2] Study Regulations p11

**Your verdict:** 

## T1 (table): Under undergraduate percentage marking, what does a mark of 78% become after a late submission penalty?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] 65%

**Expected source:** General Regulations for Assessment & Award p8

**Answer:**

> Under GR 2.3.6 for undergraduate work assessed using percentages, marks are reduced according to the table: original mark 74–86 becomes 65 after the penalty. A mark of 78% falls in the 74–86 band, so it becomes 65%. [1]

**Citations:** [1] General Regulations for Assessment & Award p8

**Your verdict:** 

## T2 (table): What happens to a B+ grade if undergraduate work is handed in one day late?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] C+

**Expected source:** General Regulations for Assessment & Award p8

**Answer:**

> For undergraduate work assessed using letter grades, work handed in one day late (i.e., within the three‑day window and with no agreed extension) receives a penalty of one full grade; after three days it is recorded as zero/non‑submission. The regulation’s examples are A− → B− and C+ → D+, i.e. the same “+/−” is kept and the base letter moves down one step, so a B+ becomes C+. [1] Saturdays and Sundays count as days in the late‑submission regulation (with the third‑day Monday 10.00 a.m. fallback), so “one day late” is counted as a calendar day. [2]
>
> Answer: B+ is reduced by one full grade to C+. [1]

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9

**Your verdict:** 

## T8 (table): How much is a postgraduate assignment penalised if it is handed in late?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] 10 percentage points
- [x] Within three days, zero after

**Expected source:** General Regulations for Assessment & Award p9

**Answer:**

> For postgraduate assessment generally, work submitted up to three days late without an agreed extension receives a penalty of **10 percentage points** (for example, a mark of 62% becomes 52%), and **zero (non-submission) thereafter** [1]. Saturdays and Sundays are included as days; however, where the third day falls on a Saturday or Sunday, students have until **10.00 a.m. on Monday** to hand in without receiving further penalty [1]. Where the application of a late submission penalty results in a Fail mark, the assessment is treated according to the standard procedures for failed work [1].
>
> For Medical Degree programmes specifically, the penalty differs: work submitted up to three days late without an agreed extension receives a deduction of **one grade and one ranking point** [2].

**Citations:** [1] General Regulations for Assessment & Award p9; [2] Medical Degree Assessment Regulations p5

**Your verdict:** 

## M1 (multi): What is the late submission penalty?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] UG: one full grade or the percentage table
- [x] PG: 10 percentage points
- [x] Within three days
- [x] Zero after three days

**Expected source:** General Regulations for Assessment & Award p8; General Regulations for Assessment & Award p9

**Answer:**

> The late submission penalty depends on the programme and type of assessment:
>
> **Postgraduate assessment (General Regulations)**  
> Work submitted up to three days late without an agreed extension receives a penalty of 10 percentage points (for example, 62% becomes 52%) and zero (non-submission) thereafter. Saturdays and Sundays count as days; if the third day falls on a Saturday or Sunday, students have until 10.00 a.m. on Monday to hand in without further penalty. If the penalty results in a Fail mark, the assessment is treated under the standard procedures for failed work. [1]
>
> **Undergraduate work assessed using letter grades (General Regulations)**  
> Work submitted up to three days late without an agreed extension receives a penalty of one full grade and zero thereafter. For example, A- becomes B- and C+ becomes D+. Work marked D+/D/D- is reduced to F1 where a late penalty is imposed; F1 becomes F2, F2 becomes F3, and F3 becomes F4. [2]
>
> **Undergraduate work assessed using percentages (General Regulations)**  
> Marks between 50% and 69% are reduced by ten percentage points (for example, 62% becomes 52%). Other marks are reduced according to this table:  
> - 87–100 → 68  
> - 74–86 → 65  
> - 70–73 → 62  
> - 40–49 → 31  
> - 31–39 → 18  
> - 18–30 → 9  
> - 0–17 → 0  
> [2]
>
> **Medical Degree**  
> Work submitted up to three days late without an agreed extension receives a deduction of one grade and one ranking point. [3]
>
> **Remote examination papers**  
> Where a student, without ‘good cause’, submits after the deadline, or does not submit by the deadline (save where previously agreed with the department), the mark is recorded as F4 (0% for PG students). [1]
>
> **Department-set penalties**  
> For work given a set number of marks (e.g., out of 30), departments may determine their own penalties provided the system is consistent, agreed by faculty committees, and students are informed in advance. [1] Departments may also shorten the three-day period for early-release assessments if the date and time of answer release is specified in advance. [1]

**Citations:** [1] General Regulations for Assessment & Award p9; [2] General Regulations for Assessment & Award p8; [3] Medical Degree Assessment Regulations p5

**Your verdict:** 

## M2 (multi): What do I need to pass first year, and can a failed module be compensated?

**Likely cause:** llm: the expected page was in the context (at rank 7) but the answer misses points or says something it should not

**Automatic:** fail (answer partly, cited expected page yes, 4 cited pages)

**Expected points:**
- [ ] Overall 9.0 and 9.0 in each module
- [x] Up to 20 credits compensated after resits
- [x] Failed score at least 7.0

**Expected source:** Undergraduate Assessment Regulations p7; Undergraduate Assessment Regulations p8

**Answer:**

> To progress from first year (Level 4) to the second year, a student who initially fails one or more subjects is offered a resit opportunity [1]. After taking resits as required, the student must pass all subjects with the required aggregation score to qualify for progression [2]. If a Level 4 module is failed, the student must undertake reassessment for that module to be considered for progression to the classifiable years [3].
>
> A failed module can be compensated, but compensation is not considered until after reassessment [3]. Under the first-year rules, failure of up to 20 credits may be compensated where the aggregation score is at least 7.0 in the failed module(s); failures below 7.0 cannot normally be compensated [2]. Compensation is granted only if the module meets the compensation eligibility criteria and the programme learning outcomes are met, unless the Board of Examiners has a good reason not to compensate, which must be recorded and justified [4].

**Citations:** [1] Undergraduate Assessment Regulations p7; [2] Undergraduate Assessment Regulations p8; [3] Undergraduate Assessment Regulations p13; [4] Undergraduate Assessment Regulations p14

**Your verdict:** 

## V1 (version): How many credits can be compensated on a taught Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Up to 30 credits (2026-27)

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p7

**Answer:**

> Up to 30 credits can be compensated on a taught Masters degree [1]. The Postgraduate Taught Assessment Regulations 2026-27 state that for a Level 7 PG Masters programme the maximum compensation is up to 30 credits [1]. A taught Masters degree normally requires at least 180 credits in total [2][3]. Compensation is only applied where the module is not designated non-compensable, the student attempted all assessment elements initially, and the mark after any required resits is a marginal fail between 40.0% and 49.9% for Level 7 modules [1].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p7; [2] Postgraduate Taught Assessment Regulations 2026-27 p4; [3] Postgraduate Taught Assessment Regulations 2026-27 p3

**Your verdict:** 

## N1 (partial): How many days of extension can I get on my coursework?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Points to the published extension guidelines or department procedure
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p8; General Regulations for Assessment & Award p17

**Answer:**

> The context does not state a fixed number of days for an agreed coursework extension. It says departments will provide clear guidelines on how to apply for deadline extensions and what generally counts as fair and reasonable cause [1].  
>
> The regulations do mention a three‑day window for late work submitted *without* an agreed extension: undergraduate work handed in up to three days late may receive a grade penalty and then zero [1], and postgraduate work handed in up to three days late may receive a 10‑percentage‑point penalty and then zero [2]. That three‑day period is a late‑submission rule, not an entitlement to a specific extension length.

**Citations:** [1] General Regulations for Assessment & Award p8; [2] General Regulations for Assessment & Award p9

**Your verdict:** 

## N2 (partial): What is the late penalty for an assignment that is marked out of 30?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Departments set their own penalties
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p9

**Answer:**

> For work given a set number of marks (e.g. out of 30), the regulations do not set a fixed late penalty. Instead, departments determine their own penalties to be applied to the grade/percentage mark, provided that: (a) the system is consistent and informed by the principles underpinning the late coursework regulation; (b) it is agreed by faculty committees as part of individual module approval; and (c) students are informed in advance in the module or programme-specific information. [1]
>
> The context does not give a specific penalty figure or mark reduction for an assignment marked out of 30; it leaves the penalty to be set by the department under those conditions. [1]

**Citations:** [1] General Regulations for Assessment & Award p9

**Your verdict:** 

## N3 (partial): How long does a department have to return my marked dissertation?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Dissertations are outside the four-week rule
- [x] The department states the expected time
- [x] Says MARP does not give the exact detail

**Expected source:** General Regulations for Assessment & Award p16

**Answer:**

> The General Regulations set a four‑week limit (excluding University closure periods) for returning marked coursework for undergraduate and taught postgraduate work, but explicitly state that dissertations and extended projects are **not** subject to this requirement [1]. Instead, the department must state the expected time taken in its published information for students at the start of the academic year [1]. The provided context does not give a specific time limit for returning a marked dissertation.

**Citations:** [1] General Regulations for Assessment & Award p16

**Your verdict:** 
