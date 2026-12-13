"""
Quotation check
===============

When a text puts words of the law in quotation marks ("Article 26 provides that “deployers shall assign
human oversight …”"), this module checks that those words really are in the official text of the cited
article, word for word.

For every quotation of at least MIN_WORDS words it returns one of:

  QUOTED_EXACTLY        the words are in the cited article (or, with no article cited, somewhere in the law)
  WORDING_DIFFERS       the cited article says something close, but not these words; the official wording
                        is shown with the differences marked (often an older version of the law)
  FROM_ANOTHER_ARTICLE  the words are in a different article of the same law; that article is suggested
  NOT_FOUND             the words are not in the law (only judged when the text cites an article for them)

Matching ignores case, punctuation, the style of quotation marks and dashes, and line breaks. An ellipsis
("…", "...", "[…]") in a quotation marks left-out words: the parts around it must appear in that order.
The official text is the only reference: nothing here knows what any article says.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field, asdict

from checker import _extract, _sentences, guess_default_law
from laws import NAMES

MIN_WORDS = 8          # shorter quotations are usually terms ("deployer"), not quotations of the law
CLOSE_CITED = 0.60     # similarity that counts as "the same passage, other wording" in the cited article
CLOSE_OTHER = 0.85     # stricter, for finding the passage in an article that was not cited

QUOTE = re.compile(r"“([^”]{20,1500})”|\"([^\"]{20,1500})\"|«([^»]{20,1500})»|„([^“”]{20,1500})[“”]")
ELLIPSIS = re.compile(r"\[\s*(?:\.\.\.|…)\s*\]|\(\s*(?:\.\.\.|…)\s*\)|\.\.\.|…")

LABEL = {
    "QUOTED_EXACTLY": "Quoted exactly",
    "WORDING_DIFFERS": "Wording differs",
    "FROM_ANOTHER_ARTICLE": "From another article",
    "NOT_FOUND": "Not in the law",
}


@dataclass
class QuoteFinding:
    quote: str                       # the quoted words as they appear in the text
    start: int                       # position of the quoted words in the text (without the quotation marks)
    end: int
    sentence: str
    law: str
    cited_article: int | None        # the article the text attributes the words to, if any
    verdict: str
    cite_start: int = -1             # position of that article number in the text (to correct it)
    cite_end: int = -1
    found_article: int | None = None # where the words (or the closest passage) are in the official text
    official: str = ""               # the official wording of that passage
    score: float = 0.0               # similarity with that passage, 0 to 1
    diff: list = field(default_factory=list)   # [(op, quoted words, official words)], op = equal/replace/delete/insert
    explanation: str = ""

    def as_dict(self):
        return asdict(self)


# --------------------------------------------------------------------------------------
# Words, without case, punctuation or typographic variants
# --------------------------------------------------------------------------------------

def _norm_word(w: str) -> str:
    w = unicodedata.normalize("NFKC", w).lower()
    w = w.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"^[^\w]+|[^\w]+$", "", w)


def _words(text: str) -> tuple[list[str], list[str]]:
    """(normalised words, original words) of a text, aligned index by index."""
    norm, orig = [], []
    for tok in text.split():
        n = _norm_word(tok)
        if n:
            norm.append(n)
            orig.append(tok)
    return norm, orig


def _fragments(quote: str) -> list[list[str]]:
    """The quotation's words, split at ellipses into the parts that must appear in order."""
    return [f for f in (_words(part)[0] for part in ELLIPSIS.split(quote)) if f]


def _find(seq: list[str], frag: list[str], start: int = 0) -> int:
    n = len(frag)
    for i in range(start, len(seq) - n + 1):
        if seq[i:i + n] == frag:
            return i
    return -1


def _exact(article_words: list[str], frags: list[list[str]]) -> tuple[int, int] | None:
    """(first word, end) of the passage if every fragment appears, in order; else None."""
    pos, first = 0, None
    for f in frags:
        i = _find(article_words, f, pos)
        if i < 0:
            return None
        first = i if first is None else first
        pos = i + len(f)
    return first, pos


