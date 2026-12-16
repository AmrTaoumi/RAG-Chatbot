"""Checks the details a question embedding blurs, before a semantic cache hit is accepted (T2-7).

bge-small scores "...with mitigating circumstances?" and "...without mitigating circumstances?" at 0.986,
because the topic is the same. So a hit also needs both questions to have the same numbers, the same
negation, and the same side of each opposite pair. Scores and pairs: docs/features/cache-similarity-tuning.md.
"""

import re

NUMBER_WORDS = set(
    "zero one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty hundred "
    "first second third fourth once twice half".split()
)
NEGATIONS = set("not no never without cannot none nor".split())
# each set is one side of an opposite pair, so "passed" and "failed" are different details
OPPOSITES = [
    {"pass", "passed", "passing"},
    {"fail", "failed", "failing"},
    {"undergraduate", "undergraduates"},
    {"postgraduate", "postgraduates"},
    {"before"},
    {"after"},
    {"early"},
    {"late", "lateness"},
    {"full", "fulltime"},
    {"part", "parttime"},
    {"taught"},
    {"research"},
    {"phd", "phds", "doctorate", "doctoral"},
    {"mphil"},
    {"exam", "exams", "examination", "examinations"},
    {"coursework"},
]


def words(question):
    # "can't" and "don't" count as "not"
    return set(re.findall(r"[a-z]+|\d+", question.lower().replace("n't", " not")))


def details(question):
    found = words(question)
    numbers = {w for w in found if w.isdigit() or w in NUMBER_WORDS}
    negated = bool(found & NEGATIONS)
    opposites = {i for i, side in enumerate(OPPOSITES) if found & side}
    return numbers, negated, opposites


def same_details(question, cached_question):
    return details(question) == details(cached_question)
