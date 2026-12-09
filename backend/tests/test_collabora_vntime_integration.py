"""A real Collabora keeps .VnTime in w:rFonts. Not part of the pull-request gate.

Same idea as .github/workflows/collabora-image.yml: this needs the container,
so the default pytest run skips it. Set COLLABORA_INTEGRATION=1 and COLLABORA_URL.
"""

from __future__ import annotations

import os
from io import BytesIO

import pytest
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from app.engine.collabora_client import convert
from app.engine.legacy_config import load_legacy_config

pytestmark = pytest.mark.integration


def _docx() -> bytes:
    document = Document()
    run = document.add_paragraph().add_run("Céng")
    r_pr = run._element.get_or_add_rPr()
    fonts = OxmlElement("w:rFonts")
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), ".VnTime")
    r_pr.append(fonts)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.mark.skipif(
    os.environ.get("COLLABORA_INTEGRATION") != "1",
    reason="needs real Collabora; kept off the pull-request gate",
)
def test_doc_round_trip_keeps_the_vntime_font_name():
    config = load_legacy_config()
    timeout = config.collabora_timeout_seconds
    legacy_doc = convert(_docx(), ".docx", "doc", timeout)
    restored = convert(legacy_doc, ".doc", "docx", timeout)
    document = Document(BytesIO(restored))
    fonts = document.paragraphs[0].runs[0]._element.find(qn("w:rPr")).find(qn("w:rFonts"))
    assert fonts.get(qn("w:ascii")) == ".VnTime"
    assert fonts.get(qn("w:hAnsi")) == ".VnTime"
