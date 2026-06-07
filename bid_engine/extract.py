"""EXTRACT — read a tender and produce a structured RequirementsMap.

The deterministic-leaning, structured-output step (Foundry V0 RELIABILITY:
deterministic critical path). No model call: section detection and requirement
mining are rule-based, so the map is reproducible and testable without a key.
The model is reserved for DRAFT, where genuine bilingual judgment is needed.

Concern (one): tender text -> {sections, requirements}.
"""

from __future__ import annotations

import re

from .types import Requirement, RequirementsMap, TenderDocument

# Modal cues that mark an obligation the bid must answer (English + Arabic).
_MANDATORY = [
    r"\bshall\b", r"\bmust\b", r"\brequired to\b", r"\bis required\b",
    r"\bare required\b", r"\bmandatory\b",
    "يجب", "يلزم", "مطلوب", "إلزامي", "ينبغي",
]
_OPTIONAL = [r"\bshould\b", r"\bmay\b", r"\bpreferred\b", "يُفضل", "يفضّل"]
_MODAL_RE = re.compile("|".join(_MANDATORY + _OPTIONAL))
_MANDATORY_RE = re.compile("|".join(_MANDATORY))

# A heading: a short line, optionally numbered, not ending in sentence punctuation.
_HEADING_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*[\.\)]?\s+|[A-Z]\.\s+|section\s+\d+|القسم\s+|البند\s+)?"
    r"(?P<title>[^\n.؟!]{3,80})\s*:?\s*$",
    re.I,
)

_STOPWORDS = {
    "the", "and", "for", "with", "this", "that", "shall", "must", "will", "are",
    "any", "all", "from", "into", "such", "each", "your", "our", "their",
    "في", "من", "على", "إلى", "عن", "أن", "يجب", "مع", "هذا", "التي", "الذي",
}


def extract(tender: TenderDocument) -> RequirementsMap:
    lines = tender.raw_text.split("\n")
    sections: list[str] = []
    requirements: list[Requirement] = []
    current_section = "General"
    counter = 0

    # Buffer consecutive non-heading lines into one logical paragraph, so a
    # requirement that wraps across physical lines is mined as ONE sentence.
    # (Invariant: segment on logical units, not physical line-wraps — see LESSONS L-001.)
    buffer: list[str] = []

    def flush() -> None:
        nonlocal counter
        if not buffer:
            return
        paragraph = " ".join(buffer)
        buffer.clear()
        for sentence in _split_sentences(paragraph):
            if _MODAL_RE.search(sentence):
                counter += 1
                requirements.append(Requirement(
                    id=f"R-{counter:03d}",
                    section=current_section,
                    text=sentence.strip(),
                    mandatory=bool(_MANDATORY_RE.search(sentence)),
                    keywords=_keywords(sentence),
                ))

    for raw in lines:
        line = raw.strip()
        if not line:
            flush()
            continue
        if _is_heading(line):
            flush()
            current_section = _clean_heading(line)
            if current_section not in sections:
                sections.append(current_section)
            continue
        buffer.append(line)
    flush()

    if not sections:
        sections = ["General"]

    return RequirementsMap(
        tender_title=tender.title,
        sections=sections,
        requirements=requirements,
    )


def _is_heading(line: str) -> bool:
    if _MODAL_RE.search(line):
        return False  # an obligation sentence, not a heading
    if len(line) > 80 or line.endswith((".", "؟", "!")):
        return False
    if re.match(r"^\s*(\d+(\.\d+)*[\.\)]|[A-Z]\.|section\s|القسم|البند|الجزء)", line, re.I):
        return True
    # ALL-CAPS or Title-style short line, or ends with a colon
    if line.endswith(":"):
        return True
    words = line.split()
    if 1 <= len(words) <= 8 and line == line.upper() and any(c.isalpha() for c in line):
        return True
    return False


def _clean_heading(line: str) -> str:
    m = _HEADING_RE.match(line)
    title = m.group("title") if m else line
    return title.strip(" :#").strip()[:80] or "General"


def _split_sentences(line: str) -> list[str]:
    parts = re.split(r"(?<=[\.؟!])\s+|;\s+|•\s+", line)
    return [p for p in (p.strip() for p in parts) if p]


def _keywords(sentence: str) -> list[str]:
    words = re.findall(r"[A-Za-z؀-ۿ]{3,}", sentence.lower())
    seen: list[str] = []
    for w in words:
        if w in _STOPWORDS or _MODAL_RE.search(w):
            continue
        if w not in seen:
            seen.append(w)
    return seen[:8]
