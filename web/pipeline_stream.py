"""PIPELINE_STREAM — web-layer streaming orchestration over the UNCHANGED engine.

This is route handling for progressive/subset rendering. It calls the engine's own
units in the same order the engine orchestrator does — ingest -> extract -> (library
lookup + draft_section) per requirement — but yields one event as each section
completes, so the browser can render progressively with honest per-section loading.

It changes NOTHING about generation: the Arabic comes from the same draft.draft_section
+ model seam, identical to the validated batch path. Only the *delivery* is streamed.
"""

from __future__ import annotations

import json

from bid_engine import draft as draft_mod
from bid_engine import extract as extract_mod
from bid_engine import ingest as ingest_mod
from bid_engine import library as library_mod
from bid_engine.model_seam import ModelSeam

import presenter
import subset as subset_mod

_RANK = {"real": 0, "fallback": 1, "no-key": 2, "degraded": 3}
QUICK_TARGET = 3  # representative subset size for the fast demo (~20-30s live)


def _line(obj) -> str:
    return json.dumps(obj, ensure_ascii=False) + "\n"


def stream_events(text: str, seam: ModelSeam, library, quick: bool):
    """Yield NDJSON lines: one `meta`, then one `section` per draft, then `done`."""
    # 1) deterministic, instant steps (same engine units)
    tender = ingest_mod.ingest(text)
    rmap = extract_mod.extract(tender)
    all_reqs = rmap.requirements
    selected = subset_mod.select_subset(all_reqs, QUICK_TARGET) if quick else all_reqs

    # 2) meta: enough for the UI to render every selected card in a PENDING state now
    yield _line({
        "event": "meta",
        "tender_title": tender.title,
        "char_count": tender.char_count,
        "warnings": tender.warnings,
        "quick": quick,
        "selected_total": len(selected),
        "tender_total": len(all_reqs),
        "requirements": [
            {"id": r.id, "section": r.section, "mandatory": r.mandatory,
             "requirement_text": r.text}
            for r in selected
        ],
    })

    # 3) draft each selected requirement; emit as each completes
    worst = "real"
    models = set()
    drafted_ids = []
    for i, req in enumerate(selected, 1):
        snippets = library_mod.lookup(req.section, req.keywords, library)
        ds = draft_mod.draft_section(req, snippets, seam)  # UNCHANGED engine call
        drafted_ids.append(req.id)
        models.update({ds.en_model, ds.ar_model})
        if _RANK.get(ds.mode, 0) > _RANK.get(worst, 0):
            worst = ds.mode
        yield _line({
            "event": "section",
            "index": i,
            "of": len(selected),
            "data": presenter.req_to_dict(ds),
        })

    # 4) done: honest coverage of what was drafted (vs the full tender)
    yield _line({
        "event": "done",
        "overall_mode": worst if selected else "no-key",
        "any_real": worst in ("real", "fallback"),
        "models": sorted(models),
        "coverage": {
            "drafted": len(drafted_ids),
            "selected_total": len(selected),
            "tender_total": len(all_reqs),
            "quick": quick,
            "note": ("Quick demo: a representative subset of the tender's requirements. "
                     "Use “Generate all” for every requirement."
                     if quick else
                     "Full run: every extracted requirement received a bilingual draft."),
        },
    })
