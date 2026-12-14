# Answer review: holdout-before-chat-b

2026-12-10T05:49:47, commit 29c595c-dirty. Chat settings: `SCORE_THRESHOLD` 0.6, `TOP_K` 8.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## H19 (fact): Who takes the decision to submit a thesis for examination?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] The student decides (taking the supervisor's opinion into account)

**Expected source:** Postgraduate Research Regulations p10; Postgraduate Research Regulations p17

**Answer:**

> The decision to submit a thesis for examination is taken by the student, although the opinion of the supervisor should be considered/taken into account. [1][2]

**Citations:** [1] Postgraduate Research Regulations p10; [2] Postgraduate Research Regulations p17

**Your verdict:** 

## H20 (paraphrase): How long after my degree results are confirmed will I get my transcript?

**Automatic:** pass (answer correct, cited expected page yes, 4 cited pages)

**Expected points:**
- [x] Within 40 days of ratification

**Expected source:** Undergraduate Assessment Regulations p21; Postgraduate Taught Assessment Regulations 2026-27 p11; Medical Degree Assessment Regulations p17

**Answer:**

> Within forty days of the ratification of degree results, students will receive (or be sent) a transcript of their results [1][2][3][4].

**Citations:** [1] Postgraduate Taught Assessment Regulations 2026-27 p11; [2] Undergraduate Assessment Regulations p21; [3] Postgraduate Taught Assessment Regulations 2025-26 p11; [4] Medical Degree Assessment Regulations p17

**Your verdict:** 

## H21 (fact): How many stations must a medical student pass in a standard 14-station OSCE?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] 10 out of 14 stations

**Expected source:** Medical Degree Assessment Regulations p24; Medical Degree Assessment Regulations p5

**Answer:**

> For a standard 14-station OSCE, the minimum station-pass requirement is normally ten stations [1][1].

**Citations:** [1] Medical Degree Assessment Regulations p5

**Your verdict:** 

## H22 (paraphrase): Can the uni change the rules before I've even got an offer?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Yes: before an offer the University may change them (no contract yet)

**Expected source:** Introduction to MARP p9

**Answer:**

> Yes. At the pre-offer stage (any time before a formal offer is made), the University may change the regulations without any impact on its relationship with the applicant and without informing applicants, because there is no formal contract at that stage [1]. The University formally enters into a contract with an applicant only when the applicant accepts an offer [2].

**Citations:** [1] Introduction to MARP p9; [2] Introduction to MARP p6

**Your verdict:** 

## H23 (table): What does the grade code RC mean?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Resit Compensated

**Expected source:** Undergraduate Assessment Regulations p22

**Answer:**

> RC means Resit Compensated: the resit mark falls within the compensable range and has met the criteria for compensation [1].

**Citations:** [1] Undergraduate Assessment Regulations p22

**Your verdict:** 

## H24 (paraphrase): If I do a study abroad year on my integrated Masters, how many credits do I need to bring back?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] All 120 credits

**Expected source:** Undergraduate Assessment Regulations p5

**Answer:**

> For students on the previous four-year Integrated Masters with Study Abroad variant who began in 2025/26 or before, you must bring back all 120 credits [1]. For students entering from the 2023-24 academic year onwards (including Integrated Masters with Study Abroad commencing from 2026-27), the number of credits brought back will be either 30, 45, or 60 credits, depending on the programme [1][1]. The exact number for each programme is set out in programme-specific published material [1].

**Citations:** [1] Undergraduate Assessment Regulations p5

**Your verdict:** 

## H25 (fact): Within what period must a request for review of an Academic Progress Concerns Panel decision be lodged?

**Likely cause:** retrieval: the expected page was at rank 9, and chat only gives the LLM the top 8

**Automatic:** fail (answer wrong, cited expected page no, 2 cited pages)

**Expected points:**
- [ ] Within 15 calendar days

**Expected source:** Study Regulations p18

**Answer:**

> The context states that students excluded by the Academic Progress Concerns Panel may appeal against the exclusion under the Academic Appeals procedures [1][2]. However, the context does not specify within what period a request for review of an Academic Progress Concerns Panel decision must be lodged.

**Citations:** [1] Postgraduate Research Regulations p7; [2] Postgraduate Research Regulations p8

**Your verdict:** 

## H26 (paraphrase): If my appeal as a final-year undergrad succeeds, could I be allowed to retake the whole year?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Yes: retaking the entire year is a possible outcome

**Expected source:** Academic Appeals p7

**Answer:**

