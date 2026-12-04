from __future__ import annotations

from app.standards.base import DocumentStandard, MarginRule

# Quy chuẩn thể thức văn bản hành chính quân sự (tham chiếu Thông tư 183/2020/TT-BQP & NĐ 30/2020/NĐ-CP)
BQP_STANDARD = DocumentStandard(
    id="bqp_183_2020",
    name="Thông tư 183/2020/TT-BQP (Văn bản Bộ Quốc phòng)",
    short_name="TT 183/2020/TT-BQP",
    reference="Thông tư 183/2020/TT-BQP & Nghị định 30/2020/NĐ-CP",
    description="Quy chuẩn thể thức và kỹ thuật trình bày văn bản trong Bộ Quốc phòng (cỡ chữ nội dung 14pt).",
    page_width_mm=210.0,
    page_height_mm=297.0,
    page_tolerance_mm=2.0,
    margins=MarginRule(
        top_mm_min=20.0,
        top_mm_max=25.0,
        top_mm_default=20.0,
        bottom_mm_min=20.0,
        bottom_mm_max=25.0,
        bottom_mm_default=20.0,
        left_mm_min=30.0,
        left_mm_max=35.0,
        left_mm_default=30.0,
        right_mm_min=15.0,
        right_mm_max=20.0,
        right_mm_default=15.0,
    ),
    font_name="Times New Roman",
    body_size_pt_min=14.0,
    body_size_pt_max=14.0,
    body_size_pt_default=14.0,
    line_spacing_min=1.0,
    line_spacing_max=1.5,
    line_spacing_default=1.15,
    space_after_pt_min=6.0,
    space_after_pt_default=6.0,
    first_line_indent_mm_min=10.0,
    first_line_indent_mm_max=12.7,
    first_line_indent_mm_default=12.7,
)
