from __future__ import annotations

import re
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn

from app.engine.models import AnalysisResult, AnalysisSummary, Issue
from app.engine.pagination import read_pagination
from app.engine.rule_lines import rule_line_findings
from app.engine.spelling_check import check_paragraphs
from app.engine.roles import (
    DATE_PATTERN,
    ParagraphRole,
    classify_paragraphs,
    component_format,
    component_ids_in_text,
    paragraph_alignment_token,
)
from app.standards.base import ComponentFormat, DocumentStandard, PageNumberRule

EMU_PER_MM = 36000.0
EMU_PER_PT = 12700.0

MULTI_SPACE_PATTERN = re.compile(r"[ \t]{2,}")
SPACE_BEFORE_PUNCT_PATTERN = re.compile(r"\s+([,.;:!?])")
_LEADING_INDENT = " \t"


def _pack_mm_label(mm: float) -> str:
    shown = f"{mm:.1f}".rstrip("0").rstrip(".")
    return f"{shown} mm"


def _leading_indent_chars(text: str) -> int:
    """Length of a leading tab, or of two or more spaces, before the first letter.

    One ordinary space is not a stand-in for the pack indent. A tab in that
    prefix always is. Characters after the first visible character stay put.
    """
    end = 0
    while end < len(text) and text[end] in _LEADING_INDENT:
        end += 1
    if end == 0:
        return 0
    lead = text[:end]
    if "\t" in lead or lead.count(" ") >= 2:
        return end
    return 0


_MISSING_COMPONENT = {
    "national_name": ("Thiếu quốc hiệu", "Văn bản chưa có dòng Quốc hiệu."),
    "national_motto": ("Thiếu tiêu ngữ", "Văn bản chưa có dòng Tiêu ngữ."),
    "document_symbol": ("Thiếu số, ký hiệu", "Văn bản chưa có dòng số, ký hiệu."),
    "recipients": ("Thiếu nơi nhận", "Văn bản chưa có dòng Nơi nhận."),
    "signature": ("Thiếu chữ ký", "Văn bản chưa có phần chữ ký của người có thẩm quyền."),
}

_ALIGNMENT_LABEL = {
    "center": "Canh giữa",
    "left": "Căn trái",
    "right": "Căn phải",
    "justify": "Căn đều",
}


def _pt_label(spacing) -> str:
    pt = float(spacing.pt)
    if abs(pt - round(pt)) < 0.05:
        return f"{int(round(pt))}pt"
    return f"{pt:.1f}pt"


_MULTIPLE_LINE_RULES = frozenset(
    {
        WD_LINE_SPACING.SINGLE,
        WD_LINE_SPACING.ONE_POINT_FIVE,
        WD_LINE_SPACING.DOUBLE,
        WD_LINE_SPACING.MULTIPLE,
    }
)


def _body_line_spacing(paragraph_format, standard: DocumentStandard) -> tuple[str, str] | None:
    """Return current and expected labels when body line spacing is outside the standard.

    Single, 1.5, double, and other multiples are the float already on the paragraph.
    Exact and at-least stay lengths: dividing by 12pt would invent a multiple.
    """
    rule = paragraph_format.line_spacing_rule
    spacing = paragraph_format.line_spacing
    expected = f"{standard.line_spacing_min:.1f}–{standard.line_spacing_max:.1f}"
    if rule in (WD_LINE_SPACING.EXACTLY, WD_LINE_SPACING.AT_LEAST) and spacing is not None:
        label = "Cố định" if rule == WD_LINE_SPACING.EXACTLY else "Tối thiểu"
        return f"{label} {_pt_label(spacing)}", expected
    if rule not in _MULTIPLE_LINE_RULES or not isinstance(spacing, float):
        return None
    if spacing < standard.line_spacing_min - 1e-6 or spacing > standard.line_spacing_max + 1e-6:
        shown = f"{spacing:.2f}".rstrip("0").rstrip(".")
        return shown, expected
    return None


