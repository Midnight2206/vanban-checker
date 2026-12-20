"""Missing quốc hiệu, tiêu ngữ, and place-and-date lines.

The packs already store the two fixed sentences. A place-and-date line is
inserted only when that pack stores a pattern. Agency names, abbreviations,
and supervising-agency lines are never guessed.
"""

from __future__ import annotations

import base64
from dataclasses import replace
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt
from fastapi.testclient import TestClient

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.main import app
from app.standards import get_standard
from app.standards.bqp import TT68_RULES

_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng nội dung được giao."
_AGENCY = "ỦY BAN NHÂN DÂN XÃ ĐÔNG HẢI"
_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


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


def _body_doc(*lines: str) -> bytes:
    doc = Document()
    _a4(doc)
    for line in lines:
        paragraph = doc.add_paragraph(line)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = paragraph.runs[0]
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)
    return _save(doc)


def _texts(data: bytes) -> list[str]:
    return [paragraph.text for paragraph in Document(BytesIO(data)).paragraphs]


def _missing(result, rule_id: str):
    return [
        issue
        for issue in result.issues
        if issue.rule_id == rule_id and issue.paragraph_index is None
    ]


def test_packs_cite_the_fixed_sentences_and_no_place_date_pattern():
    """Breaks if a pack phrase drifts, or a place-date sentence is invented."""
    nd30 = get_standard("nd30_2020")
    military = get_standard("bqp_tt68_2023")
    assert nd30.national_motto_top == "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
    assert nd30.national_motto_sub == "Độc lập - Tự do - Hạnh phúc"
    assert military.national_motto_top == TT68_RULES.national_name.text == nd30.national_motto_top
    assert military.national_motto_sub == TT68_RULES.national_motto.text == nd30.national_motto_sub
    assert nd30.place_and_date_pattern is None
    assert military.place_and_date_pattern is None
    assert TT68_RULES.place_and_date.text is None


def test_nd30_check_marks_missing_header_lines_fixable_with_pack_phrases():
    """Breaks if a missing quốc hiệu or tiêu ngữ stays unfixable or cites another sentence."""
    standard = get_standard("nd30_2020")
    result = analyze_docx_bytes(_body_doc(_BODY), "thieu-dau.docx", standard)

    name = _missing(result, "national_name")
    motto = _missing(result, "national_motto")
    assert len(name) == 1
    assert len(motto) == 1
    assert name[0].auto_fixable is True
    assert motto[0].auto_fixable is True
    assert name[0].expected_value == standard.national_motto_top
    assert motto[0].expected_value == standard.national_motto_sub
    assert _missing(result, "place_and_date") == []
    symbol = _missing(result, "document_symbol")
    assert len(symbol) == 1
    assert symbol[0].auto_fixable is False


def test_fix_inserts_pack_phrases_once_and_leaves_other_wording():
    """Breaks if the fixer skips the two sentences, duplicates them, or writes an agency."""
    standard = get_standard("nd30_2020")
    raw = _body_doc(_BODY, _AGENCY)
    before = _texts(raw)

    fixed = fix_docx_bytes(raw, standard)
    after = _texts(fixed)

    assert after.count(standard.national_motto_top) == 1
    assert after.count(standard.national_motto_sub) == 1
    assert after[:2] == [standard.national_motto_top, standard.national_motto_sub]
    assert _BODY in after
    assert _AGENCY in after
    assert [line for line in after if line in before] == before
    assert not any("BỘ" in line or line.startswith("Số:") for line in after)
    assert not any("ngày" in line and "tháng" in line for line in after)

    again = _texts(fix_docx_bytes(fixed, standard))
    assert again.count(standard.national_motto_top) == 1
    assert again.count(standard.national_motto_sub) == 1

    checked = analyze_docx_bytes(fixed, "thieu-dau.docx", standard)
    assert _missing(checked, "national_name") == []
    assert _missing(checked, "national_motto") == []
    assert any(issue.rule_id == "document_symbol" and issue.auto_fixable is False for issue in checked.issues)


def test_existing_variant_is_not_duplicated():
    """Breaks if the hò/hoà variant, or a tiêu ngữ already there, grows a second line."""
    standard = get_standard("nd30_2020")
    variant = standard.national_name_markers[1]
    raw = _body_doc(variant, standard.national_motto_sub, _BODY)

    after = _texts(fix_docx_bytes(raw, standard))

    assert after.count(standard.national_motto_top) + after.count(variant) == 1
    assert after.count(standard.national_motto_sub) == 1
    assert _BODY in after