> UG 4.3.2 states that an examination board may exceptionally offer a student the opportunity to repeat any non-Final Year on the same programme of study; this provision does not cover the Final Year [1]. MD 7.13 provides that, for MBChB registered students, if an appeal is successful the only option is to repeat the whole year of study (with Year 4 having an automatic right to repeat) [2]. Undergraduate Level 5, 6 & 7 outcomes include “Agreement to allow the student to retake the entire year” [3]. However, the context does not explicitly state that a successful appeal by a final-year undergraduate permits retaking the whole year.

**Citations:** [1] Undergraduate Assessment Regulations p10; [2] Medical Degree Assessment Regulations p13; [3] Academic Appeals p7

**Your verdict:** 

## H27 (fact): How must access and articulation partnerships be monitored?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Annual monitoring reported through Annual Programme Review

**Expected source:** Collaborative Teaching Partnerships p22

**Answer:**

> Access and articulation partnerships must be monitored as follows:
>
> - Annual monitoring by department(s) must be undertaken regarding the performance on a Lancaster University degree programme of students admitted from the access and articulation programme(s) concerned [1].
> - Performance monitoring must be benchmarked against all students in a degree programme cohort and also against appropriate peer groups [1].
> - Such annual monitoring should be reported as part of the regular Annual Programme Review (APR) process [1].
> - Access and articulation programmes should be included within the relevant departmental Periodic Quality Review process [2].
>
> Additionally, [3] states that Access, Articulation, Study Abroad/Exchange partnerships are normally considered low risk and are managed and monitored at departmental and faculty level with support and review provided by the International Office.

**Citations:** [1] Collaborative Teaching Partnerships p22; [2] Collaborative Teaching Partnerships p23; [3] Collaborative Teaching Partnerships p10

**Your verdict:** 

## H28 (paraphrase): Do the marks I got at my old uni count towards my degree class here?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] No: marks from elsewhere are not normally carried over

**Expected source:** Recognition of Prior Learning p9

**Answer:**

> No. According to the regulations, marks for credits achieved elsewhere are not normally carried into the programme and are not normally used in the calculations to determine the class of degree awarded [1]. There may be exceptions at the discretion of the exam board where consideration for grades to be transferred is permitted [1], but the general rule is that they do not count towards your degree class here.

**Citations:** [1] Recognition of Prior Learning p9

**Your verdict:** 

## H29 (fact): Where a programme has several external examiners, how should cohorts be sampled?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Each examiner looks at a different cohort

**Expected source:** External Examiner Procedures for Taught Programmes p12

**Answer:**

> Where there are several external examiners for a programme and the department decides that more than one cohort should be sampled, each individual external examiner should be asked to look at a different cohort. [1]

**Citations:** [1] External Examiner Procedures for Taught Programmes p12

**Your verdict:** 

## H30 (paraphrase): I heard about a European Doctorate, what is it?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] Involves working in more than one language
- [x] Involves time at institutions in more than one EU country

**Expected source:** Postgraduate Research Regulations p41

**Answer:**

> The European Doctorate is a qualification created by the Confederation of EU Rectors’ Conference (now the European University Association). It provides the opportunity to study for a qualification that meets criteria commonly understood to be met in a doctorate, using examination procedures widely recognised across Europe, involving an ability to work in more than one language, and entailing periods of time spent working in institutions across more than one EU member state [1]. It is also defined as a doctoral programme involving an element of study in another European Union country and study in another European language [2].
>
> Its characteristics are those of the traditional Lancaster PhD with the following amendments [1]:
> - The thesis should be reviewed by at least two academics from different higher education institutions in different EU countries, excluding the UK; at least one member of the exam board should come from an EU country other than the UK [1].
> - Part of the defence must take place in one of the official languages of the EU other than English [1].
> - The thesis must have been prepared partly as a result of a research period of at least one term spent at an institution in an EU country other than the UK [1].
>
> The European Doctorate is available in any of the areas in which the PhD is currently available at Lancaster, and is offered under the title of European Doctorate in XXXX, with postnominal letters of PhD [1][3].

**Citations:** [1] Postgraduate Research Regulations p41; [2] Postgraduate Research Regulations p29; [3] Postgraduate Research Regulations p42

**Your verdict:** 

## H31 (fact): Which modules must be passed for the award of a BSc (Hons) Chemistry?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] CHEM4061, CHEM5061, CHEM5062, CHEM6061 and CHEM6071

**Expected source:** Undergraduate Assessment Regulations p31

**Answer:**

> For the award of a BSc (Hons) Chemistry, students must pass all the modules CHEM4061, CHEM5061, CHEM5062, CHEM6061, and CHEM6071; these modules cannot be compensated [1].

**Citations:** [1] Undergraduate Assessment Regulations p31

