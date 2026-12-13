"""Quotation check (quotes.py). Uses the official texts in data/; skipped if they are not loaded.
The expected results were verified against the consolidated AI Act (CELEX 02024R1689-20260727)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import quotes  # noqa: E402
import semantic  # noqa: E402
from checker import apply_fixes  # noqa: E402

AI_EN = semantic.load_corpus("ai_act", "en")
needs_text = pytest.mark.skipif(AI_EN is None, reason="official AI Act text not loaded")


def one(text):
    found = quotes.check_quotations(text, {"ai_act": AI_EN})
    assert len(found) == 1, found
    return found[0]


@needs_text
def test_exact_quotation_of_the_cited_article():
    f = one('Under Article 50(1) of the AI Act, "providers shall ensure that AI systems intended to interact directly '
            'with natural persons are designed and developed in such a way that the natural persons concerned are '
            'informed that they are interacting with an AI system".')
    assert (f.verdict, f.cited_article, f.found_article) == ("QUOTED_EXACTLY", 50, 50)


@needs_text
def test_changed_words_are_reported_with_the_official_wording():
    f = one('Article 26 provides that "deployers shall assign human oversight to natural persons who have the '
            'necessary competence and experience".')
    assert f.verdict == "WORDING_DIFFERS" and f.found_article == 26
    assert any(op != "equal" and "experience" in q for op, q, _ in f.diff)       # the quoted word not in the law
    assert "training" in f.official                                              # the law's own words


@needs_text
def test_quotation_from_another_article_points_to_it():
    f = one('Article 14 states that "high-risk AI systems shall be accompanied by instructions for use in an '
            'appropriate digital format".')
    assert (f.verdict, f.cited_article, f.found_article) == ("FROM_ANOTHER_ARTICLE", 14, 13)


@needs_text
def test_invented_quotation_is_not_found():
    f = one('Article 9 provides that "every provider must publish its training data on a public website within '
            'thirty days".')
    assert f.verdict == "NOT_FOUND"


@needs_text
def test_ellipsis_allows_left_out_words():
    f = one("Article 26 says that “deployers shall assign human oversight to natural persons […] as well as "
            "the necessary support”.")
    assert f.verdict == "QUOTED_EXACTLY"


@needs_text
def test_quotation_of_someone_else_with_no_article_is_not_judged():
    assert quotes.check_quotations("The client called the firm “a very good company with excellent people and "
                                   "long experience”.", {"ai_act": AI_EN}) == []


def test_short_quoted_terms_are_not_quotations():
    assert quotes.find_quotations('Under Article 3, a "deployer" is defined broadly.') == []


@needs_text
def test_fixes_replace_wording_and_citation():
    text = ('Article 26 provides that "deployers shall assign human oversight to natural persons who have the '
            'necessary competence and experience". Article 14 states that "high-risk AI systems shall be accompanied '
            'by instructions for use in an appropriate digital format".')
    found = quotes.check_quotations(text, {"ai_act": AI_EN})
    edits = quotes.quote_edits(text, found, {0: "wording", 1: "citation"})
    fixed, changes = apply_fixes(text, [], extra=edits)
    assert "competence, training and authority" in fixed and "Article 13 states" in fixed and len(changes) == 2
