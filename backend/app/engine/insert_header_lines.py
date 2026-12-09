"""Insert header lines the check reports missing, using only pack sentences.

Quốc hiệu and tiêu ngữ come from the selected pack. A place-and-date line is
inserted only when that pack stores a pattern. Agency names, abbreviations,
and supervising-agency lines are not guessed. An existing line is not copied.
"""

from __future__ import annotations

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from app.engine.format_report import AppliedChange
from app.engine.roles import (
    ParagraphRole,
    classify_paragraphs,
    component_format,
    component_ids_in_text,
    is_place_and_date_line,
    set_paragraph_alignment,
)
from app.standards.base import DocumentStandard

_ORDER = (
    ParagraphRole.NATIONAL_NAME.value,
    ParagraphRole.NATIONAL_MOTTO.value,
    ParagraphRole.PLACE_AND_DATE.value,
)


def header_phrases(standard: DocumentStandard) -> dict[str, str]:
    """Fixed sentences this pack allows the fixer to insert. Order is the header order."""
    phrases: dict[str, str] = {}
    if standard.national_motto_top.strip():
        phrases[ParagraphRole.NATIONAL_NAME.value] = standard.national_motto_top
    if standard.national_motto_sub.strip():
        phrases[ParagraphRole.NATIONAL_MOTTO.value] = standard.national_motto_sub
    pattern = standard.place_and_date_pattern
    if pattern and pattern.strip():
        phrases[ParagraphRole.PLACE_AND_DATE.value] = pattern
    return phrases


def present_header_ids(doc, standard: DocumentStandard) -> set[str] | None:
    """Component ids the check can see. None means a cell could not be read."""
    table_ids = _components_in_tables(doc, standard)
    if table_ids is None:
        return None
    roles = classify_paragraphs(doc, standard)
    present = {role.value for role in roles}
    present |= table_ids
    for paragraph in doc.paragraphs:
        if _text_has_place_and_date(paragraph.text):
            present.add(ParagraphRole.PLACE_AND_DATE.value)
    return present


def insert_missing_header_lines(
    doc,
    standard: DocumentStandard,
    selected: set[str] | None = None,
) -> list[AppliedChange]:
    """Insert missing pack sentences. Existing paragraph text is left as it is."""
    phrases = header_phrases(standard)
    if selected is not None:
        phrases = {key: value for key, value in phrases.items() if key in selected}
    if not phrases or not any(paragraph.text.strip() for paragraph in doc.paragraphs):
        return []
    present = present_header_ids(doc, standard)
    if present is None:
        return []
    missing = [component_id for component_id in _ORDER if component_id in phrases and component_id not in present]
    if not missing:
        return []

    anchors = _anchors(doc, standard)
    first = doc.paragraphs[0]._p if doc.paragraphs else None
    cursor = None
    changes: list[AppliedChange] = []
    for component_id in _ORDER:
        anchor = anchors.get(component_id)
        if anchor is not None:
            cursor = anchor
            continue
        if component_id not in missing:
            continue
        paragraph = _styled_paragraph(doc, phrases[component_id], standard, component_id)
        element = paragraph._p
        parent = element.getparent()
        if parent is not None:
            parent.remove(element)
        if cursor is not None:
            cursor.addnext(element)
        elif first is not None:
            first.addprevious(element)
        else:
            doc.element.body.insert(0, element)
        cursor = element
        index = next(position for position, item in enumerate(doc.paragraphs) if item._p is element)
        changes.append(AppliedChange(kind="header_line", paragraph_index=index, detail=component_id))
    return changes


def _anchors(doc, standard: DocumentStandard) -> dict[str, object]:
    roles = classify_paragraphs(doc, standard)
    found: dict[str, object] = {}
    for index, role in enumerate(roles):
        if role.value in _ORDER and role.value not in found:
            found[role.value] = doc.paragraphs[index]._p
    return found


def _styled_paragraph(doc, text: str, standard: DocumentStandard, component_id: str):
    paragraph = doc.add_paragraph(text)
    run = paragraph.runs[0]
    _set_run_font(run, standard.font_name)
    fmt = component_format(standard, ParagraphRole(component_id))
    if fmt is None:
        return paragraph
    run.font.size = Pt(fmt.size_pt_default)
    if fmt.bold is not None:
        run.bold = fmt.bold
    if fmt.italic is not None:
        run.italic = fmt.italic
    if fmt.alignment:
        set_paragraph_alignment(paragraph, fmt.alignment)
    return paragraph


def _set_run_font(run, font_name: str) -> None:
    run.font.name = font_name
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attribute in ("w:ascii", "w:hAnsi", "w:cs"):
        r_fonts.set(qn(attribute), font_name)


def _components_in_tables(doc, standard: DocumentStandard) -> set[str] | None:
    """Ids found in cell text. None means a cell could not be read, so absence is unknown."""
    if not doc.tables:
        return set()
    found: set[str] = set()
    try:
        for table in doc.tables:
            _collect_table_components(table, standard, found)
    except Exception:
        return None
    return found


def _collect_table_components(table, standard: DocumentStandard, found: set[str]) -> None:
    for row in table.rows:
        for cell in row.cells:
            text = cell.text or ""
            found.update(component_ids_in_text(text, standard))
            if _text_has_place_and_date(text):
                found.add(ParagraphRole.PLACE_AND_DATE.value)
            for nested in getattr(cell, "tables", ()):
                _collect_table_components(nested, standard, found)


def _text_has_place_and_date(text: str) -> bool:
    if not text or not text.strip():
        return False
    return any(is_place_and_date_line(piece) for piece in (text, *text.splitlines()))
