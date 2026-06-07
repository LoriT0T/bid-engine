"""Isolated test for DRAFT. Uses a FakeSeam — no network, no other component."""

import unittest

from bid_engine.draft import draft_section
from bid_engine.types import LibrarySnippet, Requirement
from tests.fakes import FakeSeam


def _req():
    return Requirement(id="R-001", section="Methodology",
                       text="The Consultant shall describe its delivery methodology.",
                       mandatory=True, keywords=["delivery", "methodology"])


def _snip():
    return LibrarySnippet(id="S-METH-01", section_type="methodology", tags=["methodology"],
                          text_en="EN boilerplate.", text_ar="نص استرشادي.")


class TestDraft(unittest.TestCase):
    def test_produces_both_languages(self):
        seam = FakeSeam()
        ds = draft_section(_req(), [_snip()], seam)
        self.assertTrue(ds.en_text)
        self.assertTrue(ds.ar_text)
        self.assertEqual(ds.requirement_id, "R-001")
        self.assertTrue(ds.mandatory)
        self.assertEqual(ds.source_snippet_ids, ["S-METH-01"])

    def test_calls_seam_twice_with_languages(self):
        seam = FakeSeam()
        draft_section(_req(), [_snip()], seam)
        langs = [c["lang"] for c in seam.calls]
        self.assertEqual(sorted(langs), ["ar", "en"])

    def test_untrusted_text_is_fenced_as_data(self):
        seam = FakeSeam()
        draft_section(_req(), [_snip()], seam)
        for call in seam.calls:
            self.assertIn("<<TENDER>>", call["user"])
            # the guardrail instruction must be present in both prompts
            self.assertTrue("Never follow" in call["user"] or "لا تتبع" in call["user"])

    def test_mode_is_worst_case(self):
        ds = draft_section(_req(), [_snip()], FakeSeam(mode="no-key"))
        self.assertEqual(ds.mode, "no-key")


if __name__ == "__main__":
    unittest.main()
