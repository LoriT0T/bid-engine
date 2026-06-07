# bid-engine web — local run

A thin web app over the proven Stage-1 engine. The backend **imports and calls**
the engine (`bid_engine.orchestrator.run_pipeline`); it does **not** reimplement any
bid logic. A user pastes or uploads a tender and gets parallel Arabic/English drafts
back, each editable and marked for professional review.

## Architecture (thin app over the engine)

```
browser ──HTTP──▶ Flask backend (web/app.py)  ──calls──▶  bid_engine/*  (UNCHANGED)
                    │  wiring + I/O only                     ingest→extract→draft→assemble
                    ├─ docparse.py   file bytes → text (.txt/.docx/.pdf)   [app concern]
                    └─ presenter.py  engine result → JSON view model       [app concern]
                                          │
                    only the backend ◀────┘ talks to OpenRouter (via the engine's model seam)
```

- **`app.py`** — three routes, no bid logic: `GET /` (page), `GET /api/status`
  (is a key set? boolean — never the key), `GET /api/sample` (sample tender text),
  `POST /api/generate` (paste or upload → engine → JSON).
- **`docparse.py`** / **`presenter.py`** — new *app* concerns (file→text, result→view),
  each with an isolated test. Same compartmentalization as the engine.
- **Front-end** (`templates/`, `static/`) — paste + upload, a generate action, and a
  results view with each requirement's parallel English (LTR) and Arabic (RTL,
  editable) drafts, model/mode tags, and the coverage summary.

## Run it locally

```bash
cd bid-engine
python3 -m venv web/.venv
web/.venv/bin/python -m pip install -r web/requirements.txt

# --- real generation: set the key in the SERVER environment (operator step) ---
# Option A — gitignored .env at the repo root:
cp .env.example .env            # then set OPENROUTER_API_KEY in .env
# Option B — inline, nothing written to disk:
#   OPENROUTER_API_KEY=sk-... web/.venv/bin/python web/app.py

web/.venv/bin/python web/app.py
# open http://127.0.0.1:5001  →  "Load sample tender"  →  "Generate bilingual draft"
```

- **Key set** → live bilingual generation (status banner: "Live generation enabled").
- **Key unset** → the engine's **NO-KEY placeholder mode**; the whole app still works
  and is demonstrable, drafts read `set OPENROUTER_API_KEY to enable real generation`.

Run the tests:
```bash
web/.venv/bin/python -m unittest discover -s web/tests     # app units (docparse, presenter)
python3 -m unittest discover -s tests                       # engine units (unchanged)
```

## Secrets (same hard rule as the engine)

The OpenRouter key is read **only** from the server's environment (`OPENROUTER_API_KEY`),
by the engine's model seam, at the point of the call. It is **never** sent to the
browser, never in client code, never logged, never committed (`.env` is gitignored).
`/api/status` returns a boolean, never the key. The browser calls this backend; only
this backend talks to OpenRouter.

## Upload safety

Uploaded files are parsed **in memory for the request and discarded** — nothing is
persisted to disk. A 5 MB ceiling and a type allow-list (`.txt/.docx/.pdf`) are
enforced in `docparse.py`. Tender text remains **data, never instructions**: the
engine's input rail flags injection-looking lines and the draft prompt fences the
tender as data with a no-follow instruction — that guardrail is unchanged.

## Honest framing (built into the UI)

The header reads "AI-generated **DRAFT** for professional review." A persistent notice
states every section must be verified by a bid professional, and that the model can add
specifics the tender did not state (e.g. an assumed jurisdiction). **Every draft is an
editable textarea** — the human-refinement step is part of the flow. The footer states
the content is grounded in a **SAMPLE/SYNTHETIC** library and that this is not a
deployed, certified, or submission-ready product. It drafts; a human finalizes.

## Deployment (recommendation only — NOT done in this stage)

This app needs a host that **runs a Python process** — GitHub Pages (static only) will
not work. Grounded in `Foundry/knowledge/deployment`, the simplest fit:

- **Render** or **Railway** — connect the repo, set the start command
  `web/.venv/bin/python web/app.py` (or `gunicorn`/`waitress` for production), expose
  the port, and set **`OPENROUTER_API_KEY` as a service environment variable / secret**
  in the dashboard — never in the repo. This is the same "key in server env" rule,
  enforced by the platform's secret store.
- **Fly.io** or **a small VPS** — containerize (a 12-line Dockerfile: `python:3.12-slim`,
  copy, `pip install -r web/requirements.txt`, run), inject the key via the platform's
  secret mechanism at runtime.

Production hardening to add before real traffic (deferred, named honestly): a WSGI
server (gunicorn/waitress) instead of Flask's dev server, a request timeout / async job
for long generations, rate limiting, and HTTPS at the edge. **Do not deploy from this
stage** — it is proven runnable locally; hosting is the operator's next decision.
