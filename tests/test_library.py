"""Isolated test for LIBRARY. Deterministic lookup + synthetic-integrity guard."""

import unittest

from bid_engine.library import load_library, lookup


class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.lib = load_library()

    def test_loads_and_all_synthetic(self):
        self.assertTrue(self.lib)
        self.assertTrue(all(s.synthetic is True for s in self.lib))
        self.assertTrue(all(s.text_en and s.text_ar for s in self.lib))

    def test_methodology_lookup_matches(self):
        hits = lookup("Methodology", ["delivery", "approach", "governance"], self.lib)
        self.assertTrue(hits)
        self.assertEqual(hits[0].section_type, "methodology")

    def test_team_lookup_matches(self):
        hits = lookup("Team and Qualifications", ["personnel", "experts"], self.lib)
        self.assertEqual(hits[0].section_type, "team")

    def test_unknown_section_falls_back_to_general(self):
        hits = lookup("Zzz", ["qwerty"], self.lib)
        self.assertTrue(hits)  # always returns something so DRAFT has grounding

    def test_top_k_respected(self):
        hits = lookup("Methodology", ["approach"], self.lib, top_k=1)
        self.assertEqual(len(hits), 1)

    def test_integrity_rejects_non_synthetic(self):
        import json
        import tempfile
        from pathlib import Path
        bad = {"snippets": [{"id": "X", "section_type": "general", "tags": [],
                             "text_en": "a", "text_ar": "ب", "synthetic": False}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_library(p)


if __name__ == "__main__":
    unittest.main()
