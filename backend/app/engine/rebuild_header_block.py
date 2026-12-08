"""Rebuild a confident national-header block on an in-memory document.

The block is replaced only at tool score 1.0. A symbol line or a place-and-date
line inside the range keeps the original paragraphs; those lines are still
reported on ``extracted``. Scores and the scan window are tool settings.
"""

from __future__ import annotations

from dataclasses import dataclass

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from app.engine.format_config import FormatConfig
from app.engine.format_report import AppliedChange, ExtractedHeader
from app.engine.roles import DATE_PATTERN, ParagraphRole, classify_paragraphs, component_ids_in_text
from app.standards import get_standard

_KEEP_WARNING = "Giữ nguyên khối quốc hiệu."

# Tool scores, not legal measurements. Only 1.0 replaces the header block.
_SCORE_REBUILD = 1.0
_SCORE_BLOCKED = 0.4
_SCORE_MISSING = 0.0


@dataclass
class HeaderRebuild:
    confidence: float
    rebuilt: bool
    changes: list[AppliedChange]
    extracted: ExtractedHeader
    warning: str | None


def rebuild_header_block(doc, config: FormatConfig) -> HeaderRebuild:
    """Return a rebuild result. Below the threshold, the document is unchanged."""
    standard = get_standard(config.standard_id)
    roles = classify_paragraphs(doc, standard)
    limit = min(config.header_scan_paragraphs, len(doc.paragraphs))
    window = list(range(limit))
    table_paragraphs = _first_table_paragraphs(doc)

    top_indexes = [index for index in window if _matches(doc.paragraphs[index].text, config.motto_top)]
    sub_indexes = [index for index in window if _matches(doc.paragraphs[index].text, config.motto_sub)]
    top_in_table = any(_matches(paragraph.text, config.motto_top) for paragraph in table_paragraphs)
    sub_in_table = any(_matches(paragraph.text, config.motto_sub) for paragraph in table_paragraphs)

    extracted = _extract_symbol_and_date(doc, standard, window, table_paragraphs)
    if not (top_indexes or top_in_table) or not (sub_indexes or sub_in_table):
        return _kept(extracted, _SCORE_MISSING)

    if top_indexes and sub_indexes:
        return _rebuild_paragraph_range(
            doc, config, standard, roles, top_indexes, sub_indexes, extracted
        )
    if top_in_table and sub_in_table and not top_indexes and not sub_indexes:
        return _rebuild_from_table(doc, config, standard, table_paragraphs, extracted)
    return _kept(extracted, _SCORE_BLOCKED)


def _rebuild_paragraph_range(doc, config, standard, roles, top_indexes, sub_indexes, extracted):
    first = min(min(top_indexes), min(sub_indexes))
    last = max(max(top_indexes), max(sub_indexes))
    start = first
    for index in range(first - 1, -1, -1):
        if doc.paragraphs[index].text.strip():
            start = index
    paragraphs = [doc.paragraphs[index] for index in range(start, last + 1)]
    skip_ids = {
        id(doc.paragraphs[index]._p)
        for index in range(start, last + 1)
        if index < len(roles) and roles[index] == ParagraphRole.BODY
    }
    _fill_agencies(extracted, paragraphs, config, standard, skip_ids)
    if _range_blocked(doc, roles, standard, start, last) or _agency_pair(paragraphs, config, standard, skip_ids) is None:
        return _kept(extracted, _SCORE_BLOCKED)

    plain, bold = _agency_pair(paragraphs, config, standard, skip_ids)
    _replace_paragraphs(doc, paragraphs, config, plain, bold)
    return HeaderRebuild(
        confidence=_SCORE_REBUILD,
        rebuilt=True,
        changes=[AppliedChange(kind="header_block", paragraph_index=start, detail="header_rebuilt")],
        extracted=extracted,
        warning=None,
    )


def _rebuild_from_table(doc, config, standard, table_paragraphs, extracted):
    _fill_agencies(extracted, table_paragraphs, config, standard, set())
    blocked = any(
        _is_symbol(paragraph.text, standard) or _is_date_line(paragraph.text) or _has_image(paragraph)
        for paragraph in table_paragraphs
    )
    pair = _agency_pair(table_paragraphs, config, standard, set())
    if blocked or pair is None:
        return _kept(extracted, _SCORE_BLOCKED)
    plain, bold = pair
    new_table = _build_table(doc, config, plain, bold)
    old = doc.tables[0]._tbl
    old.addprevious(new_table._tbl)
    parent = old.getparent()
    if parent is not None:
        parent.remove(old)
    return HeaderRebuild(
        confidence=_SCORE_REBUILD,
        rebuilt=True,
        changes=[AppliedChange(kind="header_block", paragraph_index=0, detail="header_rebuilt")],
        extracted=extracted,
        warning=None,
    )


def _kept(extracted: ExtractedHeader, score: float) -> HeaderRebuild:
    return HeaderRebuild(
        confidence=score,
        rebuilt=False,
        changes=[],
        extracted=extracted,
        warning=_KEEP_WARNING,
    )


def _extract_symbol_and_date(doc, standard, window, table_paragraphs) -> ExtractedHeader:
    extracted = ExtractedHeader()
    candidates = [doc.paragraphs[index] for index in window]
    candidates.extend(table_paragraphs)
    for paragraph in candidates:
        text = paragraph.text.strip()
        if not text:
            continue
        if extracted.symbol is None and _is_symbol(text, standard):
            extracted.symbol = text
        if extracted.place_and_date is None and _is_date_line(paragraph.text):
            extracted.place_and_date = text
    return extracted