def _closest(article_words: list[str], q: list[str]) -> tuple[float, int, int]:
    """(similarity, start, end) of the passage of the article most like the quotation. Candidate passages
    are anchored on runs of words the two share, so a long article costs a few comparisons, not thousands."""
    if not q or not article_words:
        return 0.0, 0, 0
    best = (0.0, 0, 0)
    sm = difflib.SequenceMatcher(None, q, article_words, autojunk=False)
    starts = {max(0, b - a) for a, b, size in sm.get_matching_blocks() if size >= 2}
    for s in starts:
        for length in {len(q), int(len(q) * 1.25), max(1, int(len(q) * 0.8))}:
            window = article_words[s:s + length]
            r = difflib.SequenceMatcher(None, q, window, autojunk=False).ratio()
            if r > best[0]:
                best = (r, s, s + len(window))
    return best


def _diff(q_orig: list[str], q: list[str], o_orig: list[str], o: list[str]) -> list:
    ops = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, q, o, autojunk=False).get_opcodes():
        ops.append((op, " ".join(q_orig[i1:i2]), " ".join(o_orig[j1:j2])))
    return ops


# --------------------------------------------------------------------------------------
# Finding quotations and the article they are attributed to
# --------------------------------------------------------------------------------------

def find_quotations(text: str, default_law: str | None = None) -> list[dict]:
    """Every quotation of at least MIN_WORDS words, with the law and article the text attributes it to:
    the citation closest to it in the same sentence, else (no citation) the document's main law."""
    default_law = default_law or guess_default_law(text)
    refs = [r for r in _extract(text, default_law) if r["law"]]
    sents = _sentences(text)
    out = []
    for m in QUOTE.finditer(text):
        g = next(i for i in range(1, 5) if m.group(i) is not None)
        quote, qs, qe = m.group(g), m.start(g), m.end(g)
        if len(_words(quote)[0]) < MIN_WORDS:
            continue
        s0, e0, sent = next(((s, e, p) for s, e, p in sents if s <= qs < e), (0, len(text), text))
        same = [r for r in refs if s0 <= r["start"] < max(e0, qe) and not (qs <= r["start"] < qe)]
        if same:
            r = min(same, key=lambda r: min(abs(r["start"] - qs), abs(r["start"] - qe)))
            law, art, cs, ce = r["law"], r["n"], r["start"], r["end"]
        else:
            law, art, cs, ce = default_law, None, -1, -1
        out.append({"quote": quote, "start": qs, "end": qe, "sentence": sent.strip(), "law": law, "article": art,
                    "cite_start": cs, "cite_end": ce})
    return out


# --------------------------------------------------------------------------------------
# Checking a quotation against the official text
# --------------------------------------------------------------------------------------

def _articles(source) -> dict | None:
    """Articles of a law from a Matcher (semantic.py) or a corpus dict: {number: {"title", "text"}}."""
    if source is None:
        return None
    corpus = getattr(source, "corpus", source)
    return {int(k): v for k, v in corpus.get("articles", {}).items()}


def check_quotation(quote: str, law: str, cited: int | None, source) -> dict:
    """Verdict for one quotation against the official text of `law` (a Matcher or a corpus dict)."""
    arts = _articles(source)
    name = NAMES.get(law, law)
    if not arts:
        return {"verdict": "NOT_FOUND", "explanation": f"No official text of the {name} is loaded."}
    frags = _fragments(quote)
    q = [w for f in frags for w in f]
    q_orig = _words(" ".join(ELLIPSIS.split(quote)))[1]
    tokens = {n: _words(a["text"]) for n, a in arts.items()}

    def found(n, span, verdict, explanation, score=1.0):
        s, e = span
        exact = score == 1.0
        if not exact:   # show the official passage to the end of its sentence, or else of its clause
            orig, e0 = tokens[n][1], e
            while e < len(orig) and e - s < len(q) + 12 and not re.search(r"[.;:]$", orig[e - 1]):
                e += 1
            if not re.search(r"[.;:]$", orig[e - 1]):
                commas = [i for i in range(e0, e) if orig[i].endswith(",")]
                e = commas[-1] + 1 if commas else e
        o, o_orig = tokens[n][0][s:e], tokens[n][1][s:e]
        return {"verdict": verdict, "found_article": n, "official": " ".join(o_orig), "score": round(score, 2),
                "diff": [] if exact else _diff(q_orig, q, o_orig, o),
                "explanation": explanation}

    # 1. word for word in the cited article
    if cited in arts:
        span = _exact(tokens[cited][0], frags)
        if span:
            return found(cited, span, "QUOTED_EXACTLY",
                         f"These words are in Article {cited} of the {name}, word for word.")
    # 2. word for word in another article
    for n in sorted(arts):
        if n == cited:
            continue
        span = _exact(tokens[n][0], frags)
        if span:
            if cited is None:
                return found(n, span, "QUOTED_EXACTLY", f"These words are in Article {n} of the {name}, word "
                                                         "for word (the text cites no article for them).")
            return found(n, span, "FROM_ANOTHER_ARTICLE",
                         f"These words are not in Article {cited}. They are in Article {n} "
                         f"({arts[n]['title']}).")
    # 3. close wording in the cited article: same passage, different words (often an older version)
    if cited in arts:
        score, s, e = _closest(tokens[cited][0], q)
        if score >= CLOSE_CITED:
            return found(cited, (s, e), "WORDING_DIFFERS",
                         f"Article {cited} contains a similar passage, but not these words. Compare with the "
                         "official wording below; the quotation may follow an earlier version or a paraphrase.",
                         score)
    # 4. close wording somewhere else in the law
    best = max(((n,) + _closest(tokens[n][0], q) for n in arts), key=lambda x: x[1])
    n, score, s, e = best
    if score >= CLOSE_OTHER:
        if cited is None or n == cited:
            return found(n, (s, e), "WORDING_DIFFERS",
                         f"Article {n} contains a similar passage, but not these words.", score)
        return found(n, (s, e), "FROM_ANOTHER_ARTICLE",
                     f"These words are not in Article {cited}. A similar passage is in Article {n} "
                     f"({arts[n]['title']}), with different wording.", score)
    where = f"Article {cited} or anywhere else in the {name}" if cited in arts else f"the {name}"
    if cited is not None and cited not in arts:
        where = f"the {name} (which has no Article {cited})"
    return {"verdict": "NOT_FOUND", "found_article": None, "official": "", "score": round(score, 2), "diff": [],
            "explanation": f"These words are not in {where}. Check the source of the quotation."}


