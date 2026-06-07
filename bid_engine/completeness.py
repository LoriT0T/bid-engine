"""COMPLETENESS — reserved seam for the later-stage validator.

Stage 1 deliberately implements COVERAGE ONLY: did every extracted requirement get
a bilingual draft? Full validation (requirement-by-requirement responsiveness,
mandatory-coverage scoring, language-quality checks) is a later stage and is named
here as deferred, not faked (Foundry V0 RED_LINES: distinguish built from deferred).

Concern (one): (RequirementsMap, BilingualDraft) -> CompletenessReport.
"""

from __future__ import annotations

from .types import BilingualDraft, CompletenessReport, RequirementsMap

_NOTE = (
    "Stage-1 coverage check only. Deferred to a later stage: per-requirement "
    "responsiveness scoring, mandatory-requirement coverage, and bilingual "
    "quality validation."
)


def check(req_map: RequirementsMap, draft: BilingualDraft) -> CompletenessReport:
    required_ids = [r.id for r in req_map.requirements]
    drafted_ids = {s.requirement_id for s in draft.sections}
    missing = [rid for rid in required_ids if rid not in drafted_ids]
    return CompletenessReport(
        total_requirements=len(required_ids),
        drafted_requirements=len(required_ids) - len(missing),
        missing_requirement_ids=missing,
        note=_NOTE,
    )
