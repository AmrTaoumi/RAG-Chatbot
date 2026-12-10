# Answer review: prompt-two-sources-chat-a

2026-12-10T09:54:50, commit 8ad51a7-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 12.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## H1 (fact): What is the maximum period of registration for a part-time MPhil?

**Likely cause:** service: /chat returned 502 {'detail': 'language model unavailable'} (502 = LLM unavailable, 503 = retrieval unavailable)

**Error 502:** `{"detail": "language model unavailable"}`

## H2 (paraphrase): If the exceptional circumstances committee turns me down on my Masters, can the exam board overrule it?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: exam boards cannot reconsider or change the committee's decisions

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p11

**Answer:**

> No. For postgraduate taught (Masters) programmes, the exam board receives the Exceptional Circumstances Committee’s decisions but “cannot, of themselves, reconsider or change decisions of the Exceptional Circumstances Committee.” It may challenge an ECC decision only by referring the final decision to the Committee of Senate via CARB [1]. The General Regulations likewise describe the ECC as proposing a remedy “for consideration by the examination board,” meaning the board considers rather than unilaterally overrules the ECC’s decision [2].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p11; [2] General Regulations for Assessment & Award p18

**Your verdict:** 

## H3 (fact): Can a research student appeal against the academic judgement of the examiners?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No right of appeal against the examiners' academic judgement

**Expected source:** Postgraduate Research Regulations p53; Academic Appeals p3

**Answer:**

> No. A research student has no right of appeal against the academic judgement of the examiners; they may appeal only against the outcome of the examination under the Academic Appeals procedures [1]. Academic judgement stands outside the appeals procedure and cannot be subject to appeal [2].

**Citations:** [1] Postgraduate Research Regulations p53; [2] Academic Appeals p3

**Your verdict:** 

## H4 (paraphrase): Will I be able to get the recording of my PhD confirmation panel?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Only in case of an appeal

**Expected source:** Postgraduate Research Regulations p9

**Answer:**

> According to the Postgraduate Research Regulations, recordings of PhD confirmation panels are only available to students in case of appeal [1]. The first confirmation panel may either be recorded or independently chaired [1].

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

> No. Applications for part-time undergraduate study are made direct to the University’s Admissions Office; UCAS is used for full-time UK undergraduate programmes [1].

**Citations:** [1] Admissions p4

**Your verdict:** 

## H7 (fact): When can a student on an integrated PhD programme be confirmed as a PhD candidate?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Normally after at least 24 months

**Expected source:** Postgraduate Research Regulations p37

**Answer:**

> A student on an integrated PhD programme is eligible for confirmation of the PhD normally after a minimum of twenty-four months from first registration [1]. To be confirmed, the candidate must submit written work of an appropriate standard (a proportion specified by the department) and satisfy a departmental exam board that they are academically capable of successfully completing a thesis [1]. The board may then recommend: (a) eligibility for confirmation subject to submission of a satisfactory thesis proposal; (b) re-submission of written work with one further opportunity; or (c) completion of the requirements for the award of MPhil [1].  
>
> Separately, the general PhD confirmation panel must normally be held no later than eighteen months after initial registration (or entry into the research phase of a PhD with a previous taught component) [2], although the integrated PhD regulation specifies its own twenty-four-month minimum [1].

**Citations:** [1] Postgraduate Research Regulations p37; [2] Postgraduate Research Regulations p10

**Your verdict:** 

## H8 (paraphrase): Where are all the rules about studying and assessment actually written down?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 12; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json

**Automatic:** fail (answer correct, cited expected page no, 5 cited pages)

**Expected points:**
- [x] In MARP (the Manual of Academic Regulations and Procedures) and its regulations

**Expected source:** Management of Standards and Quality p6; Introduction to MARP p3

**Answer:**

> The context does not identify a single location containing every rule. Instead, assessment rules are written across multiple regulatory documents, including the General Regulations for Assessment & Award [1], the Undergraduate Assessment Regulations [2], the Postgraduate Taught Assessment Regulations 2025-26 [3], the Medical Degree Assessment Regulations [4], and the Postgraduate Research Regulations [1]. GR 1.2.3 states that the University ensures all assessment procedures and arrangements are made known to students through approved means such as departmental or programme-specific information, the ASK portal, Moodle, module outlines, and LUSI [5].

**Citations:** [1] General Regulations for Assessment & Award p3; [2] Undergraduate Assessment Regulations p23; [3] Postgraduate Taught Assessment Regulations 2025-26 p10; [4] Medical Degree Assessment Regulations p4; [5] General Regulations for Assessment & Award p4

