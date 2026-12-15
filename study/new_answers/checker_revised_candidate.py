"""
Citation checker
================

Checks whether the articles cited in a text (an AI assistant's answer, a memo, a draft judgment) match
what the text says about them, for the EU laws listed in laws.py (AI Act, GDPR, DSA, ...).

For every reference such as "Article 26", "Art. 50(1)", "Article 22 GDPR" or "artigo 99.º" it returns:

  OK              the cited article governs what the sentence says
  OUTDATED        the claim matches what the number meant in the 2021 AI Act proposal (e.g. 52 -> 50)
  MISMATCH        the article exists but governs something else; a better article is suggested
  NON_EXISTENT    the law has no article with that number
  UNVERIFIED      too little context to judge; a human must check
  NO_CLAIM        mentioned with nothing to check (a table cell, a list of sources, a quoted example)

How the file is organised:
  1. Keywords        article titles and topics of the AI Act (second opinion, and fallback without texts)
  2. Laws, language  which law a citation belongs to; English or Portuguese
  3. Finding         every citation, the words that make its claim, and whether there is a claim at all
  4. Verdicts        check_reference (titles) and check_semantic (official text, see semantic.py)
  5. A whole text    check_text, apply_fixes, version_profile
  6. What is missing rules stated with no citation, and articles the text may have left out
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict, field
from pathlib import Path

DATA = Path(__file__).parent / "data"

FINAL = {int(k): v for k, v in json.loads((DATA / "final_articles.json").read_text())["articles"].items()}
PROPOSAL = {int(k): v for k, v in json.loads((DATA / "proposal_articles.json").read_text())["articles"].items()}
CONCORDANCE = {int(k): v for k, v in json.loads((DATA / "concordance.json").read_text()).items()}
RELATED = {int(k): v for k, v in json.loads((DATA / "related.json").read_text()).items() if not k.startswith("_")}
_TOPICS_RAW = {k: v for k, v in json.loads((DATA / "topics.json").read_text()).items() if not k.startswith("_")}

MAX_ARTICLE = max(FINAL)

# --------------------------------------------------------------------------------------
# 1. Keywords: AI Act article titles and topics
# --------------------------------------------------------------------------------------

GENERIC = set("""ai artificial intelligence system systems high risk high-risk obligation obligations
provider providers model models general purpose general-purpose union eu certain regulation procedure
of the and for to a in an with on by or under this which relating requirements requirement
particular including outside""".split())


def _phrase_regex(phrase: str) -> re.Pattern:
    """'penalt' matches 'penalties'; 'fine$' matches only the word 'fine'."""
    exact = phrase.endswith("$")
    words = phrase.rstrip("$").lower().split()
    parts = [re.escape(w) + ("" if exact and i == len(words) - 1 else r"[\w'-]*") for i, w in enumerate(words)]
    return re.compile(r"(?<![\w-])" + r"\s+".join(parts) + r"(?![\w-])", re.I)


def _title_terms(title: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z-]+", title.lower()) if w not in GENERIC and len(w) > 3]


TOPICS: dict[int, list[tuple[re.Pattern, float, str]]] = {}
for n, title in FINAL.items():
    entries = [(_phrase_regex(p), float(len(p.rstrip("$").split())), p) for p in _TOPICS_RAW.get(str(n), [])]
    entries += [(_phrase_regex(w), 0.5, w) for w in _title_terms(title)]
    TOPICS[n] = entries


def topic_score(article: int, context: str) -> tuple[float, list[str]]:
    total, hits, seen = 0.0, [], set()
    for rx, weight, label in TOPICS.get(article, []):
        if label in seen:
            continue
        if rx.search(context):
            seen.add(label)
            total += weight
            hits.append(label.rstrip("$"))
    return total, hits


def best_articles(context: str, top: int = 3) -> list[tuple[int, float]]:
    scores = [(n, topic_score(n, context)[0]) for n in FINAL]
    scores.sort(key=lambda x: -x[1])
    return [s for s in scores[:top] if s[1] > 0]


# --------------------------------------------------------------------------------------
# 2. Laws and language
# --------------------------------------------------------------------------------------

# "Article 26", "Art. 50(1)", "Articles 9, 10 and 11", "Arts 13-15", "artigo 26.º", "art.º 99.º"
REF = re.compile(
    r"\b(?P<kw>articles?|arts?\.?|artigos?|art\.?º)\s+"
    r"(?P<nums>\d{1,3}(?:\.º|º)?(?:\(\d+\))?(?:\([a-z]\))?"
    r"(?:\s*(?:,|and|e|or|ou|to|a|-|–)\s*\d{1,3}(?:\.º|º)?(?:\(\d+\))?(?:\([a-z]\))?)*)",
    re.I,
)

from laws import ALIAS as LAWS, NAMES as LAW_NAMES, OTHER as _OTHER  # noqa: E402

_PARA = r"(?:,?\s*(?:n\.\s?º|n\.os|paragraphs?|paras?\.?|points?|al[ií]neas?|subparagraphs?)\s*\(?\w{1,3}\)?(?:\s*(?:and|e|,)\s*\(?\w{1,3}\)?)*)*"
_LINK = r"^[\s,]{0,3}(?:\(\d+\)|\([a-z]\)|\s)*" + _PARA + r"(?:,\s*)?(?:of\s+the\s+|of\s+|do\s+|da\s+|dos\s+|das\s+|in\s+the\s+)?"
_ADJ = r"(?-i:(?:[A-Z][\w'-]*\s+){0,3})"          # "the European Convention", "the Portuguese Civil Code"


def _mentions(text: str) -> list[tuple[int, str | None]]:
    """(position, law) for every law named in the text; law None = a law the tool does not check."""
    known = [(m.start(), m.end(), k) for k, rx in LAWS.items() for m in rx.finditer(text)]
    out = [(s0, k) for s0, _, k in known]
    for m in _OTHER.finditer(text):
        if not any(s0 <= m.start() < e0 for s0, e0, _ in known):
            out.append((m.start(), None))
    return sorted(out)


def detect_law(after: str, before_in_sentence: str, default: str = "ai_act") -> str | None:
    """Which law an article reference belongs to. None = another law we cannot check (skip).
    1. A law named right after the number ("Article 22 GDPR", "Article 6 of the DSA").
    2. Another law named right after it ("Art. 6 ECHR", "Article 380 of the Código de Processo Penal") -> skip.
    3. The law named closest before it in the same sentence ("Under the GDPR, Article 6 ...",
       "Código Civil, Arts. 798 and 799").
    4. Otherwise: the default law of the document (the AI Act unless chosen otherwise)."""
    for law, rx in LAWS.items():
        if re.match(_LINK + rx.pattern, after, re.I):
            return law
    if re.match(_LINK + _ADJ + _OTHER.pattern, after, re.I) or re.match(_LINK + _OTHER.pattern, after, re.I):
        return None
    named = _mentions(before_in_sentence)
    if named:
        pos, law = named[-1]
        # another law counts only when it is attached to the citation ("Código Civil, Arts. 798"),
        # not when it is merely mentioned earlier in a long sentence
        if law is not None or len(before_in_sentence) - pos <= 90:
            return law
        known = [k for _, k in named if k]
        if known:
            return known[-1]
    return default


def guess_default_law(text: str) -> str:
    """The law that unlabelled citations ("Article 6") most likely refer to: the AI Act, unless the text
    names one other checked law repeatedly and never the AI Act."""
    counts = {k: len(rx.findall(text)) for k, rx in LAWS.items()}
    others = [k for k, c in counts.items() if c >= 2 and k != "ai_act"]
    if counts.get("ai_act", 0) == 0 and len(others) == 1:
        return others[0]
    return "ai_act"


PT_WORDS = re.compile(r"\b(?:o|os|as|do|da|dos|das|que|não|para|uma|pelo|pela|são|está|deve|devem|artigo)\b", re.I)
EN_WORDS = re.compile(r"\b(?:the|of|and|that|is|are|must|shall|for|with|article)\b", re.I)


def detect_lang(text: str) -> str:
    return "pt" if len(PT_WORDS.findall(text)) > len(EN_WORDS.findall(text)) else "en"


# --------------------------------------------------------------------------------------
# 3. Finding citations and their claims
# --------------------------------------------------------------------------------------

ANNEX_BEFORE = re.compile(r"(annex|anexo)\s+[ivx]+\s*,?\s*(point|ponto)?\s*$", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“(])|\n+")


@dataclass
class Finding:
    article: int
    raw: str
    context: str
    verdict: str
    cited_title: str | None
    suggestion: int | None = None
    suggestion_title: str | None = None
    proposal_title: str | None = None
    explanation: str = ""
    matched_terms: list[str] = field(default_factory=list)
    law: str = "ai_act"
    method: str = "keywords"
    related: list = field(default_factory=list)   # [(article, title, why)] suggested further reading
    quote: str | None = None                       # passage of the official text that best supports the claim
    start: int = -1                                # position of the article number in the checked text
    end: int = -1

    def as_dict(self):
        return asdict(self)


def _sentences(text: str) -> list[tuple[int, int, str]]:
    out, pos = [], 0
    for part in SENT_SPLIT.split(text):
        start = text.find(part, pos)
        out.append((start, start + len(part), part))
        pos = start + len(part)
    return out


STOP = set("""the a an of to in on and or for with by as at is are be was were this that these those it its from
under see also art arts article articles para paragraph point annex annexes regulation directive act eu ue
o a os as do da dos das de e em no na nos nas ao aos por para com que um uma artigo artigos n º""".split())


BOILERPLATE = re.compile(
    r"\[[^\]]*\]|,?\s*as amended by[^.;]*|,?\s*na reda[cç][aã]o (?:dada|introduzida) pel[oa][^.;]*|"
    r"(?:regulation|regulamento|directive|diretiva)\s*\((?:eu|ue|ec|ce)\)\s*(?:n\.?\s*º\s*)?\d{2,4}/\d+|"
    r"\bOJ L\b[^.;]*|\bJO L\b[^.;]*|\bECLI:[\w:.]+", re.I)


def claim_text(ctx: str) -> str:
    """The claim without citation boilerplate (official numbers, 'as amended by', OJ references, editorial
    notes), so that the words of the reference do not pull the match towards the amending provisions."""
    t = BOILERPLATE.sub(" ", ctx)
    t = REF.sub(" ", t)
    for rx in LAWS.values():
        t = rx.sub(" ", t)
    return re.sub(r"\s{2,}", " ", t).strip() or ctx


def _content_words(ctx: str) -> int:
    t = REF.sub(" ", BOILERPLATE.sub(" ", ctx))   # editorial notes such as "[verify]" are not claims
    for rx in LAWS.values():
        t = rx.sub(" ", t)
    return sum(1 for w in re.findall(r"[^\W\d_]{3,}", t) if w.lower() not in STOP)


def is_claim(ctx: str, n_refs: int = 1) -> bool:
    """Does the sentence say something checkable about the article(s)? A bare table cell ("Art. 29"),
    a heading or a list of sources ("Arts. 4, 6, 14, 25, 26, 27 and 50") does not."""
    words = _content_words(ctx)
    return words >= 2 and words >= 1.5 * min(n_refs, 8)


# A citation in a pointer position ("the requirements set out in Article 31", "in accordance with
# Article 72", "as obrigações previstas no artigo 53.º") says only that the article contains the thing
# named just before it. The rest of the sentence usually describes another provision.
POINTER = re.compile(
    r"(?:\b(?:set out|laid down|referred to|provided for|specified|listed|described|defined|established|prepared|"
    r"required|applicable|imposed|mentioned|contained|provided|detailed)\s+(?:in|under|by|pursuant to)"
    r"|\b(?:compl(?:y|ies|ied|ying|iance)|accordance|conformity|line|aligned|consistent)\s+with"
    r"|\b(?:requirements?|obligations?|conditions?|criteria|procedures?|rules|provisions|fines|penalties|duties|"
    r"tasks|powers|measures|exceptions?|derogations?)\s+(?:of|in|under|from)"
    r"|\b(?:such as|including|see also)"
    r"|\b(?:previst|referid|estabelecid|definid|enumerad|mencionad|exigid|detalhad|fixad)[oa]s?\s+"
    r"(?:n[oa]s?|pel[oa]s?|ao abrigo d[oa]s?)"
    r"|\bconstantes?\s+d[oa]s?"
    r"|\b(?:conformidade|acordo|conson[aâ]ncia)\b[^,;.:()]{0,30}?\bcom\s+[oa]s?"
    r"|\b(?:requisitos|obriga[cç][oõ]es|condi[cç][oõ]es|crit[eé]rios|regras|coimas|san[cç][oõ]es|disposi[cç][oõ]es)\s+"
    r"(?:d[oa]s?|n[oa]s?)"
    r"|\b(?:tal como|como|incluindo|nomeadamente)\s+[oa]s?)\s*(?:the\s+)?$", re.I)
HEAD_AFTER = re.compile(r"^\s+(?:requirements?|obligations?|conditions?|criteria|procedures?|rules|provisions)\b", re.I)
# words that name no subject on their own ("the requirements of Article 31" tells us nothing to check)
POINTER_GENERIC = set("""requirement requirements obligation obligations condition conditions criteria criterion
procedure procedures rule rules provision provisions duty duties task tasks measure measures documentation
information compliance conformity accordance comply complies complied complying meet meets corresponding relevant
specific respective applicable set out laid down referred provided established prepared required presumed
supply ensure verify indicate article articles also other others
requisito requisitos obrigação obrigações condição condições critérios procedimento procedimentos regras disposições
medidas documentação informações informação conformidade acordo além verificar previstas previstos prevista previsto
referidas referidos estabelecidas estabelecidos outros outras conexos artigo artigos""".split())


def _pointer_claim(sentence: str, m_start: int, m_end: int) -> tuple[str, bool] | None:
    """For a citation in a pointer position, (the words that name what the article is said to contain,
    whether they say enough to check). None when the citation is not in a pointer position."""
    before = sentence[:m_start]
    p = POINTER.search(before)
    after_head = HEAD_AFTER.match(sentence[m_end:])
    if not p and not after_head:
        return None
    cut = p.start() if p else len(before)
    head = before[:cut]
    bound = max(head.rfind(c) for c in ",;:(")
    all_words = head[bound + 1:].split()
    words = all_words[-6:]
    if bound == -1 and len(all_words) <= 6 and _content_words(sentence[m_end:]) < 3:
        return None                                   # the pointer IS the sentence: judge the whole of it
    phrase = " ".join(words + [sentence[cut:m_end + (after_head.end() if after_head else 0)].strip()])
    content = [w for w in re.findall(r"[^\W\d_]{3,}", " ".join(words)) if w.lower() not in STOP
               and w.lower() not in POINTER_GENERIC]
    return phrase.strip(), len(content) >= 2


def _paren_claim(sentence: str, m_start: int, m_end: int) -> tuple[str, bool] | None:
    """For a citation that stands alone in brackets, the words it supports: "Draw up an EU declaration
    of conformity (Article 47) and affix the CE marking (Article 48)". Returns (claim, own) where own
    is False for a label followed by a colon ("Record-keeping (Art. 17(1)(k)): Systems and ...")."""
    if not re.search(r"\(\s*$", sentence[:m_start]):
        return None
    close = re.match(r"\s*\)", sentence[m_end:])
    if not close:
        return None
    open_at = sentence[:m_start].rstrip().rfind("(")
    before = sentence[:open_at]
    prev = [x.end() for x in re.finditer(r"\)\s*(?:,|;|\band\b|\be\b|\bor\b|\bou\b)?", before)
            if REF.search(before[before.rfind("(", 0, x.start() + 1):x.start() + 1] or "")]
    start = max([0] + prev + [c.end() for c in re.finditer(r"[;:]\s", before)])
    lead = re.sub(r"^\s*(?:,|and|e|or|ou)\s+", "", before[start:]).strip()
    rest = sentence[m_end + close.end():]
    if re.match(r"\s*:", rest):
        return (lead + rest).strip(), False
    return lead, True


def _extract(text: str, default: str = "ai_act") -> list[dict]:
    """Every article reference: number, raw citation, sentence, sentence + next, law, position, whether
    the sentence makes a claim, and whether it is only quoted as an example ("forms such as 'Article 26'")."""
    sents = _sentences(text)
    refs = []
    for m in REF.finditer(text):
        after = text[m.end(): m.end() + 80]
        before = text[max(0, m.start() - 25): m.start()]
        if ANNEX_BEFORE.search(before):
            continue
        ctx, ext, pre, c0 = "", "", "", m.start()
        for i, (s0, e0, part) in enumerate(sents):
            if s0 <= m.start() < e0:
                ctx, pre, c0 = part, text[s0:m.start()], s0
                if i + 1 < len(sents):
                    ext = part + " " + sents[i + 1][2]
                break
        law = detect_law(after, pre, default)
        quoted = bool(re.search(r"[\"“‘']\s*$", text[max(0, m.start() - 2):m.start()])) and \
            bool(re.match(r"\s*[\"”’']", text[m.end():m.end() + 2]))
        nums_txt = m.group("nums")
        base = m.start("nums")
        rng = re.match(r"^(\d{1,3})\s*(?:-|–|to|a)\s*(\d{1,3})$", re.sub(r"\.º|º|\(\w+\)", "", nums_txt).strip())
        if rng and int(rng.group(1)) < int(rng.group(2)) <= int(rng.group(1)) + 15:
            first = re.search(r"\d{1,3}", nums_txt)
            nums = [(k, base + first.start(), base + first.end()) for k in range(int(rng.group(1)), int(rng.group(2)) + 1)]
        else:
            nums = [(int(x.group(0)), base + x.start(), base + x.end())
                    for x in re.finditer(r"(?<![\(\d])\d{1,3}(?![\d\)])", nums_txt)]
        n_in_ctx = len(re.findall(r"(?<![\(\d/.,])\d{1,3}(?![\d\)/])", " ".join(x.group(0) for x in REF.finditer(ctx)))) or 1
        at0, at1 = m.start() - c0, m.end() - c0
        is_range = bool(rng) and len(nums) >= 3
        par = _paren_claim(ctx, at0, at1) if ctx else None
        ptr = _pointer_claim(ctx, at0, at1) if ctx and not par else None
        kind = None
        if is_range:                                   # "Articles 8–15": no single claim per member
            local, claim, kind = ctx, False, "range"
        elif par and _content_words(par[0]) >= 2:
            lead, own = par
            local = (lead + " (" + m.group(0) + ")") if own else (ctx[:at1] + ctx[at1:]).strip()
            judged = lead if own else par[0]
            claim, kind = (not quoted) and is_claim(judged, 1), ("paren" if own else "label")
            if claim and own:
                local = lead + " (" + m.group(0) + ")"
        elif ptr:
            local, kind = ptr[0], "pointer"
            claim = (not quoted) and ptr[1]
        else:
            local = _clause(ctx, at0) if n_in_ctx > 1 else ctx
            claim = (not quoted) and n_in_ctx < 5 and is_claim(local, 1 if local != ctx else n_in_ctx)
        for n, s1, e1 in nums:
            refs.append({"n": n, "raw": m.group(0), "ctx": (local if (claim or kind == "pointer") else ctx).strip(),
                         "ext": ext.strip(), "law": law, "start": s1, "end": e1, "claim": claim, "quoted": quoted,
                         "kind": kind, "sent": ctx, "at": (at0, at1),
                         "alt": _subject_clause(ctx, at0) if (kind is None and n_in_ctx == 1) else ctx})
    return refs


CLAIM_BEFORE = re.compile(r"(?:under|in|by|pursuant to|according to|as required by|see|cf\.?|nos termos d[oa]s?|"
                          r"ao abrigo d[oa]s?|previst[oa]s? n[oa]s?|segundo o|conforme o|nos)\s*(?:the\s+)?$", re.I)


def _subject_clause(sentence: str, at: int) -> str:
    """In a sentence with one citation that follows an introductory clause ("Once the provider has drawn
    up the declaration, Article 48 sets the rules for the CE marking"), the claim is what comes after
    the citation. Citations introduced by "under", "pursuant to" ... keep the whole sentence."""
    pre = sentence[:at]
    if at <= 0 or len(pre.split()) < 4 or CLAIM_BEFORE.search(pre):
        return sentence
    if not re.search(r"[,:]\s+(?:the\s+|o\s+|a\s+)?$", pre, re.I):
        return sentence
    rest = sentence[at:]
    return rest if _content_words(rest) >= 3 else sentence


def _clause(sentence: str, at: int) -> str:
    """The part of a sentence that a citation at position `at` belongs to, when the sentence cites
    several articles. Split at semicolons and quoted examples; otherwise give each citation the words
    that belong to it: "... access under Article 15 and portability under Article 20" (claim before the
    citation) or "Article 52 lays down ..., Article 50 sets ..." (claim after it)."""
    if at < 0 or at > len(sentence):
        return sentence
    for q in re.finditer(r"[\"“]([^\"”]{12,}?)[\"”]", sentence):
        if q.start(1) <= at < q.end(1):
            return q.group(1)
    cuts = [0] + [c.end() for c in re.finditer(r";\s*", sentence)] + [len(sentence)]
    for a, b in zip(cuts, cuts[1:]):
        if a <= at < b:
            part, off = sentence[a:b], a
            break
    else:
        part, off = sentence, 0
    refs = list(REF.finditer(part))
    if len(refs) < 2:
        return part.strip(" ;") if len(part.split()) >= 4 else sentence
    k = next((i for i, r in enumerate(refs) if r.start() <= at - off < r.end() + 1), None)
    if k is None:
        return part.strip(" ;")
    r = refs[k]
    if k and re.fullmatch(r"\s*(?:,|and|e|or|ou)\s*", part[refs[k - 1].end():r.start()]):
        return _clause(sentence, off + refs[k - 1].start())   # "see Article 40 and Article 42": one shared claim
    tail = re.match(r"[^,.;]{0,40}?(?=,|\.|;| and | e |$)", part[r.end():])   # "GDPR", "of the DSA"
    end = r.end() + (tail.end() if tail else 0)
    if CLAIM_BEFORE.search(part[:r.start()]):
        start = refs[k - 1].end() if k else 0
        seg = part[start:end]
        seg = re.sub(r"^[^,.;]{0,40}?(?:,|\band\b|\be\b)\s*", "", seg) if k else seg
    else:
        stop = refs[k + 1].start() if k + 1 < len(refs) else len(part)
        seg = part[r.start():stop]
    seg = seg.strip(" ,;")
    return seg if len(seg.split()) >= 4 else part.strip(" ;")


def extract_references(text: str, default: str = "ai_act") -> list[tuple[int, str, str, str, str]]:
    """Return (article, raw citation, sentence, sentence + next sentence, law) for every article reference
    to a law the tool can check. References to other laws (national codes, ECHR ...) are left out."""
    return [(r["n"], r["raw"], r["ctx"], r["ext"], r["law"]) for r in _extract(text, default) if r["law"]]


def other_law_references(text: str) -> list[str]:
    """Raw citations that belong to laws the tool does not check, for an honest 'not checked' list."""
    out = []
    for r in _extract(text):
        if r["law"] is None and r["ctx"] not in out:
            out.append(r["ctx"])
    return out


# --------------------------------------------------------------------------------------
# 4. Verdicts
# --------------------------------------------------------------------------------------

OK_THRESHOLD = 1.0       # the cited article must score at least this on its own context
FLAG_THRESHOLD = 2.0     # another article must score at least this to justify a correction


def check_reference(n: int, raw: str, context: str, extended: str = "") -> Finding:
    f = _check(n, raw, context)
    if f.verdict == "UNVERIFIED" and extended and extended != context:
        g = _check(n, raw, extended)
        if g.verdict == "OK":   # the next sentence may confirm a citation, never correct it
            g.explanation += " (Judged using the following sentence as context.)"
            return g
    return f


def _check(n: int, raw: str, context: str) -> Finding:
    cited_title = FINAL.get(n)
    prop = CONCORDANCE.get(n)
    proposal_title = prop["proposal_title"] if prop else None

    if n > MAX_ARTICLE or n < 1:
        f = Finding(n, raw, context, "NON_EXISTENT", None, proposal_title=proposal_title,
                    explanation=f"The final AI Act has {MAX_ARTICLE} articles; Article {n} does not exist.")
        best = best_articles(context, 1)
        if best and best[0][1] >= FLAG_THRESHOLD:
            f.suggestion, f.suggestion_title = best[0][0], FINAL[best[0][0]]
            f.explanation += f" Did you mean Article {f.suggestion} ({f.suggestion_title})?"
        return f

    own, hits = topic_score(n, context)
    ranking = best_articles(context, 3)
    best_n, best_s = ranking[0] if ranking else (None, 0.0)

    if own >= OK_THRESHOLD:
        return Finding(n, raw, context, "OK", cited_title, proposal_title=proposal_title, matched_terms=hits,
                       explanation=f"The claim matches the subject of Article {n} ({cited_title}).")

    # Specific hypothesis first: the text uses the numbering of the 2021 proposal.
    target = prop.get("final") if prop else None
    if target and target != n:
        t_score, t_hits = topic_score(target, context)
        if t_score >= OK_THRESHOLD and t_score >= best_s * 0.75:
            return Finding(
                n, raw, context, "OUTDATED", cited_title, target, FINAL[target], proposal_title, matched_terms=t_hits,
                explanation=(f"Article {n} was '{proposal_title}' in the 2021 Commission proposal. In the final "
                             f"AI Act this is Article {target} ({FINAL[target]}). Article {n} now concerns: {cited_title}."))

    if best_n is not None and best_n != n and best_s >= FLAG_THRESHOLD:
        _, best_hits = topic_score(best_n, context)
        return Finding(
            n, raw, context, "MISMATCH", cited_title, best_n, FINAL[best_n], proposal_title, matched_terms=best_hits,
            explanation=(f"Article {n} concerns '{cited_title}', which does not match the claim. "
                         f"Did you mean Article {best_n} ({FINAL[best_n]})?"))

    return Finding(n, raw, context, "UNVERIFIED", cited_title, proposal_title=proposal_title,
                   explanation=f"Not enough context to check automatically. Article {n} concerns: {cited_title}.")


TOP_K = 3            # OK = the cited article is the closest, or among the K closest AND within MARGIN of the best
MARGIN = 0.25        # relative lead of the best article over the cited one that counts as a mismatch
CONFIDENT = {"embeddings": 0.42, "tfidf": 0.14}   # a correction is proposed only when the best match is this clear


def check_semantic(n: int, raw: str, context: str, matcher, law: str = "ai_act", extended: str = "") -> Finding:
    """Compare the claim with the OFFICIAL TEXT of every article (no hand-written keywords)."""
    f = _check_sem(n, raw, context, matcher, law)
    if f.verdict == "UNVERIFIED" and extended and extended != context:
        g = _check_sem(n, raw, extended, matcher, law)
        if g.verdict == "OK":   # the next sentence may confirm a citation, never correct it
            g.explanation += " (Judged using the following sentence as context.)"
            return g
    return f


def _check_sem(n, raw, context, matcher, law):
    arts = matcher.corpus["articles"]
    name = LAW_NAMES.get(law, law)
    method = matcher.backend
    cited = arts.get(n)
    prop = CONCORDANCE.get(n) if law == "ai_act" else None
    ptitle = prop["proposal_title"] if prop else None
    if cited is None:
        if n > max(arts):
            f = Finding(n, raw, context, "NON_EXISTENT", None, proposal_title=ptitle, law=law, method=method,
                        explanation=f"The {name} has {max(arts)} articles; Article {n} does not exist.")
            sc = matcher.scores(claim_text(context))
            b = max(sc, key=sc.get)
            if sc[b] >= matcher.floor:
                f.suggestion, f.suggestion_title = b, arts[b]["title"]
                f.explanation += f" Closest match in the official text: Article {b} ({arts[b]['title']})."
            return f
        return Finding(n, raw, context, "UNVERIFIED", None, law=law, method=method,
                       explanation=f"Article {n} is not in the loaded text of the {name}.")
    sc = matcher.scores(claim_text(context))
    ranking = sorted(sc, key=sc.get, reverse=True)
    best = ranking[0]
    sim = f"similarity {sc[n]:.2f} (best: Art. {best}, {sc[best]:.2f})"
    if sc[best] < matcher.floor:
        return Finding(n, raw, context, "UNVERIFIED", cited["title"], proposal_title=ptitle, law=law, method=method,
                       matched_terms=[sim], explanation=f"Not enough context to judge. Article {n} concerns: {cited['title']}.")
    lead = (sc[best] - sc[n]) / max(sc[best], 1e-9)   # how far the cited article is behind the best one
    if n == best or (n in ranking[:TOP_K] and lead < MARGIN):
        return Finding(n, raw, context, "OK", cited["title"], proposal_title=ptitle, law=law, method=method,
                       matched_terms=[sim], explanation=f"The claim matches the official text of Article {n} ({cited['title']}).")
    target = prop.get("final") if prop else None
    if target and target != n and target in ranking[:TOP_K] and sc[target] > sc[n]:
        return Finding(n, raw, context, "OUTDATED", cited["title"], target, arts[target]["title"], ptitle,
                       matched_terms=[sim], law=law, method=method,
                       explanation=(f"Article {n} was '{ptitle}' in the 2021 Commission proposal. In the final AI Act "
                                    f"this is Article {target} ({arts[target]['title']}). Article {n} now concerns: {cited['title']}."))
    if lead >= MARGIN and sc[best] >= CONFIDENT.get(method, 0):
        return Finding(n, raw, context, "MISMATCH", cited["title"], best, arts[best]["title"], ptitle,
                       matched_terms=[sim], law=law, method=method,
                       explanation=(f"Article {n} concerns '{cited['title']}', which does not match the claim. "
                                    f"Did you mean Article {best} ({arts[best]['title']})?"))
    return Finding(n, raw, context, "UNVERIFIED", cited["title"], proposal_title=ptitle, law=law, method=method,
                   matched_terms=[sim], explanation=f"Unclear match. Article {n} concerns: {cited['title']}.")


# --------------------------------------------------------------------------------------
# 5. Checking a whole text
# --------------------------------------------------------------------------------------

NEG_AFTER = re.compile(r"^[^.;:]{0,45}?\b(?:does not|doesn't|do not|is not|isn't|no longer|n[aã]o)\b", re.I)
NEG_BEFORE = re.compile(r"(?:\band not|\bnot|\brather than|\binstead of|\be n[aã]o|\bem vez d[eo]|\bao inv[eé]s d[eo])"
                        r"\s+(?:in\s+|under\s+|n?[oa]\s+|the\s+)*$", re.I)
EARLIER = re.compile(r"\b(?:earlier|previous|former|older?|initial|original)\s+(?:\w+\s+){0,2}(?:drafts?|proposals?|versions?|"
                     r"numbering|text)|\bdrafts?\b|\brenumber|\bproposta\b|\bvers(?:ão|ões) anterior|\brenumera|"
                     r"\bnumera[cç][aã]o anterior|\bprojeto\b", re.I)


def _explained_by_sentence(r: dict, f: Finding) -> str | None:
    """A flag is withdrawn, and the citation listed for a manual check instead, when the sentence itself
    accounts for the mismatch: it also cites the better-matching article (a cross-reference), it says
    that the article does NOT cover the subject, or it speaks of the earlier numbering."""
    sent, (a0, a1) = r.get("sent") or "", r.get("at") or (0, 0)
    cuts = [0] + [c.end() for c in re.finditer(r";\s*", sent)] + [len(sent)]
    seg = next((sent[a:b] for a, b in zip(cuts, cuts[1:]) if a <= a0 < b), sent)
    co = set()
    for m in REF.finditer(seg):
        nums = [int(x) for x in re.findall(r"(?<![\(\d])\d{1,3}(?![\d\)])", m.group("nums"))]
        rng = re.match(r"^(\d{1,3})\s*(?:-|–|to|a)\s*(\d{1,3})$", re.sub(r"\.º|º|\(\w+\)", "", m.group("nums")).strip())
        co.update(range(nums[0], nums[-1] + 1) if rng and len(nums) == 2 and nums[0] < nums[1] <= nums[0] + 15 else nums)
    co.discard(f.article)
    if f.suggestion in co and r.get("kind") != "paren":
        return (f"Article {f.suggestion}, cited in the same sentence, matches this claim better. The sentence may "
                f"describe Article {f.suggestion} and only refer to Article {f.article}: check which article the claim belongs to.")
    if NEG_AFTER.search(sent[a1:a1 + 70]) or NEG_BEFORE.search(sent[:a0]):
        return (f"The text itself says that Article {f.article} does not cover this. The official text agrees: "
                f"see Article {f.suggestion} ({f.suggestion_title}).")
    if f.verdict == "OUTDATED" and EARLIER.search(sent):
        return (f"The text itself refers to the earlier numbering. In the adopted AI Act the subject is in "
                f"Article {f.suggestion} ({f.suggestion_title}).")
    return None


def check_text(text: str, matchers: dict | None = None, default_law: str | None = None) -> list[Finding]:
    """Check every article reference in the text.

    matchers: {law: Matcher} built from official texts (see semantic.py). With a matcher for a law,
    claims are compared with the official text; without one, AI Act references fall back to the
    keyword method and references to other laws are skipped.
    default_law: the law that unlabelled citations refer to (default: guessed from the text).
    """
    matchers = matchers or {}
    default_law = default_law or guess_default_law(text)
    out, seen = [], set()
    for r in _extract(text, default_law):
        n, raw, ctx, ext, law = r["n"], r["raw"], r["ctx"], r["ext"], r["law"]
        if law is None:
            continue
        key = (law, n, ctx)
        if key in seen:
            continue
        seen.add(key)
        if not r["claim"]:
            if law not in matchers and law != "ai_act":
                continue
            title = (matchers[law].corpus["articles"].get(n, {}).get("title") if law in matchers
                     else FINAL.get(n) if law == "ai_act" else None)
            exists = title is not None or (law in matchers and n <= max(matchers[law].corpus["articles"])) or \
                (law == "ai_act" and law not in matchers and n <= MAX_ARTICLE)
            why = ("quoted as an example" if r["quoted"] else
                   "other articles, as a range" if r.get("kind") == "range" else
                   "too little said about it to check (a cross-reference)" if r.get("kind") == "pointer" else
                   "no claim about it to check (a table cell, heading or list)")
            f = Finding(n, raw, ctx, "NO_CLAIM" if exists else "NON_EXISTENT", title, law=law, method="-",
                        explanation=(f"Article {n} of the {LAW_NAMES.get(law, law)} ({title}) is mentioned, but with {why}."
                                     if exists else f"The {LAW_NAMES.get(law, law)} has no Article {n}."))
        elif law in matchers:
            f = check_semantic(n, raw, ctx, matchers[law], law, ext)
            if law == "ai_act" and f.verdict == "UNVERIFIED" and n in FINAL and n not in matchers[law].corpus["articles"]:
                f = check_reference(n, raw, ctx, ext)   # article missing from the loaded text: use titles
            elif law == "ai_act" and f.verdict in ("MISMATCH", "UNVERIFIED"):
                k = check_reference(n, raw, ctx, ext)  # second opinion from titles and topics
                if k.verdict in ("OK", "OUTDATED") or (k.verdict == "MISMATCH" and f.verdict == "UNVERIFIED"):
                    k.method = f"{f.method} + titles"
                    k.matched_terms = f.matched_terms + k.matched_terms
                    f = k
        elif law == "ai_act":
            f = check_reference(n, raw, ctx, ext)
        else:
            continue
        if f.verdict in ("MISMATCH", "OUTDATED") and law in matchers and r.get("alt") and r["alt"] != r.get("sent"):
            g = _check_sem(n, raw, r["alt"], matchers[law], law)   # "..., Article 48 sets the rules for X"
            if g.verdict == "OK":
                g.explanation += " (Judged on the words that follow the citation.)"
                f = g
        if f.verdict in ("MISMATCH", "OUTDATED") and r.get("kind") == "pointer" and law in matchers:
            k = check_reference(n, raw, ctx) if law == "ai_act" else None   # few words: the title decides
            if k is not None and k.verdict == "OK":
                k.method = f"{f.method} + titles"
                f = k
        if f.verdict in ("MISMATCH", "OUTDATED") and f.suggestion:
            why = _explained_by_sentence(r, f)
            if why:
                f.verdict, f.explanation = "UNVERIFIED", why
                f.suggestion = f.suggestion_title = None
        f.start, f.end = r["start"], r["end"]
        out.append(f)
    for f in out:
        m = matchers.get(f.law)
        if f.law == "ai_act":
            f.related = related_for(f)
        target = f.suggestion or (f.article if f.verdict == "OK" else None)
        if m is not None and target in m.corpus["articles"] and f.verdict != "NO_CLAIM":
            f.quote = m.best_passage(f.context, target)
    return out


def apply_fixes(text: str, findings: list[Finding], accept: set[int] | None = None,
                extra: list[tuple[int, int, str, str]] | None = None) -> tuple[str, list[str]]:
    """Replace each wrong article number with the suggested one. accept: indexes of findings to apply
    (default: every finding with a suggestion). extra: other edits on the same text, as (start, end,
    new text, description), e.g. quotations replaced with the official wording (quotes.quote_edits).
    Returns the corrected text and a list of the changes."""
    edits = []
    for i, f in enumerate(findings):
        if f.suggestion and f.start >= 0 and (accept is None or i in accept) and \
                f.verdict in ("OUTDATED", "MISMATCH", "NON_EXISTENT") and text[f.start:f.end] == str(f.article):
            edits.append((f.start, f.end, str(f.suggestion),
                          f"{LAW_NAMES.get(f.law, f.law)}: Article {f.article} → Article {f.suggestion} "
                          f"({f.suggestion_title})"))
    edits += list(extra or [])
    edits.sort(key=lambda e: -e[0])
    changes, last_start = [], len(text) + 1
    for s0, e0, new, description in edits:   # from the end, so earlier positions stay valid
        if e0 > last_start:                   # overlaps an edit already made: keep the first one
            continue
        text = text[:s0] + new + text[e0:]
        last_start = s0
        changes.append(description)
    return text, changes[::-1]


if __name__ == "__main__":
    import sys
    sample = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else (
        "Under Article 52 of the AI Act, providers must inform people that they are interacting with a chatbot. "
        "Deployers of high-risk systems have specific obligations under Article 29, including monitoring the system. "
        "Fines can reach EUR 35 million under Article 71. Human oversight is regulated in Article 14. "
        "Article 22 GDPR remains applicable. The right to explanation is in Article 120.")
    for f in check_text(sample):
        print(f"[{f.verdict:12}] Art. {f.article:<4} {f.explanation}")


def version_profile(findings: list[Finding]) -> dict:
    """Which version of the AI Act does the text appear to rely on?
    final = citations that match the adopted text; proposal = citations that only make sense under the
    2021 Commission proposal's numbering; wrong = other mismatches; unclear = not judged."""
    ai = [f for f in findings if f.law == "ai_act"]
    p = {"final": sum(f.verdict == "OK" for f in ai), "proposal": sum(f.verdict == "OUTDATED" for f in ai),
         "wrong": sum(f.verdict in ("MISMATCH", "NON_EXISTENT") for f in ai),
         "unclear": sum(f.verdict == "UNVERIFIED" for f in ai), "no_claim": sum(f.verdict == "NO_CLAIM" for f in ai)}
    judged = p["final"] + p["proposal"]
    p["summary"] = ("No AI Act citations to judge." if not ai else
                    f"{p['proposal']} of {judged} judged citation(s) follow the 2021 proposal's numbering; "
                    f"{p['final']} follow the adopted text." if judged else "Too little context to tell which version is used.")
    p["drift"] = p["proposal"] > 0
    return p


# --------------------------------------------------------------------------------------
# 6. What is missing: rules stated with no citation, and articles left out
# --------------------------------------------------------------------------------------

def related_for(f: Finding, limit: int = 3) -> list[tuple[int, str, str]]:
    """Other articles worth reading with this citation: provisions commonly read together with the
    article the claim is really about, then other articles that strongly match the claim itself."""
    anchor = f.suggestion or (f.article if f.verdict == "OK" else None)
    skip = {f.article, f.suggestion}
    out = []
    for n, why in RELATED.get(anchor, []):
        if n not in skip and n in FINAL:
            out.append((n, FINAL[n], why)); skip.add(n)
    for n, s in best_articles(f.context, 5):
        if len(out) >= limit:
            break
        if n not in skip and s >= FLAG_THRESHOLD:
            out.append((n, FINAL[n], "also matches the claim")); skip.add(n)
    return out[:limit]


def possibly_missing(text: str, findings: list[Finding], limit: int = 3) -> list[tuple[int, str]]:
    """Articles that strongly match the answer as a whole but are neither cited nor suggested."""
    used = {f.article for f in findings} | {f.suggestion for f in findings if f.suggestion}
    return [(n, FINAL[n]) for n, s in best_articles(text, 8) if s >= 3.0 and n not in used][:limit]


NORMATIVE = re.compile(
    r"\b(?:must|shall|required|requires?|obliged|obligation|has to|have to|need to|needs to|may not|cannot|prohibited|"
    r"forbidden|banned|entitled|right to|rights? of|liable|fines?|penalt|deadline|within \d+|no later than|exempt|"
    r"deve|devem|dever|obrigad|obriga[cç][aã]o|tem o direito|t[eê]m o direito|direito a|direito de|proibid|"
    r"coima|san[cç][aã]o|prazo|no prazo de|isent|respons[aá]vel)", re.I)


def _law_of_sentence(sent: str, default: str) -> str:
    named = _mentions(sent)
    known = [k for _, k in named if k]
    return known[-1] if known else default


def missing_citations(text: str, matchers: dict | None = None, default_law: str | None = None,
                      limit: int = 8) -> list[dict]:
    """Sentences that state a legal rule (an obligation, right, prohibition, deadline or sanction) but cite
    no article. For each: the law, the article that best matches the rule in the official text, and the
    passage that could be quoted. Reading prompts for the reviewer, not verdicts."""
    matchers = matchers or {}
    default_law = default_law or guess_default_law(text)
    out, current = [], default_law
    for _, _, sent in _sentences(text):
        s = sent.strip()
        law = _law_of_sentence(s, current)    # the law named in this sentence, else the last one named before
        current = law
        if len(s.split()) < 7 or REF.search(s) or not NORMATIVE.search(s):
            continue
        clauses = [c.strip() for c in re.split(r";\s+|,\s+(?:and|but|while|whereas|e|mas)\s+", s)]
        clauses = [c for c in clauses if len(c.split()) >= 5 and NORMATIVE.search(c)] or [s]
        for c in clauses:
            item = _suggest_for_rule(c, s, law, matchers)
            if item and (item["law"], item["article"]) not in {(o["law"], o["article"]) for o in out}:
                out.append(item)
        if len(out) >= limit:
            break
    return out


def _suggest_for_rule(clause: str, sentence: str, law: str, matchers: dict) -> dict | None:
    m = matchers.get(law)
    n = None
    if m is not None:
        sc = m.scores(clause)
        ranked = sorted(sc, key=sc.get, reverse=True)
        if ranked:
            b, second = ranked[0], (sc[ranked[1]] if len(ranked) > 1 else 0)
            if sc[b] >= 0.8 * CONFIDENT.get(m.backend, 0) and (sc[b] - second) / max(sc[b], 1e-9) >= 0.15:
                n = b
    if law == "ai_act" and n is None:
        kw = best_articles(clause, 1)
        if kw and kw[0][1] >= FLAG_THRESHOLD:
            n = kw[0][0]
    if n is None:
        return None
    a = m.article(n) if m is not None else None
    return {"sentence": sentence, "clause": clause, "law": law, "article": n,
            "title": a["title"] if a else FINAL.get(n, ""), "quote": m.best_passage(clause, n) if a else None}


def missing_articles(text: str, findings: list[Finding], matchers: dict | None = None,
                     limit: int = 5, exclude: set | None = None) -> list[dict]:
    """Articles the text may have left out:
    1. provisions usually read together with an article the text cites (AI Act map in data/related.json),
    2. articles that strongly match a paragraph of the text but are neither cited nor suggested."""
    matchers = matchers or {}
    cited = {(f.law, f.article) for f in findings} | {(f.law, f.suggestion) for f in findings if f.suggestion}
    out, seen = [], set(cited) | set(exclude or ())

    def add(law, n, title, why):
        if (law, n) in seen or len(out) >= limit:
            return
        seen.add((law, n))
        out.append({"law": law, "article": n, "title": title, "why": why})

    for f in findings:
        if f.law != "ai_act" or f.verdict in ("NO_CLAIM", "NON_EXISTENT"):
            continue
        anchor = f.suggestion or f.article
        for n, why in RELATED.get(anchor, [])[:2]:
            if n in FINAL:
                add("ai_act", n, FINAL[n], f"usually read with Article {anchor}: {why}")
    for law in sorted({f.law for f in findings} | ({guess_default_law(text)} if findings else set())):
        m = matchers.get(law)
        if m is None:
            continue
        for para in [p for p in re.split(r"\n\s*\n", text) if len(p.split()) >= 25] or [text]:
            sc = m.scores(para)
            for n in sorted(sc, key=sc.get, reverse=True)[:2]:
                if sc[n] >= 1.6 * CONFIDENT.get(m.backend, 0):
                    add(law, n, m.article(n)["title"], "the text discusses its subject but does not cite it")
    if not any(o["law"] == "ai_act" for o in out):
        for n, t in possibly_missing(text, findings):
            add("ai_act", n, t, "the text discusses its subject but does not cite it")
    return out
