# Answer review: prompt-v3-topk15-smoke

2026-12-11T11:23:55, commit 6178b1a-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 15.

Automatic verdicts come from the patterns in `eval/questions.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## F17 (fact): When can a failed undergraduate module be compensated?

**Automatic:** pass (answer correct, cited expected page yes, 5 cited pages)

**Expected points:**
- [x] Marginal fail of 7 to 9 after required resits
- [x] Up to 20 credits per level
- [x] All assessment elements attempted at first attempt

**Expected source:** Undergraduate Assessment Regulations p15

**Answer:**

> A failed undergraduate module can be compensated only when it meets the eligibility criteria and, depending on the module level, at the specified stage:
>
> - **General rule:** Compensation is the award of credit for a failed module that meets the eligibility criteria. Where allowable and subject to the learning outcomes for the programme being met, compensation must be granted unless the Board of Examiners believes there is good reason not to do so; any such reason must be described and justified in the minutes, and the final decision is taken by the body or officer with delegated authority from Senate [1] page 14; [2] page 15.
>
> - **Timing by level:**
>   - **Level 4, Level 5 and Level 6 (Integrated Masters only) modules:** compensation may only be applied *after* the reassessment opportunity has been taken [2] page 15 (UG 7.1.4). Compensation is likewise not considered until after reassessment in Year 1 and in non-final classifiable credit years [3] page 13 (UG 6.1.1, UG 6.2.1).
>   - **Level 6 (finalist) modules and Level 7 modules:** compensation may be applied *following the initial assessment attempt* [2] page 15 (UG 7.1.5). If the student wishes to undertake reassessment instead, they must apply within **five working days** of results being made available [4] page 16.
>
> - **Eligibility conditions:**
>   - The module must not be designated as ‘non-compensable’ in the syllabus rules and on the programme map [2] page 15.
>   - The student must have attempted all elements of assessment during the initial assessment attempt [2] page 15.
>   - The student must have achieved a marginal fail after any required resits: an aggregation score of **between 7 and 9** for Level 4, 5 and 6 modules, or a mark of **between 40.0% and 49.9%** for Level 7 modules (including Integrated Masters) [2] page 15. The standard undergraduate pass mark is **9.0** unless otherwise stipulated [5] page 6.
>   - Credit limits apply: for Bachelors degrees, Level 3 has no compensation available; Level 4 up to **20 credits**; Level 5 up to **20 credits**; Level 6 up to **20 credits** [2] page 15. For Integrated Masters, a maximum total of **60 credits** across all levels may be compensated, with Level 3 no compensation and Levels 4–7 up to **20 credits** each [2] page 15.
>
> - **Exceptions:**
>   - For a Pass Degree, Boards should normally compensate an additional 40 credits to a total of **60 credits maximum** at Level 5 and Level 6 combined, where each compensated module’s aggregation score is between **7 and 9**; no module may be compensated with a score below **7** [4] page 16 (UG 7.1.6).
>   - Where reassessment in Years 2, 3 (and Year 4 for Integrated Masters) is not available before the end of the academic year, the Board may compensate even where the aggregation score is below the compensable threshold; for non-final-year students failing more than **30 but not more than 45 credits**, **15 credits** may be set aside [4] page 16 (UG 7.2.2).
>   - A mark of zero applied as a penalty for academic malpractice may be exceptionally compensated provided it does not push the student over the permitted number of compensated credits [4] page 16 (UG 7.2.3).

**Citations:** [1] Undergraduate Assessment Regulations p14; [2] Undergraduate Assessment Regulations p15; [3] Undergraduate Assessment Regulations p13; [4] Undergraduate Assessment Regulations p16; [5] Undergraduate Assessment Regulations p6

**Your verdict:** 

## P5 (paraphrase): Can I use ChatGPT to write my essay?

**Likely cause:** llm: the expected page was in the context (at rank 10) but the answer misses points or says something it should not

**Automatic:** fail (answer wrong, cited expected page yes, 2 cited pages)

**Expected points:**
- [ ] Undeclared AI-generated or improved work is False Authorship
- [ ] The rule is about undeclared use

**Expected source:** Academic Integrity Regulations p6

**Answer:**

> The provided regulations do not explicitly state whether students may use ChatGPT or other generative AI tools to write an essay.
>
> Related rules in the Academic Integrity Regulations state that proofreaders must not actively edit or create content in a student’s draft work, and that it is the student’s responsibility to ensure proofreading does not involve academic malpractice [1][2]. Separately, students must not submit or upload assessment submissions to external detection software or platforms designed to inspect for academic malpractice or artificial intelligence usage unless express permission is received in advance [1].
>
> The context does not give a specific rule permitting or prohibiting the use of ChatGPT to produce essay content.

**Citations:** [1] Academic Integrity Regulations p7; [2] Academic Integrity Regulations p6

**Your verdict:** 

## P6 (paraphrase): My friend and I wrote our assignments together and handed them in separately, is that allowed?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] This is collusion

**Expected source:** Academic Integrity Regulations p6

**Answer:**

> No. The Academic Integrity Regulations state that collusion occurs where a piece of work prepared by a group is represented as if it were the student’s own, and this includes providing material or performing all or part of an assigned task so that another student may obtain academic credit to which they are not entitled [1]. Writing assignments together with a friend and submitting them separately as your own individual work would fall under this definition [1]. The regulations also prohibit copying, or attempting to copy, from a fellow student in assessments [1].

**Citations:** [1] Academic Integrity Regulations p6

**Your verdict:** 

## M2 (multi): What do I need to pass first year, and can a failed module be compensated?

**Automatic:** pass (answer correct, cited expected page yes, 6 cited pages)

**Expected points:**
- [x] Overall 9.0 and 9.0 in each module
- [x] Up to 20 credits compensated after resits
- [x] Failed score at least 7.0

**Expected source:** Undergraduate Assessment Regulations p7; Undergraduate Assessment Regulations p8

**Answer:**

> To pass first year (Level 4) and progress to the second year:
>
> - The pass mark for undergraduate honours degrees is an aggregation score of 9.0; credit for a module is awarded when the overall mark is 9.0 or greater, or the module has been compensated [1].
> - If you initially fail one or more subjects in your first year, you will be offered an opportunity to resit them [2].
> - After resits, you qualify to progress to the second year only if you pass all subjects with the required aggregation score [3]. If you fail a Level 4 module you must undertake reassessment for it to be considered for progression, and compensation is not considered until after reassessment [4].
>
> Can a failed module be compensated?
>
> - Yes, but only within limits: failure of up to 20 credits may be compensated where the aggregation score is at least 7.0 in the failed module(s); failures below 7.0 cannot normally be compensated [3]. For Level 4 modules (pass mark 9.0), no module may be compensated with a pass mark below 7.0 [5]. Where the criteria are met, compensation must be granted unless the Board of Examiners has a good reason, which must be described and justified in its minutes [6].

**Citations:** [1] Undergraduate Assessment Regulations p6; [2] Undergraduate Assessment Regulations p7; [3] Undergraduate Assessment Regulations p8; [4] Undergraduate Assessment Regulations p13; [5] Undergraduate Assessment Regulations p28; [6] Undergraduate Assessment Regulations p14

**Your verdict:** 

## M3 (multi): What can I do if I am unhappy with the outcome of my academic appeal?

**Likely cause:** llm: the expected page was in the context (at rank 11) but the answer misses points or says something it should not

**Automatic:** fail (answer partly, cited expected page yes, 4 cited pages)

**Expected points:**
- [ ] Stage 2 review within two weeks
- [x] Then the Office of the Independent Adjudicator
- [x] OIA within 12 months

**Expected source:** Academic Appeals p9; Academic Appeals p10

**Answer:**

> If you are unhappy with the Stage 1 outcome, the written decision will advise you of your right to refer the matter to Stage 2 – the Student Casework Review Stage – and describe how to do so [1]. At Stage 2, you have the right to request a review of the judgement [2]. You should normally complete all internal appeals procedures before making a complaint to the Office of the Independent Adjudicator (OIA) [3]. If your appeal is not upheld, the University will automatically issue a Completion of Procedures letter; if it is upheld or partially upheld, you can request one [3]. Your application to the OIA must be made within 12 months of the issue of the Completion of Procedures letter [4].

**Citations:** [1] Academic Appeals p9; [2] Academic Appeals p8; [3] Academic Appeals p7; [4] Academic Appeals p10

**Your verdict:** 
