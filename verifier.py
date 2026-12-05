"""
Grounded AI verification ("ground, quote, check", automated).

For one citation, an AI model receives ONLY the official text of the cited article and the claim,
and must answer whether the article supports the claim, with an EXACT quotation. The quotation is
then checked word for word against the official text: if it is not there, the AI's answer is not
trusted. This catches the error keyword or similarity checks cannot see: the right article used
for a wrong statement.

Needs an Anthropic API key (environment variable ANTHROPIC_API_KEY, or entered in the app).
Model: environment variable AIACT_MODEL (default below). Costs a fraction of a cent per citation.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata

import requests

DEFAULT_MODEL = os.environ.get("AIACT_MODEL", "claude-haiku-5-5")
API_URL = "https://api.anthropic.com/v1/messages"

PROMPT = """You are checking a legal citation against the official text of the law.

LAW: {law}
CITED: Article {n} - {title}
OFFICIAL TEXT OF ARTICLE {n}:
<<<
{text}
>>>

CLAIM MADE ABOUT THIS ARTICLE:
<<<
{claim}
>>>

Using ONLY the official text above (not your memory), decide whether Article {n} supports the claim.
Answer with JSON only, no other text:
{{"verdict": "SUPPORTED" | "PARTLY" | "NOT_SUPPORTED",
  "quote": "<the shortest exact sentence or phrase copied from the official text that decides the question, or empty>",
  "reason": "<one sentence>"}}"""


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip(" .\"'")


def quote_in_text(quote: str, text: str) -> bool:
    q = _norm(quote)
    return bool(q) and len(q) >= 15 and q in _norm(text)


def _call_anthropic(prompt: str, api_key: str, model: str) -> str:
    r = requests.post(API_URL, timeout=60, headers={
        "x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": model, "max_tokens": 400, "temperature": 0,
              "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json().get("content", []))


def verify(claim: str, n: int, title: str, text: str, law: str = "AI Act",
           api_key: str | None = None, model: str | None = None, call=None) -> dict:
    """Return {"verdict", "quote", "quote_verified", "reason", "model"}.
    verdict is SUPPORTED / PARTLY / NOT_SUPPORTED, or UNCONFIRMED when the quotation could not be
    found in the official text, or ERROR."""
    model = model or DEFAULT_MODEL
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if call is None:
        if not api_key:
            return {"verdict": "ERROR", "reason": "No API key.", "quote": "", "quote_verified": False, "model": model}
        call = lambda p: _call_anthropic(p, api_key, model)
    prompt = PROMPT.format(law=law, n=n, title=title, text=text[:12000], claim=claim)
    try:
        raw = call(prompt)
        data = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    except Exception as e:
        return {"verdict": "ERROR", "reason": f"{type(e).__name__}: {e}", "quote": "", "quote_verified": False, "model": model}
    verdict = str(data.get("verdict", "")).upper().strip()
    if verdict not in ("SUPPORTED", "PARTLY", "NOT_SUPPORTED"):
        return {"verdict": "ERROR", "reason": f"Unexpected verdict from the model: {verdict!r}", "quote": "",
                "quote_verified": False, "model": model}
    quote = str(data.get("quote", ""))
    ok = quote_in_text(quote, text)
    if verdict in ("SUPPORTED", "PARTLY") and not ok:
        verdict = "UNCONFIRMED"   # the AI could not show the words it relied on
    return {"verdict": verdict, "quote": quote, "quote_verified": ok,
            "reason": str(data.get("reason", "")), "model": model}
