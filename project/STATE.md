# STATE — bid-engine

**Stage:** 2 (thin web app over the engine). Born 2026-06-07 from Foundry V0.

## Stage 2 polish (built-and-verified) — demo experience only
- Added a streaming route `POST /api/generate_stream` (NDJSON) + web units `subset.py`
  (Quick-demo selection) and `pipeline_stream.py` (progressive orchestration). These
  CALL the same engine units in the same order — engine + drafting byte-unchanged.
- Honest per-section loading: every pending requirement shows a spinner + "Generating
  section N of M…", a sticky overall progress bar ("X / N complete"), sections fill as
  they complete. No blank/placeholder/repeated state mid-generation.
- Quick demo (default): drafts a 3-requirement representative subset (English-source,
  Arabic-source, commercial/compliance) live in ~22-30s. "Generate all" streams all 20.
- Tests: +subset +pipeline_stream → 21 web tests green; 37 engine tests green.
- Sibling marketing site lives in its OWN repo: /Users/musaed/bid-engine-site (Stage 3).

## Stage 2 (built-and-verified) — web/
- Flask backend (`web/app.py`) = wiring + I/O only; imports and CALLS the engine
  (`run_pipeline`), engine logic byte-unchanged. Two new app units: `docparse.py`
  (.txt/.docx/.pdf → text; docx via stdlib, pdf via pypdf) and `presenter.py`
  (engine result → JSON view model), each with an isolated test (11 web tests green).
- Front-end: paste + upload, Generate action, results view with parallel English (LTR)
  / Arabic (RTL, editable) drafts, mandatory/live tags, coverage summary.
- Verified locally: real generation (key set) and NO-KEY mode, paste + file upload,
  rendered in-browser with correct RTL Arabic from `anthropic/claude-sonnet-4`.
- Secret: key read only from server env via the engine seam; never sent to browser,
  never in client code, never committed. Deployment recommended (Render/Railway/Fly/VPS)
  but NOT done — operator's next decision.
- Deps isolated in `web/.venv` (gitignored); the engine itself stays stdlib-only.

---
## Stage 1 (engine — unchanged, still the core)

## Current state (built-and-verified)
- Full pipeline INGEST → EXTRACT → DRAFT → ASSEMBLE → (COMPLETENESS seam),
  compartmentalized: 8 leaf units + shared types + wiring orchestrator + CLI.
- Single swappable **model seam** (OpenRouter, OpenAI-compatible): config-driven model,
  per-language override (A/B an Arabic model), NO-KEY mode, cross-model fallback.
- **37 isolated tests, all passing.** Modularity audit clean (no cross-component imports).
- Sample tender run end-to-end producing **real** bilingual output from
  `anthropic/claude-sonnet-4` → `out/bilingual_bid_draft.md` (20/20 requirements drafted).
- SAMPLE/SYNTHETIC library, every record `synthetic=true`, integrity-asserted at load.
- Secret hygiene: `.gitignore` excludes `.env`/`out/`; key never on disk or in any commit.

## Known gaps / deferred (honest)
- **Completeness check** is coverage-only; per-requirement responsiveness + quality
  validation is a later stage (seam reserved in `completeness.py`).
- **No web app / no file upload** (text-in only) — later stage.
- **Regulatory / compliance / certification / deployment** — deliberately out of scope.
- EXTRACT is heuristic (modal-verb + heading rules); a model-assisted extract enrichment
  seam is possible but intentionally not on the critical path.
- DRAFT calls are sequential (20 reqs × 2 langs = 40 calls); a later stage could
  parallelize via the orchestration capability.

## Next action (when Stage 2 opens)
A/B a dedicated Arabic model (Jais/Falcon/ALLaM) against the frontier default on DRAFT
by setting `BID_ENGINE_DRAFT_MODEL_AR`, and judge Arabic quality by ear against the
current `out/bilingual_bid_draft.md` baseline.

## How to run
```
python run.py                       # NO-KEY mode (placeholders), fully testable
OPENROUTER_API_KEY=sk-... python run.py    # real bilingual generation
python -m unittest discover -s tests       # 37 isolated tests
```
