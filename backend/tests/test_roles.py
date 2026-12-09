from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.engine.roles import ParagraphRole, classify_paragraphs
from app.standards import get_standard

NATIONAL_NAME = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
NATIONAL_MOTTO = "Độc lập - Tự do - Hạnh phúc"
SYMBOL = "Số: 12/UBND-VP"
LONG_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng nội dung được giao."
# 30 characters. Phụ lục I does not set this length; the test only proves the old 40-character gate is gone.
SHORT_BODY = "Đoàn đã nộp đủ hồ sơ đúng hạn."
SIGNATURE = "KT. CHỦ TỊCH"
RECIPIENTS = "Nơi nhận:"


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


def _add(doc: Document, text: str, *, size: float = 14, bold: bool | None = None, italic: bool | None = None, align=None):
    paragraph = doc.add_paragraph(text)
    if align is not None:
        paragraph.alignment = align
    run = paragraph.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    return paragraph


def _letter() -> Document:
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, NATIONAL_MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, SYMBOL, size=13, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    _add(doc, SIGNATURE, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)
    _add(doc, RECIPIENTS, size=12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    return doc


def test_full_letter_assigns_nd30_component_roles():
    """Breaks if a marker line is swallowed as body or left unknown."""
    doc = _letter()
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles == [
        ParagraphRole.NATIONAL_NAME,
        ParagraphRole.NATIONAL_MOTTO,
        ParagraphRole.DOCUMENT_SYMBOL,
        ParagraphRole.BODY,
        ParagraphRole.SIGNATURE,
        ParagraphRole.RECIPIENTS,
    ]


def test_missing_symbol_is_one_unfixable_issue_and_fix_does_not_invent_it():
    """Breaks if a missing số ký hiệu is ignored, or the fixer inserts one."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, NATIONAL_MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    body = doc.paragraphs[2]
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.first_line_indent = Mm(12.7)
    _add(doc, SIGNATURE, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)
    _add(doc, RECIPIENTS, size=12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    raw = _save(doc)
    standard = get_standard("nd30_2020")

    before = analyze_docx_bytes(raw, "thieu-so.docx", standard)
    symbol_issues = [issue for issue in before.issues if issue.rule_id == "document_symbol"]
    assert len(symbol_issues) == 1
    issue = symbol_issues[0]
    assert issue.component == "document_symbol"
    assert issue.category == "component"
    assert issue.auto_fixable is False
    assert issue.paragraph_index is None

    fixed = fix_docx_bytes(raw, standard)
    after_doc = Document(BytesIO(fixed))
    assert [paragraph.text for paragraph in after_doc.paragraphs] == [
        NATIONAL_NAME,
        NATIONAL_MOTTO,
        LONG_BODY,
        SIGNATURE,
        RECIPIENTS,
    ]
    after = analyze_docx_bytes(fixed, "thieu-so.docx", standard)
    assert any(item.rule_id == "document_symbol" and item.auto_fixable is False for item in after.issues)


def test_short_middle_paragraph_is_body_and_keeps_alignment_rule():
    """Breaks if the old 40-character gate still decides what counts as body."""
    assert len(SHORT_BODY) == 30
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True)
    _add(doc, NATIONAL_MOTTO, size=14, bold=True)
    _add(doc, SYMBOL, size=13, bold=False)
    _add(doc, SHORT_BODY, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, RECIPIENTS, size=12, bold=True, italic=True)
    _add(doc, SIGNATURE, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles[3] == ParagraphRole.BODY

    result = analyze_docx_bytes(_save(doc), "ngan.docx", standard)
    alignment = [issue for issue in result.issues if issue.rule_id == "body_alignment"]
    assert len(alignment) == 1
    assert alignment[0].paragraph_index == 4
    assert alignment[0].component == "body"


def test_uppercase_national_name_is_not_a_body_font_size_issue():
    """Breaks if all-caps quốc hiệu is still checked with the body size rule."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True)
    _add(doc, LONG_BODY, size=11)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(_save(doc), "hoa.docx", standard)
    font_size = [issue for issue in result.issues if issue.rule_id == "font_size"]
    assert [issue.paragraph_index for issue in font_size] == [2]
    assert all(issue.component != "national_name" for issue in font_size)


def test_table_between_paragraphs_does_not_shift_paragraph_index():
    """Breaks if a body table is counted as a paragraph, which the preview does not do."""
    doc = Document()
    _a4(doc)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Chữ trong ô giữa hai đoạn"
    _add(doc, SHORT_BODY, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    standard = get_standard("nd30_2020")
    assert len(doc.paragraphs) == 2
    roles = classify_paragraphs(doc, standard)
    assert roles == [ParagraphRole.BODY, ParagraphRole.BODY]

    result = analyze_docx_bytes(_save(doc), "bang-giua.docx", standard)
    alignment = [issue for issue in result.issues if issue.rule_id == "body_alignment"]
    assert {issue.paragraph_index for issue in alignment} == {1, 2}


def test_table_only_file_warns_unparsed_region_and_fix_keeps_cell_text():
    """Breaks if a table-only file is reported as clean, or the fixer rewrites a cell."""
    doc = Document()
    _a4(doc)
    table = doc.add_table(rows=1, cols=1)
    cell_text = "Chữ trong bảng không được sửa"
    table.cell(0, 0).text = cell_text
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(raw, "chi-bang.docx", standard)
    warnings = [issue for issue in result.issues if issue.rule_id == "unparsed_region"]
    assert len(warnings) == 1
    warning = warnings[0]
    assert warning.severity == "warning"
    assert warning.auto_fixable is False
    assert warning.paragraph_index is None
    assert warning.category == "component"
    assert not any(issue.rule_id == "document_symbol" for issue in result.issues)

    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))
    assert after.tables[0].cell(0, 0).text == cell_text


