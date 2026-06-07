# bid-engine

Core engine that turns a **Gulf government tender** into **parallel Arabic–English
draft bid content**. Stage 1 is the **engine only** — a working, compartmentalized
pipeline. No web app, no marketing site, no deployment.

Built on the **Foundry V0** engineering foundation: one concern per unit, a single
wiring orchestrator, a deterministic critical path, and one swappable model seam.

## Pipeline

```
text in ─▶ INGEST ─▶ EXTRACT ─▶ DRAFT (AR ∥ EN) ─▶ ASSEMBLE ─▶ one bilingual deliverable
                                   ▲                              (+ reserved completeness seam)
                         SAMPLE/SYNTHETIC library
```

| Step | Unit | Deterministic? |
|---|---|---|
| INGEST | `bid_engine/ingest.py` | yes — normalize + untrusted-input rail |
| EXTRACT | `bid_engine/extract.py` | yes — rule-based requirements map (AR+EN modals) |
| LIBRARY | `bid_engine/library.py` | yes — tag-overlap lookup over synthetic snippets |
| DRAFT | `bid_engine/draft.py` | **no** — the one model step, via the seam |
| ASSEMBLE | `bid_engine/assemble.py` | yes — compile Markdown deliverable |
| COMPLETENESS | `bid_engine/completeness.py` | yes — Stage-1 coverage seam (full validation deferred) |
| (model) | `bid_engine/model_seam.py` | the **only** unit touching the network |
| (wiring) | `bid_engine/orchestrator.py` | no concern logic — sequences units |

## Run it

```bash
# Zero-dependency, stdlib only. NO-KEY mode runs the whole pipeline with placeholders:
python run.py

# Real bilingual generation — provide an OpenRouter key (never committed):
cp .env.example .env          # then set OPENROUTER_API_KEY in .env  (.env is gitignored)
python run.py
#   or, without a file:
OPENROUTER_API_KEY=sk-... python run.py

# Tests (37, isolated, no network):
python -m unittest discover -s tests
```

Output: `out/bilingual_bid_draft.md` (gitignored).

## The model seam (swappable, model-agnostic)

All generation goes through `ModelSeam.generate()`. Nothing else calls a model.
Everything is config (env), nothing hardcoded:

| Env var | Purpose | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | enables real generation; unset ⇒ NO-KEY mode | *(unset)* |
| `BID_ENGINE_DRAFT_MODEL` | default DRAFT model | `anthropic/claude-sonnet-4` |
| `BID_ENGINE_DRAFT_MODEL_AR` | **A/B a dedicated Arabic model** (Jais/Falcon/ALLaM) | *(uses default)* |
| `BID_ENGINE_FALLBACK_MODEL` | used on primary error/rate-limit (graceful degrade) | `openai/gpt-4.1` |
| `BID_ENGINE_BASE_URL` | OpenAI-compatible endpoint | OpenRouter |

To compare an Arabic-specialist model by ear, set `BID_ENGINE_DRAFT_MODEL_AR` and re-run.

## Honesty notes

- **The sample library is SYNTHETIC.** `data/sample_library/` is fabricated illustrative
  boilerplate, not real proprietary bid content. The drafting *logic* is real.
- **Deliberately NOT built:** regulatory/compliance governance, certification, legal
  validation, deployment, the web app, and file upload. This is a working-solution
  demonstration of bilingual generation — not a governed or deployed product.
- Draft output is machine-generated and must be reviewed by a human bid lead before use.

See `BIRTH_CERTIFICATE.md` for the V0 birth-sequence answers and full architecture,
and `project/STATE.md` for current state and gaps.

## Related

- **Marketing site** (static): https://github.com/LoriT0T/bilingual-bid-drafter-site
  · live at https://lorit0t.github.io/bilingual-bid-drafter-site/

This is a **working solution available to try** (run it locally, or request demo
access) — not a deployed or certified commercial product. It produces AI-generated
**drafts for professional review**; a human finalizes every bid. The demo runs on a
clearly-labelled **synthetic** sample content library.

By **Musaed Alqanaie**.
