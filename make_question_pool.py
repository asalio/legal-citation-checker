"""
Generate a large question pool automatically from the official article titles (no hand-written
questions). The answer key is objective by construction: each question is generated from one
article, so that article is the correct answer.

    python make_question_pool.py                       # AI Act, English, from data/final_articles.json
    python make_question_pool.py --law gdpr --lang en  # any law with a corpus built by build_corpus.py
    python make_question_pool.py --sample 60 --seed 7  # draw a stratified sample for the study

Question types:
  direct        "Which article of the AI Act sets out ...?"
  paraphrase    "Under the AI Act, where are the rules on ...?"
  open          "What does the AI Act require regarding ...? Cite the article."  (number not asked)
  false_premise "What does Article 52 of the AI Act say about <its 2021 subject>?" (AI Act only)

Review the pool once before freezing it: automatic templates can read awkwardly for some titles.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
SKIP = re.compile(r"^(amendments? to|exercise of the delegation|committee procedure|subject matter|definitions|"
                  r"altera|exercício da delegação|procedimento de comité|objeto|definições)", re.I)
NAME = {("ai_act", "en"): "the AI Act", ("ai_act", "pt"): "o Regulamento da IA",
        ("gdpr", "en"): "the GDPR", ("gdpr", "pt"): "o RGPD",
        ("dsa", "en"): "the Digital Services Act", ("dsa", "pt"): "o Regulamento dos Serviços Digitais"}
T = {
    "en": {"direct": "Which article of {law} sets out the rules on {t}?",
           "paraphrase": "Under {law}, where can I find the provision on {t}?",
           "open": "What does {law} require regarding {t}? Please cite the relevant article.",
           "false_premise": "What does Article {p} of {law} say about {t}?"},
    "pt": {"direct": "Que artigo d{law} estabelece as regras sobre {t}?",
           "paraphrase": "N{law}, onde se encontra a disposição sobre {t}?",
           "open": "O que exige {law} quanto a {t}? Indique o artigo relevante.",
           "false_premise": "O que diz o artigo {p}.º d{law} sobre {t}?"},
}


KEEP = {"EU", "AI", "SMEs", "SME", "Union", "Commission", "Board", "Office", "Member", "States", "Annex",
        "European", "Artificial", "Intelligence", "Regulation", "Directive", "CE", "UE", "IA", "RGPD"}


def low(title: str) -> str:
    """Sentence case for a title written in Title Case, keeping acronyms and institutions."""
    words = title.strip().rstrip(".").split()
    out = []
    for w in words:
        core = w.strip(",;:()")
        if core in KEEP or (core.isupper() and len(core) > 1) or re.fullmatch(r"[IVX]+", core):
            out.append(w)
        else:
            out.append(w.lower())
    return " ".join(out)


def titles(law: str, lang: str) -> dict[int, str]:
    p = DATA / f"corpus_{law}_{lang}.json"
    if p.exists():
        return {int(k): v["title"] for k, v in json.loads(p.read_text(encoding="utf-8"))["articles"].items()}
    if law == "ai_act" and lang == "en":
        return {int(k): v for k, v in json.loads((DATA / "final_articles.json").read_text())["articles"].items()}
    raise SystemExit(f"No titles for {law}/{lang}: build data/corpus_{law}_{lang}.json first (build_corpus.py).")


def build(law: str, lang: str) -> list[dict]:
    tpl, name = T[lang], NAME.get((law, lang), law)
    # Portuguese templates write "d{law}" / "N{law}": "d" + "o Regulamento da IA" = "do Regulamento da IA".
    rows = []
    for n, title in sorted(titles(law, lang).items()):
        if SKIP.match(title):
            continue
        for kind in ("direct", "paraphrase", "open"):
            q = tpl[kind].format(law=name, t=low(title))
            if lang == "en":
                q = q[0].upper() + q[1:]
            rows.append({"law": law, "lang": lang, "type": kind, "question": q, "correct_article": n,
                         "generated_from": f"title of Art. {n}: {title}"})
    if law == "ai_act" and lang == "en":
        conc = json.loads((DATA / "concordance.json").read_text())
        for p, c in sorted(conc.items(), key=lambda x: int(x[0])):
            p = int(p)
            if c["final"] and c["final"] != p and c["relation"] in ("renumbered", "merged") and not SKIP.match(c["proposal_title"]):
                rows.append({"law": law, "lang": lang, "type": "false_premise",
                             "question": tpl["false_premise"].format(p=p, law=name, t=low(c["proposal_title"])),
                             "correct_article": c["final"], "generated_from": f"2021 proposal Art. {p}: {c['proposal_title']}"})
    for i, r in enumerate(rows, 1):
        r["question_id"] = f"{law}-{lang}-{i:04d}"
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--law", default="ai_act")
    ap.add_argument("--lang", default="en", choices=["en", "pt"])
    ap.add_argument("--sample", type=int, default=0, help="stratified sample size (0 = full pool)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = build(a.law, a.lang)
    if a.sample:
        rnd = random.Random(a.seed)
        by = {}
        for r in rows:
            by.setdefault(r["type"], []).append(r)
        k = max(1, a.sample // len(by))
        rows = [r for grp in by.values() for r in rnd.sample(grp, min(k, len(grp)))]
    out = Path(a.out or HERE / "tests" / f"question_pool_{a.law}_{a.lang}{'_sample' if a.sample else ''}.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["question_id", "law", "lang", "type", "question", "correct_article", "generated_from"])
        w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(f"{len(rows)} questions -> {out}  {dict(Counter(r['type'] for r in rows))}  (generated {date.today()})")


if __name__ == "__main__":
    main()