**Your verdict:** 

## H32 (paraphrase): If I fail part of Year 3 in medicine, do I have to redo the whole year or can I just resit the bits I failed?

**Automatic:** pass (answer correct, cited expected page yes, 2 cited pages)

**Expected points:**
- [x] Targeted reassessment is possible for limited deficiencies

**Expected source:** Medical Degree Assessment Regulations p7; Medical Degree Assessment Regulations p10; Medical Degree Assessment Regulations p24; Medical Degree Assessment Regulations p25

**Answer:**

> For Year 3, the rules do not allow compensation or condonation between assessment components. Where the approved progression framework identifies only limited evidence deficits, targeted reassessment may be offered for the specific learning outcomes/components failed, but you must pass that reassessment and satisfy all other Year 3 progression requirements independently [1]. If you have not passed all assessments after the annual resit period, failed components cannot be carried into the next year; studies would be terminated with a right to appeal, and if the appeal succeeds the only option is to repeat the whole year [2].

**Citations:** [1] Medical Degree Assessment Regulations p7; [2] Medical Degree Assessment Regulations p14

**Your verdict:** 

## H33 (fact): Who is responsible for right to work checks for new external examiners?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] People and Organisational Effectiveness (POE)

**Expected source:** External Examiner Procedures for Taught Programmes p13

**Answer:**

> People and Organisational Effectiveness (POE) are responsible for managing right to work checks for each new external examiner [1]. POE-designated staff check the original documentation for authenticity and currency, complete relevant paperwork, and update HR records [1][1].

**Citations:** [1] External Examiner Procedures for Taught Programmes p13

**Your verdict:** 

## H34 (paraphrase): What do I need to get onto a PhD?

**Automatic:** pass (answer correct, cited expected page yes, 3 cited pages)

**Expected points:**
- [x] A good honours degree from a recognised university (or equivalent)

**Expected source:** Admissions p6

**Answer:**

> The regulations describe different routes, so the requirements depend on the type of PhD:
>
> - **Standard PhD:** Candidates must be good honours graduates of a recognised or comparable university, or hold equivalent qualifications and show evidence of exceptional ability or demonstrated ability in graduate studies [1]. Before registration, the university may also require the candidate to obtain a master’s degree (LLM, MA, MBA, MMus, MSc, or MRes) and/or complete other prescribed coursework or preparatory work satisfactorily [1].
>
> - **PhD by submission of published work:** Candidates must be members or past members of staff at Lancaster University or at one of its associated institutions/teaching partnerships (University of Cumbria, Blackburn College, and Blackpool and The Fylde College), or alumni of Lancaster University or one of those institutions [1][2]. Alumni must be graduates of at least five years’ standing and must already have a master’s degree or show evidence of research training or equivalent experience; in exceptional circumstances, other candidates may also be considered [1].
>
> - **PhD by coursework and thesis:** Candidates register at the outset for a PhD qualification and undertake taught courses specified by the department, normally completed within twenty-four months of first registration [3]. To be eligible for confirmation, they must submit written work in the taught courses (a proportion of publishable standard) and satisfy a departmental exam board that they are academically capable of completing a thesis [3].
>
> The context does not give a single universal entry requirement covering every PhD route, and it does not specify details such as English language requirements, references, or application procedures.

**Citations:** [1] Admissions p6; [2] Postgraduate Research Regulations p43; [3] Postgraduate Research Regulations p36

**Your verdict:** 

## H35 (fact): What are students required to do with their Lancaster email accounts?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Check them regularly for official communications

**Expected source:** Study Regulations p3

**Answer:**

> Students are required to regularly check their Lancaster email accounts for official communications and notifications of the status of their registration and studies. [1]

**Citations:** [1] Study Regulations p3

**Your verdict:** 

## H36 (paraphrase): How long does a course at a partner college last before it has to be approved again?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] Usually 5-6 years

**Expected source:** Course Design, Development and Approval p7

**Answer:**

> Programmes at teaching partnerships are validated for a specific number of years, usually 5–6 years, before they must be formally revalidated. [1]

**Citations:** [1] Course Design, Development and Approval p7

**Your verdict:** 

## H37 (fact): To whom are external examiners responsible?

**Automatic:** pass (answer correct, cited expected page yes, 1 cited pages)

**Expected points:**
- [x] To Lancaster University through the Committee of Senate

**Expected source:** External Examiner Procedures for Taught Programmes p8

**Answer:**

> External examiners are responsible to Lancaster University through the Committee of Senate [1][1].

**Citations:** [1] External Examiner Procedures for Taught Programmes p8

**Your verdict:** 
