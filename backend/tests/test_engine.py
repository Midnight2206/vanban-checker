from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.shared import Mm, Pt

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.standards import get_standard


def _build_broken_docx() -> bytes:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(215.9)
    sec.page_height = Mm(279.4)
    sec.top_margin = Mm(10)
    sec.left_margin = Mm(15)

    p1 = doc.add_paragraph("cộng hòa xã hội chủ nghĩa việt nam")
    p1.runs[0].font.name = "Arial"

    p2 = doc.add_paragraph(
        "Ngày 5 tháng 2 năm 2026 , cơ quan đã ban hành  văn bản hướng dẫn thực hiện nhiệm vụ trọng tâm trong quý I."
    )
    p2.runs[0].font.name = "Calibri"
    p2.runs[0].font.size = Pt(11)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_analyze_detects_and_fixer_resolves_issues():
    standard = get_standard("nd30_2020")
    raw = _build_broken_docx()

    before = analyze_docx_bytes(raw, "mau.docx", standard)
    rule_ids = {issue.rule_id for issue in before.issues}
    assert "page_size" in rule_ids
    assert "margin_top" in rule_ids
    assert "font_name" in rule_ids
    assert "font_size" in rule_ids
    assert "date_format" in rule_ids
    assert "extra_whitespace" in rule_ids
    assert "national_motto" in rule_ids

    fixed = fix_docx_bytes(raw, standard)
    after = analyze_docx_bytes(fixed, "mau_fixed.docx", standard)
    assert after.summary.total_issues == 0


def test_fixer_keeps_body_wording_while_fixing_page():
    standard = get_standard("nd30_2020")
    body = "Cơ quan hoàn thành báo cáo quý I theo đúng tiến độ được giao."
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(215.9)
    section.page_height = Mm(279.4)
    paragraph = doc.add_paragraph(body)
    paragraph.runs[0].font.name = "Arial"
    paragraph.runs[0].font.size = Pt(11)
    buf = BytesIO()
    doc.save(buf)

    fixed = fix_docx_bytes(buf.getvalue(), standard)
    after_doc = Document(BytesIO(fixed))
    assert any(paragraph.text == body for paragraph in after_doc.paragraphs)

    after = analyze_docx_bytes(fixed, "giu-chu.docx", standard)
    assert "page_size" not in {issue.rule_id for issue in after.issues}
