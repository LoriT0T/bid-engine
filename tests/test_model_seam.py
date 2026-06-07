"""Isolated test for the MODEL SEAM. No network: only NO-KEY mode + config logic."""

import os
import unittest

from bid_engine.model_seam import NO_KEY_PLACEHOLDER, ModelConfig, ModelSeam


class TestModelSeam(unittest.TestCase):
    def setUp(self):
        # ensure a deterministic NO-KEY environment for these tests
        self._saved = os.environ.pop("OPENROUTER_API_KEY", None)

    def tearDown(self):
        if self._saved is not None:
            os.environ["OPENROUTER_API_KEY"] = self._saved

    def test_no_key_mode_returns_placeholder(self):
        seam = ModelSeam(ModelConfig())
        r = seam.generate(system="s", user="u", lang="en")
        self.assertEqual(r.mode, "no-key")
        self.assertIn(NO_KEY_PLACEHOLDER, r.text)
        self.assertIsNone(r.error)

    def test_no_key_mode_never_hits_network(self):
        # if it tried to open a socket with no key, this would raise; it must not.
        seam = ModelSeam(ModelConfig(base_url="http://10.255.255.1:1/v1"))
        r = seam.generate(system="s", user="u", lang="ar")
        self.assertEqual(r.mode, "no-key")

    def test_per_language_model_routing(self):
        cfg = ModelConfig(draft_model="frontier/x", draft_model_ar="arabic/jais")
        self.assertEqual(cfg.model_for("en"), "frontier/x")
        self.assertEqual(cfg.model_for("ar"), "arabic/jais")

    def test_ar_falls_back_to_default_when_unset(self):
        cfg = ModelConfig(draft_model="frontier/x", draft_model_ar=None)
        self.assertEqual(cfg.model_for("ar"), "frontier/x")

    def test_config_from_env(self):
        os.environ["BID_ENGINE_DRAFT_MODEL"] = "test/model"
        try:
            self.assertEqual(ModelConfig.from_env().draft_model, "test/model")
        finally:
            del os.environ["BID_ENGINE_DRAFT_MODEL"]

    def test_no_hardcoded_secret_in_source(self):
        # the seam must never embed an OpenRouter key. The forbidden prefix is built
        # at runtime so this test file itself holds no key-like literal.
        import bid_engine.model_seam as m
        forbidden_prefix = "sk-" + "or-" + "v1-"
        with open(m.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn(forbidden_prefix, src)


if __name__ == "__main__":
    unittest.main()
