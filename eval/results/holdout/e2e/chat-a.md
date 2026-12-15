# Answer review: t26-chat-a

2026-12-15T07:57:13, commit a84173f-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 15.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## H1 (fact): What is the maximum period of registration for a part-time MPhil?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] 60 months (five years)

**Expected source:** Postgraduate Research Regulations p16

**Answer:**

> For an MPhil, the maximum period of registration for a part-time student is **60 months** (five years). [1] PR 3.2.2 sets the part-time maximum period of registration at 60 months, and PR 3.2.3 confirms this specifically for the MPhil: “for those registered as part-time the maximum period shall be sixty months” (by contrast, full-time MPhil maximum is 36 months). [1]
>
> (Note: the context’s other part-time maximum figures—e.g., 84 months in [2] page 6 and 36 months in [3] page 23—relate to PhD and MA/MSc by Research respectively, not the MPhil.)

**Citations:** [1] Postgraduate Research Regulations p16; [2] Postgraduate Research Regulations p6; [3] Postgraduate Research Regulations p23

**Your verdict:** 

## H2 (paraphrase): If the exceptional circumstances committee turns me down on my Masters, can the exam board overrule it?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: exam boards cannot reconsider or change the committee's decisions

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p11

**Answer:**

> No. Under the Postgraduate Taught Assessment Regulations 2026-27, PT 9.4 states that examination boards cannot, of themselves, reconsider or change decisions of the Exceptional Circumstances Committee; they may challenge such decisions only by referring them to the Committee of Senate via CARB [1]. The General Regulations for Assessment & Award (GR 2.7.30) add that an examination board may overturn or disregard an ECC decision only in rare circumstances, and any such decision must be reported explicitly to the Classification and Assessment Review Board [2].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p11; [2] General Regulations for Assessment & Award p24

**Your verdict:** 

## H3 (fact): Can a research student appeal against the academic judgement of the examiners?

**Automatic:** pass (answer correct, cited expected page yes, 4 cited pages)

**Expected points:**
- [x] No right of appeal against the examiners' academic judgement

**Expected source:** Postgraduate Research Regulations p53; Academic Appeals p3

**Answer:**

> No. A research student has no right of appeal against the academic judgement of the examiners [1]. Academic judgement stands outside the appeals procedures and cannot be subject to appeal [2], and the General Regulations state that academic judgement cannot form the basis of an academic appeal or student complaint [3]. However, a student may appeal against the outcome of the examination under the Academic Appeals procedures [1][4].

**Citations:** [1] Postgraduate Research Regulations p53; [2] Academic Appeals p3; [3] General Regulations for Assessment & Award p13; [4] Postgraduate Research Regulations p15

**Your verdict:** 

## H4 (paraphrase): Will I be able to get the recording of my PhD confirmation panel?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Only in case of an appeal

**Expected source:** Postgraduate Research Regulations p9

**Answer:**

> Whether you can obtain a recording depends on whether your confirmation panel was recorded at all, and access is restricted:
>
> - **Not every confirmation panel is recorded.** For the first panel, the department may either record it or have an independently chaired panel instead [1].
> - **If a recording is made, it is only available to students in case of appeal** [1].
> - **You can ask for the recording to be stopped** if you discuss your supervision experiences during the panel [2][1].
>
> The context does not specify how to request a copy after an appeal or any timeframe for receiving it.

**Citations:** [1] Postgraduate Research Regulations p9; [2] Postgraduate Research Regulations p10

**Your verdict:** 

## H5 (fact): Where can Physics students find the grouped module options for condonation?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] On the ASK Portal

**Expected source:** Undergraduate Assessment Regulations p34

**Answer:**

> Physics students can find the grouped module options for condonation on the ASK Portal for Physics students, which is accessible via the ASK Portal link provided in the regulations [1].

**Citations:** [1] Undergraduate Assessment Regulations p34

**Your verdict:** 

## H6 (paraphrase): I want to do my undergrad degree part-time, do I apply through UCAS?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] No: part-time applications go direct to the Admissions Office

**Expected source:** Admissions p4

**Answer:**

> No. Applications for full-time UK undergraduate programmes are made through UCAS, but applications for part-time undergraduate study are made direct to the University’s Admissions Office [1].

**Citations:** [1] Admissions p4

**Your verdict:** 

## H7 (fact): When can a student on an integrated PhD programme be confirmed as a PhD candidate?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Normally after at least 24 months

