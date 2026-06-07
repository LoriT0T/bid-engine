"""Isolated tests for DOCPARSE (file bytes -> text). No network, no engine."""

import io
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docparse  # noqa: E402

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _make_docx(paragraphs):
    """Build a minimal valid .docx (zip of XML) in memory for testing."""
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    document = (f'<?xml version="1.0"?><w:document xmlns:w="{_W}"><w:body>{body}</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        z.writestr("word/document.xml", document)
    return buf.getvalue()


class TestDocparse(unittest.TestCase):
    def test_txt_utf8(self):
        out = docparse.extract_text("t.txt", "Scope\nيجب".encode("utf-8"))
        self.assertIn("Scope", out)
        self.assertIn("يجب", out)

    def test_txt_with_bom(self):
        out = docparse.extract_text("t.txt", "﻿Hello".encode("utf-8"))
        self.assertEqual(out, "Hello")

    def test_docx_paragraphs(self):
        data = _make_docx(["The Consultant shall do X.", "يجب على الاستشاري."])
        out = docparse.extract_text("t.docx", data)
        self.assertIn("shall do X", out)
        self.assertIn("الاستشاري", out)
        self.assertIn("\n", out)  # paragraph boundary preserved

    def test_unsupported_type_rejected(self):
        with self.assertRaises(ValueError):
            docparse.extract_text("t.doc", b"\xd0\xcf")

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            docparse.extract_text("t.txt", b"")

    def test_oversize_rejected(self):
        with self.assertRaises(ValueError):
            docparse.extract_text("t.txt", b"x" * (docparse.MAX_BYTES + 1))

    def test_bad_docx_rejected(self):
        with self.assertRaises(ValueError):
            docparse.extract_text("t.docx", b"not a zip")


if __name__ == "__main__":
    unittest.main()
