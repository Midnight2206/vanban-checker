"""A body paragraph that opens with a tab or several spaces is an error before normalize."""

from __future__ import annotations

from dataclasses import replace
from io import BytesIO

import pytest
from docx import Document
from docx.shared import Mm

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.standards import get_standard

_SENTENCE = "Cơ quan hoàn thành báo cáo quý này theo đúng tiến độ được giao."


def _docx(text: str) -> bytes:
    document = Document()
    document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _char_errors(result):
    return [
        issue
        for issue in result.issues
        if issue.rule_id == "first_line_indent" and issue.severity == "error"
    ]


def test_body_leading_tab_is_an_error_before_normalize():
    raw = _docx(f"\t{_SENTENCE}")
    standard = get_standard("nd30_2020")

    before = analyze_docx_bytes(raw, "mau.docx", standard)
    errors = _char_errors(before)
    assert len(errors) == 1
    issue = errors[0]
    assert issue.location == "Đoạn 1"
    assert issue.paragraph_index == 1
    assert issue.start == 0
    assert issue.end == 1
    assert issue.current_value == "Tab"
    assert issue.auto_fixable is True
    assert _SENTENCE not in issue.message
    assert _SENTENCE not in issue.current_value
    assert _SENTENCE not in issue.title

    fixed = fix_docx_bytes(raw, standard, {"first_line_indent"})
    after_doc = Document(BytesIO(fixed))
    assert after_doc.paragraphs[0].text == _SENTENCE
    assert "\t" not in after_doc.paragraphs[0].text
    assert after_doc.paragraphs[0]._p.xpath(".//w:tab") == []
    assert after_doc.paragraphs[0].paragraph_format.first_line_indent == Mm(
        standard.first_line_indent_mm_default
    )
    assert _char_errors(analyze_docx_bytes(fixed, "mau.docx", standard)) == []


@pytest.mark.parametrize("standard_id", ["nd30_2020", "bqp_tt68_2023"])
@pytest.mark.parametrize("lead", ["   ", "\t\t", " \t"])
def test_leading_tab_or_several_spaces_normalize_to_one_pack_indent(standard_id: str, lead: str):
    standard = get_standard(standard_id)
    raw = _docx(f"{lead}{_SENTENCE}")

    before = analyze_docx_bytes(raw, "mau.docx", standard)
    errors = _char_errors(before)
    assert len(errors) == 1
    assert errors[0].start == 0
    assert errors[0].end == len(lead)
    assert errors[0].current_value == "Tab" if "\t" in lead else "Dấu cách"
    shown = f"{standard.first_line_indent_mm_default:.1f}".rstrip("0").rstrip(".")
    assert errors[0].expected_value == f"{shown} mm"
    assert _SENTENCE not in errors[0].message

    fixed = fix_docx_bytes(raw, standard, {"first_line_indent"})
    body = Document(BytesIO(fixed)).paragraphs[0]
    assert body.text == _SENTENCE
    assert body.paragraph_format.first_line_indent == Mm(standard.first_line_indent_mm_default)

    again = fix_docx_bytes(fixed, standard, {"first_line_indent"})
    twice = Document(BytesIO(again)).paragraphs[0]
    assert twice.text == _SENTENCE
    assert twice.paragraph_format.first_line_indent == body.paragraph_format.first_line_indent


def test_leading_indent_error_reads_the_selected_pack():
    standard = replace(get_standard("nd30_2020"), first_line_indent_mm_default=10.5)
    result = analyze_docx_bytes(_docx(f"   {_SENTENCE}"), "mau.docx", standard)
    errors = _char_errors(result)
    assert len(errors) == 1
    assert errors[0].expected_value == "10.5 mm"
    assert "12.7" not in errors[0].expected_value


def test_one_leading_space_is_not_the_indent_character_error():
    result = analyze_docx_bytes(_docx(f" {_SENTENCE}"), "mau.docx", get_standard("nd30_2020"))
    assert _char_errors(result) == []


def test_a_tab_later_in_the_paragraph_is_not_a_leading_indent_error():
    text = "Cơ quan hoàn thành\tbáo cáo quý này theo đúng tiến độ được giao."
    result = analyze_docx_bytes(_docx(text), "mau.docx", get_standard("nd30_2020"))
    assert _char_errors(result) == []
    fixed = fix_docx_bytes(_docx(text), get_standard("nd30_2020"), {"first_line_indent"})
    assert "\t" in Document(BytesIO(fixed)).paragraphs[0].text
