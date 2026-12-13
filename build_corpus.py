"""
Build the official-text corpus from the AI Act as published on EUR-Lex.

Easiest: in the app, press "Download official text" in the sidebar. Or from a terminal:
      python build_corpus.py --download --law ai_act --lang en
      python build_corpus.py --download --law ai_act --lang pt
This fetches the Regulation as published in the Official Journal from EUR-Lex. If you rely on a
consolidated version (e.g. after the 2026 Digital Omnibus), use the manual route below instead.

Manual route (always works):
1. Open EUR-Lex: Regulation (EU) 2024/1689, consolidated version you rely on
   (note its date), in English and/or Portuguese.
2. Save the page as HTML (File > Save as) or copy all text into a .txt file.
3. Run:
      python build_corpus.py AI_Act_EN.html --law ai_act --lang en --version "consolidated 2026-07-27"
      python build_corpus.py AI_Act_PT.html --law ai_act --lang pt --version "consolidated 2026-07-27"
      python build_corpus.py GDPR_EN.html   --law gdpr   --lang en --version "2016/679 as in force"

This writes data/corpus_<law>_<lang>.json with the title and full text of every
article and annex. The checker then compares claims with the OFFICIAL TEXT, with no
hand-written keyword lists.
"""

from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
from datetime import date
from pathlib import Path

HEAD = {
    "en": re.compile(r"^Article\s+(\d{1,3})\s*$", re.I),
    "pt": re.compile(r"^Artigo\s+(\d{1,3})\.?\s*[ºo°]?\s*$", re.I),
}
ANNEX = {
    "en": re.compile(r"^ANNEX\s+([IVXL]+)\s*$"),
    "pt": re.compile(r"^ANEXO\s+([IVXL]+)\s*$"),
}


def to_lines(raw: str) -> list[str]:
    if "<" in raw and ">" in raw:
        raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</tr>|</li>|</td>", "\n", raw)
        raw = re.sub(r"<[^>]+>", " ", raw)
        raw = htmllib.unescape(raw)
    raw = raw.replace("\xa0", " ")
    # Consolidated texts mark where each change comes from: ▼B (the original act), ▼M1 (first
    # amendment), ▼C1 (corrigendum), ►M1 … ◄ (a change inside a sentence). They are not part of the
    # law. Left in, they ended up in quotations and, on a line of their own, were read as an article title.
    raw = re.sub(r"[▼►]\s*[A-Z]\d*\b|◄", " ", raw)
    lines = (re.sub(r"\s+", " ", l).strip() for l in raw.splitlines())
    return [l for l in lines if l]


def parse(lines: list[str], lang: str) -> tuple[dict, dict]:
    articles, annexes = {}, {}
    cur, kind, buf = None, None, []

    def flush():
        if cur is None:
            return
        title = buf[0] if buf else ""
        body = " ".join(buf[1:]).strip()
        target = articles if kind == "article" else annexes
        # keep the first full occurrence (tables of contents repeat headings without text)
        if cur not in target or len(body) > len(target[cur]["text"]):
            target[cur] = {"title": title, "text": body}

    for line in lines:
        m = HEAD[lang].match(line)
        a = ANNEX[lang].match(line)
        if m or a:
            flush()
            cur = int(m.group(1)) if m else a.group(1)
            kind = "article" if m else "annex"
            buf = []
            continue
        if cur is not None:
            buf.append(line)
    flush()
    return articles, annexes


from laws import CELEX, NAMES  # noqa: E402

URL = "https://eur-lex.europa.eu/legal-content/{lang}/TXT/HTML/?uri=CELEX:{celex}"
CELLAR = "http://publications.europa.eu/resource/celex/{celex}"
CELLAR_LANG = {"en": "eng", "pt": "por"}


def download(law: str = "ai_act", lang: str = "en", timeout: int = 90, celex: str | None = None) -> str:
    """Fetch the Official Journal text of a law. Tries the EU Publications Office first (no bot check),
    then EUR-Lex. Raises RuntimeError with a plain reason."""
    import requests
    if law not in CELEX:
        raise RuntimeError(f"No official number known for '{law}'. Use the manual route.")
    celex, problems = celex or CELEX[law], []
    tries = [(CELLAR.format(celex=celex), {"Accept": "application/xhtml+xml, text/html",
                                           "Accept-Language": CELLAR_LANG.get(lang, "eng")}),
             (URL.format(lang=lang.upper(), celex=celex), {})]
    for url, headers in tries:
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": "Legal-Citation-Checker/2.0", **headers})
        except Exception as e:  # noqa: BLE001
            problems.append(type(e).__name__)
            continue
        if r.status_code == 200 and len(r.text) > 50000:
            r.encoding = r.encoding or "utf-8"
            return r.text
        problems.append(f"status {r.status_code}")
    raise RuntimeError(f"The official text of the {NAMES.get(law, law)} could not be downloaded ({', '.join(problems)}). "
                       "Check your internet connection, or save the page from EUR-Lex and upload it.")


SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"


def versions(laws: list[str] | None = None, timeout: int = 90, tries: int = 2) -> dict[str, list[str]]:
    """All texts of each law in the EU Publications Office catalogue, newest first: the consolidated
    versions (CELEX numbers such as 02024R1689-20260727 = the Act with every amendment up to 27 July
    2026), then the original Official Journal text. One short query per law, retried if the catalogue is slow;
    a law whose query fails keeps only its original text in the list."""
    import time
    import requests
    out = {}
    for law in laws or list(CELEX):
        prefix = "0" + CELEX[law][1:] + "-"
        q = ("PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> SELECT DISTINCT ?c WHERE { "
             f'?w cdm:resource_legal_id_celex ?c . FILTER(STRSTARTS(STR(?c), "{prefix}")) }}')
        found = None
        for attempt in range(tries):
            try:
                r = requests.get(SPARQL, params={"query": q}, timeout=timeout,
                                 headers={"Accept": "application/sparql-results+json", "User-Agent": "Legal-Citation-Checker/2.1"})
                r.raise_for_status()
                found = [row["c"]["value"] for row in r.json()["results"]["bindings"]]
                break
            except Exception:  # noqa: BLE001
                time.sleep(2 * (attempt + 1))
        if found is None and len(laws or CELEX) == 1:
            raise RuntimeError("The EU Publications Office did not answer. Try again later.")
        out[law] = sorted(found or [], reverse=True) + [CELEX[law]]
    return out


def version_date(celex: str) -> str:
    """'02024R1689-20260727' -> '2026-07-27'; '' for an original Official Journal text."""
    if "-" not in celex:
        return ""
    d = celex.rsplit("-", 1)[-1]
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def current_celex(law: str, lang: str) -> str:
    """The version of a law on this computer (its CELEX number)."""
    p = Path(__file__).parent / "data" / f"corpus_{law}_{lang}.json"
    if not p.exists():
        return ""
    return json.loads(p.read_text(encoding="utf-8")).get("celex") or CELEX.get(law, "")


def _rank(celex: str) -> str:
    return version_date(celex) or "0000-00-00"


def outdated(newest: dict[str, str]) -> list[tuple[str, str]]:
    """(law, language) for every text on this computer that is older than the newest version listed
    in the catalogue. `newest` maps each law to its newest CELEX number, as versions() finds it."""
    out = []
    for p in sorted((Path(__file__).parent / "data").glob("corpus_*_*.json")):
        law, lang = p.stem[len("corpus_"):].rsplit("_", 1)
        if law in newest and _rank(newest[law]) > _rank(current_celex(law, lang)):
            out.append((law, lang))
    return out


def update(law: str, lang: str, available: list[str] | None = None) -> dict:
    """Bring a law up to date: download the newest version that is newer than the one on this computer.
    If the newest one cannot be downloaded in this language yet, try the next newest."""
    available = available or versions([law])[law]
    have = current_celex(law, lang)
    problems = []
    for celex in available:
        if have and _rank(celex) <= _rank(have):
            break
        try:
            raw = download(law, lang, celex=celex)
        except RuntimeError as e:
            problems.append(f"{celex}: {e}")
            continue
        d = version_date(celex)
        ver = (f"Consolidated text of {d} (CELEX {celex})" if d else f"Official Journal text (CELEX {celex})")
        r = build(raw, law, lang, f"{ver}, downloaded {date.today().isoformat()}", "EU Publications Office", celex=celex)
        if "error" in r:
            problems.append(f"{celex}: {r['error']}")
            continue
        r.update(law=law, lang=lang, celex=celex, date=d, status="updated", previous=have)
        return r
    newest = available[0] if available else have
    status = "up to date" if _rank(have) >= _rank(newest) else "newer version listed but not downloadable yet"
    return {"law": law, "lang": lang, "status": status, "celex": have, "newest": newest, "problems": problems}


