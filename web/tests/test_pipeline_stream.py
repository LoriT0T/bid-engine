"""Isolated test for PIPELINE_STREAM. Uses a FakeSeam — no network.

Proves the streaming orchestration emits meta -> section* -> done with correct
counts, and that quick mode drafts a subset of the full tender.
"""

import json
import os
import sys
import unittest

WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(WEB)
sys.path.insert(0, WEB)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import pipeline_stream  # noqa: E402
from bid_engine.library import load_library  # noqa: E402
from bid_engine.types import ModelResult  # noqa: E402

TENDER = """RFP — Advisory
2. Scope
The Consultant shall conduct a current-state diagnostic.
يجب على الاستشاري إعداد دراسة للوضع الراهن.
The bidder shall propose a phased roadmap.
8. Commercial Proposal
The bidder shall submit a fixed-fee proposal.
9. Compliance
The Consultant shall comply with all local regulations.
"""


class _FakeSeam:
    def generate(self, system, user, lang="en"):
        return ModelResult(text=("نص" if lang == "ar" else "draft"), model=f"fake/{lang}", mode="real")


def _collect(quick):
    lib = load_library()
    events = [json.loads(l) for l in pipeline_stream.stream_events(TENDER, _FakeSeam(), lib, quick)]
    return events


class TestPipelineStream(unittest.TestCase):
    def test_event_sequence(self):
        events = _collect(quick=False)
        self.assertEqual(events[0]["event"], "meta")
        self.assertEqual(events[-1]["event"], "done")
        middle = [e for e in events[1:-1]]
        self.assertTrue(all(e["event"] == "section" for e in middle))

    def test_full_drafts_all(self):
        events = _collect(quick=False)
        meta = events[0]
        sections = [e for e in events if e["event"] == "section"]
        self.assertEqual(len(sections), meta["selected_total"])
        self.assertEqual(meta["selected_total"], meta["tender_total"])

    def test_quick_is_subset(self):
        events = _collect(quick=True)
        meta = events[0]
        self.assertLessEqual(meta["selected_total"], 4)
        self.assertLess(meta["selected_total"], meta["tender_total"])
        self.assertTrue(meta["quick"])

    def test_section_has_both_languages(self):
        sections = [e for e in _collect(quick=True) if e["event"] == "section"]
        self.assertTrue(sections)
        for s in sections:
            self.assertTrue(s["data"]["en_text"])
            self.assertTrue(s["data"]["ar_text"])

    def test_done_coverage_counts(self):
        events = _collect(quick=True)
        done = events[-1]
        meta = events[0]
        self.assertEqual(done["coverage"]["drafted"], meta["selected_total"])
        self.assertEqual(done["coverage"]["tender_total"], meta["tender_total"])


if __name__ == "__main__":
    unittest.main()