def _emu_to_mm(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(emu / EMU_PER_MM, 1)


def _emu_to_pt(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(emu / EMU_PER_PT, 1)


def _effective_run_font(run, paragraph, doc: Document) -> str | None:
    if run.font.name:
        return run.font.name
    if paragraph.style and paragraph.style.font and paragraph.style.font.name:
        return paragraph.style.font.name
    normal = doc.styles["Normal"] if "Normal" in doc.styles else None
    if normal and normal.font and normal.font.name:
        return normal.font.name
    return None


def _effective_run_size_pt(run, paragraph, doc: Document) -> float | None:
    if run.font.size is not None:
        return round(run.font.size.pt, 1)
    if paragraph.style and paragraph.style.font and paragraph.style.font.size is not None:
        return round(paragraph.style.font.size.pt, 1)
    normal = doc.styles["Normal"] if "Normal" in doc.styles else None
    if normal and normal.font and normal.font.size is not None:
        return round(normal.font.size.pt, 1)
    return None


def _size_expected(fmt: ComponentFormat) -> str:
    if fmt.size_pt_min == fmt.size_pt_max:
        return f"{fmt.size_pt_min:.0f}pt"
    return f"{fmt.size_pt_min:.0f}–{fmt.size_pt_max:.0f}pt"


def _run_style_differs(run, fmt: ComponentFormat) -> bool:
    if fmt.bold is True and run.bold is not True:
        return True
    if fmt.bold is False and run.bold is True:
        return True
    if fmt.italic is True and run.italic is not True:
        return True
    if fmt.italic is False and run.italic is True:
        return True
    return False


def _style_expected(fmt: ComponentFormat) -> str:
    parts: list[str] = []
    if fmt.bold is True:
        parts.append("đậm")
    elif fmt.bold is False:
        parts.append("không đậm")
    if fmt.italic is True:
        parts.append("nghiêng")
    elif fmt.italic is False:
        parts.append("đứng")
    return ", ".join(parts) if parts else "Theo chuẩn"


def _check_component_format(
    add_paragraph_issue,
    para,
    role: ParagraphRole,
    standard: DocumentStandard,
    doc: Document,
    loc: str,
    preview: str,
) -> None:
    fmt = component_format(standard, role)
    if fmt is None:
        return
    label = {
        ParagraphRole.NATIONAL_NAME: "quốc hiệu",
        ParagraphRole.NATIONAL_MOTTO: "tiêu ngữ",
        ParagraphRole.DOCUMENT_SYMBOL: "số, ký hiệu",
        ParagraphRole.PLACE_AND_DATE: "địa danh và ngày ban hành",
        ParagraphRole.DOCUMENT_TITLE: "trích yếu",
        ParagraphRole.RECIPIENTS: "nơi nhận",
        ParagraphRole.SIGNATURE: "chữ ký",
    }.get(role, "thành phần")
    wrong_sizes: set[str] = set()
    style_wrong = False
    for run in para.runs:
        if not run.text.strip():
            continue
        size_pt = _effective_run_size_pt(run, para, doc)
        if size_pt is None or size_pt < fmt.size_pt_min or size_pt > fmt.size_pt_max:
            wrong_sizes.add(f"{size_pt}pt" if size_pt is not None else "Chưa đặt")
        if _run_style_differs(run, fmt):
            style_wrong = True
    if wrong_sizes:
        add_paragraph_issue(
            rule_id="component_size",
            category="component",
            severity="error",
            title=f"Cỡ chữ {label} chưa đúng",
            message=f"Đoạn \"{preview}\" có cỡ chữ ngoài chuẩn của {label}.",
            location=loc,
            current_value=", ".join(sorted(wrong_sizes)),
            expected_value=_size_expected(fmt),
            reference=fmt.reference,
        )
    if style_wrong:
        add_paragraph_issue(
            rule_id="component_style",
            category="component",
            severity="warning",
            title=f"Kiểu chữ {label} chưa đúng",
            message=f"Đoạn \"{preview}\" chưa đúng đậm hoặc nghiêng theo chuẩn của {label}.",
            location=loc,
            current_value="Khác kiểu chữ quy định",
            expected_value=_style_expected(fmt),
            reference=fmt.reference,
        )
    if fmt.alignment and paragraph_alignment_token(para) != fmt.alignment:
        add_paragraph_issue(
            rule_id="component_alignment",
            category="component",
            severity="warning",
            title=f"Căn lề {label} chưa đúng",
            message=f"Đoạn \"{preview}\" chưa căn theo chuẩn của {label}.",
            location=loc,
            current_value=_ALIGNMENT_LABEL.get(paragraph_alignment_token(para), paragraph_alignment_token(para)),
            expected_value=_ALIGNMENT_LABEL.get(fmt.alignment, fmt.alignment),
            reference=fmt.reference,
        )


def _components_in_tables(doc: Document, standard: DocumentStandard) -> set[str] | None:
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
            found.update(component_ids_in_text(cell.text or "", standard))
            for nested in getattr(cell, "tables", ()):
                _collect_table_components(nested, standard, found)


_PAGE_INSTR = re.compile(r"(?<![A-Za-z])PAGE(?![A-Za-z])")
_FORMAT_SWITCH = re.compile(r"\\\*\s*([A-Za-z]+)")
_NON_ARABIC_SWITCHES = frozenset(
    {"ROMAN", "ALPHABETIC", "ORDINAL", "ORDTEXT", "CARDTEXT", "HEX", "ARABICALPHA", "ARABICABJAD", "ARABICDASH"}
)
_PAGE_ALIGNMENT = {
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}
_PAGE_ALIGNMENT_LABEL = {
    WD_ALIGN_PARAGRAPH.CENTER: "Canh giữa",
    WD_ALIGN_PARAGRAPH.LEFT: "Căn trái",
    WD_ALIGN_PARAGRAPH.RIGHT: "Căn phải",
    WD_ALIGN_PARAGRAPH.JUSTIFY: "Căn đều",
    None: "Căn trái",
}


def _xml_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _is_page_instruction(text: str) -> bool:
    return _PAGE_INSTR.search(text or "") is not None


def _is_arabic_instruction(text: str) -> bool:
    for switch in _FORMAT_SWITCH.findall(text or ""):
        if switch.upper() in _NON_ARABIC_SWITCHES:
            return False
    return True


def _on_off(element) -> bool | None:
    if element is None:
        return None
    val = element.get(qn("w:val"))
    if val is None:
        return True
    return val not in ("0", "false", "False")


def _run_props(r_element) -> dict:
    r_pr = r_element.find(qn("w:rPr"))
    size = None
    font = None
    bold = None
    italic = None
    if r_pr is not None:
        sz = r_pr.find(qn("w:sz"))
        if sz is not None and sz.get(qn("w:val")):
            size = float(sz.get(qn("w:val"))) / 2.0
        fonts = r_pr.find(qn("w:rFonts"))
        if fonts is not None:
            font = fonts.get(qn("w:ascii")) or fonts.get(qn("w:hAnsi"))
        bold = _on_off(r_pr.find(qn("w:b")))
        italic = _on_off(r_pr.find(qn("w:i")))
    return {"size": size, "font": font, "bold": bold, "italic": italic}


def paragraph_page_fields(paragraph) -> list[tuple[str, list]]:
    """PAGE fields in one paragraph as ``(instruction, run elements)``.

    ``NUMPAGES`` and ``PAGEREF`` are not page numbers. A ``fldSimple`` and a
    complex field are both the PAGE field Word stores.
    """
    fields: list[tuple[str, list]] = []
    for node in paragraph._p.findall(qn("w:fldSimple")):
        instruction = node.get(qn("w:instr")) or ""
        if _is_page_instruction(instruction):
            fields.append((instruction, list(node.findall(qn("w:r")))))

    in_field = False
    is_page = False
    parts: list[str] = []
    group: list = []
    for child in paragraph._p:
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
                fields.append(("".join(parts), group))
            in_field = False
            group = []
    return fields


def story_page_fields(story) -> list[tuple[str, list, object]]:
    found = []
    for paragraph in story.paragraphs:
        for instruction, runs in paragraph_page_fields(paragraph):
            found.append((instruction, runs, paragraph))
    return found


def _page_story(section, position: str, *, first: bool):
    if position == "footer":
        return section.first_page_footer if first else section.footer
    return section.first_page_header if first else section.header


def _other_position(position: str) -> str:
    return "footer" if position == "header" else "header"


def _page_location(rule: PageNumberRule, section_index: int) -> str:
    place = "Đầu trang" if rule.position == "header" else "Chân trang"
    return f"{place}, phần {section_index}"


def _page_number_expected(rule: PageNumberRule) -> str:
    place = "Đầu trang" if rule.position == "header" else "Chân trang"
    align = {"center": "canh giữa", "left": "căn trái", "right": "căn phải", "justify": "căn đều"}.get(
        rule.alignment, rule.alignment
    )
    if rule.size_pt_min == rule.size_pt_max:
        size = f"{rule.size_pt_min:.0f}pt"
    else:
        size = f"{rule.size_pt_min:.0f}–{rule.size_pt_max:.0f}pt"
    style = "đứng" if rule.italic is False else ("nghiêng" if rule.italic else "kiểu chữ theo chuẩn")
    numbering = "chữ số Ả Rập" if rule.arabic else "số trang"
    return f"{place}, {align}, {size}, {style}, {numbering}, đánh từ {rule.start_number}, hiện từ trang {rule.show_from_page}"


def _pt_text(value: float) -> str:
    if abs(value - round(value)) < 0.05:
        return f"{int(round(value))}pt"
    return f"{value:.1f}pt"


def _explicit_start(section) -> int | None:
    pg = section._sectPr.find(qn("w:pgNumType"))
    if pg is None:
        return None
    raw = pg.get(qn("w:start"))
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _format_problems(story, rule: PageNumberRule, standard: DocumentStandard) -> list[str]:
    problems: list[str] = []

    def add(problem: str) -> None:
        if problem not in problems:
            problems.append(problem)

    for paragraph in story.paragraphs:
        fields = paragraph_page_fields(paragraph)
        if not fields:
            continue
        expected_align = _PAGE_ALIGNMENT.get(rule.alignment)
        if paragraph.alignment != expected_align:
            add(_PAGE_ALIGNMENT_LABEL.get(paragraph.alignment, "Căn trái"))
        for instruction, runs in fields:
            if rule.arabic and not _is_arabic_instruction(instruction):
                add("Không phải chữ số Ả Rập")
            props = [_run_props(run) for run in runs]
            sizes = [item["size"] for item in props if item["size"] is not None]
            if not sizes:
                add("Chưa đặt cỡ")
            else:
                bad = [size for size in sizes if size < rule.size_pt_min - 0.05 or size > rule.size_pt_max + 0.05]
                if bad:
                    add(", ".join(_pt_text(size) for size in bad))
            fonts = [item["font"] for item in props if item["font"]]
            if not fonts:
                add("Chưa đặt phông")
            else:
                wrong = sorted({font for font in fonts if font.lower() != standard.font_name.lower()})
                if wrong:
                    add(", ".join(wrong))
            if rule.bold is False and any(item["bold"] is True for item in props):
                add("Đậm")
            if rule.bold is True and any(item["bold"] is not True for item in props):
                add("Không đậm")
            if rule.italic is False and any(item["italic"] is True for item in props):
                add("Nghiêng")
            if rule.italic is True and any(item["italic"] is not True for item in props):
                add("Không nghiêng")
    return problems


def _check_page_numbers(add_issue, doc: Document, standard: DocumentStandard) -> None:
    rule = standard.page_number
    if rule is None:
        return

    def add(section_index: int, *, title: str, message: str, current: str) -> None:
        add_issue(
            rule_id="page_number",
            category="page_layout",
            severity="error",
            title=title,
            message=message,
            location=_page_location(rule, section_index),
            current_value=current,
            expected_value=_page_number_expected(rule),
            reference=rule.reference,
            auto_fixable=True,
            paragraph_index=None,
            section_index=section_index,
        )

    for section_index, section in enumerate(doc.sections, start=1):
        required = _page_story(section, rule.position, first=False)
        other = _page_story(section, _other_position(rule.position), first=False)
        required_fields = story_page_fields(required)
        other_fields = story_page_fields(other)
        if section.different_first_page_header_footer:
            other_fields = other_fields + story_page_fields(
                _page_story(section, _other_position(rule.position), first=True)
            )
        wrong_place = "Ở chân trang" if rule.position == "header" else "Ở đầu trang"
        if not required_fields:
            if other_fields:
                add(
                    section_index,
                    title="Số trang đặt sai vị trí",
                    message="Số trang phải nằm ở vị trí chuẩn quy định, không ở mép đối diện.",
                    current=wrong_place,
                )
            else:
                add(
                    section_index,
                    title="Thiếu số trang",
                    message=(
                        f"Văn bản từ {rule.show_from_page} trang trở lên phải có trường số trang đúng vị trí chuẩn."
                    ),
                    current="Không có",
                )
            continue
        if other_fields:
            add(
                section_index,
                title="Số trang đặt sai vị trí",
                message="Số trang phải nằm ở vị trí chuẩn quy định, không ở mép đối diện.",
                current=wrong_place,
            )
            continue
        if section_index == 1 and rule.show_from_page > 1:
            first_story = (
                _page_story(section, rule.position, first=True)
                if section.different_first_page_header_footer
                else required
            )
            if story_page_fields(first_story):
                add(
                    section_index,
                    title="Số trang thứ nhất đang hiện",
                    message="Không hiển thị số trang thứ nhất.",
                    current="Hiển thị số trang thứ nhất",
                )
                continue
        problems = _format_problems(required, rule, standard)
        if problems:
            add(
                section_index,
                title="Số trang chưa đúng quy định",
                message="Số trang chưa đúng cỡ chữ, phông, căn lề, kiểu chữ hoặc dạng chữ số.",
                current=", ".join(problems),
            )
            continue
        if section_index == 1:
            start = _explicit_start(section)
            if start is not None and start != rule.start_number:
                add(
                    section_index,
                    title="Số trang không bắt đầu đúng",
                    message="Số trang được đánh từ số của trang đầu theo chuẩn.",
                    current=f"Bắt đầu từ {start}",
                )


def _append_spelling_warnings(add_issue, doc: Document, section_for: dict[int, int]) -> None:
    """Copy confident catalog hits into the issue list. Uncertain hits stay manual."""
    report = check_paragraphs([paragraph.text for paragraph in doc.paragraphs])
    for hit in report.warnings:
        if hit.certainty != "established":
            continue
        add_issue(
            rule_id="spelling",
            category="administrative",
            severity="warning",
            title="Chính tả",
            message=hit.message,
            location=f"Đoạn {hit.paragraph_index}",
            current_value=hit.excerpt,
            expected_value=hit.quoted_form or "",
            reference="Catalog chính tả",
            auto_fixable=False,
            paragraph_index=hit.paragraph_index,
            section_index=section_for.get(hit.paragraph_index),
            start=hit.start,
            end=hit.end,
        )


def analyze_docx_bytes(data: bytes, filename: str, standard: DocumentStandard) -> AnalysisResult:
    doc = Document(BytesIO(data))
    issues: list[Issue] = []
    counter = 0

    def add_issue(
        *,
        rule_id: str,
        category: str,
        severity: str,
        title: str,
        message: str,
        location: str,
        current_value: str,
        expected_value: str,
        reference: str = "",
        auto_fixable: bool = True,
        paragraph_index: int | None = None,
        section_index: int | None = None,
        start: int | None = None,
        end: int | None = None,
        component: str | None = None,
    ) -> None:
        nonlocal counter
        counter += 1
        issues.append(
            Issue(
                id=f"ISS-{counter:04d}",
                rule_id=rule_id,
                category=category,
                severity=severity,
                title=title,
                message=message,
                location=location,
                current_value=current_value,
                expected_value=expected_value,
                reference=reference or standard.reference,
                auto_fixable=auto_fixable,
                component=component,
                paragraph_index=paragraph_index,
                section_index=section_index,
                start=start,
                end=end,
            )
        )

    section_for: dict[int, int] = {}
    section_cursor = 1
    for p_idx, para in enumerate(doc.paragraphs, start=1):
        section_for[p_idx] = section_cursor
        p_pr = para._p.pPr
        if p_pr is not None and p_pr.sectPr is not None:
            section_cursor += 1

    # 1. Page size & margins
    for idx, section in enumerate(doc.sections, start=1):
        loc = f"Phần (Section) {idx}"
        w_mm = _emu_to_mm(section.page_width)
        h_mm = _emu_to_mm(section.page_height)
        if w_mm is not None and h_mm is not None:
            if (
                abs(w_mm - standard.page_width_mm) > standard.page_tolerance_mm
                or abs(h_mm - standard.page_height_mm) > standard.page_tolerance_mm
            ):
                add_issue(
                    rule_id="page_size",
                    category="page_layout",
                    severity="error",
                    title="Khổ giấy không phải A4",
                    message="Khổ giấy cần đặt theo chuẩn A4 (210 × 297 mm).",
                    location=loc,
                    current_value=f"{w_mm} × {h_mm} mm",
                    expected_value=f"{standard.page_width_mm} × {standard.page_height_mm} mm",
                    section_index=idx,
                )

        m = standard.margins
        margin_checks = [
            ("margin_top", "Lề trên", _emu_to_mm(section.top_margin), m.top_mm_min, m.top_mm_max),
            ("margin_bottom", "Lề dưới", _emu_to_mm(section.bottom_margin), m.bottom_mm_min, m.bottom_mm_max),
            ("margin_left", "Lề trái", _emu_to_mm(section.left_margin), m.left_mm_min, m.left_mm_max),
            ("margin_right", "Lề phải", _emu_to_mm(section.right_margin), m.right_mm_min, m.right_mm_max),
        ]
        for rule_id, label, actual, lo, hi in margin_checks:
            if actual is None or actual < lo - 0.5 or actual > hi + 0.5:
                add_issue(
                    rule_id=rule_id,
                    category="page_layout",
                    severity="error",
                    title=f"{label} chưa đúng quy định",
                    message=f"{label} phải nằm trong khoảng {lo:.0f}–{hi:.0f} mm.",
                    location=loc,
                    current_value=f"{actual} mm" if actual is not None else "Chưa thiết lập",
                    expected_value=f"{lo:.0f}–{hi:.0f} mm",
                    section_index=idx,
                )

    roles = classify_paragraphs(doc, standard)
    first_body = next((index for index, role in enumerate(roles) if role == ParagraphRole.BODY), None)

    # 2. Paragraphs: typography, paragraph formatting, administrative rules
    for p_idx, para in enumerate(doc.paragraphs, start=1):
        text = para.text
        stripped = text.strip()
        if not stripped:
            continue
        loc = f"Đoạn {p_idx}"
        role = roles[p_idx - 1]
        para_section = section_for.get(p_idx)
        preview = stripped[:60] + ("…" if len(stripped) > 60 else "")
        lead = len(text) - len(text.lstrip())

        # Font family
        wrong_fonts: set[str] = set()
        for run in para.runs:
            if not run.text.strip():
                continue
            font = _effective_run_font(run, para, doc)
            if font is None or font.lower() != standard.font_name.lower():
                wrong_fonts.add(font or "Mặc định")
        def add_paragraph_issue(
            *,
            rule_id: str,
            category: str,
            severity: str,
            title: str,
            message: str,
            location: str,
            current_value: str,
            expected_value: str,
            start: int | None = None,
            end: int | None = None,
            reference: str = "",
            auto_fixable: bool = True,
        ) -> None:
            add_issue(
                rule_id=rule_id,
                category=category,
                severity=severity,
                title=title,
                message=message,
                location=location,
                current_value=current_value,
                expected_value=expected_value,
                reference=reference,
                auto_fixable=auto_fixable,
                paragraph_index=p_idx,
                section_index=para_section,
                start=start,
                end=end,
                component=role.value,
            )

        if wrong_fonts:
            add_paragraph_issue(
                rule_id="font_name",
                category="typography",
                severity="error",
                title="Phông chữ không đúng chuẩn",
                message=f"Đoạn \"{preview}\" dùng phông chưa đúng chuẩn.",
                location=loc,
                current_value=", ".join(sorted(wrong_fonts)),
                expected_value=standard.font_name,
            )

        # Body font size & paragraph formatting. Only a paragraph classified as body.
        if role == ParagraphRole.BODY:
            wrong_sizes: set[str] = set()
            for run in para.runs:
                if not run.text.strip():
                    continue
                size_pt = _effective_run_size_pt(run, para, doc)
                if size_pt is None or size_pt < standard.body_size_pt_min or size_pt > standard.body_size_pt_max:
                    wrong_sizes.add(f"{size_pt}pt" if size_pt is not None else "Chưa đặt")
            if wrong_sizes:
                expected_sz = (
                    f"{standard.body_size_pt_min:.0f}pt"
                    if standard.body_size_pt_min == standard.body_size_pt_max
                    else f"{standard.body_size_pt_min:.0f}–{standard.body_size_pt_max:.0f}pt"
                )
                add_paragraph_issue(
                    rule_id="font_size",
                    category="typography",
                    severity="error",
                    title="Cỡ chữ nội dung chưa đúng",
                    message=f"Đoạn \"{preview}\" có cỡ chữ ngoài chuẩn nội dung.",
                    location=loc,
                    current_value=", ".join(sorted(wrong_sizes)),
                    expected_value=expected_sz,
                )

            pf = para.paragraph_format
            if pf.alignment not in (WD_ALIGN_PARAGRAPH.JUSTIFY,):
                add_paragraph_issue(
                    rule_id="body_alignment",
                    category="paragraph",
                    severity="warning",
                    title="Đoạn nội dung chưa căn đều hai bên",
                    message=f"Đoạn \"{preview}\" nên căn đều hai bên (Justify).",
                    location=loc,
                    current_value=str(pf.alignment.name if pf.alignment else "LEFT"),
                    expected_value="JUSTIFY",
                )

            space_after = _emu_to_pt(pf.space_after)
            if space_after is None or space_after < standard.space_after_pt_min:
                add_paragraph_issue(
                    rule_id="space_after",
                    category="paragraph",
                    severity="warning",
                    title="Khoảng cách sau đoạn quá nhỏ",
                    message=f"Khoảng cách giữa các đoạn tối thiểu {standard.space_after_pt_min:.0f}pt.",
                    location=loc,
                    current_value=f"{space_after}pt" if space_after is not None else "0pt",
                    expected_value=f"≥ {standard.space_after_pt_min:.0f}pt",
                )

            indent_mm = _emu_to_mm(pf.first_line_indent)
            if indent_mm is None or indent_mm < standard.first_line_indent_mm_min - 0.5 or indent_mm > standard.first_line_indent_mm_max + 0.5:
                add_paragraph_issue(
                    rule_id="first_line_indent",
                    category="paragraph",
                    severity="warning",
                    title="Thụt đầu dòng chưa đúng chuẩn",
                    message="Dòng đầu tiên của đoạn nội dung cần thụt vào 1–1.27 cm.",
                    location=loc,
                    current_value=f"{indent_mm} mm" if indent_mm is not None else "0 mm",
                    expected_value=f"{standard.first_line_indent_mm_min:.0f}–{standard.first_line_indent_mm_max:.1f} mm",
                )

            lead_end = _leading_indent_chars(text)
            if lead_end:
                pack_indent = _pack_mm_label(standard.first_line_indent_mm_default)
                add_paragraph_issue(
                    rule_id="first_line_indent",
                    category="paragraph",
                    severity="error",
                    title="Đoạn bắt đầu bằng tab hoặc nhiều dấu cách",
                    message=(
                        "Xóa tab và dấu cách đứng trước chữ, rồi thụt dòng đầu đúng một lần "
                        f"({pack_indent})."
                    ),
                    location=loc,
                    current_value="Tab" if "\t" in text[:lead_end] else "Dấu cách",
                    expected_value=pack_indent,
                    start=0,
                    end=lead_end,
                )

            line_spacing = _body_line_spacing(pf, standard)
            if line_spacing is not None:
                current_spacing, expected_spacing = line_spacing
                add_paragraph_issue(
                    rule_id="line_spacing",
                    category="paragraph",
                    severity="warning",
                    title="Giãn dòng nội dung chưa đúng",
                    message=(
                        "Khoảng cách giữa các dòng của đoạn nội dung phải từ "
                        f"{standard.line_spacing_min:.1f} đến {standard.line_spacing_max:.1f}."
                    ),
                    location=loc,
                    current_value=current_spacing,
                    expected_value=expected_spacing,
                    reference=standard.line_spacing_reference or standard.reference,
                )

        # Administrative: date format (ngày < 10 or tháng 1, 2 must have leading 0)
        for match in DATE_PATTERN.finditer(stripped):
            day_str, month_str = match.group(2), match.group(4)
            day_val, month_val = int(day_str), int(month_str)
            needs_zero_day = day_val < 10 and len(day_str) == 1
            needs_zero_month = month_val in (1, 2) and len(month_str) == 1
            if needs_zero_day or needs_zero_month:
                fixed_day = f"{day_val:02d}" if day_val < 10 else day_str
                fixed_month = f"{month_val:02d}" if month_val in (1, 2) else month_str
                add_paragraph_issue(
                    rule_id="date_format",
                    category="administrative",
                    severity="error",
                    title="Cách ghi ngày tháng chưa thêm số 0",
                    message="Ngày dưới 10 và tháng 1, 2 phải ghi thêm số 0 ở trước.",
                    location=loc,
                    current_value=match.group(0),
                    expected_value=f"{match.group(1)} {fixed_day} {match.group(3)} {fixed_month} {match.group(5)} {match.group(6)}",
                    start=lead + match.start(),
                    end=lead + match.end(),
                )

        # Administrative: extra whitespace / space before punctuation
        space_spans = [
            match.span()
            for pattern in (MULTI_SPACE_PATTERN, SPACE_BEFORE_PUNCT_PATTERN)
            if (match := pattern.search(text))
        ]
        if space_spans:
            space_start, space_end = min(space_spans)
            add_paragraph_issue(
                rule_id="extra_whitespace",
                category="administrative",
                severity="warning",
                title="Khoảng trắng thừa hoặc dấu câu sai khoảng cách",
                message=f"Đoạn \"{preview}\" có nhiều dấu cách liên tiếp hoặc khoảng trắng trước dấu câu.",
                location=loc,
                current_value="Có khoảng trắng thừa",
                expected_value="1 dấu cách giữa các từ, không cách trước dấu câu",
                start=space_start,
                end=space_end,
            )

        # Administrative: Quốc hiệu / Tiêu ngữ check. Wording only; the fixer may
        # replace these two sentences when the user selects this existing rule.
        upper_no_extra = " ".join(stripped.split()).upper()
        if any(marker.upper() in upper_no_extra for marker in standard.national_name_markers):
            if stripped != standard.national_motto_top:
                add_paragraph_issue(
                    rule_id="national_motto",
                    category="administrative",
                    severity="error",
                    title="Quốc hiệu viết chưa chuẩn",
                    message="Quốc hiệu phải viết in hoa toàn bộ và đúng chính tả chuẩn.",
                    location=loc,
                    current_value=stripped,
                    expected_value=standard.national_motto_top,
                    start=lead,
                    end=lead + len(stripped),
                )
        if standard.national_motto_markers and all(
            marker.lower() in stripped.lower() for marker in standard.national_motto_markers
        ):
            if stripped != standard.national_motto_sub:
                add_paragraph_issue(
                    rule_id="national_motto",
                    category="administrative",
                    severity="error",
                    title="Tiêu ngữ viết chưa chuẩn",
                    message="Tiêu ngữ phải trình bày đúng định dạng 'Độc lập - Tự do - Hạnh phúc'.",
                    location=loc,
                    current_value=stripped,
                    expected_value=standard.national_motto_sub,
                    start=lead,
                    end=lead + len(stripped),
                )

        _check_component_format(
            add_paragraph_issue,
            para,
            role,
            standard,
            doc,
            loc,
            preview,
        )
        if (
            first_body is not None
            and p_idx - 1 > first_body
            and role in (ParagraphRole.NATIONAL_NAME, ParagraphRole.NATIONAL_MOTTO)
        ):
            placed = component_format(standard, role)
            add_paragraph_issue(
                rule_id="component_position",
                category="component",
                severity="warning",
                title="Quốc hiệu hoặc tiêu ngữ không ở phần đầu",
                message="Quốc hiệu và tiêu ngữ phải ở phía trên cùng, trước phần nội dung.",
                location=loc,
                current_value=stripped,
                expected_value="Phía trên cùng, trước nội dung",
                reference=placed.reference if placed else standard.reference,
                auto_fixable=False,
            )

    has_paragraph_text = any(paragraph.text.strip() for paragraph in doc.paragraphs)
    table_components = _components_in_tables(doc, standard)
    if doc.tables and not has_paragraph_text:
        add_issue(
            rule_id="unparsed_region",
            category="component",
            severity="warning",
            title="Có vùng không đọc được thành đoạn",
            message="Tệp chỉ có bảng. Công cụ không gán vai trong bảng và không sửa chữ trong ô.",
            location="Bảng",
            current_value="Có bảng",
            expected_value="Thành phần thể thức nằm ở đoạn văn",
            auto_fixable=False,
            section_index=1 if doc.sections else None,
        )
    elif has_paragraph_text and table_components is not None:
        present = {role.value for role in roles} | table_components
        for component_id in standard.required_components:
            if component_id in present:
                continue
            title, message = _MISSING_COMPONENT.get(
                component_id,
                ("Thiếu thành phần thể thức", "Văn bản còn thiếu một thành phần thể thức."),
            )
            add_issue(
                rule_id=component_id,
                category="component",
                severity="error",
                title=title,
                message=message,
                location="Toàn văn bản",
                current_value="Không có",
                expected_value="Có thành phần này",
                auto_fixable=False,
                section_index=1 if doc.sections else None,
                component=component_id,
            )

    for finding in rule_line_findings(doc, standard):
        add_issue(
            rule_id="rule_line",
            category="component",
            severity="error",
            title=finding.title,
            message=finding.message,
            location=finding.location,
            current_value=finding.current_value,
            expected_value=finding.expected_value,
            reference=finding.reference,
            auto_fixable=finding.auto_fixable,
            paragraph_index=finding.paragraph_index,
            section_index=section_for.get(finding.paragraph_index) if finding.paragraph_index else None,
            component=finding.component,
        )

    pages, sections, pagination = read_pagination(doc)
    rule = standard.page_number
    if rule is not None and len(pages) >= rule.show_from_page:
        _check_page_numbers(add_issue, doc, standard)

    _append_spelling_warnings(add_issue, doc, section_for)

    errors = sum(1 for item in issues if item.severity == "error")
    warnings = sum(1 for item in issues if item.severity == "warning")
    auto_fixable = sum(1 for item in issues if item.auto_fixable)

    return AnalysisResult(
        filename=filename,
        standard_id=standard.id,
        standard_name=standard.name,
        summary=AnalysisSummary(
            total_issues=len(issues),
            errors=errors,
            warnings=warnings,
            auto_fixable=auto_fixable,
            paragraph_count=len([p for p in doc.paragraphs if p.text.strip()]),
            section_count=len(doc.sections),
        ),
        issues=issues,
        page_count=len(pages),
        pagination=pagination,
        pages=pages,
        sections=sections,
        roles=[role.value for role in roles],
    )
