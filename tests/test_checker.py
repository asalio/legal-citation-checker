"""Unit tests. Run:  python -m pytest tests/  (or: python tests/test_checker.py)"""

import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checker import check_text, extract_references, version_profile  # noqa: E402
import semantic  # noqa: E402
import verifier  # noqa: E402


def verdicts(text, matchers=None):
    return [(f.article, f.verdict) for f in check_text(text, matchers)]


# ---------- extraction ----------

def test_extracts_english_and_portuguese_forms():
    nums = [r[0] for r in extract_references("See Article 26(5), Art. 50(1)(a) and o artigo 99.º do Regulamento da IA.")]
    assert nums == [26, 50, 99]


def test_lists_and_ranges():
    assert [r[0] for r in extract_references("Articles 9, 10 and 11 apply.")] == [9, 10, 11]
    assert [r[0] for r in extract_references("Arts 13-15 apply.")] == [13, 14, 15]


def test_other_laws_are_skipped_or_tagged():
    refs = extract_references("Article 6 ECHR guarantees a fair trial. Article 22 GDPR applies.")
    assert [(r[0], r[4]) for r in refs] == [(22, "gdpr")]


def test_law_named_earlier_in_sentence_does_not_leak_to_next_sentence():
    refs = extract_references("Human oversight is in Article 14. Under the GDPR, Article 22 limits automated decisions.")
    assert [(r[0], r[4]) for r in refs] == [(14, "ai_act"), (22, "gdpr")]


def test_annex_points_are_not_articles():
    assert extract_references("Annex III, point 8 lists the administration of justice.") == []


# ---------- verdicts (keyword fallback, no corpus needed) ----------

def test_outdated_proposal_numbers():
    v = verdicts("Under Article 52 of the AI Act, providers must inform people that they are interacting with a chatbot.")
    assert v == [(52, "OUTDATED")]


def test_non_existent_article():
    assert verdicts("The right to explanation is in Article 120 of the AI Act.") == [(120, "NON_EXISTENT")]


def test_correct_citation():
    assert verdicts("Human oversight of high-risk AI systems is regulated in Article 14.") == [(14, "OK")]


def test_version_profile_counts_drift():
    f = check_text("Under Article 52, chatbots must disclose that they are AI. Human oversight is in Article 14.")
    p = version_profile(f)
    assert p["proposal"] == 1 and p["final"] == 1 and p["drift"]


def test_related_articles_follow_the_corrected_article():
    f = check_text("Deployers of high-risk AI systems must monitor the system and keep the logs under Article 29.")[0]
    assert f.verdict == "OUTDATED" and f.suggestion == 26
    assert [n for n, _, _ in f.related][:2] == [14, 27]


def test_possibly_missing_articles():
    from checker import possibly_missing
    t = "Member States must have at least one AI regulatory sandbox operational under Article 57. Deployers of high-risk AI systems must carry out a fundamental rights impact assessment."
    assert 27 in [n for n, _ in possibly_missing(t, check_text(t))]


def test_uncited_claims_get_a_suggested_article():
    from checker import missing_citations
    t = ("Deployers of high-risk AI systems must carry out a fundamental rights impact assessment before use. "
         "Human oversight is regulated in Article 14. This is an evolving area of law.")
    u = missing_citations(t)          # no official text loaded: falls back to the AI Act titles
    assert [x["article"] for x in u] == [27]


def test_best_passage_gives_a_quotable_sentence():
    m = fixture_matcher()
    if 50 not in m.corpus["articles"]:
        return
    q = m.best_passage("Providers must ensure people know they are interacting with an AI system.", 50)
    assert q and q in m.corpus["articles"][50]["text"].replace("\n", " ") or "interacting" in q


# ---------- official-text matching ----------

def fixture_matcher():
    c = json.loads((ROOT / "tests" / "fixture_corpus.json").read_text(encoding="utf-8"))
    c["articles"] = {int(k): v for k, v in c["articles"].items()}
    return semantic.Matcher(c, backend="tfidf")


def test_tfidf_matcher_flags_wrong_article():
    m = fixture_matcher()
    if 13 not in m.corpus["articles"] or 27 not in m.corpus["articles"]:
        return
    f = check_text("Article 13 of the AI Act requires deployers to carry out a fundamental rights impact assessment.",
                   {"ai_act": m})
    assert f[0].verdict == "MISMATCH" and f[0].suggestion == 27


def test_passages_respect_length_and_keep_title():
    text = " ".join(f"Sentence number {i} about logging and record keeping." for i in range(60))
    ps = semantic.passages("Record-Keeping", text)
    assert ps[0] == "Record-Keeping"
    assert all(p.startswith("Record-Keeping") for p in ps)
    assert all(len(p) <= semantic.CHUNK_CHARS + 120 for p in ps[1:])


def test_embedding_backend_scores_article_by_best_passage(monkeypatch=None):
    """A stand-in model: a passage 'matches' when it shares the claim's keyword."""
    import numpy as np

    class Fake:
        def __init__(self, *_): pass

        def encode(self, texts, **_):
            return np.array([[1.0, 0.0] if "secret-word" in t else [0.0, 1.0] for t in texts])

    mod = types.ModuleType("sentence_transformers"); mod.SentenceTransformer = Fake
    sys.modules["sentence_transformers"] = mod
    try:
        long_text = "Filler sentence. " * 200 + "The secret-word appears only at the end."
        corpus = {"articles": {1: {"title": "A", "text": long_text}, 2: {"title": "B", "text": "Nothing here."}}}
        m = semantic.Matcher(corpus, backend="embeddings")
        s = m.scores("secret-word")
        assert m.backend == "embeddings" and s[1] > s[2]   # found even though it is past the first 128 words
    finally:
        del sys.modules["sentence_transformers"]


