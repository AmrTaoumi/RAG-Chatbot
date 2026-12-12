# Answer review: prompt-v3-topk15-chat-a

2026-12-11T12:47:32, commit 6178b1a-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 15.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## H1 (fact): What is the maximum period of registration for a part-time MPhil?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] 60 months (five years)

**Expected source:** Postgraduate Research Regulations p16

**Answer:**

> For a part-time MPhil, the maximum period of registration is 60 months (five years). PR 3.2.2 states that for part-time students the maximum period of registration is 60 months, and PR 3.2.3 confirms that for students registered part-time the maximum period is sixty months, expressly in the context of the MPhil [1]. PR 3.2.4 adds that where a student changes mode of study, the remaining duration is calculated using a full-time to part-time ratio of 1:1.5, rounding up to the nearest month [1].

**Citations:** [1] Postgraduate Research Regulations p16

**Your verdict:** 

## H2 (paraphrase): If the exceptional circumstances committee turns me down on my Masters, can the exam board overrule it?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: exam boards cannot reconsider or change the committee's decisions

**Expected source:** Postgraduate Taught Assessment Regulations 2026-27 p11

**Answer:**

> For a Masters (postgraduate taught) programme, the exam board cannot itself overrule an Exceptional Circumstances Committee decision. The regulations state that examination boards receive ECC decisions but “cannot, of themselves, reconsider or change decisions of the Exceptional Circumstances Committee”; they may challenge them only by referring final decisions to the Committee of Senate via CARB [1]. The General Regulations add that examination boards must take due cognisance of ECC recommendations, and “only in rare circumstances” should an exam board overturn or disregard an ECC decision, with all such decisions reported explicitly to the Classification and Assessment Review Board [2].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p11; [2] General Regulations for Assessment & Award p24

**Your verdict:** 

## H3 (fact): Can a research student appeal against the academic judgement of the examiners?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No right of appeal against the examiners' academic judgement

**Expected source:** Postgraduate Research Regulations p53; Academic Appeals p3

**Answer:**

> No. A research student has no right of appeal against the academic judgement of the examiners [1]. Academic judgement stands outside the Academic Appeals procedures and cannot be subject to appeal [2]. However, a student may appeal against the outcome of the examination under the Academic Appeals procedures [1].

**Citations:** [1] Postgraduate Research Regulations p53; [2] Academic Appeals p3

**Your verdict:** 

## H4 (paraphrase): Will I be able to get the recording of my PhD confirmation panel?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Only in case of an appeal

**Expected source:** Postgraduate Research Regulations p9

**Answer:**

> No—not as a matter of routine. The Postgraduate Research Regulations state that confirmation panel recordings are only available to students in the case of an appeal [1]. Whether a recording exists at all depends on the panel: a first confirmation panel may either be recorded or independently chaired, and if it is recorded, you should be given the option to stop the recording when discussing your supervision experiences (including when supervisors discuss you in your absence) [1][2]. A second confirmation panel must be both independently chaired and recorded [1]. Recordings remain the property of the University and no other recording is permitted [3]—a rule stated for vivas but expressly applied to confirmation panel recordings by the phrase “as with viva recordings” [1]. The context does not specify a time limit for obtaining a recording once an appeal is underway.

**Citations:** [1] Postgraduate Research Regulations p9; [2] Postgraduate Research Regulations p10; [3] Postgraduate Research Regulations p55

**Your verdict:** 

## H5 (fact): Where can Physics students find the grouped module options for condonation?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] On the ASK Portal

**Expected source:** Undergraduate Assessment Regulations p34

**Answer:**

> Physics students can find information on the grouped module options for condonation on the ASK Portal for Physics students [1].

**Citations:** [1] Undergraduate Assessment Regulations p34

**Your verdict:** 

## H6 (paraphrase): I want to do my undergrad degree part-time, do I apply through UCAS?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] No: part-time applications go direct to the Admissions Office

**Expected source:** Admissions p4

**Answer:**

> No. The regulations state that applications for full-time UK undergraduate programmes are made through UCAS, whereas applications for part-time undergraduate study are made direct to the University’s Admissions Office. [1]

**Citations:** [1] Admissions p4

**Your verdict:** 

## H7 (fact): When can a student on an integrated PhD programme be confirmed as a PhD candidate?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Normally after at least 24 months

**Expected source:** Postgraduate Research Regulations p37

**Answer:**

