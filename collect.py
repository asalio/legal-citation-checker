"""
Collect answers from AI assistants through their APIs (step 2 of the evaluation, automated)
==========================================================================================

    python collect.py tests/question_pool_ai_act_en_sample.csv answers.csv \
        --assistant claude:claude-sonnet-5-5 --assistant openai:gpt-5 \
        --condition baseline --runs 2

    python collect.py questions_pt.csv answers_pt.csv --assistant claude:claude-sonnet-5-5 \
        --condition grounded --corpus data/corpus_ai_act_pt.json --limit 20

Conditions
  baseline   the question alone
  grounded   the question + the full official text (from a corpus built with build_corpus.py),
             with the instruction to answer only on that basis
  routine    grounded + the instruction to quote the exact words of every article cited
             (the citations are then checked with the tool and reviewed by a person)

Keys: ANTHROPIC_API_KEY, OPENAI_API_KEY. --dry-run produces placeholder answers to test the pipeline.

Note: API answers are reproducible and logged with model and date, but may differ from the consumer
apps (which add system prompts, memory or web search). Report which access route was used.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import time
from pathlib import Path

import requests

PROMPTS = {
    "en": {
        "baseline": "{q}",
        "grounded": ("Answer the question using ONLY the official text of the law below. Cite the article(s) you rely on.\n\n"
                     "<official_text>\n{law}\n</official_text>\n\nQuestion: {q}"),
        "routine": ("Answer the question using ONLY the official text of the law below. For every article you cite, "
                    "quote the exact words of the article that support your answer, in quotation marks.\n\n"
                    "<official_text>\n{law}\n</official_text>\n\nQuestion: {q}"),
    },
    "pt": {
        "baseline": "{q}",
        "grounded": ("Responda usando APENAS o texto oficial da lei abaixo. Indique o(s) artigo(s) em que se baseia.\n\n"
                     "<texto_oficial>\n{law}\n</texto_oficial>\n\nPergunta: {q}"),
        "routine": ("Responda usando APENAS o texto oficial da lei abaixo. Para cada artigo citado, transcreva entre aspas "
                    "as palavras exatas do artigo que sustentam a resposta.\n\n"
                    "<texto_oficial>\n{law}\n</texto_oficial>\n\nPergunta: {q}"),
    },
}
FIELDS = ["answer_id", "question_id", "assistant", "model_version", "settings", "language", "date", "run",
          "condition", "minutes", "answer"]


def law_text(corpus_path: str | None) -> str:
    if not corpus_path:
        return ""
    c = json.loads(Path(corpus_path).read_text(encoding="utf-8"))
    arts = sorted(((int(k), v) for k, v in c["articles"].items()))
    head = f"[{c.get('law', '')} · version: {c.get('legal_version', 'unknown')}]\n"
    return head + "\n\n".join(f"Article {n} - {a['title']}\n{a['text']}" for n, a in arts)


def ask_anthropic(model: str, prompt: str) -> str:
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=300, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": model, "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json().get("content", []))


def ask_openai(model: str, prompt: str) -> str:
    r = requests.post("https://api.openai.com/v1/chat/completions", timeout=300, headers={
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "content-type": "application/json"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


PROVIDERS = {"claude": ask_anthropic, "anthropic": ask_anthropic, "openai": ask_openai}


def collect(questions_csv, out_csv, assistants, condition, runs=1, corpus=None, limit=None, dry_run=False, ask=None):
    qs = list(csv.DictReader(open(questions_csv, encoding="utf-8")))[: limit or None]
    if condition != "baseline" and not corpus and not dry_run:
        raise SystemExit("grounded/routine need --corpus (the official text).")
    law = law_text(corpus)
    exists = Path(out_csv).exists()
    done = {(r["question_id"], r["assistant"], r["run"], r["condition"])
            for r in csv.DictReader(open(out_csv, encoding="utf-8"))} if exists else set()
    n = 0
    with open(out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if not exists:
            w.writeheader()
        for spec in assistants:
            provider, model = spec.split(":", 1)
            for run in range(1, runs + 1):
                for q in qs:
                    key = (q["question_id"], provider, str(run), condition)
                    if key in done:
                        continue          # resume safely after an interruption
                    lang = q.get("lang", "en")
                    prompt = PROMPTS[lang][condition].format(q=q["question"], law=law)
                    if dry_run:
                        ans = f"[dry run] answer to {q['question_id']}"
                    else:
                        fn = ask or PROVIDERS[provider]
                        for attempt in range(3):
                            try:
                                ans = fn(model, prompt); break
                            except Exception as e:  # noqa: BLE001
                                if attempt == 2:
                                    ans = f"[ERROR] {type(e).__name__}: {e}"
                                time.sleep(5 * (attempt + 1))
                    w.writerow({"answer_id": f"{provider}-{condition}-{run}-{q['question_id']}", "question_id": q["question_id"],
                                "assistant": provider, "model_version": model,
                                "settings": "API; no web search; default temperature" + ("; full official text" if condition != "baseline" else ""),
                                "language": lang, "date": dt.date.today().isoformat(), "run": run, "condition": condition,
                                "minutes": "", "answer": ans})
                    f.flush(); n += 1
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("questions"); ap.add_argument("out")
    ap.add_argument("--assistant", action="append", required=True, help="provider:model, e.g. claude:claude-sonnet-5-5")
    ap.add_argument("--condition", default="baseline", choices=["baseline", "grounded", "routine"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--corpus"); ap.add_argument("--limit", type=int); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    print(collect(a.questions, a.out, a.assistant, a.condition, a.runs, a.corpus, a.limit, a.dry_run), "answers written to", a.out)
