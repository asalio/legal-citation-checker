# Tests written for the revised candidate (not part of the released tool's test suite).
from checker import check_text


# --- which words belong to which citation (added after the December 2026 pilot) ---

def _verdicts(text):
    return {(f.article, f.verdict) for f in check_text(text)}


def test_bracketed_citations_are_judged_on_their_own_words():
    t = "Draw up an EU declaration of conformity (Article 47) and affix the CE marking (Article 48)."
    assert not [f for f in check_text(t) if f.verdict in ("MISMATCH", "OUTDATED")]


def test_a_range_of_articles_is_not_judged_member_by_member():
    t = "The system must comply with the requirements in Section 2 (Articles 8–15, covering risk management and data governance)."
    assert all(f.verdict == "NO_CLAIM" for f in check_text(t))


def test_a_sentence_that_rejects_the_number_is_not_flagged():
    t = "In the final text of the AI Act, Article 51 does not concern registration in the EU database."
    assert not [f for f in check_text(t) if f.verdict in ("MISMATCH", "OUTDATED")]


def test_a_cross_reference_to_the_better_matching_article_is_not_flagged():
    t = "The evaluation and review of the Regulation are provided for in Article 112, and not in Article 84."
    assert not [f for f in check_text(t) if f.verdict in ("MISMATCH", "OUTDATED")]


def test_a_wrong_article_in_pointer_position_is_still_flagged():
    t = "The registration takes place in the EU database established under Article 60, subject to specific exceptions."
    assert (60, "OUTDATED") in _verdicts(t) or (60, "MISMATCH") in _verdicts(t)


def test_an_article_of_another_regulation_is_not_checked_against_the_ai_act():
    t = "A Comissão designa estruturas para as atividades previstas no artigo 21.º, n.º 6, do Regulamento (UE) 2019/1020."
    assert not check_text(t)