def test_lines_already_in_a_cell_are_not_copied_into_paragraphs():
    """Breaks if quốc hiệu or tiêu ngữ inside a cell is treated as absent."""
    standard = get_standard("nd30_2020")
    doc = Document()
    _a4(doc)
    doc.add_paragraph(_BODY)
    table = doc.add_table(rows=2, cols=1)
    table.cell(0, 0).text = standard.national_motto_top
    table.cell(1, 0).text = standard.national_motto_sub
    raw = _save(doc)

    fixed = fix_docx_bytes(raw, standard)
    after = Document(BytesIO(fixed))

    assert [paragraph.text for paragraph in after.paragraphs].count(standard.national_motto_top) == 0
    assert [paragraph.text for paragraph in after.paragraphs].count(standard.national_motto_sub) == 0
    assert after.tables[0].cell(0, 0).text == standard.national_motto_top
    assert after.tables[0].cell(1, 0).text == standard.national_motto_sub


def test_other_rules_do_not_insert_header_lines():
    """Breaks if a line-spacing fix also invents quốc hiệu."""
    standard = get_standard("nd30_2020")
    raw = _body_doc(_BODY)

    after = _texts(fix_docx_bytes(raw, standard, {"line_spacing"}))

    assert after == [_BODY]


def test_tt68_fix_uses_the_pack_sentences_and_skips_a_place_date():
    """Breaks if Thông tư 68 inserts a different sentence or a guessed place-date line."""
    standard = get_standard("bqp_tt68_2023")
    raw = _body_doc(_BODY)

    result = analyze_docx_bytes(raw, "thieu-tt68.docx", standard)
    assert _missing(result, "national_name")[0].expected_value == TT68_RULES.national_name.text
    assert _missing(result, "national_motto")[0].expected_value == TT68_RULES.national_motto.text
    assert _missing(result, "place_and_date") == []
    assert _missing(result, "document_symbol") == []

    after = _texts(fix_docx_bytes(raw, standard))
    assert after[:2] == [TT68_RULES.national_name.text, TT68_RULES.national_motto.text]
    assert after[-1] == _BODY
    assert not any("ngày" in line and "tháng" in line for line in after)


def test_place_date_pattern_is_inserted_only_when_the_pack_defines_it():
    """Breaks if a defined pattern is skipped, or a place name is guessed instead."""
    standard = get_standard("nd30_2020")
    pattern = "địa danh, ngày 01 tháng 01 năm 2020"
    patterned = replace(standard, place_and_date_pattern=pattern)
    raw = _body_doc(standard.national_motto_top, standard.national_motto_sub, _BODY)

    missing = analyze_docx_bytes(raw, "thieu-ngay.docx", patterned)
    place = _missing(missing, "place_and_date")
    assert len(place) == 1
    assert place[0].auto_fixable is True
    assert place[0].expected_value == pattern

    after = _texts(fix_docx_bytes(raw, patterned))
    assert after == [
        standard.national_motto_top,
        standard.national_motto_sub,
        pattern,
        _BODY,
    ]
    assert not any("Hà Nội" in line for line in after)

    present = _body_doc(
        standard.national_motto_top,
        standard.national_motto_sub,
        "Hà Nội, ngày 05 tháng 01 năm 2020",
        _BODY,
    )
    kept = _texts(fix_docx_bytes(present, patterned))
    assert pattern not in kept
    assert kept.count("Hà Nội, ngày 05 tháng 01 năm 2020") == 1


def test_normalize_inserts_the_same_pack_phrases_without_a_second_copy():
    """Breaks if chuẩn hóa leaves the lines out, or copies them when they already exist."""
    standard = get_standard("nd30_2020")
    client = TestClient(app)

    def post(data: bytes) -> list[str]:
        response = client.post(
            "/api/normalize",
            files={"file": ("mau.docx", data, _DOCX)},
            data={"standard_id": standard.id, "rebuild_header": "false"},
        )
        assert response.status_code == 200
        body = response.json()
        saved = Document(BytesIO(base64.b64decode(body["docx_base64"])))
        return [paragraph.text for paragraph in saved.paragraphs]

    inserted = post(_body_doc(_BODY))
    assert inserted[:2] == [standard.national_motto_top, standard.national_motto_sub]
    assert inserted[-1] == _BODY
    assert not any(line.startswith("Số:") or "BỘ" in line for line in inserted)

    already = post(_body_doc(standard.national_motto_top, standard.national_motto_sub, _BODY))
    assert already.count(standard.national_motto_top) == 1
    assert already.count(standard.national_motto_sub) == 1
