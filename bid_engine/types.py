"""Shared data contracts for the bid engine.

Per Foundry V0 COMPARTMENTALIZATION: every component depends ONLY on these shared
types, never on a sibling component. This module is pure data — no logic, no I/O,
no model calls. It is the one thing all units are allowed to import in common.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# --- INGEST output --------------------------------------------------------

@dataclass
class TenderDocument:
    """A cleaned, vetted tender ready for extraction.

    `warnings` carries input-rail notes (e.g. suspected injection lines treated
    as data). The raw text is preserved; ingestion normalizes, it does not censor.
    """
    title: str
    raw_text: str
    char_count: int
    warnings: list[str] = field(default_factory=list)


# --- EXTRACT output -------------------------------------------------------

@dataclass
class Requirement:
    """One thing the bid must respond to, located deterministically in the tender."""
    id: str                       # stable, e.g. "R-003"
    section: str                  # the heading it was found under
    text: str                     # the requirement sentence/clause
    mandatory: bool               # detected modal strength (shall/must/يجب => True)
    keywords: list[str] = field(default_factory=list)


@dataclass
class RequirementsMap:
    """The structured map of what the bid must answer. Deterministic, reproducible."""
    tender_title: str
    sections: list[str]
    requirements: list[Requirement]


# --- LIBRARY ---------------------------------------------------------------

@dataclass
class LibrarySnippet:
    """A SAMPLE/SYNTHETIC bid-response snippet. NOT real proprietary content.

    `synthetic` is always True for this library and is asserted at load time.
    """
    id: str
    section_type: str             # e.g. "methodology", "team", "experience"
    tags: list[str]
    text_en: str
    text_ar: str
    synthetic: bool = True


# --- MODEL SEAM ------------------------------------------------------------

@dataclass
class ModelResult:
    """The single return shape of every model-seam call.

    `mode` is one of: "real" (live generation), "no-key" (placeholder because no
    OPENROUTER_API_KEY), "fallback" (primary failed, secondary model used),
    "degraded" (all model paths failed; placeholder so the pipeline survives).
    """
    text: str
    model: str
    mode: str
    error: Optional[str] = None


# --- DRAFT output ----------------------------------------------------------

@dataclass
class DraftSection:
    """Parallel bilingual draft content for one requirement."""
    requirement_id: str
    section: str
    requirement_text: str
    mandatory: bool
    en_text: str
    ar_text: str
    source_snippet_ids: list[str]
    en_model: str
    ar_model: str
    mode: str                     # worst-case mode across the two calls


@dataclass
class BilingualDraft:
    tender_title: str
    sections: list[DraftSection]


# --- COMPLETENESS (reserved seam) -----------------------------------------

@dataclass
class CompletenessReport:
    """Reserved seam for the later-stage validator. Stage 1 does coverage only."""
    total_requirements: int
    drafted_requirements: int
    missing_requirement_ids: list[str]
    note: str
