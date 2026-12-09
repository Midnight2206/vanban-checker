"""Page numbers from Phụ lục I, Phần I, Mục I, khoản 7.

Được đánh từ số 1, bằng chữ số Ả Rập, cỡ chữ 13 đến 14, kiểu chữ đứng,
canh giữa trong phần lề trên, không hiển thị số trang thứ nhất.
Mục V lists the same 13–14 pt upright sample, with 14 in the size column.
"""

from __future__ import annotations

import re
from io import BytesIO

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.standards import get_standard

# Khoản 7 is the normative sentence. Mục V repeats 13–14, đứng, and shows 14.
_PAGE_NUMBER_REFERENCE = "Phụ lục I, Nghị định 30/2020/NĐ-CP, Phần I, Mục I, khoản 7"
_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng nội dung được giao."
_BODY_NEXT = "Đoàn đã nộp đủ hồ sơ đúng hạn theo yêu cầu."


def _save(doc: Document) -> bytes:
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _a4(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)


def _two_pages(doc: Document) -> None:
    first = doc.add_paragraph(_BODY)
    first.runs[0].font.name = "Times New Roman"
    first.runs[0].font.size = Pt(14)
    first.runs[0].add_break(WD_BREAK.PAGE)
    second = doc.add_paragraph(_BODY_NEXT)
    second.runs[0].font.name = "Times New Roman"
    second.runs[0].font.size = Pt(14)


def _page_issues(data: bytes, standard_id: str = "nd30_2020"):
    standard = get_standard(standard_id)
    result = analyze_docx_bytes(data, "so-trang.docx", standard)
    return [issue for issue in result.issues if issue.rule_id == "page_number"], result, standard


def _instructions(story) -> str:
    texts: list[str] = []
    for node in story._element.iter():
        local = node.tag.rsplit("}", 1)[-1]
        if local == "instrText" and node.text:
            texts.append(node.text)
        elif local == "fldSimple":
            instr = node.get(qn("w:instr"))
            if instr:
                texts.append(instr)
    return "\n".join(texts)


def _has_page_field(story) -> bool:
    return re.search(r"(?<![A-Za-z])PAGE(?![A-Za-z])", _instructions(story)) is not None


def _style_run(run, *, size: float, bold: bool = False, italic: bool = False, font: str = "Times New Roman") -> None:
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:ascii"), font)
    r_fonts.set(qn("w:hAnsi"), font)


