#!/usr/bin/env python3
"""CLI entry — run a tender through the full bid-engine pipeline.

Usage:
    python run.py [path/to/tender.txt]        # defaults to data/sample_tender.txt

Reads OPENROUTER_API_KEY from the environment (or a local, gitignored .env).
If unset, the pipeline still runs end-to-end in NO-KEY mode with clear placeholders.
The model and per-language overrides are config (see .env.example) — no secrets,
no model id, are hardcoded into the engine.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from bid_engine.model_seam import ModelConfig, ModelSeam
from bid_engine.orchestrator import run_pipeline

ROOT = Path(__file__).resolve().parent


def load_dotenv(path: Path) -> None:
    """Minimal .env loader (stdlib only). Does not overwrite already-set vars."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def main() -> int:
    load_dotenv(ROOT / ".env")

    tender_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "sample_tender.txt"
    if not tender_path.exists():
        print(f"tender not found: {tender_path}", file=sys.stderr)
        return 2
    text = tender_path.read_text(encoding="utf-8")

    config = ModelConfig.from_env()
    seam = ModelSeam(config)
    key_set = bool(os.environ.get("OPENROUTER_API_KEY", "").strip())

    print("=" * 72)
    print("bid-engine — Stage 1 pipeline run")
    print(f"  tender:      {tender_path}")
    print(f"  mode:        {'REAL generation (key set)' if key_set else 'NO-KEY mode (placeholders)'}")
    print(f"  draft model: {config.draft_model}"
          + (f"  | AR: {config.draft_model_ar}" if config.draft_model_ar else "  | AR: (same)"))
    print("=" * 72)

    result = run_pipeline(text, seam)

    print(f"\nINGEST   → title: {result.tender.title!r} ({result.tender.char_count} chars)")
    if result.tender.warnings:
        for w in result.tender.warnings:
            print(f"           ⚠ {w}")
    print(f"EXTRACT  → {len(result.requirements.sections)} sections, "
          f"{len(result.requirements.requirements)} requirements")
    print(f"DRAFT    → {len(result.draft.sections)} bilingual sections")
    print(f"ASSEMBLE → deliverable built")
    print(f"CHECK    → {result.completeness.drafted_requirements}/"
          f"{result.completeness.total_requirements} requirements drafted; "
          f"missing: {result.completeness.missing_requirement_ids or 'none'}")

    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "bilingual_bid_draft.md"
    # atomic write (RELIABILITY): temp then replace
    tmp = out_path.with_suffix(".md.tmp")
    tmp.write_text(result.deliverable_markdown, encoding="utf-8")
    tmp.replace(out_path)
    print(f"\n✓ deliverable written: {out_path}")
    if not key_set:
        print("\nTo enable REAL bilingual generation:")
        print("  cp .env.example .env   # then set OPENROUTER_API_KEY in .env")
        print("  python run.py          # or: OPENROUTER_API_KEY=sk-... python run.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
