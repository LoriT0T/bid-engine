"""THE model seam — the single, swappable interface to LLM generation.

Foundry V0 discipline embodied here:
  * COMPARTMENTALIZATION: this is the ONLY unit that touches the network. No other
    component calls a model directly; they all call ModelSeam.generate(). Swap the
    model in one place and the whole pipeline swaps.
  * RELIABILITY / cost-routing: config-driven model choice, automatic fallback to a
    secondary model, and graceful degrade to a placeholder so the pipeline never
    dies on a model outage.
  * RED_LINES (secrets): the API key is read from the environment at the point of
    use and is NEVER logged, echoed, or placed in code. If unset -> NO-KEY mode.

The endpoint is OpenAI-compatible (OpenRouter by default), so the same seam can
A/B a dedicated Arabic model (Jais/Falcon/ALLaM) against a frontier model by
config alone — see ModelConfig.model_for(lang).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

from .types import ModelResult

NO_KEY_PLACEHOLDER = "set OPENROUTER_API_KEY to enable real generation"


@dataclass
class ModelConfig:
    """All model-seam tuning lives here, sourced from env with safe defaults."""
    draft_model: str = "anthropic/claude-sonnet-4"     # mid-tier frontier default (verified live on OpenRouter)
    draft_model_ar: str | None = None                  # per-language override (A/B Arabic)
    fallback_model: str = "openai/gpt-4.1"             # strong, valid fallback for graceful degrade
    base_url: str = "https://openrouter.ai/api/v1"
    temperature: float = 0.4
    max_tokens: int = 900
    timeout_seconds: int = 60

    @classmethod
    def from_env(cls) -> "ModelConfig":
        return cls(
            draft_model=os.environ.get("BID_ENGINE_DRAFT_MODEL", cls.draft_model),
            draft_model_ar=os.environ.get("BID_ENGINE_DRAFT_MODEL_AR") or None,
            fallback_model=os.environ.get("BID_ENGINE_FALLBACK_MODEL", cls.fallback_model),
            base_url=os.environ.get("BID_ENGINE_BASE_URL", cls.base_url),
            temperature=float(os.environ.get("BID_ENGINE_TEMPERATURE", cls.temperature)),
            max_tokens=int(os.environ.get("BID_ENGINE_MAX_TOKENS", cls.max_tokens)),
            timeout_seconds=int(os.environ.get("BID_ENGINE_TIMEOUT_SECONDS", cls.timeout_seconds)),
        )

    def model_for(self, lang: str) -> str:
        """Pick the model for a language. Arabic can be routed to a dedicated model."""
        if lang == "ar" and self.draft_model_ar:
            return self.draft_model_ar
        return self.draft_model


class ModelSeam:
    """One entry point: generate(). Hides whether generation is real, no-key, or degraded."""

    def __init__(self, config: ModelConfig | None = None):
        self.config = config or ModelConfig.from_env()

    # -- the narrow interface every component depends on --
    def generate(self, system: str, user: str, lang: str = "en") -> ModelResult:
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            return ModelResult(
                text=f"[{NO_KEY_PLACEHOLDER}]",
                model=self.config.model_for(lang),
                mode="no-key",
            )

        primary = self.config.model_for(lang)
        result = self._call(api_key, primary, system, user, mode="real")
        if result.error is None:
            return result

        # graceful degrade: try the fallback model on a different provider
        if self.config.fallback_model and self.config.fallback_model != primary:
            fb = self._call(api_key, self.config.fallback_model, system, user, mode="fallback")
            if fb.error is None:
                return fb

        # all model paths failed — keep the pipeline alive with a labelled placeholder
        return ModelResult(
            text=f"[degraded: model unavailable — {result.error}]",
            model=primary,
            mode="degraded",
            error=result.error,
        )

    # -- the only place an HTTP request is made --
    def _call(self, api_key: str, model: str, system: str, user: str, mode: str) -> ModelResult:
        payload = json.dumps({
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{self.config.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",   # key used here, never logged
                "Content-Type": "application/json",
                "HTTP-Referer": "https://localhost/bid-engine",
                "X-Title": "bid-engine",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body["choices"][0]["message"]["content"].strip()
            return ModelResult(text=text, model=model, mode=mode)
        except urllib.error.HTTPError as e:
            # read the body for diagnostics, but NEVER include the auth header
            detail = e.read().decode("utf-8", "ignore")[:300] if e.fp else ""
            return ModelResult(text="", model=model, mode=mode,
                               error=f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, KeyError, TimeoutError, json.JSONDecodeError) as e:
            return ModelResult(text="", model=model, mode=mode, error=f"{type(e).__name__}: {e}")
