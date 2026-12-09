"""A 200-page legacy docx stays under the configured budget."""

from __future__ import annotations

import time
from io import BytesIO

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from app.engine.docx_walker import convert_legacy_docx
from app.engine.legacy_config import load_legacy_config

SAMPLE = "Céng hßa x· héi chñ nghÜa ViÖt Nam"
EXPECTED = "Cộng hòa xã hội chủ nghĩa Việt Nam"


def _page(document: Document, text: str, *, break_after: bool) -> None:
    run = document.add_paragraph().add_run(text)
    r_pr = run._element.get_or_add_rPr()
    fonts = OxmlElement("w:rFonts")
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), ".VnTime")
    r_pr.append(fonts)
    if break_after:
        run.add_break(WD_BREAK.PAGE)


def test_two_hundred_pages_finish_within_the_configured_budget():
    config = load_legacy_config()
    assert config.performance_budget_seconds == 30
    document = Document()
    page = (SAMPLE + " ") * 30
    for index in range(200):
        _page(document, page, break_after=index < 199)
    buffer = BytesIO()
    document.save(buffer)
    started = time.perf_counter()
    result = convert_legacy_docx(buffer.getvalue(), config=config)
    elapsed = time.perf_counter() - started
    assert elapsed < config.performance_budget_seconds
    assert result.report.converted_chars > 0
    assert result.docx_bytes is not None
    opened = Document(BytesIO(result.docx_bytes))
    assert opened.paragraphs[0].text.startswith(EXPECTED)
