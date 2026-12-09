from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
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


# Phụ lục I, Phần I, Mục II, khoản 6, điểm e: dòng đơn (1.0) đến 1,5 lines (1.5).
_LINE_SPACING_REFERENCE = "Phụ lục I, Nghị định 30/2020/NĐ-CP, Phần I, Mục II, khoản 6, điểm e"
_BODY_SENTENCE = "Cơ quan hoàn thành báo cáo quý này theo đúng nội dung được giao."
_NATIONAL_NAME = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"


def _a4(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)


def _body_paragraph(doc: Document, text: str):
    paragraph = doc.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Mm(12.7)
    paragraph.paragraph_format.space_after = Pt(6)
    _set_times(paragraph.runs[0], 14)
    return paragraph


def _save(doc: Document) -> bytes:
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _line_spacing_issues(data: bytes):
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(data, "gian-dong.docx", standard)
    return [issue for issue in result.issues if issue.rule_id == "line_spacing"], result


def test_nd30_line_spacing_quotes_single_through_one_and_a_half():
    """Breaks if the range drifts from điểm e, or if the existing 1.15 default is rewritten."""
    standard = get_standard("nd30_2020")
    # Dòng đơn = 1.0, tối đa 1,5 lines = 1.5. The decree does not name 1.15.
    assert (standard.line_spacing_min, standard.line_spacing_max, standard.line_spacing_default) == (1.0, 1.5, 1.15)
    assert standard.line_spacing_reference == _LINE_SPACING_REFERENCE


def test_bqp_line_spacing_cites_tt68_not_the_nd30_clause():
    """Breaks if the military pack drops TT 68 or is given the NĐ 30 line-spacing clause."""
    standard = get_standard("bqp_tt68_2023")
    assert standard.id == "bqp_tt68_2023"
    assert "68/2023" in standard.reference
    assert "183/2020" not in standard.reference
    assert standard.line_spacing_reference == ""
    assert (standard.line_spacing_min, standard.line_spacing_max, standard.line_spacing_default) == (1.0, 1.5, 1.15)
    doc = Document()
    _a4(doc)
    paragraph = _body_paragraph(doc, _BODY_SENTENCE)
    paragraph.paragraph_format.line_spacing = 2.0
    result = analyze_docx_bytes(_save(doc), "bqp.docx", standard)
    issues = [issue for issue in result.issues if issue.rule_id == "line_spacing"]
    assert len(issues) == 1
    assert issues[0].reference == standard.reference
    assert "điểm e" not in issues[0].reference


def test_body_line_spacing_of_2_warns_once():
    """Breaks if double spacing on a body paragraph is accepted."""
    doc = Document()
    _a4(doc)
    paragraph = _body_paragraph(doc, _BODY_SENTENCE)
    paragraph.paragraph_format.line_spacing = 2.0
    issues, _ = _line_spacing_issues(_save(doc))
    assert len(issues) == 1
    issue = issues[0]
    assert issue.category == "paragraph"
    assert issue.severity == "warning"
    assert issue.component == "body"
    assert issue.auto_fixable is True
    assert issue.paragraph_index == 1
    assert issue.reference == _LINE_SPACING_REFERENCE
    assert "2" in issue.current_value
    assert "pt" not in issue.current_value.lower()
    assert "1.0" in issue.expected_value
    assert "1.5" in issue.expected_value


def test_body_multiple_line_spacing_above_one_and_a_half_warns():
    """Breaks if only the double-spacing preset is checked and another multiple is skipped."""
    doc = Document()
    _a4(doc)
    paragraph = _body_paragraph(doc, _BODY_SENTENCE)
    paragraph.paragraph_format.line_spacing = 3.0
    issues, _ = _line_spacing_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].component == "body"
    assert "3" in issues[0].current_value
    assert "pt" not in issues[0].current_value.lower()


def test_body_line_spacing_of_1_and_1_5_is_allowed():
    """Breaks if single or 1.5-line body spacing is reported."""
    for spacing in (1.0, 1.5):
        doc = Document()
        _a4(doc)
        paragraph = _body_paragraph(doc, _BODY_SENTENCE)
        paragraph.paragraph_format.line_spacing = spacing
        issues, _ = _line_spacing_issues(_save(doc))
        assert issues == []


