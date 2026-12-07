from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.shared import Mm

from app.engine.analyzer import analyze_docx_bytes
from app.standards import get_standard


def _save(doc: Document) -> bytes:
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _rendered_break(run) -> None:
    run._r.insert(0, OxmlElement("w:lastRenderedPageBreak"))


def test_no_stored_breaks_is_one_page_with_section_margins():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(22)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)
    doc.add_paragraph("Một đoạn duy nhất, không có ngắt trang Word.")
    result = analyze_docx_bytes(_save(doc), "mot-trang.docx", get_standard("nd30_2020"))

    assert result.pagination == "explicit"
    assert result.page_count == 1
    assert result.pages[0].page == 1
    assert result.pages[0].paragraph_index == 1
    assert result.pages[0].start == 0
    layout = result.sections[0]
    assert layout.width_mm == 210.0
    assert layout.height_mm == 297.0
    assert layout.top_mm == 22.0
    assert layout.bottom_mm == 20.0
    assert layout.left_mm == 30.0
    assert layout.right_mm == 15.0


def test_word_rendered_breaks_split_pages_at_paragraph_starts():
    doc = Document()
    doc.add_paragraph("Trang một.")
    second = doc.add_paragraph("Trang hai.")
    _rendered_break(second.runs[0])
    third = doc.add_paragraph("Trang ba.")
    _rendered_break(third.runs[0])
    result = analyze_docx_bytes(_save(doc), "ba-trang.docx", get_standard("nd30_2020"))

    assert result.pagination == "word"
    assert result.page_count == 3
    assert [(item.paragraph_index, item.start) for item in result.pages] == [(1, 0), (2, 0), (3, 0)]


def test_explicit_page_break_starts_the_next_paragraph():
    doc = Document()
    first = doc.add_paragraph("Hết trang một.")
    first.runs[0].add_break(WD_BREAK.PAGE)
    doc.add_paragraph("Đầu trang hai.")
    result = analyze_docx_bytes(_save(doc), "ngat.docx", get_standard("nd30_2020"))

    assert result.pagination == "explicit"
    assert result.page_count == 2
    assert result.pages[1].paragraph_index == 1
    assert result.pages[1].start == len("Hết trang một.")


def test_explicit_break_plus_rendered_break_is_one_boundary():
    doc = Document()
    first = doc.add_paragraph("Hết trang một.")
    first.runs[0].add_break(WD_BREAK.PAGE)
    second = doc.add_paragraph("Đầu trang hai.")
    _rendered_break(second.runs[0])
    result = analyze_docx_bytes(_save(doc), "kep.docx", get_standard("nd30_2020"))

    assert result.page_count == 2
    assert [(item.paragraph_index, item.start) for item in result.pages] == [
        (1, 0),
        (2, 0),
    ]


def test_two_explicit_page_breaks_keep_a_blank_page():
    doc = Document()
    first = doc.add_paragraph("Trang một.")
    first.runs[0].add_break(WD_BREAK.PAGE)
    first.runs[0].add_break(WD_BREAK.PAGE)
    doc.add_paragraph("Trang ba.")
    result = analyze_docx_bytes(_save(doc), "trang-trang.docx", get_standard("nd30_2020"))

    assert result.page_count == 3


def test_rendered_break_inside_a_paragraph_uses_the_text_offset():
    doc = Document()
    paragraph = doc.add_paragraph()
    paragraph.add_run("Cơ quan hoàn thành báo cáo ")
    tail = paragraph.add_run("ngày 5 tháng 2 năm 2026 theo tiến độ.")
    tail._r.insert(0, OxmlElement("w:lastRenderedPageBreak"))
    text = paragraph.text
    phrase = "ngày 5 tháng 2 năm 2026 theo tiến độ."
    result = analyze_docx_bytes(_save(doc), "giua.docx", get_standard("nd30_2020"))

    assert result.page_count == 2
    assert result.pages[1].paragraph_index == 1
    assert result.pages[1].start == text.index(phrase)
    assert text[result.pages[1].start :] == phrase
