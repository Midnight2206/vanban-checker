"""Mẫu .docx dựng trong test để đối chiếu bản xem trước A4 với Word.

Các file này không phải văn bản thật. Chúng gom kỹ thuật trình bày hay gặp
ở văn bản NĐ 30 / TT 68: bảng không viền, thụt dòng, giãn dòng, tab, gạch chân.
"""

from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt


def _mm(length: int) -> float:
    return int(length) / 36000


def _set_run_font(run, *, size: float, bold: bool = False, italic: bool = False, underline: bool = False) -> None:
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    r_pr = run._element.get_or_add_rPr()
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        r_pr.append(fonts)
    for part in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(part), "Times New Roman")


def _nil_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        element.set(qn("w:sz"), "0")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "auto")
        borders.append(element)
    tbl_pr.append(borders)


def _bottom_border(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    border.append(bottom)
    p_pr.append(border)


def _a4(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15


def _save(doc: Document) -> bytes:
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _header_and_signature() -> bytes:
    doc = Document()
    _a4(doc)
    header = doc.add_table(rows=1, cols=2)
    _nil_borders(header)
    left, right = header.rows[0].cells
    agency = left.paragraphs[0]
    agency.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(agency.add_run("ỦY BAN NHÂN DÂN"), size=12, bold=True)
    motto_left = left.add_paragraph("PHƯỜNG BẾN THÀNH")
    motto_left.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(motto_left.runs[0], size=13, bold=True)
    _bottom_border(motto_left)
    symbol = left.add_paragraph("Số: 12/CV-UB")
    symbol.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(symbol.runs[0], size=13)

    nation = right.paragraphs[0]
    nation.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(nation.add_run("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), size=13, bold=True)
    motto = right.add_paragraph("Độc lập - Tự do - Hạnh phúc")
    motto.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(motto.runs[0], size=14, bold=True)
    _bottom_border(motto)
    dated = right.add_paragraph("Thành phố Hồ Chí Minh, ngày 07 tháng 12 năm 2026")
    dated.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(dated.runs[0], size=14, italic=True)

    body = doc.add_paragraph()
    body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.first_line_indent = Cm(1.27)
    body.paragraph_format.space_before = Pt(0)
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.line_spacing = 1.5
    _set_run_font(body.add_run("Đoạn căn đều, thụt đầu dòng. "), size=14)
    _set_run_font(body.add_run("đậm"), size=14, bold=True)
    _set_run_font(body.add_run(" "), size=14)
    _set_run_font(body.add_run("nghiêng"), size=14, italic=True)
    _set_run_font(body.add_run(" "), size=14)
    _set_run_font(body.add_run("gạch chân"), size=14, underline=True)

    exact = doc.add_paragraph("Đoạn giãn dòng đúng 18 pt, đủ dài để xuống dòng thứ hai.")
    exact.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    exact.paragraph_format.first_line_indent = Cm(1.27)
    exact.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    exact.paragraph_format.line_spacing = Pt(18)
    exact.paragraph_format.space_before = Pt(12)
    exact.paragraph_format.space_after = Pt(0)
    _set_run_font(exact.runs[0], size=14)

    tabs = doc.add_paragraph()
    tabs.paragraph_format.tab_stops.add_tab_stop(Cm(4), WD_TAB_ALIGNMENT.LEFT)
    tabs.paragraph_format.tab_stops.add_tab_stop(Cm(12), WD_TAB_ALIGNMENT.RIGHT)
    _set_run_font(tabs.add_run("Hạng mục\tNội dung chi tiết\tGhi chú"), size=14)

    broken = doc.add_paragraph()
    broken.paragraph_format.space_before = Pt(0)
    broken.paragraph_format.space_after = Pt(0)
    broken.paragraph_format.line_spacing = 1.0
    run = broken.add_run()
    _set_run_font(run, size=14)
    run.add_break(WD_BREAK.PAGE)

    sign = doc.add_table(rows=1, cols=2)
    _nil_borders(sign)
    noi, ky = sign.rows[0].cells
    label = noi.paragraphs[0]
    _set_run_font(label.add_run("Nơi nhận:"), size=12, bold=True, italic=True)
    item = noi.add_paragraph("- Lưu: VT.")
    _set_run_font(item.runs[0], size=11)
    role = ky.paragraphs[0]
    role.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(role.add_run("KT. CHỦ TỊCH"), size=14, bold=True)
    name = ky.add_paragraph("Trần Văn Mẫu")
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(name.runs[0], size=14, bold=True)
    return _save(doc)


def _style_spacing_only() -> bytes:
    doc = Document()
    _a4(doc)
    normal = doc.styles["Normal"]
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.first_line_indent = Cm(1)
    paragraph = doc.add_paragraph("Đoạn lấy giãn dòng và thụt dòng từ style Normal, không ghi đè trên đoạn.")
    _set_run_font(paragraph.runs[0], size=13)
    return _save(doc)


def _multiple_and_exact() -> bytes:
    doc = Document()
    _a4(doc)
    single = doc.add_paragraph("Dòng đơn.")
    single.paragraph_format.line_spacing = 1.0
    single.paragraph_format.space_after = Pt(0)
    _set_run_font(single.runs[0], size=12)
    multiple = doc.add_paragraph("Giãn 1,15.")
    multiple.paragraph_format.line_spacing = 1.15
    _set_run_font(multiple.runs[0], size=13)
    exact = doc.add_paragraph("Đúng 20 pt.")
    exact.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    exact.paragraph_format.line_spacing = Pt(20)
    _set_run_font(exact.runs[0], size=14, italic=True, underline=True)
    return _save(doc)


def test_header_signature_sample_keeps_word_layout():
    raw = _header_and_signature()
    doc = Document(BytesIO(raw))
    section = doc.sections[0]
    assert abs(_mm(section.page_width) - 210) < 0.2
    assert abs(_mm(section.page_height) - 297) < 0.2
    assert abs(_mm(section.top_margin) - 20) < 0.2
    assert abs(_mm(section.bottom_margin) - 20) < 0.2
    assert abs(_mm(section.left_margin) - 30) < 0.2
    assert abs(_mm(section.right_margin) - 15) < 0.2
    assert len(doc.tables) == 2
    xml = doc.element.xml
    assert xml.count('w:val="nil"') >= 12
    assert 'w:type="page"' in xml
    assert "Times New Roman" in xml
    assert 'w:val="single"' in xml
    body = next(p for p in doc.paragraphs if "gạch chân" in p.text)
    assert body.paragraph_format.first_line_indent is not None
    assert abs(_mm(body.paragraph_format.first_line_indent) - 12.7) < 0.2
    assert body.paragraph_format.line_spacing == 1.5
    assert any(run.bold for run in body.runs)
    assert any(run.italic for run in body.runs)
    assert any(run.underline for run in body.runs)
    assert {run.font.size.pt for run in body.runs if run.font.size} == {14}
    exact = next(p for p in doc.paragraphs if "18 pt" in p.text)
    assert exact.paragraph_format.line_spacing_rule == WD_LINE_SPACING.EXACTLY
    assert exact.paragraph_format.space_before == Pt(12)
    tabs = next(p for p in doc.paragraphs if "Hạng mục" in p.text)
    assert "\t" in tabs.text
    assert len(tabs.paragraph_format.tab_stops) >= 2


def test_normal_style_carries_spacing_when_paragraph_does_not():
    doc = Document(BytesIO(_style_spacing_only()))
    normal = doc.styles["Normal"]
    assert normal.paragraph_format.line_spacing == 1.5
    assert normal.paragraph_format.space_after == Pt(8)
    assert normal.paragraph_format.first_line_indent is not None
    paragraph = doc.paragraphs[0]
    assert paragraph.paragraph_format.line_spacing is None
    assert "w:spacing" not in paragraph._p.xml
    assert 'w:val="26"' in paragraph._p.xml or "w:val=\"26\"" in paragraph._p.xml


def test_line_spacing_sample_has_single_multiple_and_exact():
    doc = Document(BytesIO(_multiple_and_exact()))
    rules = [p.paragraph_format.line_spacing_rule for p in doc.paragraphs]
    assert WD_LINE_SPACING.EXACTLY in rules
    spacings = [p.paragraph_format.line_spacing for p in doc.paragraphs]
    assert 1.0 in spacings
    assert 1.15 in spacings
    sizes = sorted(run.font.size.pt for p in doc.paragraphs for run in p.runs if run.font.size)
    assert sizes == [12, 13, 14]
