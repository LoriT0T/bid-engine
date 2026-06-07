"""Test doubles. A FakeSeam lets every component be tested WITHOUT the network."""

from __future__ import annotations

from bid_engine.types import ModelResult


class FakeSeam:
    """Deterministic stand-in for ModelSeam. Records calls; returns canned text."""

    def __init__(self, mode: str = "real"):
        self.mode = mode
        self.calls: list[dict] = []

    def generate(self, system: str, user: str, lang: str = "en") -> ModelResult:
        self.calls.append({"system": system, "user": user, "lang": lang})
        text = ("نص عربي تجريبي" if lang == "ar" else "fake english draft")
        return ModelResult(text=text, model=f"fake/{lang}", mode=self.mode)
