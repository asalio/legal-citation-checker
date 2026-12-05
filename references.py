"""General legal references (EU legislation, CJEU, ECLI, ECtHR, quotations): extraction,
EUR-Lex existence check, and the verification record. Used by app.py."""

import datetime
import hashlib
import re

import requests

# ---------------------------------------------------------------------------
# 1. Extraction
# ---------------------------------------------------------------------------

REGULATION = re.compile(
    r"Regulation\s*\((EU|EC|EEC|Euratom)\)\s*(No\.?\s*)?(\d{1,4})/(\d{1,4})", re.I
)
DIRECTIVE = re.compile(
    r"Directive\s*(?:\((EU|EC|EEC)\)\s*)?(\d{2,4})/(\d{1,4})(?:/(EU|EC|EEC))?", re.I
)
CJEU_CASE = re.compile(r"\b([CT])[-‑–](\d{1,4})/(\d{2})\b")
ECLI = re.compile(r"\bECLI:[A-Z]{2}:[A-Z0-9]+:\d{4}:[A-Z0-9.]+\b")
ECTHR_APP = re.compile(r"(?:[Aa]pplication|[Aa]pp\.?)\s*[Nn]o\.?\s*(\d{1,6}/\d{2})")
QUOTE = re.compile(r"[\"“]([^\"”]{40,600})[\"”]")


def _full_year(y: int) -> int:
    if y >= 100:
        return y
    return 1900 + y if y > 50 else 2000 + y


def extract_references(text: str) -> list[dict]:
    """Return a list of references found in the text, without duplicates."""
    found, seen = [], set()

    def add(kind, label, link, eli=None):
        if label in seen:
            return
        seen.add(label)
        found.append({"type": kind, "reference": label, "link": link, "eli": eli})

    for m in REGULATION.finditer(text):
        a, b = int(m.group(3)), int(m.group(4))
        # Pre-2015 style "No 1049/2001" is number/year; newer "(EU) 2024/1689" is year/number.
        num, year = (a, _full_year(b)) if m.group(2) else (b, _full_year(a))
        eli = f"https://eur-lex.europa.eu/eli/reg/{year}/{num}/oj"
        label = (f"Regulation ({m.group(1).upper()}) No {num}/{year}" if m.group(2)
                 else f"Regulation ({m.group(1).upper()}) {year}/{num}")
        add("EU regulation", label, eli, eli)

    for m in DIRECTIVE.finditer(text):
        year, num = _full_year(int(m.group(2))), int(m.group(3))
        eli = f"https://eur-lex.europa.eu/eli/dir/{year}/{num}/oj"
        add("EU directive", f"Directive {year}/{num}", eli, eli)

    for m in CJEU_CASE.finditer(text):
        case = f"{m.group(1)}-{m.group(2)}/{m.group(3)}"
        link = f"https://curia.europa.eu/juris/liste.jsf?num={case}&language=en"
        add("CJEU case", case, link)

    for m in ECLI.finditer(text):
        link = f"https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=ecli:{m.group(0)}"
        add("ECLI", m.group(0), link)

    for m in ECTHR_APP.finditer(text):
        app = m.group(1)
        link = 'https://hudoc.echr.coe.int/eng#{"appno":["' + app + '"]}'
        add("ECtHR application", f"App. no. {app}", link)

    for m in QUOTE.finditer(text):
        q = " ".join(m.group(1).split())
        add("Quotation", (q[:120] + "...") if len(q) > 120 else q, "")

    return found


# ---------------------------------------------------------------------------
# 2. Automatic check (only where a reliable public URL exists)
# ---------------------------------------------------------------------------

def auto_check(ref: dict) -> str:
    """Check that EU legislation exists via its ELI address. Everything else is manual."""
    if not ref.get("eli"):
        return "Manual check"
    try:
        r = requests.get(ref["eli"], timeout=10, allow_redirects=True,
                         headers={"User-Agent": "AI-Output-Verification-Log/0.1"})
        if r.status_code == 200:
            return "Found on EUR-Lex"
        if r.status_code == 404:
            return "NOT FOUND"
        return f"Unclear (HTTP {r.status_code})"
    except requests.RequestException:
        return "Could not connect"


# ---------------------------------------------------------------------------
# 3. Report
# ---------------------------------------------------------------------------

def build_report(text, reviewer, matter, prior_assessment, rows, final_note) -> str:
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    counts = {}
    for r in rows:
        counts[r["Human status"]] = counts.get(r["Human status"], 0) + 1

    lines = [
        "# AI Output Verification Record",
        "",
        f"- **Matter:** {matter or '-'}",
        f"- **Reviewer:** {reviewer or '-'}",
        f"- **Date:** {now}",
        f"- **Document fingerprint (SHA-256):** `{digest}`",
        "",
        "## 1. Reviewer's assessment before checking",
        prior_assessment or "_(none recorded)_",
        "",
        "## 2. References checked",
        "",
        "| # | Type | Reference | Automatic check | Human status | Note |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(rows, 1):
        ref = r["Reference"].replace("|", "/")
        note = (r.get("Note") or "").replace("|", "/")
        lines.append(f"| {i} | {r['Type']} | {ref} | {r['Automatic check']} | "
                     f"{r['Human status']} | {note} |")
    lines += [
        "",
        "**Summary:** " + ", ".join(f"{k}: {v}" for k, v in counts.items()),
        "",
        "## 3. Final conclusion of the reviewer",
        final_note or "_(none recorded)_",
        "",
        "_This record documents the human verification of an AI-assisted text. "
        "It does not certify the legal correctness of the text as a whole._",
    ]
    return "\n".join(lines)