**Expected source:** Postgraduate Research Regulations p37

**Answer:**

> A student on an integrated PhD programme can normally be confirmed as a PhD candidate after a minimum of twenty-four months from first registration [1]. To be eligible, the candidate must submit written work of which a proportion specified by the department is of an appropriate standard, and satisfy a departmental exam board that they are academically capable of successfully completing a thesis [1]. The board may then recommend: (a) that the candidate is eligible for confirmation, subject to submission of a satisfactory thesis proposal; (b) that the candidate re-submit elements of written work, with one further opportunity to apply for confirmation; or (c) that the candidate complete the requirements for the award of MPhil [1]. The integrated PhD taught courses are normally completed within twenty-four months of first registration and lead to the award of MRes [1].
>
> Under the general PhD confirmation rules, a confirmation panel must normally be held no later than eighteen months after initial registration (twenty-four months for part-time) or entry into the research phase of a PhD with a previous taught component [2]. If PhD status is confirmed after twenty-four months have elapsed from initial registration, the student is liable for fees for a further twelve months from the date of the panel (pro rata for part-time students) [2].

**Citations:** [1] Postgraduate Research Regulations p37; [2] Postgraduate Research Regulations p10

**Your verdict:** 

## H8 (paraphrase): Where are all the rules about studying and assessment actually written down?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 15; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json

**Automatic:** fail (answer correct, cited expected page no, 5 cited pages)

**Expected points:**
- [x] In MARP (the Manual of Academic Regulations and Procedures) and its regulations

**Expected source:** Management of Standards and Quality p6; Introduction to MARP p3

**Answer:**

> The context shows that the rules about studying and assessment are written down in several named University regulation documents:
>
> - **General Regulations for Assessment & Award** [1]  
> - **Undergraduate Assessment Regulations** [2]  
> - **Postgraduate Taught Assessment Regulations 2025-26** [3]  
> - **Medical Degree Assessment Regulations** [4]
>
> In addition, GR 1.2.3 states that assessment procedures and arrangements are made known to students through approved means such as departmental or programme-specific information, the ASK portal, Moodle, module outlines, and LUSI [5].

**Citations:** [1] General Regulations for Assessment & Award p3; [2] Undergraduate Assessment Regulations p23; [3] Postgraduate Taught Assessment Regulations 2025-26 p10; [4] Medical Degree Assessment Regulations p4; [5] General Regulations for Assessment & Award p4

**Your verdict:** 

## H9 (fact): Within what time must external examiners submit their annual reports?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Within four weeks of the final exam board

**Expected source:** External Examiner Procedures for Taught Programmes p15

**Answer:**

> External examiners must submit their annual reports within four weeks of the final examination board meeting [1][2]. Section EE 1.5.1 states that reports are to be submitted by specified deadlines but does not itself give the exact period [3].

**Citations:** [1] External Examiner Procedures for Taught Programmes p15; [2] External Examiner Procedures for Taught Programmes p14; [3] External Examiner Procedures for Taught Programmes p4

**Your verdict:** 

## H10 (paraphrase): Who looks at the external examiner reports for the regional partner colleges?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] They go to the Regional Partnerships Teaching Committee (RPTC)

**Expected source:** External Examiner Procedures for Taught Programmes p17

**Answer:**

> The external examiner reports for Regional Teaching Partnership (RTP) provision are reviewed by the Associate Colleges as part of their Annual Programme Review (APR), and a senior member of the central quality unit at the colleges also undertakes a review of the reports [1]. Copies are circulated by AQSC to the equivalent academic heads and quality officers within the partner institution, as well as to the body or officer with delegated authority from Senate and the head of the associated department at Lancaster [2]. In addition, AQSC undertakes separate analyses of the RTP reports (one for each partner) and submits a briefing on the general issues and themes to the Regional Partnerships Teaching Committee (RPTC), which monitors the associated action plan throughout the year [1].

**Citations:** [1] External Examiner Procedures for Taught Programmes p17; [2] External Examiner Procedures for Taught Programmes p15

**Your verdict:** 

## H11 (fact): At what stage must the risk of a proposed collaborative partnership be evaluated?

**Automatic:** pass (answer correct, cited expected page yes, 4 cited pages)

**Expected points:**
- [x] During the initial evaluation

**Expected source:** Collaborative Teaching Partnerships p13

**Answer:**

