"""Isolated test for EXTRACT. Deterministic — no model, no network."""

import unittest

from bid_engine.extract import extract
from bid_engine.types import TenderDocument


def _doc(text: str) -> TenderDocument:
    return TenderDocument(title="T", raw_text=text, char_count=len(text))


class TestExtract(unittest.TestCase):
    def test_finds_english_shall_must(self):
        m = extract(_doc("2. Scope\nThe Consultant shall do X.\nThe firm must do Y."))
        texts = [r.text for r in m.requirements]
        self.assertEqual(len(m.requirements), 2)
        self.assertTrue(all(r.mandatory for r in m.requirements))
        self.assertIn("Scope", m.sections)
        self.assertTrue(any("do X" in t for t in texts))

    def test_finds_arabic_yajib(self):
        m = extract(_doc("القسم\nيجب على الاستشاري إعداد دراسة."))
        self.assertEqual(len(m.requirements), 1)
        self.assertTrue(m.requirements[0].mandatory)

    def test_optional_modal_not_mandatory(self):
        m = extract(_doc("Notes\nThe bidder should consider Z."))
        self.assertEqual(len(m.requirements), 1)
        self.assertFalse(m.requirements[0].mandatory)

    def test_stable_ids_and_section_attribution(self):
        m = extract(_doc("1. Alpha\nThe team shall A.\n2. Beta\nThe team must B."))
        self.assertEqual([r.id for r in m.requirements], ["R-001", "R-002"])
        self.assertEqual(m.requirements[0].section, "Alpha")
        self.assertEqual(m.requirements[1].section, "Beta")

    def test_keywords_exclude_stopwords_and_modals(self):
        m = extract(_doc("Scope\nThe Consultant shall design a roadmap."))
        kws = m.requirements[0].keywords
        self.assertIn("design", kws)
        self.assertNotIn("shall", kws)
        self.assertNotIn("the", kws)

    def test_wrapped_requirement_not_truncated(self):
        # L-001 regression: a requirement spanning two physical lines must be one
        # complete requirement, not truncated at the wrap.
        m = extract(_doc("Scope\nThe Consultant shall conduct a diagnostic of the\n"
                         "Ministry's key services within eight weeks."))
        self.assertEqual(len(m.requirements), 1)
        self.assertIn("eight weeks", m.requirements[0].text)
        self.assertNotIn("\n", m.requirements[0].text)

    def test_reproducible(self):
        text = "Scope\nThe firm shall do X.\nThe firm must do Y."
        self.assertEqual(
            [r.text for r in extract(_doc(text)).requirements],
            [r.text for r in extract(_doc(text)).requirements],
        )


if __name__ == "__main__":
    unittest.main()
