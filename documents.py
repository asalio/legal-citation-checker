"""
Read the text of an uploaded document (PDF, Word, plain text or Markdown) so that it can be checked.
Everything happens on this computer: the document is not sent anywhere.
"""

from __future__ import annotations

import io
import re


def _tidy(text: str) -> str:
    """Undo the line-wrapping and hyphenation that PDF extraction leaves behind, keep paragraphs."""
    text = text.replace("\r", "").replace("\xa0", " ").replace("­", "")
    text = re.sub(r"(\w)-\n(?=[a-zà-ÿ])", r"\1", text)          # hyphen at line end
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"(?<![.!?:;\n])\n(?!\n)", " ", text)       # single line breaks inside a paragraph
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def read_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in reader.pages]
    return _tidy("\n\n".join(pages))


def read_docx(data: bytes) -> str:
    import docx
    d = docx.Document(io.BytesIO(data))
    parts = [p.text for p in d.paragraphs]
    for table in d.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    try:  # footnotes hold many citations in legal writing
        for rel in d.part.rels.values():
            if "footnotes" in rel.reltype:
                xml = rel.target_part.blob.decode("utf-8", errors="ignore")
                notes = [re.sub(r"<[^>]+>", "", n) for n in re.findall(r"<w:footnote [^>]*>(.*?)</w:footnote>", xml, re.S)]
                parts += [n.strip() for n in notes if n.strip()]
    except Exception:  # noqa: BLE001
        pass
    return "\n\n".join(p for p in parts if p.strip())


def read_upload(name: str, data: bytes) -> str:
    """Text of an uploaded file. Raises ValueError with a plain reason if it cannot be read."""
    low = name.lower()
    try:
        if low.endswith(".pdf"):
            text = read_pdf(data)
        elif low.endswith(".docx"):
            text = read_docx(data)
        elif low.endswith((".txt", ".md", ".markdown", ".text")):
            text = data.decode("utf-8", errors="ignore")
        else:
            raise ValueError("Upload a PDF, a Word document (.docx) or a text file.")
    except ValueError:
        raise
    except ImportError as e:
        raise ValueError(f"A reader for this file type is not installed ({e.name}). Run: pip install -r requirements.txt")
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"This file could not be read ({type(e).__name__}). Try saving it as PDF or copying the text.")
    if len(text.strip()) < 20:
        raise ValueError("No text found in this file. A scanned PDF needs OCR first; or copy the text in instead.")
    return text
