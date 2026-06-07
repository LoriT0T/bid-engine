"""LIBRARY — deterministic lookup over the SAMPLE/SYNTHETIC content library.

Concern (one): given a section type + keywords, return the best-matching synthetic
snippets. Pure deterministic scoring (tag overlap), no model call.

Honesty guard: load_library() ASSERTS every snippet is flagged synthetic. This is
fabricated illustrative content, never real proprietary bid material.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .types import LibrarySnippet

_DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_library" / "snippets.json"

# Map a free-text section heading onto a library section_type.
_SECTION_HINTS = {
    "methodology": ["method", "approach", "delivery", "plan", "work", "scope", "execution"],
    "team": ["team", "staff", "personnel", "expert", "cv", "resource", "key person"],
    "experience": ["experience", "track", "past", "performance", "reference", "similar", "project"],
    "quality": ["quality", "assurance", "qa", "standard", "iso"],
    "timeline": ["timeline", "schedule", "milestone", "duration", "gantt", "time"],
    "commercial": ["price", "pricing", "cost", "fee", "financial", "commercial", "budget"],
    "compliance": ["compliance", "regulat", "conform", "policy", "confidential", "security", "data"],
    "general": ["general", "overview", "introduction", "objective", "understanding", "summary"],
}


def load_library(path: Path | str | None = None) -> list[LibrarySnippet]:
    p = Path(path) if path else _DEFAULT_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    snippets: list[LibrarySnippet] = []
    for rec in data["snippets"]:
        if rec.get("synthetic") is not True:
            raise ValueError(f"library integrity: snippet {rec.get('id')} is not flagged synthetic")
        snippets.append(LibrarySnippet(
            id=rec["id"],
            section_type=rec["section_type"],
            tags=rec["tags"],
            text_en=rec["text_en"],
            text_ar=rec["text_ar"],
            synthetic=True,
        ))
    return snippets


def lookup(section: str, keywords: list[str], library: list[LibrarySnippet],
           top_k: int = 2) -> list[LibrarySnippet]:
    """Score snippets by section-type match + keyword/tag overlap; return top_k."""
    section_type = _classify_section(section, keywords)
    haystack = set(_tokens(section)) | {k.lower() for k in keywords}

    scored: list[tuple[int, LibrarySnippet]] = []
    for snip in library:
        score = 0
        if snip.section_type == section_type:
            score += 5
        score += len(haystack & {t.lower() for t in snip.tags}) * 2
        scored.append((score, snip))

    scored.sort(key=lambda x: x[0], reverse=True)
    best = [s for score, s in scored if score > 0][:top_k]
    if best:
        return best
    # deterministic fallback: the general snippet, so DRAFT always has something
    general = [s for s in library if s.section_type == "general"]
    return general[:1] or library[:1]


def _classify_section(section: str, keywords: list[str]) -> str:
    text = (section + " " + " ".join(keywords)).lower()
    best_type, best_hits = "general", 0
    for stype, hints in _SECTION_HINTS.items():
        hits = sum(1 for h in hints if h in text)
        if hits > best_hits:
            best_type, best_hits = stype, hits
    return best_type


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z؀-ۿ]{3,}", text.lower())