def test_uncertain_header_line_stays_unknown_and_is_not_reformatted():
    """Breaks if an all-caps header line is guessed as body or as the issuing agency and then restyled."""
    agency = "ỦY BAN NHÂN DÂN XÃ ĐÔNG HẢI"
    doc = Document()
    _a4(doc)
    header = _add(doc, agency, size=16, align=WD_ALIGN_PARAGRAPH.LEFT)
    header.paragraph_format.space_after = Pt(0)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles[0] == ParagraphRole.UNKNOWN
    assert roles[1] == ParagraphRole.BODY

    result = analyze_docx_bytes(raw, "chua-ro.docx", standard)
    assert result.roles[0] == "unknown"
    assert not any(issue.rule_id == "body_alignment" and issue.paragraph_index == 1 for issue in result.issues)
    assert not any(issue.component == "issuing_agency" for issue in result.issues)

    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))
    agency_lines = [paragraph for paragraph in after.paragraphs if paragraph.text == agency]
    assert len(agency_lines) == 1
    assert agency_lines[0].alignment != WD_ALIGN_PARAGRAPH.JUSTIFY


def test_long_right_aligned_footer_line_is_unknown_not_a_signature():
    """Breaks if every right-aligned closing line is guessed to be the signature block."""
    long_line = "Cơ quan gửi lại toàn bộ hồ sơ kèm giải trình cho từng mục mà đoàn kiểm tra đã nêu trong biên bản."
    assert len(long_line) > 80
    doc = Document()
    _a4(doc)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    _add(doc, RECIPIENTS, size=12, bold=True, italic=True)
    _add(doc, long_line, size=14, align=WD_ALIGN_PARAGRAPH.RIGHT)
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles[2] == ParagraphRole.UNKNOWN
    assert ParagraphRole.SIGNATURE not in roles


def test_national_name_after_the_body_is_a_position_issue_and_is_not_moved():
    """Breaks if quốc hiệu below the body is treated as correctly placed, or the fixer reorders paragraphs."""
    doc = Document()
    _a4(doc)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    _add(doc, NATIONAL_NAME, size=13, bold=True)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(raw, "sai-vi-tri.docx", standard)
    position = [
        issue
        for issue in result.issues
        if issue.component == "national_name" and issue.rule_id == "component_position"
    ]
    assert len(position) == 1
    assert position[0].auto_fixable is False
    assert position[0].paragraph_index == 2

    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))
    assert after.paragraphs[0].text == LONG_BODY
    assert after.paragraphs[1].text == NATIONAL_NAME


