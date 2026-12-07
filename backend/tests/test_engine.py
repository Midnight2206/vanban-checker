from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt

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
    # The sample never had a tiêu ngữ, số ký hiệu, nơi nhận, or chữ ký.
    # Those stay as errors the fixer is not allowed to invent.
    assert [issue.rule_id for issue in after.issues] == [
        "national_motto",
        "document_symbol",
        "recipients",
        "signature",
    ]
    assert all(issue.auto_fixable is False and issue.paragraph_index is None for issue in after.issues)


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


def _set_times(run, size_pt: float) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")


def test_location_fields_are_null_when_the_issue_is_not_a_text_span():
    standard = get_standard("nd30_2020")
    before = analyze_docx_bytes(_build_broken_docx(), "mau.docx", standard)
    page = next(issue for issue in before.issues if issue.rule_id == "page_size")
    assert page.section_index == 1
    assert page.paragraph_index is None
    assert page.start is None
    assert page.end is None

    font = next(issue for issue in before.issues if issue.rule_id == "font_name" and issue.paragraph_index == 1)
    assert font.location == "Đoạn 1"
    assert font.section_index == 1
    assert font.start is None
    assert font.end is None


def test_date_issue_marks_a_span_inside_the_paragraph():
    standard = get_standard("nd30_2020")
    sentence = "Cơ quan hoàn thành báo cáo ngày 5 tháng 2 năm 2026 theo tiến độ được giao trong quý này."
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)
    paragraph = doc.add_paragraph(sentence)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.27)
    paragraph.paragraph_format.space_after = Pt(6)
    _set_times(paragraph.runs[0], 14)
    buf = BytesIO()
    doc.save(buf)

    result = analyze_docx_bytes(buf.getvalue(), "ngay.docx", standard)
    date_issues = [issue for issue in result.issues if issue.rule_id == "date_format"]
    assert len(date_issues) == 1
    issue = date_issues[0]
    assert issue.paragraph_index == 1
    assert issue.section_index == 1
    assert issue.start is not None and issue.end is not None
    assert sentence[issue.start : issue.end] == "ngày 5 tháng 2 năm 2026"
    assert issue.end - issue.start < len(sentence)


def test_date_span_counts_a_tab_in_paragraph_text():
    standard = get_standard("nd30_2020")
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.27)
    paragraph.paragraph_format.space_after = Pt(6)
    lead = paragraph.add_run("Cơ quan ")
    _set_times(lead, 14)
    tab = paragraph.add_run()
    tab.add_tab()
    _set_times(tab, 14)
    rest = paragraph.add_run("hoàn thành báo cáo ngày 5 tháng 2 năm 2026 theo tiến độ được giao trong quý này.")
    _set_times(rest, 14)
    text = paragraph.text
    assert "\t" in text
    buf = BytesIO()
    doc.save(buf)

    result = analyze_docx_bytes(buf.getvalue(), "tab.docx", standard)
    issue = next(item for item in result.issues if item.rule_id == "date_format")
    assert issue.start is not None and issue.end is not None
    assert text[issue.start : issue.end] == "ngày 5 tháng 2 năm 2026"
    assert issue.start > text.index("\t")
    assert issue.end - issue.start < len(text)
