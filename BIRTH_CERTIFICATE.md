# Birth Certificate — bid-engine

> A fresh agent born from **Foundry V0** (engineering-rigor foundation only). The
> problem-discovery and regulatory-architecture layers were deliberately excluded
> by the brief: the problem is given and verified, and this build is intentionally
> un-regulated in scope. This certificate records the V0 birth-sequence answers
> and the resulting architecture.

## Loading contract honored (BOOTSTRAP Part 0)
- **Foundation:** loaded all 9 files fully (THINKING, COMPARTMENTALIZATION, RELIABILITY,
  ORCHESTRATION, MISTAKE_ENGINE, SELF_IMPROVEMENT, MEMORY_ARCHITECTURE, QUALITY_RUBRIC, RED_LINES).
- **Knowledge:** read `INDEX.md` (map only); loaded exactly the triggered files —
  `cost-routing` (the model seam / gateway) and `guardrails` (untrusted tender input).
  `problem-discovery` and `regulatory-architecture` were **not** loaded (excluded by brief).
- **Tools:** none instantiated — the pipeline's only external data source is the
  OpenRouter API, reached solely through the model seam.

## The birth questions (answered from THIS project's context)

**1. Problem verified or assumed?**
**Given and verified** by the brief (problem-discovery deliberately does not run).
Consulting/advisory firms bidding for Gulf government tenders must produce bilingual
(Arabic–English) bid responses — slow and junior-analyst-heavy.

**2. Goal — one sentence + "working well."**
Given a tender as text, produce parallel Arabic/English draft bid content through a
compartmentalized pipeline. *Working well* = the sample tender runs end-to-end and
emits one organized bilingual deliverable in which **the Arabic reads as fluent,
professional MSA a human bid lead would edit, not rewrite** — verifiable by reading
the artifact `out/bilingual_bid_draft.md`.

**3. Judgment vs. determinism.**
- **Deterministic** (reliable critical path, no model): INGEST (normalize + vet),
  EXTRACT (rule-based requirements map), LIBRARY (tag-overlap lookup), ASSEMBLE
  (markdown compile), COMPLETENESS (coverage count).
- **Model, reserved for genuine judgment:** DRAFT only — tailoring bilingual prose
  to each requirement. Isolated behind the seam so everything else tests offline.

**4. Data.**
One distinct knowledge base: a **SAMPLE / SYNTHETIC** bid-content library
(`data/sample_library/snippets.json`, EN+AR, every record `synthetic=true`). Domain:
Gulf government consulting bids; languages Arabic + English. Tender text is the input,
treated as **untrusted** external content.

**5. Irreversibility.**
None in Stage 1 — the engine only reads input and writes a local draft (atomic write).
No money, no public messages, no deletions. The one external call (the model) is
read-only generation. Secret handling is the sensitive surface: the key lives only in
env, never in code/logs/commits.

**6. Cadence.**
On-demand CLI (`python run.py`). It reports a per-stage pulse (ingest→extract→draft→
assemble→check) and writes the deliverable. No schedule in Stage 1.

**7. Regulated domain?**
**Deliberately scoped out** by the brief — regulatory/compliance governance,
certification, and legal validation are explicitly **not built**, and that is stated
honestly in the deliverable and README. (The regulatory-architecture capability was
not loaded.) This is a working-solution demonstration, not a governed/deployed product.

## Component architecture (COMPARTMENTALIZATION — one concern per unit)

```
bid_engine/
├── types.py          shared data contracts ONLY (no logic) — the one common import
├── model_seam.py     ⟵ the ONLY unit touching the network. OpenRouter, NO-KEY mode,
│                       config-driven + per-language model, graceful fallback
├── ingest.py         INGEST  — raw text → vetted TenderDocument (+ injection input-rail)
├── extract.py        EXTRACT — tender → RequirementsMap (deterministic, paragraph-aware)
├── library.py        LIBRARY — deterministic lookup over the synthetic snippets
├── draft.py          DRAFT   — requirement → parallel AR/EN via the seam (data-fenced)
├── assemble.py       ASSEMBLE— bilingual draft → one organized Markdown deliverable
├── completeness.py   reserved seam — Stage-1 coverage only (full validation deferred)
└── orchestrator.py   wires the units; contains NO concern logic
run.py                CLI entry (loads optional .env, runs pipeline, atomic write)
```

**Dependency rule verified:** every leaf unit imports only `types` (DRAFT also imports
the `model_seam` interface — the intended seam dependency). No leaf imports a sibling.
The orchestrator is the only module that imports all units. Each unit has an isolated
test that runs without the orchestrator or siblings (`tests/`, 37 tests, all green).

## Engineering discipline inherited from V0
- **Deterministic-first** critical path; model isolated to one swappable seam.
- **Reliability:** NO-KEY mode, cross-model fallback, atomic write, graceful degrade —
  the pipeline always produces a deliverable.
- **Guardrails:** tender treated as untrusted; injection lines flagged as data; the
  requirement is data-fenced inside the prompt with a no-follow instruction (EN+AR).
- **Mistake engine:** L-001 (paragraph-aware extraction) climbed to an invariant and
  wired to a regression test — see `project/LESSONS.md`.
- **Honest status labels:** built-and-verified vs. deferred (completeness, web app,
  regulatory) never blurred.
```