# ---------- grounded AI check ----------

ART = "Deployers shall assign human oversight to natural persons who have the necessary competence, training and authority."


def test_verifier_accepts_verified_quote():
    out = verifier.verify("x", 26, "t", ART, call=lambda p: json.dumps(
        {"verdict": "SUPPORTED", "quote": "assign human oversight to natural persons", "reason": "r"}))
    assert out["verdict"] == "SUPPORTED" and out["quote_verified"]


def test_verifier_rejects_invented_quote():
    out = verifier.verify("x", 26, "t", ART, call=lambda p: json.dumps(
        {"verdict": "SUPPORTED", "quote": "deployers must pay a fine of 7% of turnover", "reason": "r"}))
    assert out["verdict"] == "UNCONFIRMED"


def test_verifier_rejects_unknown_verdict():
    out = verifier.verify("x", 26, "t", ART, call=lambda p: '{"verdict": "YES", "quote": "", "reason": ""}')
    assert out["verdict"] == "ERROR"


# ---------- answer collection ----------

def test_collect_with_stand_in_assistant(tmp=None):
    import collect, csv, tempfile, os
    out = os.path.join(tempfile.mkdtemp(), "a.csv")
    seen = []
    n = collect.collect(str(ROOT / "tests" / "question_pool_ai_act_en_sample.csv"), out, ["claude:m"], "baseline",
                        runs=2, limit=2, ask=lambda model, p: seen.append(p) or "See Article 14 on human oversight.")
    again = collect.collect(str(ROOT / "tests" / "question_pool_ai_act_en_sample.csv"), out, ["claude:m"], "baseline",
                            runs=2, limit=2, ask=lambda model, p: "x")
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert n == 4 and again == 0 and len(rows) == 4 and {r["run"] for r in rows} == {"1", "2"}


# ---------- version 2: other laws, mentions, clauses, fixes, what is missing ----------

def official(law, lang="en"):
    c = semantic.load_corpus(law, lang)
    return semantic.Matcher(c, backend="tfidf") if c else None


def test_national_codes_are_not_read_as_ai_act():
    t = "Código Civil, Arts. 798 and 799(1). Nos termos do artigo 799.º do Código Civil, presume-se a culpa."
    assert extract_references(t) == []
    t2 = "Convention for the Protection of Human Rights and Fundamental Freedoms, Art. 6."
    assert extract_references(t2) == []


def test_code_of_practice_is_not_another_law():
    refs = extract_references("The code of practice is addressed in Article 56.")
    assert [(r[0], r[4]) for r in refs] == [(56, "ai_act")]


def test_bare_table_cells_and_source_lists_are_mentions_not_claims():
    v = verdicts("Art. 29\n\nAdopted text Art. 43 Art. 19\n\nRegulation (EU) 2024/1689, in particular Arts. 4, 6, 14, 25, 26 and 27.")
    assert {x for _, x in v} == {"NO_CLAIM"}


def test_quoted_example_citation_is_a_mention():
    v = verdicts('The tool finds forms such as "Article 26" and "Art. 50(1)" in a text.')
    assert {x for _, x in v} == {"NO_CLAIM"}


def test_each_citation_in_a_sentence_gets_its_own_claim():
    m = official("gdpr")
    if m is None:
        return
    t = ("Candidates have the right to obtain a copy of their data under Article 15 GDPR and the right to data "
         "portability under Article 15 GDPR as well.")
    f = check_text(t, {"gdpr": m})
    assert [(x.article, x.verdict, x.suggestion) for x in f] == [(15, "OK", None), (15, "MISMATCH", 20)]


def test_apply_fixes_changes_only_the_number():
    from checker import apply_fixes
    t = "Fines are set out in Article 71. Human oversight is regulated in Article 14."
    fixed, changes = apply_fixes(t, check_text(t))
    assert fixed == "Fines are set out in Article 99. Human oversight is regulated in Article 14." and len(changes) == 1


def test_missing_citations_for_another_law():
    from checker import missing_citations
    m = official("dsa")
    if m is None:
        return
    t = ("The platform is a very large online platform under the DSA. It must carry out an assessment of systemic "
         "risks at least once every year, and it must provide an easy notice and action mechanism.")
    assert [(u["law"], u["article"]) for u in missing_citations(t, {"dsa": m})] == [("dsa", 34), ("dsa", 16)]


def test_portuguese_language_detection():
    from checker import detect_lang
    assert detect_lang("Nos termos do artigo 50.º do Regulamento da IA, os prestadores devem informar as pessoas.") == "pt"
    assert detect_lang("Under Article 50 of the AI Act, providers must inform people.") == "en"


def test_documents_read_text_and_refuse_images():
    import documents
    assert documents.read_upload("a.txt", "Article 50 of the AI Act applies to chatbots.".encode()) .startswith("Article 50")
    try:
        documents.read_upload("a.png", b"x")
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("ok  ", name)
            except Exception as e:  # noqa: BLE001
                fails += 1; print("FAIL", name, "-", e)
    sys.exit(1 if fails else 0)