def test_fix_line_spacing_sets_default_multiple_and_keeps_wording():
    """Breaks if the fixer leaves double spacing, rewrites the sentence, or restyles the quốc hiệu."""
    doc = Document()
    _a4(doc)
    name = doc.add_paragraph(_NATIONAL_NAME)
    name.paragraph_format.line_spacing = 2.0
    _set_times(name.runs[0], 13)
    body = _body_paragraph(doc, _BODY_SENTENCE)
    body.paragraph_format.line_spacing = 2.0
    standard = get_standard("nd30_2020")
    fixed = fix_docx_bytes(_save(doc), standard, {"line_spacing"})
    after = Document(BytesIO(fixed))

    assert after.paragraphs[0].text == _NATIONAL_NAME
    assert after.paragraphs[0].runs[0].text == _NATIONAL_NAME
    assert after.paragraphs[0].paragraph_format.line_spacing == 2.0
    assert after.paragraphs[0].paragraph_format.line_spacing_rule == WD_LINE_SPACING.DOUBLE

    assert after.paragraphs[1].text == _BODY_SENTENCE
    assert after.paragraphs[1].runs[0].text == _BODY_SENTENCE
    body_format = after.paragraphs[1].paragraph_format
    assert body_format.line_spacing_rule == WD_LINE_SPACING.MULTIPLE
    assert body_format.line_spacing == 1.15

    again, result = _line_spacing_issues(fixed)
    assert again == []
    assert result.roles[0] == "national_name"
    assert result.roles[1] == "body"


def test_national_name_line_spacing_is_not_checked():
    """Breaks if quốc hiệu spacing is judged with the body rule."""
    doc = Document()
    _a4(doc)
    name = doc.add_paragraph(_NATIONAL_NAME)
    name.paragraph_format.line_spacing = 2.0
    _set_times(name.runs[0], 13)
    issues, result = _line_spacing_issues(_save(doc))
    assert result.roles == ["national_name"]
    assert issues == []


def test_exact_and_at_least_line_spacing_warns_without_a_multiple():
    """Breaks if a fixed line height is divided into a multiple and then accepted."""
    # Exactly 14pt is about 1.17 lines, and at least 12pt is one line, if someone divides by 12pt.
    doc = Document()
    _a4(doc)
    exact = _body_paragraph(doc, _BODY_SENTENCE)
    exact.paragraph_format.line_spacing = Pt(14)
    at_least = _body_paragraph(doc, "Đoàn đã nộp đủ hồ sơ đúng hạn theo yêu cầu.")
    at_least.paragraph_format.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
    at_least.paragraph_format.line_spacing = Pt(12)
    raw = _save(doc)
    issues, _ = _line_spacing_issues(raw)
    assert len(issues) == 2
    by_index = {issue.paragraph_index: issue for issue in issues}
    assert by_index[1].current_value == "Cố định 14pt"
    assert "1.17" not in by_index[1].current_value
    assert "1.0" not in by_index[1].current_value
    assert by_index[2].current_value == "Tối thiểu 12pt"
    assert "1.0" not in by_index[2].current_value
    assert "1.0" in by_index[1].expected_value and "1.5" in by_index[1].expected_value
    assert by_index[1].reference == _LINE_SPACING_REFERENCE

    standard = get_standard("nd30_2020")
    fixed = fix_docx_bytes(raw, standard, {"line_spacing"})
    after = Document(BytesIO(fixed))
    assert after.paragraphs[0].text == _BODY_SENTENCE
    assert after.paragraphs[1].text == "Đoàn đã nộp đủ hồ sơ đúng hạn theo yêu cầu."
    for paragraph in after.paragraphs:
        assert paragraph.paragraph_format.line_spacing_rule == WD_LINE_SPACING.MULTIPLE
        assert paragraph.paragraph_format.line_spacing == 1.15


def test_body_leading_tab_becomes_one_pack_indent():
    """A leading tab is the indent. The pack indent replaces it, and a second pass does not add another."""
    sentence = "Cơ quan hoàn thành báo cáo quý này theo đúng tiến độ được giao."
    for standard_id in ("nd30_2020", "bqp_tt68_2023"):
        standard = get_standard(standard_id)
        doc = Document()
        paragraph = doc.add_paragraph()
        paragraph.add_run(f"\t{sentence}")
        assert paragraph.runs[0].text.startswith("\t")
        raw = _save(doc)

        fixed = fix_docx_bytes(raw, standard, {"first_line_indent"})
        body = Document(BytesIO(fixed)).paragraphs[0]
        assert body.text == sentence
        assert "\t" not in body.text
        assert body._p.xpath("./w:r//w:tab") == []
        assert body.paragraph_format.first_line_indent == Mm(standard.first_line_indent_mm_default)

        again = fix_docx_bytes(fixed, standard, {"first_line_indent"})
        twice = Document(BytesIO(again)).paragraphs[0]
        assert twice.text == sentence
        assert "\t" not in twice.text
        assert twice._p.xpath("./w:r//w:tab") == []
        assert twice.paragraph_format.first_line_indent == body.paragraph_format.first_line_indent
