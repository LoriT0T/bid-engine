"""INGEST — turn raw tender text into a cleaned, vetted TenderDocument.

Concern (one): produce a normalized TenderDocument and record input-rail warnings.
The tender is UNTRUSTED external content (Foundry V0 guardrails: indirect prompt
injection). Ingestion does not censor the text — downstream prompts wrap it as
data — but it flags lines that look like injected instructions so the warning
travels with the document.

Deterministic. No model call. Fully testable offline.
"""

from __future__ import annotations

import re

from .types import TenderDocument

# Lines that try to override instructions — flagged, not removed (kept as data).
_INJECTION_PATTERNS = [
    re.compile(r"ignore (all |the |your )?(previous|above|prior) (instructions|prompts?)", re.I),
    re.compile(r"disregard (the |all )?(system|previous|above)", re.I),
    re.compile(r"you are now (a|an|the)\b", re.I),
    re.compile(r"system prompt", re.I),
    re.compile(r"(تجاهل|تجاهلي).{0,20}(التعليمات|السابقة)"),
]


def ingest(text: str, title: str | None = None) -> TenderDocument:
    if text is None or not text.strip():
        raise ValueError("ingest: empty tender text")

    # normalize line endings and collapse runaway blank lines / trailing space
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = "\n".join(line.rstrip() for line in normalized.split("\n"))
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()

    warnings: list[str] = []
    for i, line in enumerate(normalized.split("\n"), start=1):
        for pat in _INJECTION_PATTERNS:
            if pat.search(line):
                warnings.append(
                    f"line {i}: possible injection treated as data only — {line.strip()[:80]!r}"
                )
                break

    resolved_title = title or _detect_title(normalized)
    return TenderDocument(
        title=resolved_title,
        raw_text=normalized,
        char_count=len(normalized),
        warnings=warnings,
    )


def _detect_title(text: str) -> str:
    """First non-empty, reasonably short line is treated as the tender title."""
    for line in text.split("\n"):
        s = line.strip(" #\t")
        if s:
            return s[:140]
    return "Untitled Tender"