> For students on an Integrated PhD Programme, the regulations state that a candidate is eligible for confirmation of the PhD **normally after a minimum of twenty-four months from first registration** [1]. At that stage, the candidate must:  
> (a) submit for assessment written work of which a proportion specified by the department is of an appropriate standard; and  
> (b) satisfy a departmental exam board that they are academically capable of successfully completing a thesis [1].  
>
> The board may then recommend that the candidate is eligible for confirmation (subject to a satisfactory thesis proposal), require re-submission of written work with one further opportunity to apply for confirmation, or invite the candidate to complete the requirements for the award of MPhil [1].  
>
> The regulations also specify that taught courses on the Integrated PhD are normally completed within twenty-four months of first registration [1], and re-registration for the second year is contingent upon successful completion of those courses (normally above the minimum pass mark) and identification of a suitable research topic [1].  
>
> More generally, confirmation panels must normally be held no later than eighteen months after initial registration (twenty-four months part-time) or entry into the research phase of a PhD with a previous taught component [2], though the Integrated PhD-specific rule in [1] sets the minimum at twenty-four months from first registration.

**Citations:** [1] Postgraduate Research Regulations p37; [2] Postgraduate Research Regulations p10

**Your verdict:** 

## H8 (paraphrase): Where are all the rules about studying and assessment actually written down?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 15; the answer is still right, so if a cited page holds the same rule, add it to expected in questions.json

**Automatic:** fail (answer correct, cited expected page no, 6 cited pages)

**Expected points:**
- [x] In MARP (the Manual of Academic Regulations and Procedures) and its regulations

**Expected source:** Management of Standards and Quality p6; Introduction to MARP p3

**Answer:**

> The rules are written down in the University’s assessment regulations manual, principally the **General Regulations for Assessment & Award** [1][1][2], together with the **Undergraduate Assessment Regulations** [3], the **Postgraduate Taught Assessment Regulations 2025-26** [4], and the **Medical Degree Assessment Regulations** [5].
>
> GR 1.2.1 states that the University’s Education Framework summarises the values upholding learning, teaching and assessment, and that the regulations contained in the Manual are informed by the QAA Quality Code for Higher Education and the Frameworks for HE Qualifications of UK Degree-Awarding Bodies [1].
>
> GR 1.2.3 requires that all assessment procedures and arrangements be made known to students through approved means, including departmental or programme-specific information, the ASK portal, Moodle, module outlines, and LUSI [6].
>
> GR 1.2.4 provides that changes to assessment regulations and content are made through agreed academic approval procedures, including consultation with students, as detailed in the Course Design, Development and Approval chapter of MARP [6].

**Citations:** [1] General Regulations for Assessment & Award p3; [2] General Regulations for Assessment & Award p5; [3] Undergraduate Assessment Regulations p20; [4] Postgraduate Taught Assessment Regulations 2025-26 p10; [5] Medical Degree Assessment Regulations p4; [6] General Regulations for Assessment & Award p4

**Your verdict:** 

## H9 (fact): Within what time must external examiners submit their annual reports?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Within four weeks of the final exam board

**Expected source:** External Examiner Procedures for Taught Programmes p15

**Answer:**

