"""
The verification record: what was checked, against which version of the law, what the tool found and
what the reviewer decided. Produced as Markdown and as a printable HTML page (print it to PDF).
"""

import base64
import html
from pathlib import Path

from laws import NAMES

VERSION = "2.1"
COURSE = "AI for Judges and Arbitrators · Faculty of Law, University of Lisbon · 2026/2027"
LOGO = Path(__file__).parent / "assets" / "course_logo.png"


def logo_b64() -> str:
    return base64.b64encode(LOGO.read_bytes()).decode() if LOGO.exists() else ""


def record_md(meta: dict, rows: list, uncited: list, changes: list, conclusion: str,
              quote_rows: list | None = None) -> str:
    lines = ["# Citation verification record", "",
             f"- **Matter:** {meta['matter'] or '-'}", f"- **Reviewer:** {meta['reviewer'] or '-'}",
             f"- **Date:** {meta['date']}", f"- **Document:** {meta['source']}",
             f"- **Checked against:** {meta['versions']}", f"- **Method:** {meta['method']}",
             f"- **Review time:** {meta['minutes']:.1f} min",
             f"- **Text fingerprint (SHA-256):** `{meta['digest']}`", "",
             "## Reviewer's assessment before checking", meta["prior"] or "_(none recorded)_", "",
             "## Citations", "", "| # | Citation | Law | Tool | Suggested | AI check | Human decision | Note |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    if quote_rows:
        lines += ["", "## Quotations", "", "| # | Quotation | Cited | Tool | Found in | Human decision | Note |",
                  "|---|---|---|---|---|---|---|"]
        for r in quote_rows:
            lines.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    if changes:
        lines += ["", "## Corrections applied", ""] + [f"- {c}" for c in changes]
    if uncited:
        lines += ["", "## Rules stated with no citation", ""] + [
            f"- \"{u.get('clause') or u['sentence']}\" → consider Art. {u['article']} {NAMES[u['law']]} ({u['title']})"
            for u in uncited]
    lines += ["", "## Conclusion", conclusion or "_(none recorded)_", "",
              f"_Legal Citation Checker {VERSION}. The tool checks whether cited articles match the claims made about "
              "them, against the official text. It does not assess the legal analysis. The decisions above are the "
              "reviewer's own._"]
    return "\n".join(lines)


def record_html(md: str) -> str:
    body, in_table = [], False
    for line in md.splitlines():
        if line.startswith("|---"):
            continue
        if line.startswith("| "):
            if not in_table:
                body.append("<table>")
                in_table = True
            cells = [html.escape(c.strip()) for c in line.strip("|").split("|")]
            tag = "th" if line.startswith("| # ") else "td"
            body.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            body.append("</table>")
            in_table = False
        if line.startswith("# "):
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            t = html.escape(line[2:]).replace("**", "")
            body.append(f"<p class='li'>{t}</p>")
        elif line.strip():
            body.append(f"<p>{html.escape(line).replace('_', '')}</p>")
    if in_table:
        body.append("</table>")
    joined = "\n".join(body)
    logo = f"<img src='data:image/png;base64,{logo_b64()}' alt='' style='height:46px'>" if LOGO.exists() else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Citation verification record</title>
<style>body{{font:14px/1.5 -apple-system,Segoe UI,sans-serif;color:#060307;max-width:900px;margin:32px auto;padding:0 16px}}
h1{{font-size:22px;border-bottom:3px solid #3970ff;padding-bottom:8px}}h2{{font-size:16px;margin-top:22px;color:#3970ff}}
table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border:1px solid #dfe3ea;padding:5px 7px;text-align:left;vertical-align:top}}
th{{background:#eef3ff}}p.li{{margin:2px 0}}@media print{{body{{margin:0}}}}</style></head>
<body>{logo}{joined}<p style="color:#5b6170;font-size:12px;margin-top:26px">{COURSE}</p></body></html>"""