def rebuild(law: str, lang: str) -> dict:
    """Download the version of a law already on this computer again and rebuild it, keeping its
    version description. Used after a change to how texts are read; the version stays the same."""
    p = Path(__file__).parent / "data" / f"corpus_{law}_{lang}.json"
    old = json.loads(p.read_text(encoding="utf-8"))
    celex = old.get("celex") or CELEX[law]
    return build(download(law, lang, celex=celex), law, lang, old.get("legal_version", ""),
                 old.get("source_file", ""), celex=celex)


def build(raw: str, law: str, lang: str, version: str = "", source_name: str = "", out: str | None = None, celex: str = "") -> dict:
    """Parse EUR-Lex HTML or text and write data/corpus_<law>_<lang>.json. Returns a summary dict."""
    arts, annexes = parse(to_lines(raw), lang)
    path = Path(out or Path(__file__).parent / "data" / f"corpus_{law}_{lang}.json")
    found = sorted(arts)
    summary = {"path": str(path), "articles": len(arts), "annexes": len(annexes),
               "missing": [n for n in range(1, (max(found) if found else 0) + 1) if n not in arts]}
    expected = {"ai_act": 113, "gdpr": 99, "dsa": 93, "dma": 54, "data_act": 50, "nis2": 46, "pld": 24}.get(law, 5)
    if len(arts) < expected * 0.9:
        summary["error"] = (f"Only {len(arts)} articles found: this does not look like the full text of the "
                            f"{NAMES.get(law, law)} in {lang.upper()}. Nothing was saved.")
        return summary
    # Write to a temporary file first and then swap it in, so the app never reads a half-written text
    # (updates can now happen in the background while someone is checking a document).
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({
        "law": law, "source_file": source_name, "language": lang, "legal_version": version,
        "celex": celex or CELEX.get(law, ""),
        "built": date.today().isoformat(),
        "articles": {str(k): v for k, v in sorted(arts.items())}, "annexes": annexes,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", nargs="?", help="saved EUR-Lex HTML or .txt (not needed with --download)")
    ap.add_argument("--download", action="store_true", help="fetch the Official Journal text from EUR-Lex")
    ap.add_argument("--lang", choices=["en", "pt"], default="en")
    ap.add_argument("--law", default="ai_act", help="short name: " + ", ".join(CELEX))
    ap.add_argument("--version", default="", help="e.g. 'consolidated 2026-07-27' - which text this is")
    ap.add_argument("--out", default=None)
    ap.add_argument("--latest", action="store_true", help="download the newest consolidated version if it is newer")
    ap.add_argument("--all", action="store_true", help="with --latest or --rebuild: every law, English and Portuguese")
    ap.add_argument("--rebuild", action="store_true",
                    help="download the version already on this computer again and rebuild it (after a parser change)")
    a = ap.parse_args()

    if a.rebuild:
        for law, lang in ([(l, g) for l in CELEX for g in ("en", "pt")] if a.all else [(a.law, a.lang)]):
            try:
                r = rebuild(law, lang)
            except (RuntimeError, FileNotFoundError) as e:
                r = {"error": str(e)}
            print(f"{NAMES.get(law, law)} ({lang.upper()}): " + (r.get("error") or f"{r['articles']} articles"), flush=True)
        return

    if a.latest:
        targets = [(l, g) for l in CELEX for g in ("en", "pt")] if a.all else [(a.law, a.lang)]
        try:
            avail = versions(sorted({l for l, _ in targets}))
        except RuntimeError as e:
            sys.exit(str(e))
        for law, lang in targets:
            r = update(law, lang, avail[law])
            print(f"{NAMES.get(law, law)} ({lang.upper()}): {r['status']} - {r['celex']}", flush=True)
        return

    if a.download:
        try:
            raw = download(a.law, a.lang)
        except RuntimeError as e:
            sys.exit(f"Download failed: {e}")
        src, ver = "Publications Office / EUR-Lex", a.version or f"Official Journal text, downloaded {date.today().isoformat()}"
    elif a.source:
        raw, src, ver = Path(a.source).read_text(encoding="utf-8", errors="ignore"), Path(a.source).name, a.version
    else:
        sys.exit("Give a saved EUR-Lex file, or use --download.")
    r = build(raw, a.law, a.lang, ver, src, a.out)
    if "error" in r:
        sys.exit(r["error"])
    print(f"{r['articles']} articles, {r['annexes']} annexes -> {r['path']}")
    if r["missing"]:
        print(f"WARNING: missing article numbers: {r['missing'][:20]}", file=sys.stderr)


if __name__ == "__main__":
    main()
