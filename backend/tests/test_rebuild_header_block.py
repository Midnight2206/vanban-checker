from __future__ import annotations

import pytest
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

from app.engine.format_config import load_format_config
from app.engine.rebuild_header_block import rebuild_header_block
from app.standards import get_standard

_SUPERVISING = "BỘ NỘI VỤ"
_UNIT = "CỤC KẾ HOẠCH"
_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng tiến độ được giao cho đơn vị."
_KEEP = "Giữ nguyên khối quốc hiệu."


def _config(standard_id: str = "nd30_2020"):
    return load_format_config(get_standard(standard_id), rebuild_header=True)


def _add(doc, text: str, *, bold: bool | None = None, size_pt: float | None = None):
    paragraph = doc.add_paragraph(text)
    run = paragraph.runs[0]
    if bold is not None:
        run.bold = bold
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    return paragraph


def _four_lines(doc, config, *, motto: str | None = None, extra: str | None = None, supervising_size: float | None = None, unit_size: float | None = None):
    _add(doc, _SUPERVISING, bold=False, size_pt=supervising_size)
    _add(doc, _UNIT, bold=True, size_pt=unit_size)
    if extra is not None:
        _add(doc, extra, bold=False)
    _add(doc, config.motto_top, bold=True)
    _add(doc, motto if motto is not None else config.motto_sub, bold=True)


def _border_values(table) -> dict[str, str | None]:
    borders = table._tbl.xpath("./w:tblPr/w:tblBorders/*")
    return {element.tag.split("}")[-1]: element.get(qn("w:val")) for element in borders}


def _has_bottom_rule(paragraph) -> bool:
    return bool(paragraph._p.xpath("./w:pPr/w:pBdr/w:bottom"))


def test_malformed_block_is_kept():
    config = _config()
    doc = Document()
    _add(doc, config.motto_top, bold=True)
    _add(doc, _BODY)
    _add(doc, config.motto_sub, bold=True)
    before = [paragraph.text for paragraph in doc.paragraphs]

    result = rebuild_header_block(doc, config)

    assert [paragraph.text for paragraph in doc.paragraphs] == before
    assert len(doc.tables) == 0
    assert result.rebuilt is False
    assert result.confidence < config.confidence_threshold
    assert result.warning == _KEEP


def test_document_without_quoc_hieu_gains_no_table():
    config = _config()
    doc = Document()
    _add(doc, "Kính gửi các cơ quan liên quan.")
    _add(doc, _BODY)
    paragraphs_before = len(doc.paragraphs)
    tables_before = len(doc.tables)

    result = rebuild_header_block(doc, config)

    assert len(doc.paragraphs) == paragraphs_before
    assert len(doc.tables) == tables_before
    assert result.rebuilt is False
    assert result.confidence == 0
    assert result.warning == _KEEP


@pytest.mark.parametrize(
    "extra",
    ["Số: 12/VB-BNV", "Hà Nội, ngày 7 tháng 12 năm 2026"],
)
def test_symbol_or_date_inside_block_blocks_rebuild(extra: str):
    config = _config()
    doc = Document()
    _four_lines(doc, config, extra=extra)
    before = [paragraph.text for paragraph in doc.paragraphs]

    result = rebuild_header_block(doc, config)

    assert result.rebuilt is False
    assert result.confidence < config.confidence_threshold
    assert before == [paragraph.text for paragraph in doc.paragraphs]
    assert extra in before
    assert result.warning == _KEEP
    if extra.startswith("Số:"):
        assert result.extracted.symbol == extra
        assert result.extracted.place_and_date is None
    else:
        assert result.extracted.place_and_date == extra
        assert result.extracted.symbol is None
    assert result.extracted.supervising_agency == _SUPERVISING
    assert result.extracted.unit_name == _UNIT


def test_four_line_block_becomes_borderless_table():
    config = _config()
    doc = Document()
    _four_lines(doc, config, unit_size=13)

    result = rebuild_header_block(doc, config)

    assert result.rebuilt is True
    assert result.confidence == 1
    assert result.warning is None
    assert any(change.kind == "header_block" and change.detail == "header_rebuilt" for change in result.changes)
    assert len(doc.tables) == 1
    table = doc.tables[0]
    assert len(table.columns) == 2
    assert _border_values(table) == {
        "top": "nil",
        "left": "nil",
        "bottom": "nil",
        "right": "nil",
        "insideH": "nil",
        "insideV": "nil",
    }
    assert table._tbl.xpath(".//w:u") == []
    left = table.cell(0, 0).paragraphs
    right = table.cell(0, 1).paragraphs
    assert [paragraph.text for paragraph in left] == [_SUPERVISING, _UNIT.upper()]
    assert [paragraph.text for paragraph in right] == [config.motto_top, config.motto_sub]
    assert left[0].runs[0].bold is False
    assert left[1].runs[0].bold is True
    assert right[0].runs[0].bold is True
    assert right[1].runs[0].bold is True
    assert right[0].runs[0].font.size.pt == pytest.approx(config.national_name_pt)
    assert right[0].runs[0].font.name == config.font_name
    assert not _has_bottom_rule(left[0])
    assert not _has_bottom_rule(left[1])
    assert not _has_bottom_rule(right[0])
    assert not _has_bottom_rule(right[1])
    assert left[1]._p.xpath(".//w:u") == []
    assert right[1]._p.xpath(".//w:u") == []
    assert left[0]._p.xpath(".//w:drawing") == []
    assert right[0]._p.xpath(".//w:drawing") == []
    assert left[1]._p.xpath(".//w:drawing") != []
    assert right[1]._p.xpath(".//w:drawing") != []
    assert result.extracted.supervising_agency == _SUPERVISING
    assert result.extracted.unit_name == _UNIT


@pytest.mark.parametrize("dash", ["–", "—"])
def test_fuzzy_dashes_match(dash: str):
    config = _config()
    doc = Document()
    motto = f"Độc lập {dash} Tự do {dash} Hạnh phúc"
    _four_lines(doc, config, motto=motto)

    result = rebuild_header_block(doc, config)

    assert result.rebuilt is True
    right = doc.tables[0].cell(0, 1).paragraphs
    assert right[1].text == config.motto_sub


def test_tt68_unit_size_comes_from_rules():
    config = _config("bqp_tt68_2023")
    doc = Document()
    _four_lines(doc, config, unit_size=11, supervising_size=11)

    result = rebuild_header_block(doc, config)

    assert result.rebuilt is True
    unit = doc.tables[0].cell(0, 0).paragraphs[1]
    assert unit.runs[0].font.size.pt == pytest.approx(config.unit_pt)


def test_nd30_agency_size_unchanged():
    config = _config()
    doc = Document()
    _four_lines(doc, config, supervising_size=11, unit_size=11)

    rebuild_header_block(doc, config)

    supervising = doc.tables[0].cell(0, 0).paragraphs[0]
    assert supervising.runs[0].font.size.pt == pytest.approx(11)
