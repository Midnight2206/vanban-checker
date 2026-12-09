"""Horizontal rules under the motto, the issuing unit, and the abstract.

The lines are drawing shapes. Character underline is not a rule. Length and
position come from the selected pack. A pack with no number is not guessed.
"""

from __future__ import annotations

from dataclasses import replace
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.engine.rule_lines import measure_paragraph
from app.standards import get_standard
from app.standards.bqp import TT68_RULES

MOTTO = "Độc lập - Tự do - Hạnh phúc"
NATIONAL = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
UNIT = "CỤC KẾ HOẠCH"
SUPERVISING = "BỘ NỘI VỤ"
ABSTRACT = "Về việc ban hành nội quy làm việc"
BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng nội dung được giao."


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


def _add(doc, text: str, *, size: float = 14, bold: bool | None = None, align=None):
    paragraph = doc.add_paragraph(text)
    if align is not None:
        paragraph.alignment = align
    run = paragraph.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    return paragraph


def _issues(result, component: str):
    return [issue for issue in result.issues if issue.rule_id == "rule_line" and issue.component == component]


def _shapes(paragraph):
    return paragraph._p.xpath(".//w:drawing | .//w:pict")


def _extent_cx(paragraph) -> int | None:
    nodes = paragraph._p.xpath(".//wp:extent")
    if not nodes:
        return None
    return int(nodes[0].get("cx"))


def _doc_pr_id(paragraph) -> str | None:
    nodes = paragraph._p.xpath(".//wp:docPr")
    if not nodes:
        return None
    return nodes[0].get("id")


def _h_offset(paragraph) -> int | None:
    nodes = paragraph._p.xpath(".//wp:positionH/wp:posOffset")
    if not nodes or nodes[0].text is None:
        return None
    return int(nodes[0].text)


def _v_offset(paragraph) -> int | None:
    nodes = paragraph._p.xpath(".//wp:positionV/wp:posOffset")
    if not nodes or nodes[0].text is None:
        return None
    return int(nodes[0].text)


def _set_extent(paragraph, cx: int) -> None:
    for node in paragraph._p.xpath(".//wp:extent | .//a:ext"):
        node.set("cx", str(cx))


def test_nd30_pack_quotes_the_three_rule_lengths():
    """Breaks if a length is invented or the clause citation moves off Phụ lục I."""
    standard = get_standard("nd30_2020")
    motto = standard.motto_rule
    agency = standard.issuing_agency_rule
    abstract = standard.abstract_rule
    assert motto is not None and agency is not None and abstract is not None
    assert (motto.length_ratio_min, motto.length_ratio_max, motto.length_ratio_fix) == (1.0, 1.0, 1.0)
    assert motto.centered is True
    assert "1.b" in motto.reference
    assert "Phụ lục I" in motto.reference
    assert agency.length_ratio_min == 1 / 3
    assert agency.length_ratio_max == 1 / 2
    assert agency.length_ratio_fix == 1 / 3
    assert agency.centered is True
    assert "2.b" in agency.reference
    assert abstract.length_ratio_min == 1 / 3
    assert abstract.length_ratio_max == 1 / 2
    assert abstract.length_ratio_fix == 1 / 3
    assert abstract.centered is True
    assert "5.b" in abstract.reference
    assert motto.approximate_tolerance is None
    assert agency.approximate_tolerance is None


def test_tt68_rule_lengths_come_from_the_stored_underline_ratios():
    """Breaks if the engine grows its own TT 68 ratios instead of reading the pack."""
    standard = get_standard("bqp_tt68_2023")
    motto = standard.motto_rule
    agency = standard.issuing_agency_rule
    abstract = standard.abstract_rule
    assert (motto.length_ratio_min, motto.length_ratio_max) == TT68_RULES.national_motto.underline
    assert motto.length_ratio_fix == TT68_RULES.national_motto.underline[0]
    assert "II.1.b" in motto.reference
    assert (agency.length_ratio_min, agency.length_ratio_max) == TT68_RULES.issuing_agency.underline
    assert agency.length_ratio_fix == TT68_RULES.issuing_agency.underline[0]
    assert "II.2.b" in agency.reference
    assert (abstract.length_ratio_min, abstract.length_ratio_max) == TT68_RULES.subject.underline
    assert abstract.approximate is True
    assert abstract.approximate_tolerance is not None
    assert "II.5.b" in abstract.reference
    civilian = get_standard("nd30_2020")
    assert abstract.length_ratio_max < civilian.abstract_rule.length_ratio_max