> The risk of a proposed collaborative partnership must be evaluated during the **initial evaluation stage** of the approval process. CP 4.1.3 states that “an evaluation of the level of risk inherent in any proposed partnership must be made during this initial evaluation” because it determines the appropriate process to be followed [1]. The initial evaluation must also establish whether the partnership presents a significant risk to the University or conflicts with existing partnerships [2]. CP 2.2.1 adds that the degree of risk determines the level and detail of scrutiny undertaken before a formal partnership agreement can be signed, the level of approval needed, and the management, oversight, monitoring and review arrangements [3]. Oversight and management structures are likewise determined during the initial approval process on the basis of risk evaluation [4].

**Citations:** [1] Collaborative Teaching Partnerships p13; [2] Collaborative Teaching Partnerships p14; [3] Collaborative Teaching Partnerships p6; [4] Collaborative Teaching Partnerships p7

**Your verdict:** 

## H12 (paraphrase): Do I actually have to turn up to teaching and placements on the medicine course?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Yes: attendance is mandatory

**Expected source:** Medical Degree Assessment Regulations p3

**Answer:**

> Yes. Attendance and engagement in scheduled teaching, clinical placements and other prescribed course activities are mandatory requirements of the MBChB programme [1]. Students must satisfy the published attendance, engagement and professional requirements for the relevant year of study; where they do not, and no approved exceptional circumstances or authorised absence applies, the Examination Board may determine that the progression requirements for that year have not been met [1]. The 2026/27 regulations retain attendance and engagement as mandatory, with detailed operational expectations and monitoring arrangements published in programme guidance rather than duplicated in the regulations [2]. Satisfactory attendance and engagement in accordance with MD1.4 is also listed as a progression requirement for each year transition and for graduation [3].

**Citations:** [1] Medical Degree Assessment Regulations p3; [2] Medical Degree Assessment Regulations p23; [3] Medical Degree Assessment Regulations p7

**Your verdict:** 

## H13 (fact): What must the University establish about a proposed partner's legal powers?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] That the partner has the legal powers to do what it undertakes to do

**Expected source:** Collaborative Teaching Partnerships p15

**Answer:**

> The University must establish that the proposed partner has the legal powers to do what it undertakes to do under the partnership agreement [1]. Where programmes lead to awards by more than one degree-awarding body, the University must ascertain at the outset that the intended partner has the legal and regulatory capacity to grant degree awards alongside any degrees awarded by Lancaster [1]. The investigation also covers the partner’s governmental, legal and jurisdictional environment and higher education regulatory framework, including its degree awarding powers where relevant [2].

**Citations:** [1] Collaborative Teaching Partnerships p15; [2] Collaborative Teaching Partnerships p12

**Your verdict:** 

## H14 (paraphrase): What makes something count as an exam rather than coursework?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] It is timed and controlled (invigilated)

**Expected source:** General Regulations for Assessment & Award p7

**Answer:**

> An assessment counts as an examination rather than coursework when it is invigilated or proctored; students undertake it independently and in silence, or working with other students in a specified manner (for example, in pairs for laboratory-based examinations); external aids are prohibited unless specifically exempted (e.g. calculators or reference texts) or allowed as pre-approved reasonable adjustments; and it may take place in-person or online. A class test is not a separate formal category from an examination provided it conforms to this definition. [1] Coursework is treated as submitted work (including dissertations and theses) for which students must declare that it is their own. [1] Separately, the Study Regulations require departments to inform students how marks for written examinations and coursework assessment are combined, and to notify them of formal examinations and class examinations, treating examinations as a distinct assessment method. [2]

**Citations:** [1] General Regulations for Assessment & Award p7; [2] Study Regulations p5

**Your verdict:** 

## H15 (fact): What are the criteria for progression from Year 3 to Year 4 on an Integrated Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A 2(i) standard, or Year 2 average 12.0 and Year 3 average 15.0 (from 2021-22)

**Expected source:** Undergraduate Assessment Regulations p10; Undergraduate Assessment Regulations p11

**Answer:**

