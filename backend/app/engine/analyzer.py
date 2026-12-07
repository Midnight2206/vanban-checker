from __future__ import annotations

import re
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.engine.models import AnalysisResult, AnalysisSummary, Issue
from app.engine.pagination import read_pagination
from app.standards.base import DocumentStandard

EMU_PER_MM = 36000.0
EMU_PER_PT = 12700.0

DATE_PATTERN = re.compile(
    r"\b(ngày)\s+(\d{1,2})\s+(tháng)\s+(\d{1,2})\s+(năm)\s+(\d{4})\b",
    re.IGNORECASE,
)
MULTI_SPACE_PATTERN = re.compile(r"[ \t]{2,}")
SPACE_BEFORE_PUNCT_PATTERN = re.compile(r"\s+([,.;:!?])")


def _emu_to_mm(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(emu / EMU_PER_MM, 1)


def _emu_to_pt(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(emu / EMU_PER_PT, 1)


def _is_likely_body_paragraph(text: str) -> bool:
    stripped = text.strip()
    if len(stripped) < 40:
        return False
    if stripped.isupper():
        return False
    return True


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

    # 2. Paragraphs: typography, paragraph formatting, administrative rules
    for p_idx, para in enumerate(doc.paragraphs, start=1):
        text = para.text
        stripped = text.strip()
        if not stripped:
            continue
        loc = f"Đoạn {p_idx}"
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
                paragraph_index=p_idx,
                section_index=para_section,
                start=start,
                end=end,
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

        # Body font size & paragraph formatting
        if _is_likely_body_paragraph(stripped):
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

        # Administrative: Quốc hiệu / Tiêu ngữ check
        upper_no_extra = " ".join(stripped.split()).upper()
        if "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM" in upper_no_extra or "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM" in upper_no_extra:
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
        if "độc lập" in stripped.lower() and "hạnh phúc" in stripped.lower():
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

    errors = sum(1 for item in issues if item.severity == "error")
    warnings = sum(1 for item in issues if item.severity == "warning")
    auto_fixable = sum(1 for item in issues if item.auto_fixable)
    pages, sections, pagination = read_pagination(doc)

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
    )
