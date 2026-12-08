"""Format targets for normalization, read from the selected rule pack at runtime.

Sizes and the first-line indent are not declared here. Heading style name and
spacing stay unset: headings are only detected, and their run size is kept.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.standards.base import DocumentStandard
from app.standards.bqp import TT68_RULES

# Tool default from the normalization spec, not a quotation from a decree.
_HEADING_PATTERN = r"^(Điều\s+\d+|Chương\s+[IVX]+|[IVX]+\.|\d+\.)"

# Tool score, not a clause. Only a score of 1.0 rebuilds a header block.
_CONFIDENCE_THRESHOLD = 0.8

# Leading body paragraphs to scan, together with the first table. Not a legal width.
_HEADER_SCAN_PARAGRAPHS = 8


@dataclass(frozen=True)
class FormatConfig:
    standard_id: str
    indent_mm: float
    body_size_pt: float
    national_name_pt: float | None
    national_motto_pt: float | None
    supervising_pt: float | None
    unit_pt: float | None
    font_name: str
    heading_regex: re.Pattern[str]
    confidence_threshold: float
    header_scan_paragraphs: int
    rebuild_header: bool
    motto_top: str
    motto_sub: str


def load_format_config(standard: DocumentStandard, *, rebuild_header: bool) -> FormatConfig:
    """Read indent, font, and header sizes from ``standard``. This is the only reader."""
    if standard.id == "bqp_tt68_2023":
        national_name_pt: float | None = TT68_RULES.national_name.size_pt
        national_motto_pt: float | None = TT68_RULES.national_motto.size_pt
        supervising_pt: float | None = TT68_RULES.supervising_agency.size_pt
        unit_pt: float | None = TT68_RULES.issuing_agency.size_pt
    else:
        national_name_pt = (
            standard.national_name_format.size_pt_default
            if standard.national_name_format is not None
            else None
        )
        national_motto_pt = (
            standard.national_motto_format.size_pt_default
            if standard.national_motto_format is not None
            else None
        )
        supervising_pt = None
        unit_pt = None

    return FormatConfig(
        standard_id=standard.id,
        indent_mm=standard.first_line_indent_mm_default,
        body_size_pt=standard.body_size_pt_default,
        national_name_pt=national_name_pt,
        national_motto_pt=national_motto_pt,
        supervising_pt=supervising_pt,
        unit_pt=unit_pt,
        font_name=standard.font_name,
        heading_regex=re.compile(_HEADING_PATTERN),
        confidence_threshold=_CONFIDENCE_THRESHOLD,
        header_scan_paragraphs=_HEADER_SCAN_PARAGRAPHS,
        rebuild_header=rebuild_header,
        motto_top=standard.national_motto_top,
        motto_sub=standard.national_motto_sub,
    )
