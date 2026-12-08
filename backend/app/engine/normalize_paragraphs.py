"""Normalize body paragraphs on a document already opened in memory.

Leading tabs and spaces on body text become the pack's first-line indent.
Headings lose that indent only. Run size, style, and spacing stay as they are.
"""

from __future__ import annotations

from docx.shared import Mm

from app.engine.format_config import FormatConfig
from app.engine.format_report import AppliedChange
from app.engine.roles import ParagraphRole, classify_paragraphs
from app.standards import get_standard

_LEADING = " \t"


def plain_paragraphs(text: str) -> list[str]:
    """Split plain text on newline boundaries. A CRLF pair is one boundary."""
    if text == "":
        return []
    return text.splitlines()


def is_heading(paragraph, config: FormatConfig) -> bool:
    """True when the paragraph or its style has an outline level, or the tool regex matches."""
    if _has_outline_level(paragraph):
        return True
    return config.heading_regex.search(paragraph.text.strip()) is not None


def normalize_paragraphs(doc, config: FormatConfig) -> list[AppliedChange]:
    """Indent body paragraphs and clear heading indents. Returns the changes made."""
    standard = get_standard(config.standard_id)
    roles = classify_paragraphs(doc, standard)
    changes: list[AppliedChange] = []
    for index, paragraph in enumerate(doc.paragraphs):
        if _has_mid_line_tab(paragraph):
            changes.append(AppliedChange(kind="tab_kept", paragraph_index=index, detail="tab_kept"))
        if is_heading(paragraph, config):
            # (e) No heading style, spacing, or size. Only the first-line indent goes.
            paragraph.paragraph_format.first_line_indent = Mm(0)
            paragraph.paragraph_format.left_indent = Mm(0)
            changes.append(AppliedChange(kind="heading", paragraph_index=index, detail="first_line_indent"))
            continue
        if index >= len(roles) or roles[index] != ParagraphRole.BODY or _has_numbering(paragraph):
            continue
        removed = _strip_leading_indent(paragraph)
        paragraph.paragraph_format.first_line_indent = Mm(config.indent_mm)
        paragraph.paragraph_format.left_indent = Mm(0)
        if removed:
            changes.append(
                AppliedChange(kind="indent", paragraph_index=index, detail="leading_tab_removed")
            )
        changes.append(AppliedChange(kind="indent", paragraph_index=index, detail="first_line_indent"))
    return changes


def _has_outline_level(paragraph) -> bool:
    if paragraph._p.xpath("./w:pPr/w:outlineLvl"):
        return True
    style = paragraph.style
    element = getattr(style, "element", None)
    if element is None:
        return False
    return bool(element.xpath("./w:pPr/w:outlineLvl"))


def _has_numbering(paragraph) -> bool:
    return bool(paragraph._p.xpath("./w:pPr/w:numPr"))


def _has_mid_line_tab(paragraph) -> bool:
    text = paragraph.text
    index = 0
    while index < len(text) and text[index] in _LEADING:
        index += 1
    return "\t" in text[index:]


def _strip_leading_indent(paragraph) -> bool:
    """Drop spaces and tabs before the first visible character. Leave later tabs."""
    removed = False
    for run in paragraph.runs:
        text = run.text
        if text == "":
            continue
        index = 0
        while index < len(text) and text[index] in _LEADING:
            index += 1
        if index == 0:
            return removed
        removed = True
        run.text = "" if index == len(text) else text[index:]
        if index < len(text):
            return True
    return removed
