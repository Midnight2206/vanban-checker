from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from app.engine.analyzer import (
    DATE_PATTERN,
    MULTI_SPACE_PATTERN,
    SPACE_BEFORE_PUNCT_PATTERN,
)
from app.engine.roles import ParagraphRole, classify_paragraphs, component_format, set_paragraph_alignment
from app.standards.base import DocumentStandard

ALL_FIXABLE_RULES = {
    "page_size",
    "margin_top",
    "margin_bottom",
    "margin_left",
    "margin_right",
    "font_name",
    "font_size",
    "body_alignment",
    "space_after",
    "first_line_indent",
    "line_spacing",
    "date_format",
    "extra_whitespace",
    "national_motto",
    "component_size",
    "component_alignment",
    "component_style",
}


def _set_run_font(run, font_name: str) -> None:
    run.font.name = font_name
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        from docx.oxml import OxmlElement

        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:ascii"), font_name)
    r_fonts.set(qn("w:hAnsi"), font_name)
    r_fonts.set(qn("w:cs"), font_name)


def _fix_date_text(text: str) -> str:
    def repl(match):
        day_val = int(match.group(2))
        month_val = int(match.group(4))
        day_str = f"{day_val:02d}" if day_val < 10 else match.group(2)
        month_str = f"{month_val:02d}" if month_val in (1, 2) else match.group(4)
        return f"{match.group(1)} {day_str} {match.group(3)} {month_str} {match.group(5)} {match.group(6)}"

    return DATE_PATTERN.sub(repl, text)


def _fix_whitespace_text(text: str) -> str:
    cleaned = MULTI_SPACE_PATTERN.sub(" ", text)
    cleaned = SPACE_BEFORE_PUNCT_PATTERN.sub(r"\1", cleaned)
    return cleaned


def fix_docx_bytes(
    data: bytes,
    standard: DocumentStandard,
    selected_rules: set[str] | None = None,
) -> bytes:
    rules = ALL_FIXABLE_RULES if not selected_rules else (selected_rules & ALL_FIXABLE_RULES)
    doc = Document(BytesIO(data))

    # 1. Page layout
    for section in doc.sections:
        if "page_size" in rules:
            section.page_width = Mm(standard.page_width_mm)
            section.page_height = Mm(standard.page_height_mm)
        if "margin_top" in rules:
            section.top_margin = Mm(standard.margins.top_mm_default)
        if "margin_bottom" in rules:
            section.bottom_margin = Mm(standard.margins.bottom_mm_default)
        if "margin_left" in rules:
            section.left_margin = Mm(standard.margins.left_mm_default)
        if "margin_right" in rules:
            section.right_margin = Mm(standard.margins.right_mm_default)

    # 2. Normal style font default
    if "font_name" in rules and "Normal" in doc.styles:
        doc.styles["Normal"].font.name = standard.font_name

    # 3. Paragraphs
    roles = classify_paragraphs(doc, standard)
    for para, role in zip(doc.paragraphs, roles):
        stripped = para.text.strip()
        if not stripped:
            continue

        is_body = role == ParagraphRole.BODY

        if "national_motto" in rules:
            upper_norm = " ".join(stripped.split()).upper()
            if any(marker.upper() in upper_norm for marker in standard.national_name_markers):
                para.text = standard.national_motto_top
            elif standard.national_motto_markers and all(
                marker.lower() in stripped.lower() for marker in standard.national_motto_markers
            ):
                para.text = standard.national_motto_sub

        fmt = component_format(standard, role)
        for run in para.runs:
            if not run.text:
                continue
            if "date_format" in rules:
                run.text = _fix_date_text(run.text)
            if "extra_whitespace" in rules:
                run.text = _fix_whitespace_text(run.text)
            if "font_name" in rules:
                _set_run_font(run, standard.font_name)
            if "font_size" in rules and is_body:
                run.font.size = Pt(standard.body_size_pt_default)
            if fmt is not None and "component_size" in rules:
                run.font.size = Pt(fmt.size_pt_default)
            if fmt is not None and "component_style" in rules:
                if fmt.bold is not None:
                    run.bold = fmt.bold
                if fmt.italic is not None:
                    run.italic = fmt.italic

        if fmt is not None and "component_alignment" in rules and fmt.alignment:
            set_paragraph_alignment(para, fmt.alignment)

        if is_body:
            pf = para.paragraph_format
            if "body_alignment" in rules:
                pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if "space_after" in rules:
                pf.space_after = Pt(standard.space_after_pt_default)
            if "first_line_indent" in rules:
                pf.first_line_indent = Mm(standard.first_line_indent_mm_default)
            if "line_spacing" in rules:
                pf.line_spacing = standard.line_spacing_default

    out = BytesIO()
    doc.save(out)
    return out.getvalue()