> External examiners must submit their annual reports within four weeks of the final examination board meeting [1]. Departments are also required to provide the due date for submission, which is normally four weeks after the meeting of the examination board [2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p15; [2] External Examiner Procedures for Taught Programmes p14

**Your verdict:** 

## H10 (paraphrase): Who looks at the external examiner reports for the regional partner colleges?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] They go to the Regional Partnerships Teaching Committee (RPTC)

**Expected source:** External Examiner Procedures for Taught Programmes p17

**Answer:**

> For Regional Teaching Partnership (RTP) provision, external examiner reports are reviewed by the Associate Colleges as part of their Annual Programme Review (APR), and the colleges must incorporate the reports, together with their response, into the APR report [1]. A senior member of the central quality unit at the colleges also undertakes a review of the reports [1]. The resulting issues and actions are summarised in the college Annual Programme Review Overview report presented to the Regional Partnerships Teaching Committee (RPTC), and the action plan is monitored throughout the year through the RPTC [1]. Separately, AQSC undertakes separate analyses (one for each partner) of RTP external examiner reports and submits a briefing on the general issues and themes to RPTC [1]. In addition, copies of the reports are circulated by AQSC to the equivalent academic heads and quality officers within the partner institution, to the body or officer with delegated authority from Senate, and to the head of the associated department at Lancaster [2].

**Citations:** [1] External Examiner Procedures for Taught Programmes p17; [2] External Examiner Procedures for Taught Programmes p15

**Your verdict:** 

## H11 (fact): At what stage must the risk of a proposed collaborative partnership be evaluated?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] During the initial evaluation

**Expected source:** Collaborative Teaching Partnerships p13

**Answer:**

> The risk of a proposed collaborative partnership must be evaluated during the **initial evaluation** stage (the preliminary consideration of the idea/proposal), before any decision to proceed and before due diligence or final approval.
>
> - CP 4.1.3 states that “an evaluation of the level of risk inherent in any proposed partnership must be made during this initial evaluation as this will determine the appropriate process to be [followed]” [1].
> - CP 4.2.1 requires that, in the preliminary stages, the evaluation establish whether the partnership presents a significant risk to Lancaster University and whether there is any significant financial investment or risk for the University [2].
> - CP 2.2.1 adds that the degree of risk determines the level and detail of scrutiny undertaken before a formal partnership agreement can be signed [3].

**Citations:** [1] Collaborative Teaching Partnerships p13; [2] Collaborative Teaching Partnerships p14; [3] Collaborative Teaching Partnerships p6

**Your verdict:** 

## H12 (paraphrase): Do I actually have to turn up to teaching and placements on the medicine course?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Yes: attendance is mandatory

**Expected source:** Medical Degree Assessment Regulations p3

**Answer:**

> Yes. Attendance and engagement in scheduled teaching, clinical placements and other prescribed course activities are mandatory requirements of the MBChB programme [1]. Students must satisfy the published attendance, engagement and professional requirements for the relevant year of study, as determined through the Medical School’s approved monitoring processes [1]. Where a student does not satisfy these requirements and no approved exceptional circumstances or other authorised absence applies, the Examination Board may determine that the progression requirements for the relevant year have not been met [1]. The 2026/27 regulations retain attendance and engagement as mandatory requirements [2], and satisfactory attendance and engagement in accordance with MD 1.4 is also listed as a condition for progression between years and for graduation [3].
>
> The context does not give a specific minimum attendance percentage; it refers to the published requirements and the Medical School’s monitoring processes [1].

**Citations:** [1] Medical Degree Assessment Regulations p3; [2] Medical Degree Assessment Regulations p23; [3] Medical Degree Assessment Regulations p7

**Your verdict:** 

## H13 (fact): What must the University establish about a proposed partner's legal powers?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] That the partner has the legal powers to do what it undertakes to do

**Expected source:** Collaborative Teaching Partnerships p15

**Answer:**

> The University must establish that the proposed partner has the legal powers to do what it undertakes to do under the partnership agreement [1]. Where the partnership delivers programmes leading to the award of more than one degree by different degree awarding bodies, the University must ascertain at the outset that the intended partner has the legal and regulatory capacity to grant degree awards alongside any degree(s) awarded by Lancaster [1]. The investigation also requires assessment of the partner’s governmental, legal and jurisdictional environment and Higher Education regulatory environment, framework and structures, including its degree awarding powers where relevant [2].

**Citations:** [1] Collaborative Teaching Partnerships p15; [2] Collaborative Teaching Partnerships p12

**Your verdict:** 

## H14 (paraphrase): What makes something count as an exam rather than coursework?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] It is timed and controlled (invigilated)

**Expected source:** General Regulations for Assessment & Award p7

**Answer:**

> An assessment counts as an examination rather than coursework when it is invigilated or proctored; examinees undertake it independently and in silence or working with other students in a specified manner (for example, in pairs for laboratory-based examinations); external aids are prohibited unless specifically exempted (e.g. calculators or reference texts) or for pre-approved reasonable adjustments (e.g. disability-related arrangements or dual language dictionaries); and it may take place in-person or online. A class test is not a separate category from an examination if it conforms to this definition [1]. The same regulations treat submitted coursework (including dissertations and theses) as a distinct category requiring a declaration of own work [1]. Study Regulations also confirm that written examinations and coursework assessment are separate assessment methods that departments must communicate to students [2].

**Citations:** [1] General Regulations for Assessment & Award p7; [2] Study Regulations p5

**Your verdict:** 

## H15 (fact): What are the criteria for progression from Year 3 to Year 4 on an Integrated Masters degree?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A 2(i) standard, or Year 2 average 12.0 and Year 3 average 15.0 (from 2021-22)

**Expected source:** Undergraduate Assessment Regulations p10; Undergraduate Assessment Regulations p11

**Answer:**

> The regulations differ depending on when the student entered the Integrated Masters programme.
>
> **Students who entered from 2021-22 onwards** (UG 4.3.9–4.3.11):  
> - **Main Progression Rule:** to progress, students must achieve a Year 2 average of **12.0 or above** and a Year 3 average of **15.0 or above** [1].  
> - **Alternative Progression Rule:** if a student fails to progress under the Main Rule, they may still progress to Year 4 if they achieve a **2(i) overall in the classifiable components** of their degree, or if they meet the borderline criteria for a 2(i) under UG 5.6(a) [1].  
> - Any student who does not meet the Year 3 to Year 4 progression requirement, or who does not wish to continue to Year 4, will be considered for classification for a **Bachelors Honours degree** [1].  
> - For Integrated Masters with Study Abroad, the higher Study Abroad progression requirement takes precedence over UG 4.3.9–4.3.10 [1].
>
> **Students who entered prior to 2021-22** (UG 4.3.5–4.3.8):  
> - Progression from Year 3 to Year 4 should be **automatic** for students meeting the criteria, at the first sitting, for a **2(i) Bachelors Honours degree** [2].  
> - For students who have not met the standard 2(i) criteria, progression is permitted only if they have met other criteria defined under programme-specific regulations previously approved and published [2].  
> - Any student who does not meet the progression requirement, or who does not wish to continue to Year 4, will be considered for classification for a **Bachelors Honours degree** [2].

**Citations:** [1] Undergraduate Assessment Regulations p11; [2] Undergraduate Assessment Regulations p10

**Your verdict:** 

## H16 (paraphrase): What happens if the two people marking my work give it really different marks?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] A third internal marker adjudicates

**Expected source:** General Regulations for Assessment & Award p15; General Regulations for Assessment & Award p11

**Answer:**

> If the two markers disagree, the department must follow a clear procedure for deciding the final mark or grade, and there must be a clear audit trail showing how the final mark or grade was reached [1][2].
>
> For a small disagreement, taking a simple average may be appropriate [1][2].
>
> Where the difference is significant — for example, a difference of 10 percentage points or a full grade or more — and the two markers remain unable to reconcile their differences even after discussion, an appropriate procedure is for the programme director or other appropriate person to ask a third internal marker to adjudicate [1][2].

**Citations:** [1] General Regulations for Assessment & Award p15; [2] General Regulations for Assessment & Award p11

**Your verdict:** 

## H17 (fact): Is a student entitled to a second oral examination when a resubmitted PhD thesis is examined?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] No: a second oral is at the examiners' discretion

**Expected source:** Postgraduate Research Regulations p14; Postgraduate Research Regulations p53

**Answer:**

> No. For a resubmitted PhD thesis, PR 2.11.3 states that the examination “may include a second oral examination if the examiners require it,” and expressly provides that “A student is not entitled to a second oral defence; this is at the discretion of the examiners” [1]. The general research regulations likewise state that examiners can require a second viva voce as part of the examination of a revised and resubmitted thesis, but this is not an automatic student entitlement [2].

**Citations:** [1] Postgraduate Research Regulations p14; [2] Postgraduate Research Regulations p53

**Your verdict:** 

## H18 (paraphrase): Who decides whether my previous study counts towards my degree here?

**Likely cause:** retrieval: the expected page was not in the top 20, and chat only gives the LLM the top 15

**Automatic:** fail (answer wrong, cited expected page no, 2 cited pages)

**Expected points:**
- [ ] The department (its RPL Assessment Panel)

**Expected source:** Recognition of Prior Learning p6; Recognition of Prior Learning p7; Recognition of Prior Learning p9

**Answer:**

> The context does not state who decides whether previous study counts towards a degree in general. It only addresses related situations: for study abroad credits, the assessment must be approved by a faculty Associate Dean [1]; and for an MPhil, recognition of a higher degree from another university may count towards the total period but is not granted if that degree has already been awarded [2], without specifying who makes that recognition decision. No general decision-maker for prior study credit is identified in the provided sources.

**Citations:** [1] Undergraduate Assessment Regulations p5; [2] Postgraduate Research Regulations p16

**Your verdict:** 