def test_national_name_size_uses_appendix_range_and_fix_does_not_change_wording():
    """Breaks if quốc hiệu size is hardcoded in the engine, or a size fix rewrites the line."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=11, bold=True)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(raw, "co-chu.docx", standard)
    size_issues = [
        issue
        for issue in result.issues
        if issue.rule_id == "component_size" and issue.component == "national_name"
    ]
    assert len(size_issues) == 1
    assert size_issues[0].expected_value == "12–13pt"
    assert size_issues[0].severity == "error"
    assert size_issues[0].auto_fixable is True
    assert "Phụ lục I" in size_issues[0].reference
    assert "1.a" in size_issues[0].reference

    legal = Document()
    _a4(legal)
    _add(legal, NATIONAL_NAME, size=12, bold=True)
    legal_result = analyze_docx_bytes(_save(legal), "co-chu-dung.docx", standard)
    assert not any(
        issue.rule_id == "component_size" and issue.component == "national_name" for issue in legal_result.issues
    )

    fixed = fix_docx_bytes(raw, standard, {"component_size"})
    after = Document(BytesIO(fixed))
    assert after.paragraphs[0].text == NATIONAL_NAME
    assert after.paragraphs[0].runs[0].font.size.pt == 13


def test_motto_alignment_fix_centers_the_line_without_changing_words():
    """Breaks if tiêu ngữ that is not centered is ignored, or the fixer edits the sentence."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_MOTTO, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(raw, "tieu-ngu.docx", standard)
    alignment = [
        issue
        for issue in result.issues
        if issue.rule_id == "component_alignment" and issue.component == "national_motto"
    ]
    assert len(alignment) == 1
    assert alignment[0].auto_fixable is True
    assert alignment[0].severity == "warning"

    fixed = fix_docx_bytes(raw, standard, {"component_alignment"})
    after = Document(BytesIO(fixed))
    assert after.paragraphs[0].text == NATIONAL_MOTTO
    assert after.paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.CENTER


def test_salutation_stays_unknown_and_does_not_swallow_the_body():
    """Breaks if 'Kính gửi' is treated as body, or as the footer where-to line."""
    doc = Document()
    _a4(doc)
    _add(doc, "Kính gửi: Phòng Nội vụ", size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    roles = classify_paragraphs(doc, get_standard("nd30_2020"))
    assert roles == [ParagraphRole.UNKNOWN, ParagraphRole.BODY]


def test_place_date_and_subject_lines_are_not_body():
    """Breaks if a header date line or a V/v line is checked as body text."""
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True)
    _add(doc, "Hà Nội, ngày 05 tháng 01 năm 2020", size=14, italic=True)
    _add(doc, "V/v kiểm tra thể thức mẫu", size=13)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    roles = classify_paragraphs(doc, get_standard("nd30_2020"))
    assert roles == [
        ParagraphRole.NATIONAL_NAME,
        ParagraphRole.PLACE_AND_DATE,
        ParagraphRole.DOCUMENT_TITLE,
        ParagraphRole.BODY,
    ]


def test_nd30_component_fields_quote_appendix_i():
    """Breaks if a component measurement drifts from Phụ lục I Nghị định 30/2020/NĐ-CP."""
    standard = get_standard("nd30_2020")
    name = standard.national_name_format
    motto = standard.national_motto_format
    symbol = standard.document_symbol_format
    recipients = standard.recipients_format
    signature = standard.signature_format
    # Mục 1.a and Mục V: in hoa, 12–13, đứng, đậm. Default 13 pairs with tiêu ngữ 14 (chú thích Mục V).
    assert (name.size_pt_min, name.size_pt_max, name.size_pt_default) == (12, 13, 13)
    assert name.bold is True
    assert name.italic is False
    assert name.alignment is None
    # Mục 1.b and Mục V: in thường, 13–14, đứng, đậm, canh giữa dưới Quốc hiệu.
    assert (motto.size_pt_min, motto.size_pt_max, motto.size_pt_default) == (13, 14, 14)
    assert motto.bold is True
    assert motto.italic is False
    assert motto.alignment == "center"
    # Mục 3.c and Mục V: từ "Số" rồi dấu hai chấm, cỡ 13, đứng, canh giữa.
    assert standard.document_symbol_prefix == "Số:"
    assert (symbol.size_pt_min, symbol.size_pt_max, symbol.size_pt_default) == (13, 13, 13)
    assert symbol.bold is False
    assert symbol.italic is False
    assert symbol.alignment == "center"
    # Mục 9.d ô 9b and Mục V: "Nơi nhận" cỡ 12, nghiêng, đậm, sát lề trái.
    assert standard.recipients_label == "Nơi nhận"
    assert (recipients.size_pt_min, recipients.size_pt_max, recipients.size_pt_default) == (12, 12, 12)
    assert recipients.bold is True
    assert recipients.italic is True
    assert recipients.alignment == "left"
    # Mục 7.đ and Mục V: quyền hạn, chức vụ in hoa, 13–14, đứng, đậm.
    assert (signature.size_pt_min, signature.size_pt_max, signature.size_pt_default) == (13, 14, 14)
    assert signature.bold is True
    assert signature.italic is False
    assert signature.alignment is None
    assert standard.required_components == (
        "national_name",
        "national_motto",
        "document_symbol",
        "recipients",
        "signature",
    )
    # Not a legal measurement. Lines longer than this stay unknown instead of being called a signature.
    assert standard.signature_max_chars == 80