**Your verdict:** 

## H9 (fact): Within what time must external examiners submit their annual reports?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Within four weeks of the final exam board

**Expected source:** External Examiner Procedures for Taught Programmes p15

**Answer:**

> External examiners are asked to submit their annual reports within four weeks of the final examination board meeting [1]. Departments also provide the due date for submission, which is normally four weeks after the meeting of the examination board [2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p15; [2] External Examiner Procedures for Taught Programmes p14

**Your verdict:** 

## H10 (paraphrase): Who looks at the external examiner reports for the regional partner colleges?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] They go to the Regional Partnerships Teaching Committee (RPTC)

**Expected source:** External Examiner Procedures for Taught Programmes p17

**Answer:**

> For Regional Teaching Partnership (RTP) provision, the external examiner reports are reviewed by the Associate Colleges as part of their Annual Programme Review (APR), and a review is also undertaken by a senior member of the central quality unit at the colleges [1]. AQSC carries out separate analyses (one for each partner) and submits a briefing on general issues and themes to the Regional Partnerships Teaching Committee (RPTC) [1]. In addition, AQSC circulates the reports to the equivalent academic heads and quality officers within the partner institution, to the body or officer with delegated authority from Senate, and to the head of the associated department at Lancaster [2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p17; [2] External Examiner Procedures for Taught Programmes p15

**Your verdict:** 

## H11 (fact): At what stage must the risk of a proposed collaborative partnership be evaluated?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] During the initial evaluation

**Expected source:** Collaborative Teaching Partnerships p13

**Answer:**

> The risk of a proposed collaborative partnership must be evaluated during the **initial evaluation**—i.e., the preliminary stages of consideration—before a decision is made to proceed and before any formal approval or agreement is signed [1][2]. This initial risk evaluation determines the appropriate approval process and level of scrutiny for the partnership [2][3].

**Citations:** [1] Collaborative Teaching Partnerships p14; [2] Collaborative Teaching Partnerships p13; [3] Collaborative Teaching Partnerships p6

**Your verdict:** 

## H12 (paraphrase): Do I actually have to turn up to teaching and placements on the medicine course?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Yes: attendance is mandatory

**Expected source:** Medical Degree Assessment Regulations p3

**Answer:**

> Yes. Attendance and engagement in scheduled teaching, clinical placements and other prescribed course activities are mandatory requirements of the MBChB programme [1]. Students must satisfy the published attendance, engagement and professional requirements for the relevant year of study, as determined through the Medical School’s approved monitoring processes [1]. Where these requirements are not met and no approved exceptional circumstances or authorised absence applies, the Examination Board may determine that the progression requirements for the relevant year have not been met [1]. The 2026/27 regulations confirm that attendance and engagement remain mandatory requirements [2].

**Citations:** [1] Medical Degree Assessment Regulations p3; [2] Medical Degree Assessment Regulations p23

**Your verdict:** 

## H13 (fact): What must the University establish about a proposed partner's legal powers?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] That the partner has the legal powers to do what it undertakes to do

**Expected source:** Collaborative Teaching Partnerships p15

**Answer:**

> The University must establish that the proposed partner has the legal powers to do what it undertakes to do under the partnership agreement [1]. Where programmes lead to awards by more than one degree-awarding body, every effort must be made at the outset to ascertain that the intended partner(s) has/have the legal and regulatory capacity to grant degree awards alongside any degree(s) awarded by Lancaster [1]. The investigation also includes assessing the partner’s governmental, legal and jurisdictional environment and Higher Education regulatory environment, framework and structures, including its degree awarding powers where relevant [2].

**Citations:** [1] Collaborative Teaching Partnerships p15; [2] Collaborative Teaching Partnerships p12

**Your verdict:** 

## H14 (paraphrase): What makes something count as an exam rather than coursework?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] It is timed and controlled (invigilated)

**Expected source:** General Regulations for Assessment & Award p7

**Answer:**

> An assessment counts as an examination when it is invigilated or proctored, examinees undertake it independently and in silence or in a specified manner (e.g., pairs for laboratory-based examinations), external aids are prohibited unless specifically exempted or pre-approved as reasonable adjustments, and it may take place in-person or online; a class test is not a separate category from examination if it conforms to this definition [1]. The context does not provide a separate definition of coursework or an explicit rule contrasting exams with coursework beyond this examination definition [1].

**Citations:** [1] General Regulations for Assessment & Award p7

**Your verdict:** 

## H15 (fact): What are the criteria for progression from Year 3 to Year 4 on an Integrated Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A 2(i) standard, or Year 2 average 12.0 and Year 3 average 15.0 (from 2021-22)

**Expected source:** Undergraduate Assessment Regulations p10; Undergraduate Assessment Regulations p11

**Answer:**

> For students who entered an Integrated Masters programme from 2021-22 onwards, progression from Year 3 to Year 4 is governed by UG 4.3.9–4.3.11:
>
> - **Main Progression Rule**: students must achieve a Year 2 average of 12.0 or above and a Year 3 average of 15.0 or above [1].
> - **Alternative Progression Rule**: if a student fails to progress under the Main Rule, they may still progress to Year 4 if they achieve a 2(i) overall in the classifiable components of their degree, or if they meet the borderline criteria for a 2(i) as set out in UG 5.6(a) [1].
> - If a student does not meet the progression requirement, or does not wish to continue to Year 4, they will be considered for classification for a Bachelors Honours degree [1].
>
> For students who entered prior to academic year 2021-22, UG 4.3.5–4.3.8 applies:
>
> - Progression from Year 3 to Year 4 should be automatic for students meeting the criteria, at the first sitting, for a 2(i) Bachelors Honours degree [2].
> - Students who have not met the standard criteria for a 2(i) may progress only if they meet other criteria defined under programme-specific regulations that have been previously approved and published [2].
> - Students who do not meet the progression requirement, or do not wish to continue to Year 4, will be considered for classification for a Bachelors Honours degree [2].
>
> For Integrated Masters with Study Abroad students (from 2023-24 onwards), the higher Study Abroad progression requirement in UG 4.3.12 takes precedence over the Integrated Masters progression rules in UG 4.3.9–4.3.10 [1].

**Citations:** [1] Undergraduate Assessment Regulations p11; [2] Undergraduate Assessment Regulations p10

**Your verdict:** 

## H16 (paraphrase): What happens if the two people marking my work give it really different marks?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A third internal marker adjudicates

**Expected source:** General Regulations for Assessment & Award p15; General Regulations for Assessment & Award p11

**Answer:**

> If two markers disagree, departments must follow a clear procedure for determining the final mark or grade, and there must be a clear audit trail showing how the final mark or grade was reached [1][2]. For small disagreements, taking a simple average may be appropriate [1][2]. Where the difference is significant (for example, a difference of 10 percentage points or a full grade or more) and the two markers remain unable to reconcile their differences even after discussion, an appropriate procedure is for the programme director or other appropriate person to ask a third internal marker to adjudicate [1][2].

**Citations:** [1] General Regulations for Assessment & Award p15; [2] General Regulations for Assessment & Award p11

**Your verdict:** 

## H17 (fact): Is a student entitled to a second oral examination when a resubmitted PhD thesis is examined?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: a second oral is at the examiners' discretion

**Expected source:** Postgraduate Research Regulations p14; Postgraduate Research Regulations p53

**Answer:**

> No. For a resubmitted PhD thesis, the regulations state that the examination “may include a second oral examination if the examiners require it,” and expressly provide that “[a] student is not entitled to a second oral defence; this is at the discretion of the examiners” [1]. Separately, the general provisions state that examiners can require a student to attend a second viva voce as part of the examination of a revised and resubmitted thesis, but this is an examiner requirement rather than a student entitlement [2].

**Citations:** [1] Postgraduate Research Regulations p14; [2] Postgraduate Research Regulations p53

**Your verdict:** 

## H18 (paraphrase): Who decides whether my previous study counts towards my degree here?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 12

**Automatic:** fail (answer wrong, cited expected page no, 2 cited pages)

**Expected points:**
- [ ] The department (its RPL Assessment Panel)

**Expected source:** Recognition of Prior Learning p6; Recognition of Prior Learning p7; Recognition of Prior Learning p9

**Answer:**

> The context does not state who decides whether previous study counts towards a degree in general. It does say that for study abroad, credits are awarded only where the department’s assessment is approved by the faculty Associate Dean [1][1], and that for postgraduate research a higher degree from another university may count towards the total period for the MPhil, but such recognition is not granted if the higher degree has already been awarded [2]. No further detail on a decision-maker for prior study is provided.

**Citations:** [1] Undergraduate Assessment Regulations p5; [2] Postgraduate Research Regulations p16

**Your verdict:** 
