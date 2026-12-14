# Answer review: holdout-pr88-chat-a

2026-12-10T05:34:55, commit 29c595c-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 8.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## H1 (fact): What is the maximum period of registration for a part-time MPhil?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] 60 months (five years)

**Expected source:** Postgraduate Research Regulations p16

**Answer:**

> The maximum period of registration for a part-time MPhil is 60 months [1].

**Citations:** [1] Postgraduate Research Regulations p16

**Your verdict:** 

## H2 (paraphrase): If the exceptional circumstances committee turns me down on my Masters, can the exam board overrule it?

**Likely cause:** retrieval: the expected page was at rank 10, and chat only gives the LLM the top 8; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json

**Automatic:** fail (answer correct, cited expected page no, 3 cited pages)

**Expected points:**
- [x] No: exam boards cannot reconsider or change the committee's decisions

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p11

**Answer:**

> No. PT 9.4 states that examination boards cannot, of themselves, reconsider or change decisions of the Exceptional Circumstances Committees; they may challenge such decisions only by referring them to the Committee of Senate via CARB [1]. ECC decisions are received by the exam board and are subject to confirmation by examining bodies [2][3], but the board itself cannot overrule the ECC directly.

**Citations:** [1] Postgraduate Taught Assessment Regulations 2025-26 p11; [2] Postgraduate Taught Assessment Regulations 2025-26 p8; [3] General Regulations for Assessment & Award p17

**Your verdict:** 

## H3 (fact): Can a research student appeal against the academic judgement of the examiners?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No right of appeal against the examiners' academic judgement

**Expected source:** Postgraduate Research Regulations p53; Academic Appeals p3

**Answer:**

> No. A student has no right of appeal against the academic judgement of the examiners [1]. Academic judgement stands outside the appeals procedures and cannot be subject to appeal [2]. However, a student may appeal against the outcome of the examination under the Academic Appeals procedures [1][2].

**Citations:** [1] Postgraduate Research Regulations p53; [2] Academic Appeals p3

**Your verdict:** 

## H4 (paraphrase): Will I be able to get the recording of my PhD confirmation panel?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Only in case of an appeal

**Expected source:** Postgraduate Research Regulations p9

**Answer:**

> According to the regulations, recordings of PhD confirmation panels are only available to students in case of appeal [1]. The context does not provide any other circumstances under which a recording would be released.

**Citations:** [1] Postgraduate Research Regulations p9

**Your verdict:** 

## H5 (fact): Where can Physics students find the grouped module options for condonation?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] On the ASK Portal

**Expected source:** Undergraduate Assessment Regulations p34

**Answer:**

> Physics students can find the grouped module options for condonation on the ASK Portal for Physics students [1].

**Citations:** [1] Undergraduate Assessment Regulations p34

**Your verdict:** 

## H6 (paraphrase): I want to do my undergrad degree part-time, do I apply through UCAS?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] No: part-time applications go direct to the Admissions Office

**Expected source:** Admissions p4

**Answer:**

> No. Applications for part-time undergraduate study are made direct to the Admissions Office, not through UCAS [1].

**Citations:** [1] Admissions p4

**Your verdict:** 

## H7 (fact): When can a student on an integrated PhD programme be confirmed as a PhD candidate?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Normally after at least 24 months

**Expected source:** Postgraduate Research Regulations p37

**Answer:**

> Normally after a minimum of twenty-four months from first registration, provided the candidate submits written work of an appropriate standard and satisfies a departmental exam board that they are academically capable of successfully completing a thesis [1].

**Citations:** [1] Postgraduate Research Regulations p37

**Your verdict:** 

## H8 (paraphrase): Where are all the rules about studying and assessment actually written down?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 8; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json

**Automatic:** fail (answer correct, cited expected page no, 5 cited pages)

**Expected points:**
- [x] In MARP (the Manual of Academic Regulations and Procedures) and its regulations

**Expected source:** Management of Standards and Quality p6; Introduction to MARP p3

**Answer:**

> The context does not identify a single document containing all the rules. Instead, it indicates that assessment and study rules are spread across several regulations, chapters, and appendices:
>
> - **General Regulations for Assessment & Award** — contains definitions, principles, conditions, and examination board sections [1][2].
> - **Chapter on Academic Appeals** — referenced for appeal procedures [3].
> - **Chapter on External Examiner Procedures (Taught Programmes)** — referenced for external examiner details [3].
> - **Appendix 4 of the Undergraduate Assessment Regulations** — referenced for translation of marks from exchange programmes [3].
> - **Appendix 3 of the Postgraduate Research Regulations** — referenced regarding thesis or alternative body of work for PhDs [1].
> - **Course Design, Development and Approval chapter of MARP** — referenced for procedures on revising programmes and modules [4].
> - **Education Framework** — summarises values upholding learning, teaching, and assessment [4].
>
> The context also states that the ultimate authority for regulating assessment practice rests with the Senate, which may delegate operational authority [5][1][1].