def _add_page_field(paragraph, *, size: float = 14, bold: bool = False, italic: bool = False, instruction: str = " PAGE ") -> None:
    """Complex PAGE field, the form Word writes. Instruction text is not paragraph text."""

    def _run():
        run = paragraph.add_run()
        _style_run(run, size=size, bold=bold, italic=italic)
        return run

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    _run()._r.append(begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    _run()._r.append(instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    _run()._r.append(separate)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _run()._r.append(end)


def _arm_header(section, *, size: float = 14, bold: bool = False, italic: bool = False, align=WD_ALIGN_PARAGRAPH.CENTER, instruction: str = " PAGE ", hide_first: bool = True) -> None:
    if hide_first:
        section.different_first_page_header_footer = True
    paragraph = section.header.paragraphs[0]
    paragraph.alignment = align
    _add_page_field(paragraph, size=size, bold=bold, italic=italic, instruction=instruction)


def _body_texts(doc: Document) -> list[str]:
    return [paragraph.text for paragraph in doc.paragraphs]


def _body_run_texts(doc: Document) -> list[str]:
    return [run.text for paragraph in doc.paragraphs for run in paragraph.runs]


def test_nd30_page_number_quotes_khoan_7():
    """Breaks if the header placement, 13–14 pt range, or the citation drifts from khoản 7."""
    rule = get_standard("nd30_2020").page_number
    assert rule is not None
    # Đánh từ số 1, không hiển thị số trang thứ nhất.
    assert rule.start_number == 1
    assert rule.show_from_page == 2
    assert rule.position == "header"
    assert rule.alignment == "center"
    assert rule.arabic is True
    # Cỡ chữ 13 đến 14. Mục V's sample column is 14, inside that range.
    assert (rule.size_pt_min, rule.size_pt_max, rule.size_pt_default) == (13, 14, 14)
    assert rule.bold is False
    assert rule.italic is False
    assert rule.reference == _PAGE_NUMBER_REFERENCE


def test_two_pages_without_a_header_page_field_is_one_error():
    """Breaks if a two-page document with an empty header is accepted."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    raw = _save(doc)
    issues, result, standard = _page_issues(raw)
    assert result.page_count == 2
    assert len(issues) == 1
    issue = issues[0]
    rule = standard.page_number
    assert issue.severity == "error"
    assert issue.category == "page_layout"
    assert issue.paragraph_index is None
    assert issue.start is None
    assert issue.end is None
    assert issue.section_index == 1
    assert issue.location == "Đầu trang, phần 1"
    assert issue.auto_fixable is True
    assert issue.component is None
    assert issue.current_value == "Không có"
    assert issue.reference == rule.reference == _PAGE_NUMBER_REFERENCE
    assert str(int(rule.size_pt_min)) in issue.expected_value
    assert str(int(rule.size_pt_max)) in issue.expected_value
    assert str(rule.show_from_page) in issue.expected_value


def test_one_page_without_a_number_is_not_forced():
    """Breaks if a single sheet is reported or the fixer inserts a page field."""
    doc = Document()
    _a4(doc)
    doc.add_paragraph(_BODY)
    raw = _save(doc)
    issues, result, standard = _page_issues(raw)
    assert result.page_count == 1
    assert issues == []

    fixed = fix_docx_bytes(raw, standard, {"page_number"})
    after = Document(BytesIO(fixed))
    assert _body_texts(after) == [_BODY]
    assert _body_run_texts(after) == [_BODY]
    assert not _has_page_field(after.sections[0].header)
    assert not _has_page_field(after.sections[0].footer)


def test_page_number_in_the_footer_is_an_error():
    """Breaks if a footer PAGE field satisfies the header rule in khoản 7."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    footer = doc.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_field(footer, size=14)
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].location == "Đầu trang, phần 1"
    assert issues[0].paragraph_index is None
    assert issues[0].section_index == 1
    assert issues[0].severity == "error"
    assert issues[0].current_value == "Ở chân trang"


def test_compliant_header_page_number_is_not_an_error():
    """Breaks if either legal size, 13 pt or 14 pt, is rejected when the header is otherwise right."""
    standard = get_standard("nd30_2020")
    rule = standard.page_number
    for size in (rule.size_pt_min, rule.size_pt_max):
        doc = Document()
        _a4(doc)
        _two_pages(doc)
        _arm_header(doc.sections[0], size=size)
        issues, result, _ = _page_issues(_save(doc))
        assert result.page_count == 2
        assert issues == [], size


def test_simple_page_field_in_the_header_counts():
    """Breaks if only a complex field is recognized and fldSimple PAGE is reported missing."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    paragraph = section.header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    simple = OxmlElement("w:fldSimple")
    simple.set(qn("w:instr"), " PAGE ")
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Times New Roman")
    fonts.set(qn("w:hAnsi"), "Times New Roman")
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), "28")
    size_cs = OxmlElement("w:szCs")
    size_cs.set(qn("w:val"), "28")
    r_pr.extend((fonts, size, size_cs))
    text = OxmlElement("w:t")
    text.text = "2"
    run.extend((r_pr, text))
    simple.append(run)
    paragraph._p.append(simple)
    issues, _, _ = _page_issues(_save(doc))
    assert issues == []


def test_header_page_number_outside_the_size_range_is_an_error():
    """Breaks if a header PAGE field below the standard minimum is accepted."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    standard = get_standard("nd30_2020")
    rule = standard.page_number
    _arm_header(doc.sections[0], size=rule.size_pt_min - 1)
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "12" in issues[0].current_value or str(int(rule.size_pt_min - 1)) in issues[0].current_value
    assert str(int(rule.size_pt_min)) in issues[0].expected_value
    assert str(int(rule.size_pt_max)) in issues[0].expected_value


def test_page_number_shown_on_the_first_page_is_an_error():
    """Breaks if the header number is accepted while page 1 still displays it."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0], hide_first=False)
    assert doc.sections[0].different_first_page_header_footer is False
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].current_value == "Hiển thị số trang thứ nhất"
    assert issues[0].paragraph_index is None
    assert issues[0].section_index == 1


def test_italic_or_left_aligned_page_number_is_an_error():
    """Breaks if a left-aligned or italic header number is treated as đứng and canh giữa."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0], italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "nghiêng" in issues[0].current_value.lower() or "Nghiêng" in issues[0].current_value
    assert "trái" in issues[0].current_value.lower() or "Trái" in issues[0].current_value


def test_roman_page_field_is_not_arabic():
    """Breaks if PAGE \\* ROMAN is accepted as chữ số Ả Rập."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0], instruction=" PAGE \\* ROMAN ")
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert "Ả Rập" in issues[0].current_value or "Ả-rập" in issues[0].current_value or "La Mã" in issues[0].current_value


def test_numpages_is_not_a_page_number():
    """Breaks if NUMPAGES is treated as the PAGE field khoản 7 requires."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0], instruction=" NUMPAGES ")
    issues, _, _ = _page_issues(_save(doc))
    assert len(issues) == 1
    assert issues[0].current_value == "Không có"


def test_each_section_without_a_header_number_is_reported():
    """Breaks if a later section with its own empty header is skipped."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0])
    doc.add_section(WD_SECTION.CONTINUOUS)
    doc.sections[1].header.is_linked_to_previous = False
    issues, result, _ = _page_issues(_save(doc))
    assert result.page_count == 2
    assert [issue.section_index for issue in issues] == [2]
    assert issues[0].location == "Đầu trang, phần 2"
    assert issues[0].paragraph_index is None
    assert issues[0].current_value == "Không có"


def test_linked_header_uses_the_previous_section_number():
    """Breaks if a section that inherits a compliant header is reported as missing."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0])
    doc.add_section(WD_SECTION.CONTINUOUS)
    assert doc.sections[1].header.is_linked_to_previous is True
    issues, _, _ = _page_issues(_save(doc))
    assert issues == []


def test_fix_page_number_adds_header_field_and_keeps_body_wording():
    """Breaks if the fixer rewrites body runs or leaves the header without a PAGE field."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    footer = doc.sections[0].footer.paragraphs[0]
    footer.add_run("Lưu: VT.")
    _add_page_field(footer, size=14)
    raw = _save(doc)
    before = Document(BytesIO(raw))
    body = _body_texts(before)
    runs = _body_run_texts(before)
    standard = get_standard("nd30_2020")
    fixed = fix_docx_bytes(raw, standard, {"page_number"})
    after = Document(BytesIO(fixed))

    assert _body_texts(after) == body == [_BODY, _BODY_NEXT]
    assert _body_run_texts(after) == runs
    assert [paragraph.text for paragraph in after.paragraphs] == [_BODY, _BODY_NEXT]
    for paragraph in after.paragraphs:
        assert paragraph.text in (_BODY, _BODY_NEXT)
        for run in paragraph.runs:
            assert run.text in (_BODY, _BODY_NEXT)

    header = after.sections[0].header
    assert _has_page_field(header)
    assert header.paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert after.sections[0].different_first_page_header_footer is True
    assert not _has_page_field(after.sections[0].first_page_header)
    assert not _has_page_field(after.sections[0].footer)
    assert after.sections[0].footer.paragraphs[0].text == "Lưu: VT."

    again, _, _ = _page_issues(fixed)
    assert again == []


def test_line_spacing_fix_does_not_insert_a_page_field():
    """Breaks if selecting line spacing also writes a page number."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    doc.paragraphs[0].paragraph_format.line_spacing = 2.0
    doc.paragraphs[1].paragraph_format.line_spacing = 2.0
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    fixed = fix_docx_bytes(raw, standard, {"line_spacing"})
    after = Document(BytesIO(fixed))
    assert _body_texts(after) == [_BODY, _BODY_NEXT]
    assert _body_run_texts(after) == [_BODY, _BODY_NEXT]
    assert not _has_page_field(after.sections[0].header)
    assert after.paragraphs[0].paragraph_format.line_spacing == standard.line_spacing_default


def test_tt68_does_not_inherit_nd30_page_numbers():
    """Breaks if TT 68 is given NĐ 30 khoản 7 or the fixer stamps a header number onto it."""
    standard = get_standard("bqp_tt68_2023")
    assert standard.id == "bqp_tt68_2023"
    assert standard.page_number is None
    assert "68/2023" in standard.reference
    assert "183/2020" not in standard.reference
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    raw = _save(doc)
    issues, _, _ = _page_issues(raw, "bqp_tt68_2023")
    assert issues == []
    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))
    assert [paragraph.text for paragraph in after.paragraphs if paragraph.text in (_BODY, _BODY_NEXT)] == [
        _BODY,
        _BODY_NEXT,
    ]
    body_runs = [
        run.text
        for paragraph in after.paragraphs
        if paragraph.text in (_BODY, _BODY_NEXT)
        for run in paragraph.runs
    ]
    assert body_runs == [_BODY, _BODY_NEXT]
    assert not _has_page_field(after.sections[0].header)


def test_non_numeric_page_start_does_not_abort_analysis():
    """Breaks if a corrupt page-start attribute raises instead of leaving a compliant header alone."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0])
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "abc")
    doc.sections[0]._sectPr.append(pg)
    issues, result, _ = _page_issues(_save(doc))
    assert result.page_count == 2
    assert issues == []


def test_numbering_that_does_not_start_at_one_is_an_error():
    """Breaks if a header number that starts at 0 is accepted as đánh từ số 1."""
    doc = Document()
    _a4(doc)
    _two_pages(doc)
    _arm_header(doc.sections[0])
    sect_pr = doc.sections[0]._sectPr
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "0")
    sect_pr.append(pg)
    issues, _, standard = _page_issues(_save(doc))
    assert len(issues) == 1
    assert "0" in issues[0].current_value
    assert str(standard.page_number.start_number) in issues[0].expected_value
