from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MarginRule:
    top_mm_min: float
    top_mm_max: float
    top_mm_default: float
    bottom_mm_min: float
    bottom_mm_max: float
    bottom_mm_default: float
    left_mm_min: float
    left_mm_max: float
    left_mm_default: float
    right_mm_min: float
    right_mm_max: float
    right_mm_default: float


@dataclass(frozen=True)
class DocumentStandard:
    id: str
    name: str
    short_name: str
    reference: str
    description: str
    page_width_mm: float
    page_height_mm: float
    page_tolerance_mm: float
    margins: MarginRule
    font_name: str
    body_size_pt_min: float
    body_size_pt_max: float
    body_size_pt_default: float
    line_spacing_min: float
    line_spacing_max: float
    line_spacing_default: float
    space_after_pt_min: float
    space_after_pt_default: float
    first_line_indent_mm_min: float
    first_line_indent_mm_max: float
    first_line_indent_mm_default: float
    national_motto_top: str = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
    national_motto_sub: str = "Độc lập - Tự do - Hạnh phúc"