> The criteria depend on when the student entered the Integrated Masters programme.
>
> **Students who entered from 2021-22 onwards** (UG 4.3.9–4.3.11, page 11)[1]:
> - **Main Progression Rule (UG 4.3.9):** To progress, students must achieve a **Year 2 average of 12.0 or above** and a **Year 3 average of 15.0 or above**.[1]
> - **Alternative Progression Rule (UG 4.3.10):** If a student fails to progress to Year 4 under the Main Progression Rule, they may still progress to Year 4 if they achieve a **2(i) overall in the classifiable components** of their degree, or if they meet the **borderline criteria for a 2(i)** under UG 5.6(a).[1]
> - **UG 4.3.11:** Any student who does not meet the requirement for progression from Year 3 to Year 4, or who does not wish to continue to Year 4, will be considered for classification for a Bachelors Honours degree.[1]
>
> **Students who entered prior to 2021-22** (UG 4.3.5–4.3.8, page 10)[2]:
> - **UG 4.3.6:** Progression from Year 3 to Year 4 should be **automatic** for students meeting the criteria, at the first sitting, for a **2(i) Bachelors Honours degree**.[2]
> - **UG 4.3.7:** For students who have not met the standard criteria for a 2(i) Bachelors Honours degree, progression is permitted provided they have met other criteria defined under programme-specific regulations previously approved and published as part of the University’s programme approval procedures.[2]
> - **UG 4.3.8:** Any student who does not meet the requirement for progression from Year 3 to Year 4, or who does not wish to continue to Year 4, will be considered for classification for a Bachelors Honours degree.[2]
>
> **Integrated Masters with Study Abroad:** Students on Integrated Masters programmes with a Study Abroad year are subject to the higher Study Abroad progression requirement (UG 4.3.12), which takes precedence over the IM progression rules in UG 4.3.9–4.3.10.[1] UG 4.3.12 normally requires a pass at the first attempt and an overall aggregation score of at least 15.0, with exact requirements set by each department.[1]

**Citations:** [1] Undergraduate Assessment Regulations p11; [2] Undergraduate Assessment Regulations p10

**Your verdict:** 

## H16 (paraphrase): What happens if the two people marking my work give it really different marks?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A third internal marker adjudicates

**Expected source:** General Regulations for Assessment & Award p15; General Regulations for Assessment & Award p11

**Answer:**

> Where double marking or second marking is used, departments must follow a clear procedure for deciding the final mark or grade when the two markers disagree, and there must be a clear audit trail showing how the final mark or grade was reached [1][2].
>
> For small disagreements, taking a simple average may be appropriate [1][2].
>
> Where the difference is significant — for example, a difference of 10 percentage points or a full grade or more — and the two markers remain unable to reconcile their differences even after discussion, an appropriate procedure is for the programme director or other appropriate person to ask a third internal marker to adjudicate [1][2].

**Citations:** [1] General Regulations for Assessment & Award p11; [2] General Regulations for Assessment & Award p15

**Your verdict:** 

## H17 (fact): Is a student entitled to a second oral examination when a resubmitted PhD thesis is examined?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: a second oral is at the examiners' discretion

**Expected source:** Postgraduate Research Regulations p14; Postgraduate Research Regulations p53

**Answer:**

> No. For a resubmitted PhD thesis, the regulations state that the examination “may include a second oral examination if the examiners require it,” and expressly provide that “a student is not entitled to a second oral defence; this is at the discretion of the examiners” [1]. More generally, the rules note that examiners can require a second viva voce for a revised and resubmitted thesis, but this is not an automatic right [2].

**Citations:** [1] Postgraduate Research Regulations p14; [2] Postgraduate Research Regulations p53

**Your verdict:** 

## H18 (paraphrase): Who decides whether my previous study counts towards my degree here?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 15

**Automatic:** fail (answer wrong, cited expected page no, 2 cited pages)

**Expected points:**
- [ ] The department (its RPL Assessment Panel)

**Expected source:** Recognition of Prior Learning p6; Recognition of Prior Learning p7; Recognition of Prior Learning p9

**Answer:**

> The context does not give a single general decision-maker for whether all previous study counts towards a degree. It addresses only specific situations:
>
> - **Study abroad credits:** Under UG 1.2.3 (Undergraduate Assessment Regulations, page 5), students must agree with their study abroad advisor **in writing, in advance of departure**, which credits are designated as being “brought back” and included in the final degree classification. The number of credits brought back is either **30, 45, or 60**, as set out in programme-specific published material. [1]
> - **Prior higher degree for an MPhil:** Under the Postgraduate Research Regulations (page 16), a higher degree from another university may count towards the total period for the MPhil, but such recognition is **not granted if the higher degree has already been awarded**. [2] The context does not identify who grants or refuses that recognition.
>
> No other provided regulation names a decision-maker for recognition of previous study outside these cases.

**Citations:** [1] Undergraduate Assessment Regulations p5; [2] Postgraduate Research Regulations p16

**Your verdict:** 
