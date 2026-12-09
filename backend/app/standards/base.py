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
class ComponentFormat:
    """Size and style of one administrative component. Alignment is a paragraph token.

    ``alignment`` is None when Phụ lục I describes a position the paragraph
    alignment cannot represent on its own. Callers must not invent one.
    """

    size_pt_min: float
    size_pt_max: float
    size_pt_default: float
    bold: bool | None = None
    italic: bool | None = None
    alignment: str | None = None
    reference: str = ""


@dataclass(frozen=True)
class RuleLine:
    """A drawing-shape rule under one component.

    Length is a fraction of that component's text. ``centered`` places the
    shorter line on the same horizontal center as the text. ``approximate_tolerance``
    is a tool band for a clause that says "khoảng" and gives no second bound.
    None means the clause's minimum and maximum are the whole range.

    The appendix does not give a stroke weight. This type has no millimetre for one.
    """

    length_ratio_min: float
    length_ratio_max: float
    length_ratio_fix: float
    centered: bool
    reference: str
    approximate: bool = False
    approximate_tolerance: float | None = None


@dataclass(frozen=True)
class PageNumberRule:
    """Where the page number sits. ``None`` on a standard means that standard does not check it.

    ``position`` is ``header`` for the top margin and ``footer`` for the bottom margin.
    ``start_number`` is the number of the first sheet. ``show_from_page`` is the first
    sheet that must display it. Values come from the standard's own citation.
    """

    start_number: int
    show_from_page: int
    position: str
    alignment: str
    size_pt_min: float
    size_pt_max: float
    size_pt_default: float
    bold: bool | None = None
    italic: bool | None = None
    arabic: bool = True
    reference: str = ""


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
    # Recognition only. The required wording remains national_motto_top.
    # The second spelling is the hò/hoà variant the checker already treated as an attempt.
    national_name_markers: tuple[str, ...] = (
        "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
        "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM",
    )
    national_motto_markers: tuple[str, ...] = ("độc lập", "hạnh phúc")
    document_symbol_prefix: str | None = None
    recipients_label: str | None = None
    document_title_prefix: str | None = None
    salutation_prefix: str | None = None
    # Not a legal length. None means this standard does not guess a signature line.
    signature_max_chars: int | None = None
    required_components: tuple[str, ...] = ()
    national_name_format: ComponentFormat | None = None
    national_motto_format: ComponentFormat | None = None
    document_symbol_format: ComponentFormat | None = None
    place_and_date_format: ComponentFormat | None = None
    document_title_format: ComponentFormat | None = None
    recipients_format: ComponentFormat | None = None
    signature_format: ComponentFormat | None = None
    # Empty when this standard has not cited a clause for the line-spacing range.
    line_spacing_reference: str = ""
    # None until this standard cites a page-number clause. The engine must not borrow another pack's rule.
    page_number: PageNumberRule | None = None
    # None means this pack has not encoded that line. The engine must not invent one.
    motto_rule: RuleLine | None = None
    issuing_agency_rule: RuleLine | None = None
    abstract_rule: RuleLine | None = None
