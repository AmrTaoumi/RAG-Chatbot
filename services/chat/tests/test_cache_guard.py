import pytest

from cache_guard import same_details


@pytest.mark.parametrize(
    "question, cached_question",
    [
        ("What counts as plagiarism?", "What is considered plagiarism?"),
        ("Can I resit a failed module?", "Am I allowed to retake a module I failed?"),
        ("What is the penalty for late coursework?", "How many marks do I lose for late coursework?"),
        ("Can't I resit this?", "Can I not resit this?"),
        ("What happens if I miss 5 classes?", "What happens if I miss 5 lectures?"),
        ("How long is a full-time PhD?", "How long is a full time PhD?"),
        ("Can I resit an exam?", "Can I retake an examination?"),
    ],
)
def test_same_details_can_be_a_hit(question, cached_question):
    assert same_details(question, cached_question)


@pytest.mark.parametrize(
    "question, cached_question",
    [
        ("What happens if I miss classes?", "What happens if I miss 5 classes?"),
        ("What happens if I fail one module?", "What happens if I fail two modules?"),
        ("Is the penalty 10 marks?", "Is the penalty 5 marks?"),
        ("Can I submit with mitigating circumstances?", "Can I submit without mitigating circumstances?"),
        ("Can I resit?", "Can't I resit?"),
        ("Can I resit a failed exam?", "Can I resit an exam I passed?"),
        ("Can undergraduate students get extensions?", "Can postgraduate students get extensions?"),
        ("Can I appeal before the exam board?", "Can I appeal after the exam board?"),
        ("Can I submit coursework early?", "Can I submit coursework late?"),
        ("How long is a full-time PhD?", "How long is a part-time PhD?"),
        ("What is the pass mark for a taught Masters module?", "What is the pass mark for a research Masters module?"),
        ("How long can I be registered for a PhD?", "How long can I be registered for an MPhil?"),
        ("Can I get an extension for my exam?", "Can I get an extension for my coursework?"),
    ],
)
def test_different_details_are_a_miss(question, cached_question):
    assert not same_details(question, cached_question)