def test_noi_nhan_sentence_stays_body_and_is_not_restyled_as_recipients():
    """Breaks if a sentence that merely starts with 'Nơi nhận' ends the body and is restyled."""
    sentence = "Nơi nhận hồ sơ của đợt này đã nộp đủ."
    follow = "Cơ quan đã kiểm tra xong toàn bộ hồ sơ đó."
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, sentence, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, follow, size=14, align=WD_ALIGN_PARAGRAPH.LEFT)
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles[1] == ParagraphRole.BODY
    assert roles[2] == ParagraphRole.BODY
    assert ParagraphRole.RECIPIENTS not in roles

    fixed = fix_docx_bytes(_save(doc), standard, {"component_size", "component_style", "component_alignment"})
    after = Document(BytesIO(fixed))
    assert after.paragraphs[1].text == sentence
    assert after.paragraphs[2].text == follow
    assert after.paragraphs[1].runs[0].font.size.pt == 14
    assert after.paragraphs[1].runs[0].italic is not True


def test_so_luong_sentence_is_not_a_symbol_and_does_not_hide_the_missing_number():
    """Breaks if 'Số: lượng...' is centered as the symbol line and clears the missing-symbol error."""
    sentence = "Số: lượng bản in đã phát hành trong quý này."
    doc = Document()
    _a4(doc)
    _add(doc, NATIONAL_NAME, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(doc, sentence, size=14, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    standard = get_standard("nd30_2020")
    roles = classify_paragraphs(doc, standard)
    assert roles[1] == ParagraphRole.BODY
    assert ParagraphRole.DOCUMENT_SYMBOL not in roles

    result = analyze_docx_bytes(_save(doc), "so-luong.docx", standard)
    assert any(issue.rule_id == "document_symbol" and issue.auto_fixable is False for issue in result.issues)

    fixed = fix_docx_bytes(_save(doc), standard, {"component_size", "component_alignment"})
    after = Document(BytesIO(fixed))
    assert after.paragraphs[1].text == sentence
    assert after.paragraphs[1].runs[0].font.size.pt == 14
    assert after.paragraphs[1].alignment != WD_ALIGN_PARAGRAPH.CENTER


def test_components_in_table_cells_count_as_present_without_editing_the_cells():
    """Breaks if quốc hiệu, tiêu ngữ, or số ký hiệu inside a cell are reported missing or rewritten."""
    doc = Document()
    _a4(doc)
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    table = doc.add_table(rows=3, cols=1)
    table.cell(0, 0).text = NATIONAL_NAME
    table.cell(1, 0).text = NATIONAL_MOTTO
    table.cell(2, 0).text = SYMBOL
    _add(doc, SIGNATURE, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)
    _add(doc, RECIPIENTS, size=12, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    cell_text = [table.cell(row, 0).text for row in range(3)]
    raw = _save(doc)
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(raw, "trong-bang.docx", standard)
    missing = {issue.rule_id for issue in result.issues if issue.paragraph_index is None and issue.auto_fixable is False}
    assert "national_name" not in missing
    assert "national_motto" not in missing
    assert "document_symbol" not in missing
    assert "unparsed_region" not in {issue.rule_id for issue in result.issues}

    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))
    assert [after.tables[0].cell(row, 0).text for row in range(3)] == cell_text


def test_unreadable_table_cell_does_not_report_components_missing(monkeypatch):
    """Breaks if a cell that cannot be read is treated as proof the component is absent."""
    doc = Document()
    _a4(doc)
    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = NATIONAL_NAME
    _add(doc, LONG_BODY, size=14, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    raw = _save(doc)

    from docx.table import _Cell

    def _unreadable(self):
        raise RuntimeError("cannot read cell")

    monkeypatch.setattr(_Cell, "text", property(_unreadable))
    result = analyze_docx_bytes(raw, "khong-doc-o.docx", get_standard("nd30_2020"))
    for rule_id in ("national_name", "national_motto", "document_symbol", "recipients", "signature"):
        assert not any(issue.rule_id == rule_id and issue.paragraph_index is None for issue in result.issues)


def test_military_standard_does_not_inherit_nd30_component_rules():
    """Breaks if Thông tư 68 silently receives NĐ 30 component measurements."""
    military = get_standard("bqp_tt68_2023")
    assert military.required_components == ()
    assert military.document_symbol_prefix is None
    assert military.recipients_label is None
    assert military.national_name_format is None
    assert military.document_symbol_format is None
    assert military.recipients_format is None
    assert military.signature_format is None
