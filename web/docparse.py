"""DOCPARSE — turn an uploaded file's bytes into plain tender text.

This is an APP concern (I/O), not engine logic: the engine takes text in. This unit
converts .txt / .docx / .pdf bytes to text so the engine can ingest them unchanged.

Compartmentalization: one concern (bytes -> text), one narrow entry point
(extract_text). No engine import, no model call. .docx is parsed with the stdlib
(it is a zip of XML) to avoid a fragile dependency; .pdf uses pypdf.

Upload hygiene: a hard size ceiling; nothing is persisted — callers pass bytes that
live only for the request.
"""

from __future__ import annotations

import io
import zipfile
import xml.etree.ElementTree as ET

MAX_BYTES = 5 * 1024 * 1024  # 5 MB ceiling for an uploaded tender
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SUPPORTED = (".txt", ".docx", ".pdf")


def extract_text(filename: str, data: bytes) -> str:
    """Dispatch on extension. Raises ValueError on unsupported type / empty result."""
    if data is None or len(data) == 0:
        raise ValueError("empty file")
    if len(data) > MAX_BYTES:
        raise ValueError(f"file too large (> {MAX_BYTES // (1024*1024)} MB)")

    name = (filename or "").lower()
    if name.endswith(".txt"):
        text = _from_txt(data)
    elif name.endswith(".docx"):
        text = _from_docx(data)
    elif name.endswith(".pdf"):
        text = _from_pdf(data)
    else:
        raise ValueError(f"unsupported file type (allowed: {', '.join(SUPPORTED)})")

    text = text.strip()
    if not text:
        raise ValueError("no extractable text found in file")
    return text


def _from_txt(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _from_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError) as e:
        raise ValueError(f"invalid .docx file: {e}")
    root = ET.fromstring(xml)
    paragraphs: list[str] = []
    for p in root.iter(_W + "p"):
        parts = [t.text for t in p.iter(_W + "t") if t.text]
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def _from_pdf(data: bytes) -> str:
    from pypdf import PdfReader  # imported here so non-PDF paths need no dependency
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as e:  # pypdf raises a variety of types on malformed input
        raise ValueError(f"could not read PDF: {e}")
