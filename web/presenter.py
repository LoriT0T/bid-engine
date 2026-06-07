"""PRESENTER — turn the engine's PipelineResult into a JSON-serializable view model.

App concern: the engine returns dataclasses; the browser needs JSON grouped for
display. This unit does NO bid logic — it only reshapes what the engine produced,
grouping requirements by section (first-seen order, like the engine's assembler).
"""

from __future__ import annotations

from bid_engine.orchestrator import PipelineResult

_RANK = {"real": 0, "fallback": 1, "no-key": 2, "degraded": 3}


def req_to_dict(ds) -> dict:
    """Shape ONE completed DraftSection for the browser. Shared by batch + streaming."""
    return {
        "id": ds.requirement_id,
        "section": ds.section,
        "mandatory": ds.mandatory,
        "requirement_text": ds.requirement_text,
        "en_text": ds.en_text,
        "ar_text": ds.ar_text,
        "en_model": ds.en_model,
        "ar_model": ds.ar_model,
        "mode": ds.mode,
        "source_snippet_ids": ds.source_snippet_ids,
    }


def to_view(result: PipelineResult) -> dict:
    # group draft sections by tender section, preserving first-seen order
    order: list[str] = []
    grouped: dict[str, list] = {}
    for ds in result.draft.sections:
        if ds.section not in grouped:
            grouped[ds.section] = []
            order.append(ds.section)
        grouped[ds.section].append(req_to_dict(ds))

    overall_mode = _overall_mode(result.draft.sections)
    models = sorted({s.en_model for s in result.draft.sections}
                    | {s.ar_model for s in result.draft.sections})

    return {
        "tender_title": result.tender.title,
        "char_count": result.tender.char_count,
        "warnings": result.tender.warnings,
        "overall_mode": overall_mode,
        "any_real": any(s.mode in ("real", "fallback") for s in result.draft.sections),
        "models": models,
        "coverage": {
            "total": result.completeness.total_requirements,
            "drafted": result.completeness.drafted_requirements,
            "missing": result.completeness.missing_requirement_ids,
            "note": result.completeness.note,
        },
        "sections": [{"section": name, "requirements": grouped[name]} for name in order],
    }


def _overall_mode(sections) -> str:
    if not sections:
        return "no-key"
    return max((s.mode for s in sections), key=lambda m: _RANK.get(m, 0))
