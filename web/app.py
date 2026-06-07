"""Flask backend for bid-engine — WIRING + I/O ONLY.

This file contains NO bid logic. It:
  * imports the proven engine (bid_engine.orchestrator.run_pipeline) and calls it,
  * uses the app-layer units docparse (file->text) and presenter (result->JSON),
  * exposes three routes the browser talks to.

SECRETS: the OpenRouter key is read by the engine's ModelSeam from the SERVER's
environment only. It is NEVER sent to the browser. /api/status returns a boolean,
never the key. The browser calls this backend; only this backend (via the seam)
talks to OpenRouter.

UPLOADS: processed in memory for the duration of the request and discarded. Nothing
is persisted to disk.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# make the engine importable without modifying it (repo root = parent of this dir)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flask import Flask, Response, jsonify, render_template, request  # noqa: E402

import docparse  # noqa: E402
import pipeline_stream  # noqa: E402
import presenter  # noqa: E402
from bid_engine.library import load_library  # noqa: E402
from bid_engine.model_seam import ModelConfig, ModelSeam  # noqa: E402
from bid_engine.orchestrator import run_pipeline  # noqa: E402

_LIBRARY = load_library()  # loaded once; synthetic-integrity asserted at load

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = docparse.MAX_BYTES + 1024  # reject oversized uploads


def _load_dotenv() -> None:
    """Load repo-root .env into the SERVER env if present (gitignored). Operator-set."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_dotenv()


def _key_set() -> bool:
    return bool(os.environ.get("OPENROUTER_API_KEY", "").strip())


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    cfg = ModelConfig.from_env()
    # NOTE: returns whether a key exists, never the key itself.
    return jsonify({
        "key_set": _key_set(),
        "mode": "real" if _key_set() else "no-key",
        "draft_model": cfg.draft_model,
        "draft_model_ar": cfg.draft_model_ar or cfg.draft_model,
    })


@app.get("/api/sample")
def sample():
    path = ROOT / "data" / "sample_tender.txt"
    return jsonify({"text": path.read_text(encoding="utf-8")})


def _tender_text_from_request():
    """Extract tender text from an upload or pasted text. Returns (text, error)."""
    upload = request.files.get("file")
    if upload and upload.filename:
        try:
            return docparse.extract_text(upload.filename, upload.read()), None
        except ValueError as e:
            return None, f"file: {e}"
    if request.is_json:
        text = (request.json or {}).get("text")
    else:
        text = request.form.get("text")
    if not text or not text.strip():
        return None, "provide tender text (paste) or upload a .txt/.docx/.pdf"
    return text, None


@app.post("/api/generate")
def generate():
    """Batch path (full result at once) — unchanged behavior, kept for compatibility."""
    text, err = _tender_text_from_request()
    if err:
        return jsonify({"error": err}), 400
    try:
        seam = ModelSeam(ModelConfig.from_env())
        result = run_pipeline(text, seam)  # UNCHANGED engine
    except Exception as e:  # never leak internals/secrets to the client
        return jsonify({"error": f"generation failed: {type(e).__name__}"}), 500
    view = presenter.to_view(result)
    return jsonify(view)


@app.post("/api/generate_stream")
def generate_stream():
    """Progressive path: stream one event per section as it completes (NDJSON).

    Powers the honest per-section loading UI and the Quick-demo subset. Calls the
    same engine units as the batch path — generation is identical, only streamed.
    """
    text, err = _tender_text_from_request()
    if err:
        return jsonify({"error": err}), 400
    quick = (request.args.get("mode", "quick") != "full")
    seam = ModelSeam(ModelConfig.from_env())

    def body():
        try:
            yield from pipeline_stream.stream_events(text, seam, _LIBRARY, quick)
        except Exception as e:  # surface as a stream event, never leak internals
            import json
            yield json.dumps({"event": "error", "message": type(e).__name__}) + "\n"

    return Response(body(), mimetype="application/x-ndjson",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    print(f"bid-engine web — http://127.0.0.1:{port}  "
          f"({'REAL generation' if _key_set() else 'NO-KEY placeholder mode'})")
    app.run(host="127.0.0.1", port=port, threaded=True)