def _fill_agencies(extracted, paragraphs, config, standard, skip_ids) -> None:
    pair = _agency_pair(paragraphs, config, standard, skip_ids)
    if pair is None:
        return
    plain, bold = pair
    extracted.supervising_agency = plain.text.strip()
    extracted.unit_name = bold.text.strip()


def _agency_pair(paragraphs, config, standard, skip_ids):
    plain = []
    bold = []
    for paragraph in paragraphs:
        if id(paragraph._p) in skip_ids or not paragraph.text.strip():
            continue
        if _matches(paragraph.text, config.motto_top) or _matches(paragraph.text, config.motto_sub):
            continue
        if _is_symbol(paragraph.text, standard) or _is_date_line(paragraph.text):
            continue
        if _is_bold(paragraph):
            bold.append(paragraph)
        else:
            plain.append(paragraph)
    if len(plain) == 1 and len(bold) == 1:
        return plain[0], bold[0]
    return None


def _range_blocked(doc, roles, standard, start: int, last: int) -> bool:
    for index in range(start, last + 1):
        paragraph = doc.paragraphs[index]
        if index < len(roles) and roles[index] == ParagraphRole.BODY:
            return True
        if _is_symbol(paragraph.text, standard) or _is_date_line(paragraph.text) or _has_image(paragraph):
            return True
    return False


def _replace_paragraphs(doc, paragraphs, config, plain, bold) -> None:
    table = _build_table(doc, config, plain, bold)
    paragraphs[0]._element.addprevious(table._tbl)
    for paragraph in paragraphs:
        element = paragraph._element
        parent = element.getparent()
        if parent is not None:
            parent.remove(element)


def _build_table(doc, config: FormatConfig, plain, bold):
    table = doc.add_table(rows=1, cols=2)
    _nil_borders(table)
    _write_line(
        table.cell(0, 0).paragraphs[0],
        plain.text.strip(),
        font_name=config.font_name,
        size_pt=config.supervising_pt,
        source_size=_source_size(plain),
        bold=False,
        underline=False,
    )
    _write_line(
        table.cell(0, 0).add_paragraph(),
        bold.text.strip().upper(),
        font_name=config.font_name,
        size_pt=config.unit_pt,
        source_size=_source_size(bold),
        bold=True,
        underline=True,
    )
    _write_line(
        table.cell(0, 1).paragraphs[0],
        config.motto_top,
        font_name=config.font_name,
        size_pt=config.national_name_pt,
        source_size=None,
        bold=True,
        underline=False,
    )
    _write_line(
        table.cell(0, 1).add_paragraph(),
        config.motto_sub,
        font_name=config.font_name,
        size_pt=config.national_motto_pt,
        source_size=None,
        bold=True,
        underline=True,
    )
    return table


def _write_line(paragraph, text: str, *, font_name: str, size_pt: float | None, source_size, bold: bool, underline: bool) -> None:
    paragraph.text = text
    run = paragraph.runs[0]
    run.bold = bold
    run.font.name = font_name
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attribute in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        r_fonts.set(qn(attribute), font_name)
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    elif source_size is not None:
        run.font.size = source_size
    if underline:
        _bottom_rule(paragraph)


def _nil_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    style = tbl_pr.find(qn("w:tblStyle"))
    if style is not None:
        tbl_pr.remove(style)
    existing = tbl_pr.find(qn("w:tblBorders"))
    if existing is not None:
        tbl_pr.remove(existing)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        element.set(qn("w:sz"), "0")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "auto")
        borders.append(element)
    tbl_pr.append(borders)


def _bottom_rule(paragraph) -> None:
    """Paragraph bottom border, not a character underline.

    ``sz`` is a stroke weight so the rule is visible. It is not the TT68
    underline ratio: that pack stores a range and has no single target.
    """
    p_pr = paragraph._p.get_or_add_pPr()
    existing = p_pr.find(qn("w:pBdr"))
    if existing is not None:
        p_pr.remove(existing)
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "auto")
    border.append(bottom)
    p_pr.append(border)


def _source_size(paragraph):
    for run in paragraph.runs:
        if run.font.size is not None:
            return run.font.size
    return None


def _first_table_paragraphs(doc):
    if not doc.tables:
        return []
    seen: set[int] = set()
    found = []
    for row in doc.tables[0].rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                key = id(paragraph._p)
                if key in seen:
                    continue
                seen.add(key)
                found.append(paragraph)
    return found


def _is_bold(paragraph) -> bool:
    runs = [run for run in paragraph.runs if run.text.strip()]
    return bool(runs) and all(bool(run.bold) for run in runs)


def _is_symbol(text: str, standard) -> bool:
    return "document_symbol" in component_ids_in_text(text, standard)


def _is_date_line(text: str) -> bool:
    match = DATE_PATTERN.search(text)
    if match is None:
        return False
    tail = text[match.end() :].strip(" \t.,;")
    return tail == ""


def _has_image(paragraph) -> bool:
    return bool(paragraph._p.xpath(".//w:drawing | .//w:pict"))


def _fold(text: str) -> str:
    folded = " ".join(text.split())
    folded = folded.replace("–", "-").replace("—", "-")
    return folded.casefold()


def _matches(text: str, phrase: str) -> bool:
    if not text.strip() or not phrase.strip():
        return False
    return _fold(phrase) in _fold(text)
