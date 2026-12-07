from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from app.engine.format_config import load_format_config
from app.engine.normalize_paragraphs import is_heading, normalize_paragraphs, plain_paragraphs
from app.standards import get_standard

_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng tiến độ được giao."


def _config(standard_id: str = "nd30_2020"):
    return load_format_config(get_standard(standard_id), rebuild_header=False)


def _tabs_xml(paragraph) -> str | None:
    tabs = paragraph._p.xpath("./w:pPr/w:tabs")
    if not tabs:
        return None
    return tabs[0].xml


def _add_tab_stop(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "left")
    tab.set(qn("w:pos"), "720")
    tabs.append(tab)
    p_pr.append(tabs)


def _add_num_pr(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    num_pr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    num_id = OxmlElement("w:numId")
    num_id.set(qn("w:val"), "1")
    num_pr.append(ilvl)
    num_pr.append(num_id)
    p_pr.append(num_pr)


def _set_outline(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    outline = OxmlElement("w:outlineLvl")
    outline.set(qn("w:val"), "0")
    p_pr.append(outline)


def _by_text(doc, text: str):
    matches = [paragraph for paragraph in doc.paragraphs if paragraph.text == text]
    assert len(matches) == 1
    return matches[0]


@pytest.mark.parametrize("standard_id", ["nd30_2020", "bqp_tt68_2023"])
def test_leading_tab_becomes_pack_indent(standard_id: str):
    config = _config(standard_id)
    doc = Document()
    paragraph = doc.add_paragraph(f"\t\t{_BODY}")
    _add_tab_stop(paragraph)
    tabs_before = _tabs_xml(paragraph)

    normalize_paragraphs(doc, config)

    assert paragraph.text == _BODY
    assert "\t" not in paragraph.text
    assert paragraph.paragraph_format.first_line_indent == Mm(config.indent_mm)
    assert paragraph.paragraph_format.left_indent == Mm(0)
    assert _tabs_xml(paragraph) == tabs_before


@pytest.mark.parametrize("standard_id", ["nd30_2020", "bqp_tt68_2023"])
def test_leading_spaces_become_pack_indent(standard_id: str):
    config = _config(standard_id)
    doc = Document()
    paragraph = doc.add_paragraph(f"   {_BODY}")

    normalize_paragraphs(doc, config)

    assert paragraph.text == _BODY
    assert paragraph.paragraph_format.first_line_indent == Mm(config.indent_mm)
    assert paragraph.paragraph_format.left_indent == Mm(0)


def test_soft_break_stays_in_the_paragraph():
    doc = Document()
    paragraph = doc.add_paragraph()
    run = paragraph.add_run("dòng trên")
    run.add_break()
    run.add_text("dòng dưới")
    paragraph_count = len(doc.paragraphs)

    normalize_paragraphs(doc, _config())

    assert len(doc.paragraphs) == paragraph_count
    breaks = paragraph._p.xpath(".//w:br")
    assert len(breaks) == 1
    assert breaks[0].get(qn("w:type")) in (None, "text")
    assert paragraph._p in breaks[0].iterancestors()


def test_plain_newline_splits_paragraphs():
    assert plain_paragraphs("một\nhai") == ["một", "hai"]
    assert len(plain_paragraphs("một\nhai")) == 2
    assert plain_paragraphs("một\r\nhai") == ["một", "hai"]
    assert len(plain_paragraphs("một\r\nhai")) == 2


def test_mid_line_tab_is_kept():
    doc = Document()
    doc.add_paragraph(_BODY)
    signature = doc.add_paragraph("Người ký\tTrần An")
    signature.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    changes = normalize_paragraphs(doc, _config())

    assert signature.text == "Người ký\tTrần An"
    assert any(change.kind == "tab_kept" and change.detail == "tab_kept" for change in changes)


def test_heading_between_body_has_no_first_line_indent():
    config = _config()
    doc = Document()
    before = doc.add_paragraph("Đoạn thân đứng trước đề mục và vẫn phải thụt.")
    heading = doc.add_paragraph("Điều 1. Phạm vi điều chỉnh được giữ nguyên.")
    heading.runs[0].font.size = Pt(16)
    heading.paragraph_format.first_line_indent = Mm(config.indent_mm)
    after = doc.add_paragraph("Đoạn thân đứng sau đề mục và vẫn phải thụt.")

    normalize_paragraphs(doc, config)

    assert heading.text == "Điều 1. Phạm vi điều chỉnh được giữ nguyên."
    assert heading.paragraph_format.first_line_indent == Mm(0)
    assert heading.paragraph_format.left_indent == Mm(0)
    assert heading.runs[0].font.size == Pt(16)
    assert before.paragraph_format.first_line_indent == Mm(config.indent_mm)
    assert after.paragraph_format.first_line_indent == Mm(config.indent_mm)
    assert before.paragraph_format.left_indent == Mm(0)
    assert after.paragraph_format.left_indent == Mm(0)


def test_outline_heading_has_no_first_line_indent():
    config = _config()
    doc = Document()
    heading = doc.add_paragraph("Phần mở đầu nêu nhiệm vụ của cơ quan trong quý này.")
    _set_outline(heading)
    heading.runs[0].font.size = Pt(16)
    heading.paragraph_format.first_line_indent = Mm(config.indent_mm)
    assert is_heading(heading, config)

    normalize_paragraphs(doc, config)

    assert heading.paragraph_format.first_line_indent == Mm(0)
    assert heading.runs[0].font.size == Pt(16)
    assert heading.text == "Phần mở đầu nêu nhiệm vụ của cơ quan trong quý này."


def test_numbered_list_is_unchanged():
    doc = Document()
    item = doc.add_paragraph("Mục liệt kê giữ nguyên chữ và thụt.")
    item.paragraph_format.first_line_indent = Mm(5)
    item.paragraph_format.left_indent = Mm(8)
    _add_num_pr(item)
    indent_before = item.paragraph_format.first_line_indent
    left_before = item.paragraph_format.left_indent

    normalize_paragraphs(doc, _config())

    assert item.text == "Mục liệt kê giữ nguyên chữ và thụt."
    assert item.paragraph_format.first_line_indent == indent_before
    assert item.paragraph_format.left_indent == left_before


def test_table_header_footer_text_unchanged():
    doc = Document()
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0).paragraphs[0]
    cell.text = "ô bảng"
    cell.paragraph_format.first_line_indent = Mm(3)
    cell_indent = cell.paragraph_format.first_line_indent
    header = doc.sections[0].header.paragraphs[0]
    header.text = "đầu trang"
    footer = doc.sections[0].footer.paragraphs[0]
    footer.text = "chân trang"
    doc.add_paragraph(_BODY)

    normalize_paragraphs(doc, _config())

    assert cell.text == "ô bảng"
    assert cell.paragraph_format.first_line_indent == cell_indent
    assert header.text == "đầu trang"
    assert footer.text == "chân trang"
    assert _by_text(doc, _BODY).paragraph_format.first_line_indent == Mm(_config().indent_mm)