def test_missing_motto_shape_is_an_error_and_the_fix_places_the_pack_length():
    """Breaks if a missing tiêu ngữ line is ignored, or the fix hardcodes a length."""
    doc = Document()
    _a4(doc)
    _add(doc, MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    before = analyze_docx_bytes(raw, "tieu-ngu.docx", standard)
    issues = _issues(before, "national_motto")
    assert len(issues) == 1
    issue = issues[0]
    assert issue.severity == "error"
    assert issue.auto_fixable is True
    assert issue.paragraph_index == 1
    assert issue.reference == standard.motto_rule.reference
    assert MOTTO not in issue.message
    assert MOTTO not in issue.current_value
    assert MOTTO not in issue.expected_value

    fixed = fix_docx_bytes(raw, standard, {"rule_line"})
    after = Document(BytesIO(fixed))
    paragraph = after.paragraphs[0]
    assert paragraph.text == MOTTO
    assert len(_shapes(paragraph)) == 1
    measured = measure_paragraph(paragraph)
    assert measured is not None
    text_width, box = measured
    assert _extent_cx(paragraph) == round(text_width * standard.motto_rule.length_ratio_fix)
    assert _v_offset(paragraph) == box
    assert paragraph._p.xpath(".//w:u") == []
    again = analyze_docx_bytes(fixed, "tieu-ngu.docx", standard)
    assert _issues(again, "national_motto") == []


def test_character_underline_is_not_the_rule_and_the_fix_draws_a_shape():
    """Breaks if gạch chân chữ is accepted as the đường kẻ."""
    doc = Document()
    _a4(doc)
    paragraph = _add(doc, MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    paragraph.runs[0].underline = True
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    issues = _issues(analyze_docx_bytes(raw, "gach-chan.docx", standard), "national_motto")
    assert len(issues) == 1
    assert issues[0].current_value == "Gạch chân chữ"
    assert issues[0].auto_fixable is True

    fixed = fix_docx_bytes(raw, standard, {"rule_line"})
    after = Document(BytesIO(fixed))
    line = after.paragraphs[0]
    assert line.text == MOTTO
    assert line._p.xpath(".//w:u") == []
    assert len(_shapes(line)) == 1
    assert _issues(analyze_docx_bytes(fixed, "gach-chan.docx", standard), "national_motto") == []


def test_a_legal_shorter_agency_line_is_kept_and_a_wrong_one_is_resized_in_place():
    """Breaks if a line already inside 1/3–1/2 is redrawn, or a short line is left short."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    unit = _add(doc, UNIT, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    raw = _save(doc)
    standard = get_standard("nd30_2020")

    seeded = fix_docx_bytes(raw, standard, {"rule_line"})
    host = Document(BytesIO(seeded))
    agency = host.paragraphs[1]
    measured = measure_paragraph(agency)
    assert measured is not None
    text_width, box = measured
    half = round(text_width * standard.issuing_agency_rule.length_ratio_max)
    _set_extent(agency, half)
    # Center the shorter line on the left-aligned text: (text - line) / 2.
    offset = (text_width - half) // 2
    for node in agency._p.xpath(".//wp:positionH/wp:posOffset"):
        node.text = str(offset)
    kept_id = _doc_pr_id(agency)
    kept = _save(host)

    kept_issues = _issues(analyze_docx_bytes(kept, "co-quan.docx", standard), "issuing_agency")
    assert kept_issues == []
    still = Document(BytesIO(fix_docx_bytes(kept, standard, {"rule_line"})))
    assert _extent_cx(still.paragraphs[1]) == half
    assert _doc_pr_id(still.paragraphs[1]) == kept_id
    assert len(_shapes(still.paragraphs[1])) == 1
    assert still.paragraphs[1].text == UNIT

    _set_extent(still.paragraphs[1], round(text_width * 0.1))
    wrong = _save(still)
    wrong_issues = _issues(analyze_docx_bytes(wrong, "co-quan.docx", standard), "issuing_agency")
    assert len(wrong_issues) == 1
    assert wrong_issues[0].reference == standard.issuing_agency_rule.reference
    assert UNIT not in wrong_issues[0].message
    repaired = Document(BytesIO(fix_docx_bytes(wrong, standard, {"rule_line"})))
    line = repaired.paragraphs[1]
    assert len(_shapes(line)) == 1
    assert _doc_pr_id(line) == kept_id
    assert _extent_cx(line) == round(text_width * standard.issuing_agency_rule.length_ratio_fix)
    assert _h_offset(line) == (text_width - _extent_cx(line)) // 2
    assert _v_offset(line) == box
    assert line.text == UNIT


def test_tt68_abstract_rejects_a_half_length_that_nd30_allows():
    """Breaks if both packs share one hardcoded abstract length."""
    def build(standard_id: str) -> bytes:
        doc = Document()
        _a4(doc)
        _add(doc, NATIONAL, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        _add(doc, MOTTO, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        _add(doc, "QUYẾT ĐỊNH", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        _add(doc, ABSTRACT, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        _add(doc, BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        standard = get_standard(standard_id)
        seeded = fix_docx_bytes(_save(doc), standard, {"rule_line"})
        host = Document(BytesIO(seeded))
        abstract = host.paragraphs[3]
        measured = measure_paragraph(abstract)
        assert measured is not None
        text_width, _box = measured
        column = int(host.sections[0].page_width) - int(host.sections[0].left_margin) - int(
            host.sections[0].right_margin
        )
        half = round(text_width / 2)
        _set_extent(abstract, half)
        # Centered paragraph: the line is centered on the text, which is centered in the column.
        line_left = (column - half) // 2
        for node in abstract._p.xpath(".//wp:positionH/wp:posOffset"):
            node.text = str(line_left)
        return _save(host)

    civilian = analyze_docx_bytes(build("nd30_2020"), "trich-yeu.docx", get_standard("nd30_2020"))
    assert _issues(civilian, "document_abstract") == []
    military = analyze_docx_bytes(build("bqp_tt68_2023"), "trich-yeu.docx", get_standard("bqp_tt68_2023"))
    issues = _issues(military, "document_abstract")
    assert len(issues) == 1
    assert issues[0].reference == get_standard("bqp_tt68_2023").abstract_rule.reference
    assert ABSTRACT not in issues[0].message


def test_a_letter_subject_is_not_given_the_abstract_rule():
    """Breaks if the công văn V/v line is treated as the trích yếu that has a rule."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, "Số: 12/UBND-VP", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, "V/v kiểm tra thể thức mẫu", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    raw = _save(doc)
    result = analyze_docx_bytes(raw, "cong-van.docx", get_standard("nd30_2020"))
    assert _issues(result, "document_abstract") == []
    fixed = Document(BytesIO(fix_docx_bytes(raw, get_standard("nd30_2020"), {"rule_line"})))
    assert fixed.paragraphs[3].text == "V/v kiểm tra thể thức mẫu"
    assert _shapes(fixed.paragraphs[3]) == []


def test_an_uncertain_header_line_is_not_an_issuing_agency_rule():
    """Breaks if a lone all-caps line is guessed to be the issuing unit."""
    doc = Document()
    _a4(doc)
    _add(doc, "ỦY BAN NHÂN DÂN XÃ ĐÔNG HẢI", size=16, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    result = analyze_docx_bytes(_save(doc), "chua-ro.docx", get_standard("nd30_2020"))
    assert _issues(result, "issuing_agency") == []
    assert not any(issue.component == "issuing_agency" for issue in result.issues)


def test_pack_without_a_number_reports_the_line_and_does_not_draw_it():
    """Breaks if a missing pack number is replaced with a guessed length."""
    standard = replace(get_standard("nd30_2020"), motto_rule=None)
    doc = Document()
    _a4(doc)
    _add(doc, MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    raw = _save(doc)
    issues = _issues(analyze_docx_bytes(raw, "chua-ma.docx", standard), "national_motto")
    assert len(issues) == 1
    assert issues[0].auto_fixable is False
    assert issues[0].expected_value == "Chưa mã hóa"
    assert "1.b" not in issues[0].reference
    assert MOTTO not in issues[0].message
    fixed = Document(BytesIO(fix_docx_bytes(raw, standard, {"rule_line"})))
    assert fixed.paragraphs[0].text == MOTTO
    assert _shapes(fixed.paragraphs[0]) == []


def test_motto_normalization_keeps_an_existing_shape():
    """Breaks if rewriting the tiêu ngữ sentence deletes the drawing."""
    doc = Document()
    _a4(doc)
    _add(doc, "Độc lập - tự do - hạnh phúc", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    seeded = fix_docx_bytes(raw, standard, {"rule_line"})
    host = Document(BytesIO(seeded))
    shape_id = _doc_pr_id(host.paragraphs[0])
    assert shape_id is not None
    assert host.paragraphs[0].text == "Độc lập - tự do - hạnh phúc"
    fixed = Document(BytesIO(fix_docx_bytes(seeded, standard)))
    paragraph = fixed.paragraphs[0]
    assert paragraph.text == MOTTO
    assert _doc_pr_id(paragraph) == shape_id
    assert len(_shapes(paragraph)) == 1
    measured = measure_paragraph(paragraph)
    assert measured is not None
    assert _extent_cx(paragraph) == round(measured[0] * standard.motto_rule.length_ratio_fix)


def test_existing_rule_shape_blocks_header_rebuild_and_is_kept():
    """Breaks if normalization drops a rule shape that the source file already has."""
    from app.engine.format_config import load_format_config
    from app.engine.rebuild_header_block import rebuild_header_block

    config = load_format_config(get_standard("nd30_2020"), rebuild_header=True)
    doc = Document()
    _add(doc, SUPERVISING, bold=False, size=13)
    _add(doc, UNIT, bold=True, size=13)
    _add(doc, config.motto_top, bold=True, size=13)
    motto = _add(doc, config.motto_sub, bold=True, size=14)
    # A drawing on the motto must block the rebuild that would delete the paragraph.
    run = motto.add_run()
    drawing = run._r.makeelement(qn("w:drawing"))
    run._r.append(drawing)
    before = [paragraph.text for paragraph in doc.paragraphs]

    result = rebuild_header_block(doc, config)

    assert result.rebuilt is False
    assert [paragraph.text for paragraph in doc.paragraphs] == before
    assert doc.paragraphs[3]._p.xpath(".//w:drawing") != []
