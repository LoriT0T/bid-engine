"""SUBSET — pick a small, representative set of requirements for the Quick demo.

App concern (NOT drafting logic): this only CHOOSES which requirements to draft so a
first-time visitor sees real bilingual output fast. The engine drafts the chosen ones
exactly as validated — nothing about generation changes.

Representative = covers an English-source requirement, an Arabic-source requirement,
and a commercial/compliance one, so the demo shows the bilingual range honestly.
Deterministic; preserves tender order in the returned list.
"""

from __future__ import annotations

import re

from bid_engine.types import Requirement

_ARABIC = re.compile(r"[؀-ۿ]")
_SCOPE_LIKE = ("scope", "methodology", "background", "objective")
_COMMERCIAL = ("commercial", "price", "pricing", "cost", "fee", "financial")
_COMPLIANCE = ("compliance", "regulat", "data", "security", "confidential")


def _has_arabic(text: str) -> bool:
    return bool(_ARABIC.search(text))


def _first(reqs, pred):
    for r in reqs:
        if pred(r):
            return r
    return None


def select_subset(reqs: list[Requirement], target: int = 4) -> list[Requirement]:
    """Return up to `target` representative requirements, in tender order."""
    if len(reqs) <= target:
        return list(reqs)

    chosen: dict[str, Requirement] = {}

    def add(r):
        if r is not None and r.id not in chosen:
            chosen[r.id] = r

    # English-source obligation from an early/scope-like section
    add(_first(reqs, lambda r: not _has_arabic(r.text)
               and any(k in r.section.lower() for k in _SCOPE_LIKE)))
    # an Arabic-source obligation (shows AR-in -> bilingual out)
    add(_first(reqs, lambda r: _has_arabic(r.text)))
    # a commercial requirement
    add(_first(reqs, lambda r: any(k in r.section.lower() for k in _COMMERCIAL)))
    # a compliance requirement
    add(_first(reqs, lambda r: any(k in r.section.lower() for k in _COMPLIANCE)))

    # pad to target with the earliest still-unused requirements
    for r in reqs:
        if len(chosen) >= target:
            break
        add(r)

    # preserve tender order
    order = {r.id: i for i, r in enumerate(reqs)}
    return sorted(chosen.values(), key=lambda r: order[r.id])[:target]
