from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from app.engine.analyzer import (
    DATE_PATTERN,
    MULTI_SPACE_PATTERN,
    SPACE_BEFORE_PUNCT_PATTERN,
    _is_page_instruction,
    _page_story,
    _xml_local,
    paragraph_page_fields,
)
from app.engine.insert_header_lines import insert_missing_header_lines
from app.engine.normalize_paragraphs import strip_leading_indent
from app.engine.pagination import read_pagination
from app.engine.roles import ParagraphRole, classify_paragraphs, component_format, set_paragraph_alignment
from app.standards.base import DocumentStandard, PageNumberRule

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
    "national_name",
    "national_motto",
    "place_and_date",
    "component_size",
    "component_alignment",
    "component_style",
    "page_number",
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


_PAGE_ALIGNMENT = {
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


def _strip_page_fields(paragraph) -> None:
    """Remove PAGE fields only. Other runs, including footer wording, stay."""
    parent = paragraph._p
    for node in list(parent.findall(qn("w:fldSimple"))):
        if _is_page_instruction(node.get(qn("w:instr")) or ""):
            parent.remove(node)

    in_field = False
    is_page = False
    parts: list[str] = []
    group: list = []
    for child in list(parent):
        if _xml_local(child.tag) != "r":
            continue
        fld = child.find(qn("w:fldChar"))
        kind = fld.get(qn("w:fldCharType")) if fld is not None else None
        if kind == "begin" and not in_field:
            in_field = True
            is_page = False
            parts = []
            group = [child]
            continue
        if not in_field:
            continue
        group.append(child)
        instr = child.find(qn("w:instrText"))
        if instr is not None and instr.text:
            parts.append(instr.text)
            if _is_page_instruction("".join(parts)):
                is_page = True
        if kind == "end":
            if is_page:
                for node in group:
                    parent.remove(node)
            in_field = False
            group = []


def _strip_story(story) -> None:
    for paragraph in story.paragraphs:
        _strip_page_fields(paragraph)


def _format_page_run(run, standard: DocumentStandard, rule: PageNumberRule) -> None:
    _set_run_font(run, standard.font_name)
    run.font.size = Pt(rule.size_pt_default)
    if rule.bold is not None:
        run.bold = rule.bold
    if rule.italic is not None:
        run.italic = rule.italic


def _insert_page_field(paragraph, standard: DocumentStandard, rule: PageNumberRule) -> None:
    def add_char(kind: str) -> None:
        run = paragraph.add_run()
        _format_page_run(run, standard, rule)
        node = OxmlElement("w:fldChar")
        node.set(qn("w:fldCharType"), kind)
        run._r.append(node)

    add_char("begin")
    run = paragraph.add_run()
    _format_page_run(run, standard, rule)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run._r.append(instr)
    add_char("separate")
    add_char("end")


def _format_fld_simple(paragraph, standard: DocumentStandard, rule: PageNumberRule) -> None:
    half = str(int(round(rule.size_pt_default * 2)))
    for node in paragraph._p.findall(qn("w:fldSimple")):
        if not _is_page_instruction(node.get(qn("w:instr")) or ""):
            continue
        for r_element in node.findall(qn("w:r")):
            r_pr = r_element.find(qn("w:rPr"))
            if r_pr is None:
                r_pr = OxmlElement("w:rPr")
                r_element.insert(0, r_pr)
            fonts = r_pr.find(qn("w:rFonts"))
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                r_pr.insert(0, fonts)
            fonts.set(qn("w:ascii"), standard.font_name)
            fonts.set(qn("w:hAnsi"), standard.font_name)
            fonts.set(qn("w:cs"), standard.font_name)
            sz = r_pr.find(qn("w:sz"))
            if sz is None:
                sz = OxmlElement("w:sz")
                r_pr.append(sz)
            sz.set(qn("w:val"), half)
            for tag, enabled in (("w:b", rule.bold), ("w:i", rule.italic)):
                if enabled is None:
                    continue
                element = r_pr.find(qn(tag))
                if element is None:
                    element = OxmlElement(tag)
                    r_pr.append(element)
                element.set(qn("w:val"), "1" if enabled else "0")


def _ensure_page_field(story, standard: DocumentStandard, rule: PageNumberRule) -> None:
    if story.is_linked_to_previous and paragraph_page_fields_anywhere(story):
        return
    if story.is_linked_to_previous:
        story.is_linked_to_previous = False
    target = None
    for paragraph in story.paragraphs:
        if paragraph_page_fields(paragraph):
            target = paragraph
            break
    if target is None:
        target = next((paragraph for paragraph in story.paragraphs if not paragraph.text.strip()), None)
        if target is None:
            target = story.add_paragraph()
        _insert_page_field(target, standard, rule)
    target.alignment = _PAGE_ALIGNMENT.get(rule.alignment, WD_ALIGN_PARAGRAPH.CENTER)
    for run in target.runs:
        _format_page_run(run, standard, rule)
    _format_fld_simple(target, standard, rule)


def paragraph_page_fields_anywhere(story) -> bool:
    return any(paragraph_page_fields(paragraph) for paragraph in story.paragraphs)


def _set_start_number(section, start: int) -> None:
    sect_pr = section._sectPr
    pg = sect_pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sect_pr.append(pg)
    pg.set(qn("w:start"), str(start))


def _fix_page_numbers(doc: Document, standard: DocumentStandard) -> None:
    rule = standard.page_number
    if rule is None:
        return
    pages, _, _ = read_pagination(doc)
    if len(pages) < rule.show_from_page:
        return
    other = "footer" if rule.position == "header" else "header"
    for section_index, section in enumerate(doc.sections, start=1):
        if section_index == 1 and rule.show_from_page > 1:
            section.different_first_page_header_footer = True
            _strip_story(_page_story(section, rule.position, first=True))
            _strip_story(_page_story(section, other, first=True))
            _set_start_number(section, rule.start_number)
        _strip_story(_page_story(section, other, first=False))
        _ensure_page_field(_page_story(section, rule.position, first=False), standard, rule)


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

    # 3. Header lines the check reports missing, then the paragraphs already there.
    if rules & {"national_name", "national_motto", "place_and_date"}:
        insert_missing_header_lines(doc, standard, rules)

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
                # A leading tab is already an indent. Drop it, then set the pack indent once.
                strip_leading_indent(para)
                pf.first_line_indent = Mm(standard.first_line_indent_mm_default)
            if "line_spacing" in rules:
                pf.line_spacing = standard.line_spacing_default

    if "page_number" in rules:
        _fix_page_numbers(doc, standard)

    out = BytesIO()
    doc.save(out)
    return out.getvalue()
