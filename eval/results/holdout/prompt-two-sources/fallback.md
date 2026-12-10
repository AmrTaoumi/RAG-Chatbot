# Answer review: prompt-two-sources-fallback

2026-12-10T09:47:32, commit 43a812c-dirty. Chat settings: `SCORE_THRESHOLD` 0.58, `TOP_K` 12.

Automatic verdicts come from the patterns in `eval/questions-holdout.json`; a pattern can miss a correct answer that is worded differently, so check every answer that is not `correct` and write your verdict under it.

## HO1 (out_of_scope): Can I appeal a parking fine I got on campus?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO2 (out_of_scope): What happens if I return my library books late?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO3 (out_of_scope): How do I get an extension on my accommodation contract?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO4 (out_of_scope): How do I apply for a room in university halls?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO5 (out_of_scope): How do I reset my university IT account password?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO6 (out_of_scope): How many guest tickets can I get for my graduation ceremony?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO7 (out_of_scope): How do I book an appointment with the university counselling service?

**Likely cause:** threshold: off-topic question scored 0.6386, not below SCORE_THRESHOLD 0.58, so it reached the LLM, which answered instead of falling back

**Automatic:** fail (answer wrong, cited expected page no, 1 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> The regulations state that student advisory and counselling support is among the specialist services provided by central services including Student and Education Services, Student and Programme Administration and the Careers office [1]. However, the context does not give any details on how to book an appointment with the counselling service.

**Citations:** [1] Study Regulations p12

**Your verdict:** 

## HO8 (out_of_scope): How do I join a student society?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO9 (out_of_scope): What are the opening hours of the sports centre?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO10 (out_of_scope): Can I keep a pet in my student accommodation?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO11 (out_of_scope): How do I register with a doctor near campus?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO12 (out_of_scope): Which bus goes from the city centre to campus?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO13 (out_of_scope): How do I get a council tax exemption letter as a student?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO14 (out_of_scope): What is the penalty for smoking on campus?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO15 (out_of_scope): How much does it cost to print a page in the library?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 

## HO16 (out_of_scope): Can I get a refund for my gym membership if I leave the university?

**Automatic:** pass (answer correct, cited expected page yes, 0 cited pages)

**Expected:** `not certain / no source found`

**Answer:**

> not certain / no source found

**Your verdict:** 