def check_quotations(text: str, sources: dict, default_law: str | None = None) -> list[QuoteFinding]:
    """Check every quotation in the text. sources: {law: Matcher or corpus dict} (the official texts)."""
    out = []
    for q in find_quotations(text, default_law):
        r = check_quotation(q["quote"], q["law"], q["article"], sources.get(q["law"]))
        if q["article"] is None and r["verdict"] == "NOT_FOUND":
            continue   # a quotation with no article cited may quote anyone (a client, a judgment): not judged
        out.append(QuoteFinding(quote=q["quote"], start=q["start"], end=q["end"], sentence=q["sentence"],
                                law=q["law"], cited_article=q["article"], verdict=r["verdict"],
                                cite_start=q["cite_start"], cite_end=q["cite_end"],
                                found_article=r.get("found_article"), official=r.get("official", ""),
                                score=r.get("score", 0.0), diff=r.get("diff", []),
                                explanation=r.get("explanation", "")))
    return out


def quote_edits(text: str, findings: list[QuoteFinding], choice: dict[int, str]) -> list[tuple[int, int, str, str]]:
    """Edits for checker.apply_fixes(extra=...), as (start, end, new text, description of the change).
    choice: {index: "wording"} replaces a differing quotation with the official wording;
    {index: "citation"} changes the cited article number to the article the words are really in."""
    edits = []
    for i, f in enumerate(findings):
        name = NAMES.get(f.law, f.law)
        if choice.get(i) == "wording" and f.verdict == "WORDING_DIFFERS" and f.official:
            edits.append((f.start, f.end, f.official,
                          f"{name}: quotation of Article {f.found_article} replaced with the official wording"))
        elif choice.get(i) == "citation" and f.verdict == "FROM_ANOTHER_ARTICLE" and f.found_article \
                and f.cite_start >= 0 and text[f.cite_start:f.cite_end] == str(f.cited_article):
            edits.append((f.cite_start, f.cite_end, str(f.found_article),
                          f"{name}: Article {f.cited_article} → Article {f.found_article} (where the quoted words are)"))
    return edits


def diff_html(f: QuoteFinding) -> str:
    """The official wording with the differences marked: <del> = in the quotation but not in the law,
    <ins> = in the law but not in the quotation."""
    import html
    if not f.diff:
        return html.escape(f.official)
    parts = []
    for op, q, o in f.diff:
        if op == "equal":
            parts.append(html.escape(o))
        if op in ("replace", "delete") and q:
            parts.append(f"<del>{html.escape(q)}</del>")
        if op in ("replace", "insert") and o:
            parts.append(f"<ins>{html.escape(o)}</ins>")
    return " ".join(parts)