**Citations:** [1] General Regulations for Assessment & Award p3; [2] Postgraduate Taught Assessment Regulations 2025-26 p10; [3] General Regulations for Assessment & Award p13; [4] General Regulations for Assessment & Award p4; [5] General Regulations for Assessment & Award p7

**Your verdict:** 

## H9 (fact): Within what time must external examiners submit their annual reports?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Within four weeks of the final exam board

**Expected source:** External Examiner Procedures for Taught Programmes p15

**Answer:**

> External examiners are asked to submit their annual reports within four weeks of the final examination board meeting [1][2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p15; [2] External Examiner Procedures for Taught Programmes p14

**Your verdict:** 

## H10 (paraphrase): Who looks at the external examiner reports for the regional partner colleges?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] They go to the Regional Partnerships Teaching Committee (RPTC)

**Expected source:** External Examiner Procedures for Taught Programmes p17

**Answer:**

> For Regional Teaching Partnership (RTP) provision, external examiner reports are reviewed by the Associate Colleges as part of their Annual Programme Review (APR), and a review is also undertaken by a senior member of the central quality unit at the colleges [1]. A summary of resulting issues and actions is incorporated into the college Annual Programme Review Overview report presented to the Regional Partnerships Teaching Committee (RPTC), and AQSC undertakes separate analyses (one for each partner) and submits a briefing on general issues and themes to RPTC [1]. Additionally, AQSC circulates copies to the equivalent academic heads and quality officers within the partner institution, to the body or officer with delegated authority from Senate, and to the head of the associated department at Lancaster [2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p17; [2] External Examiner Procedures for Taught Programmes p15

**Your verdict:** 

## H11 (fact): At what stage must the risk of a proposed collaborative partnership be evaluated?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] During the initial evaluation

**Expected source:** Collaborative Teaching Partnerships p13

**Answer:**

> The risk of a proposed collaborative partnership must be evaluated during the initial evaluation (the preliminary stages of consideration) [1][2]. CP 4.2.1 requires that, in the preliminary stages, an evaluation be conducted to establish whether the partnership presents a significant risk to the University [1]. CP 4.1.3 states that an evaluation of the level of risk inherent in any proposed partnership must be made during this initial evaluation, as it determines the appropriate process [2].

**Citations:** [1] Collaborative Teaching Partnerships p14; [2] Collaborative Teaching Partnerships p13

**Your verdict:** 

## H12 (paraphrase): Do I actually have to turn up to teaching and placements on the medicine course?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Yes: attendance is mandatory

**Expected source:** Medical Degree Assessment Regulations p3

**Answer:**

> Yes. Attendance and engagement in scheduled teaching, clinical placements and other prescribed course activities are mandatory requirements of the MBChB programme [1]. Students must satisfy the published attendance, engagement and professional requirements for the relevant year of study, as determined through the Medical School’s approved monitoring processes [1]. Where a student does not satisfy these requirements and no approved exceptional circumstances or authorised absence applies, the Examination Board may determine that the progression requirements for the relevant year have not been met [1]. This remains the position under the 2026/27 regulations, which retain attendance and engagement as mandatory requirements [2].

**Citations:** [1] Medical Degree Assessment Regulations p3; [2] Medical Degree Assessment Regulations p23

**Your verdict:** 

## H13 (fact): What must the University establish about a proposed partner's legal powers?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] That the partner has the legal powers to do what it undertakes to do

**Expected source:** Collaborative Teaching Partnerships p15

**Answer:**

> The University must establish that the proposed partner has the legal powers to do what it undertakes to do under the partnership agreement [1]. It must also establish that the University itself has the legal powers to carry out what it undertakes to do [1]. For partnerships delivering programmes leading to awards by more than one degree awarding body, every effort must be made to ascertain at the outset that the intended partner(s) has/have the legal and regulatory capacity to grant degree awards alongside any degree(s) awarded by Lancaster [1].

**Citations:** [1] Collaborative Teaching Partnerships p15

**Your verdict:** 

## H14 (paraphrase): What makes something count as an exam rather than coursework?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] It is timed and controlled (invigilated)

**Expected source:** General Regulations for Assessment & Award p7

**Answer:**

> According to the regulations, an assessment counts as an examination (rather than coursework) if it is invigilated or proctored, and examinees undertake the assessment independently and in silence—or working with other students in a specified manner, such as in pairs for laboratory-based examinations [1]. External aids are prohibited unless specifically exempted (for example, calculators or reference texts) or allowed as pre-approved reasonable adjustments (for example, disability-related arrangements or dual language dictionaries) [1]. Examinations may take place in-person or online [1]. A “class test” is not a separate formal category from an examination provided it conforms to that definition [1]. By contrast, coursework (including dissertations and theses) is submitted work for which students must declare that it is their own and has not been submitted in substantially the same form elsewhere [1].

**Citations:** [1] General Regulations for Assessment & Award p7

**Your verdict:** 

## H15 (fact): What are the criteria for progression from Year 3 to Year 4 on an Integrated Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A 2(i) standard, or Year 2 average 12.0 and Year 3 average 15.0 (from 2021-22)

**Expected source:** Undergraduate Assessment Regulations p10; Undergraduate Assessment Regulations p11

**Answer:**

> For students who entered an Integrated Masters programme from 2021-22 onwards, progression from Year 3 to Year 4 is governed by UG 4.3.9–4.3.11 [1]:
>
> - **Main Progression Rule (UG 4.3.9):** Students must achieve a Year 2 average of 12.0 or above and a Year 3 average of 15.0 or above [1].
> - **Alternative Progression Rule (UG 4.3.10):** If a student fails to progress under the Main Rule, they may still progress to Year 4 if they achieve a 2(i) overall in the classifiable components of their degree, or if they meet the borderline criteria for a 2(i) as set out in UG 5.6(a) [1].
> - **UG 4.3.11:** Any student who does not meet the requirement for progression from Year 3 to Year 4, or who does not wish to continue to Year 4, will be considered for classification for a Bachelors Honours degree [1].
>
> For students who entered prior to academic year 2021-22, the rules in UG 4.3.5–4.3.8 apply [2]:
>
> - **UG 4.3.6:** Progression from Year 3 to Year 4 should be automatic for students meeting the criteria, at the first sitting, for a 2(i) Bachelors Honours degree [2].
> - **UG 4.3.7:** For students who have not met the standard criteria for a 2(i) Bachelors Honours degree, progression is permitted provided they have met other criteria defined under programme-specific regulations that have been previously approved and published [2].
> - **UG 4.3.8:** Any student who does not meet the requirement for progression from Year 3 to Year 4, or who does not wish to continue to Year 4, will be considered for classification for a Bachelors Honours degree [2].
>
> For Integrated Masters programmes with a Study Abroad year, UG 4.3.13 states that students are subject to the higher Study Abroad progression requirement (UG 4.3.12), which takes precedence over the IM progression rules in UG 4.3.9–4.3.10 [1].

**Citations:** [1] Undergraduate Assessment Regulations p11; [2] Undergraduate Assessment Regulations p10

**Your verdict:** 

## H16 (paraphrase): What happens if the two people marking my work give it really different marks?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] A third internal marker adjudicates

**Expected source:** General Regulations for Assessment & Award p15; General Regulations for Assessment & Award p11

**Answer:**

> If two markers disagree, departments must follow a clear procedure for determining the final mark or grade, and there must be a clear audit trail showing how the final mark or grade was reached [1]. For small disagreements, taking a simple average may be appropriate [1]. Where the difference is significant (for example, a difference of 10 percentage points or a full grade or more) and the two markers remain unable to reconcile their differences even after discussion, an appropriate procedure is for the programme director or other appropriate person to ask a third internal marker to adjudicate [1].

**Citations:** [1] General Regulations for Assessment & Award p15

**Your verdict:** 

## H17 (fact): Is a student entitled to a second oral examination when a resubmitted PhD thesis is examined?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] No: a second oral is at the examiners' discretion

**Expected source:** Postgraduate Research Regulations p14; Postgraduate Research Regulations p53

**Answer:**

> No. Under PR 2.11.3, after examination of a resubmitted PhD thesis, a second oral examination may be held only if the examiners require it; the regulations state that a student is not entitled to a second oral defence and that this is at the discretion of the examiners [1].

**Citations:** [1] Postgraduate Research Regulations p14

**Your verdict:** 

## H18 (paraphrase): Who decides whether my previous study counts towards my degree here?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 8

**Automatic:** fail (answer wrong, cited expected page no, 1 cited pages)

**Expected points:**
- [ ] The department (its RPL Assessment Panel)

**Expected source:** Recognition of Prior Learning p6; Recognition of Prior Learning p7; Recognition of Prior Learning p9

**Answer:**

> The context does not provide a general rule for who decides whether previous study counts towards a degree. For study abroad specifically, credits are counted based on an assessment devised by the department and approved by the faculty Associate Dean [1][1], and the student must agree in writing with the study abroad advisor in advance which credits are designated as being brought back [1]. The context does not state who decides for previous study outside of study abroad.

**Citations:** [1] Undergraduate Assessment Regulations p5

**Your verdict:** 
