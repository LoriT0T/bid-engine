"""ORCHESTRATOR — wires the pipeline. Contains NO concern logic.

Foundry V0 COMPARTMENTALIZATION: this reads like a table of contents.
INGEST -> EXTRACT -> (LIBRARY lookup + DRAFT per requirement) -> ASSEMBLE -> COMPLETENESS.
Every transformation belongs to a unit; the orchestrator only sequences and passes
outputs to inputs. It is also the only place the model seam and library are injected,
so the whole pipeline is testable with a fake seam.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import assemble as assemble_mod
from . import completeness as completeness_mod
from . import draft as draft_mod
from . import extract as extract_mod
from . import ingest as ingest_mod
from . import library as library_mod
from .model_seam import ModelSeam
from .types import (
    BilingualDraft,
    CompletenessReport,
    LibrarySnippet,
    RequirementsMap,
    TenderDocument,
)


@dataclass
class PipelineResult:
    tender: TenderDocument
    requirements: RequirementsMap
    draft: BilingualDraft
    completeness: CompletenessReport
    deliverable_markdown: str


def run_pipeline(text: str, seam: ModelSeam,
                 library: list[LibrarySnippet] | None = None,
                 title: str | None = None) -> PipelineResult:
    lib = library if library is not None else library_mod.load_library()

    tender = ingest_mod.ingest(text, title=title)
    requirements = extract_mod.extract(tender)

    sections = []
    for req in requirements.requirements:
        snippets = library_mod.lookup(req.section, req.keywords, lib)
        sections.append(draft_mod.draft_section(req, snippets, seam))
    draft = BilingualDraft(tender_title=tender.title, sections=sections)

    report = completeness_mod.check(requirements, draft)
    model_summary = _summarize_modes(draft)
    deliverable = assemble_mod.assemble(tender, draft, report, model_summary)

    return PipelineResult(
        tender=tender,
        requirements=requirements,
        draft=draft,
        completeness=report,
        deliverable_markdown=deliverable,
    )


def _summarize_modes(draft: BilingualDraft) -> str:
    if not draft.sections:
        return "no requirements drafted"
    modes: dict[str, int] = {}
    for s in draft.sections:
        modes[s.mode] = modes.get(s.mode, 0) + 1
    parts = ", ".join(f"{n}× {m}" for m, n in modes.items())
    models = sorted({s.en_model for s in draft.sections} | {s.ar_model for s in draft.sections})
    return f"{parts} | models: {', '.join(models)}"
