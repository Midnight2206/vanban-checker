"""Thể thức văn bản Bộ Quốc phòng theo Thông tư 68/2023/TT-BQP.

Chỉ ghi thông số đọc được từ Điều 2 của Thông tư và Phụ lục I, III của Quy chế
kèm theo. Dấu kết thúc căn cứ cuối, dấu kết thúc nội dung, và Mẫu 21–22 không
có giá trị ở đây.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.standards.base import DocumentStandard, MarginRule, RuleLine

_PL1 = "Thông tư 68/2023/TT-BQP, Quy chế, Phụ lục I Phần I"


@dataclass(frozen=True)
class MarginSpan:
    top_mm_min: float
    top_mm_max: float
    bottom_mm_min: float
    bottom_mm_max: float
    left_mm_min: float
    left_mm_max: float
    right_mm_min: float
    right_mm_max: float
    reference: str


@dataclass(frozen=True)
class FormatSpec:
    size_pt: float
    bold: bool
    italic: bool
    uppercase: bool
    reference: str
    text: str | None = None
    includes_rank: bool = False
    omit_academic_title: bool = False
    academic_title_exception: str | None = None
    marks: tuple[str, ...] = ()
    underline: tuple[float, float] | None = None
    underline_approximate: bool = False
    indent_mm: tuple[float, float] | None = None
    space_after_pt_min: float | None = None
    space_before_pt: float | None = None
    line_spacing: tuple[float, float] | None = None
    terminal_mark: str | None = None


@dataclass(frozen=True)
class LegalBasisSpec:
    size_pt: float
    italic: bool
    leading_dash: bool
    final_punctuation: str | None
    reference: str


@dataclass(frozen=True)
class OpenPoint:
    topic: str
    citation: str
    last_defined_sample: int | None = None
    cited_missing_samples: tuple[int, ...] = ()


@dataclass(frozen=True)
class Tt68Rules:
    number: str
    issued_on: str
    effective_on: str
    replaces: tuple[str, ...]
    identity_reference: str
    page_width_mm: float
    page_height_mm: float
    page_reference: str
    font_name: str
    font_reference: str
    margins_recto: MarginSpan
    margins_verso: MarginSpan
    national_name: FormatSpec
    national_motto: FormatSpec
    supervising_agency: FormatSpec
    issuing_agency: FormatSpec
    document_symbol: FormatSpec
    place_and_date: FormatSpec
    document_type: FormatSpec
    subject: FormatSpec
    letter_subject: FormatSpec
    body: FormatSpec
    signing_authority: FormatSpec
    signer_name: FormatSpec
    salutation: FormatSpec
    recipients_label: FormatSpec
    recipients_list: FormatSpec
    page_number: FormatSpec
    urgency_stamp: FormatSpec
    urgency_levels: tuple[str, ...]
    urgency_reference: str
    type_abbreviations: tuple[tuple[str, str], ...]
    copy_abbreviations: tuple[tuple[str, str], ...]
    abbreviation_reference: str
    legal_basis: LegalBasisSpec
    open_points: tuple[OpenPoint, ...]


def _spec(
    size_pt: float,
    *,
    bold: bool,
    italic: bool,
    uppercase: bool,
    muc: str,
    text: str | None = None,
    includes_rank: bool = False,
    omit_academic_title: bool = False,
    academic_title_exception: str | None = None,
    marks: tuple[str, ...] = (),
    underline: tuple[float, float] | None = None,
    underline_approximate: bool = False,
    indent_mm: tuple[float, float] | None = None,
    space_after_pt_min: float | None = None,
    space_before_pt: float | None = None,
    line_spacing: tuple[float, float] | None = None,
    terminal_mark: str | None = None,
) -> FormatSpec:
    return FormatSpec(
        size_pt=size_pt,
        bold=bold,
        italic=italic,
        uppercase=uppercase,
        reference=f"{_PL1} mục {muc}",
        text=text,
        includes_rank=includes_rank,
        omit_academic_title=omit_academic_title,
        academic_title_exception=academic_title_exception,
        marks=marks,
        underline=underline,
        underline_approximate=underline_approximate,
        indent_mm=indent_mm,
        space_after_pt_min=space_after_pt_min,
        space_before_pt=space_before_pt,
        line_spacing=line_spacing,
        terminal_mark=terminal_mark,
    )


TT68_RULES = Tt68Rules(
    number="68/2023/TT-BQP",
    issued_on="25/9/2023",
    effective_on="09/11/2023",
    replaces=(
        "Thông tư 22/2021/TT-BQP",
        "Thông tư 217/2013/TT-BQP",
    ),
    identity_reference="Thông tư 68/2023/TT-BQP, Điều 2",
    page_width_mm=210,
    page_height_mm=297,
    page_reference=f"{_PL1} mục I.1",
    font_name="Times New Roman",
    font_reference=f"{_PL1} mục I.4, Unicode TCVN 6909:2001, màu đen",
    margins_recto=MarginSpan(
        top_mm_min=20,
        top_mm_max=25,
        bottom_mm_min=20,
        bottom_mm_max=25,
        left_mm_min=30,
        left_mm_max=35,
        right_mm_min=15,
        right_mm_max=20,
        reference=f"{_PL1} mục I.3.a (in một mặt)",
    ),
    # Mặt sau khi in hai mặt để đóng quyển. Engine chưa phân biệt mặt sau,
    # nên lề đưa vào kiểm tra vẫn là lề mặt trước.
    margins_verso=MarginSpan(
        top_mm_min=20,
        top_mm_max=25,
        bottom_mm_min=20,
        bottom_mm_max=25,
        left_mm_min=15,
        left_mm_max=20,
        right_mm_min=30,
        right_mm_max=35,
        reference=f"{_PL1} mục I.3.a (in hai mặt, đóng quyển, mặt sau)",
    ),
    national_name=_spec(
        13,
        bold=True,
        italic=False,
        uppercase=True,
        muc="II.1.a",
        text="CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
    ),
    national_motto=_spec(
        13,
        bold=True,
        italic=False,
        uppercase=False,
        muc="II.1.b",
        text="Độc lập - Tự do - Hạnh phúc",
        underline=(1.0, 1.0),
    ),
    supervising_agency=_spec(13, bold=False, italic=False, uppercase=True, muc="II.2.b"),
    issuing_agency=_spec(
        13,
        bold=True,
        italic=False,
        uppercase=True,
        muc="II.2.b",
        underline=(1 / 3, 1 / 2),
    ),
    document_symbol=_spec(13, bold=False, italic=False, uppercase=False, muc="II.3.c"),
    place_and_date=_spec(13, bold=False, italic=True, uppercase=False, muc="II.4"),
    document_type=_spec(14, bold=True, italic=False, uppercase=True, muc="II.5.b"),
    subject=_spec(
        14,
        bold=True,
        italic=False,
        uppercase=False,
        muc="II.5.b",
        underline=(1 / 3, 1 / 3),
        underline_approximate=True,
    ),
    letter_subject=_spec(
        12,
        bold=False,
        italic=False,
        uppercase=False,
        muc="II.5.b",
        space_before_pt=6,
    ),
    body=_spec(
        14,
        bold=False,
        italic=False,
        uppercase=False,
        muc="II.6.b",
        indent_mm=(10, 12.7),
        space_after_pt_min=6,
        line_spacing=(1, 1.5),
        # OCR mục II.6.b không đọc chắc dấu kết thúc nội dung.
        terminal_mark=None,
    ),
    signing_authority=_spec(
        14,
        bold=True,
        italic=False,
        uppercase=True,
        muc="II.7.b và mục II.7.đ",
        marks=("TM.", "Q.", "KT.", "TL.", "TUQ."),
    ),
    signer_name=_spec(
        14,
        bold=True,
        italic=False,
        uppercase=False,
        muc="II.7.c và mục II.7.đ",
        includes_rank=True,
        omit_academic_title=True,
        academic_title_exception="văn bản khoa học, văn bằng, chứng chỉ",
    ),
    salutation=_spec(
        14,
        bold=False,
        italic=False,
        uppercase=False,
        muc="II.9.đ",
        text="Kính gửi",
    ),
    recipients_label=_spec(
        12,
        bold=True,
        italic=True,
        uppercase=False,
        muc="II.9.đ",
        text="Nơi nhận",
    ),
    recipients_list=_spec(11, bold=False, italic=False, uppercase=False, muc="II.9.đ"),
    page_number=_spec(14, bold=False, italic=False, uppercase=False, muc="I.7"),
    urgency_stamp=_spec(13, bold=True, italic=False, uppercase=True, muc="III.2.b"),
    urgency_levels=(
        "Thượng khẩn",
        "Khẩn",
        "Hỏa tốc hẹn giờ",
        "Hỏa tốc",
    ),
    urgency_reference=f"{_PL1} mục III.2.b",
    # Phụ lục III mục I, đọc từ bảng trên ảnh. Công văn không có viết tắt tên loại
    # (Phụ lục I mục II.3.b). Giấy công tác có trong bảng, không có trong Điều 9.
    type_abbreviations=(
        ("Nghị quyết", "NQ"),
        ("Quyết định", "QĐ"),
        ("Chỉ thị", "CT"),
        ("Quy chế", "QC"),
        ("Quy định", "QyĐ"),
        ("Thông cáo", "TC"),
        ("Thông báo", "TB"),
        ("Hướng dẫn", "HD"),
        ("Chương trình", "CTr"),
        ("Kế hoạch", "KH"),
        ("Phương án", "PA"),
        ("Đề án", "ĐA"),
        ("Dự án", "DA"),
        ("Báo cáo", "BC"),
        ("Biên bản", "BB"),
        ("Tờ trình", "TTr"),
        ("Hợp đồng", "HĐ"),
        ("Công điện", "CĐ"),
        ("Bản ghi nhớ", "BGN"),
        ("Bản thỏa thuận", "BTT"),
        ("Giấy ủy quyền", "GUQ"),
        ("Giấy công tác", "GCT"),
        ("Giấy mời", "GM"),
        ("Giấy giới thiệu", "GGT"),
        ("Giấy nghỉ phép", "GNP"),
        ("Phiếu gửi", "PG"),
        ("Phiếu chuyển", "PC"),
        ("Phiếu báo", "PB"),
    ),
    copy_abbreviations=(
        ("Bản sao y", "SY"),
        ("Bản sao lục", "SL"),
        ("Bản trích sao", "TrS"),
    ),
    abbreviation_reference="Thông tư 68/2023/TT-BQP, Quy chế, Phụ lục III mục I",
    legal_basis=LegalBasisSpec(
        size_pt=14,
        italic=True,
        leading_dash=False,
        # OCR mục II.6.a không đọc chắc dấu của căn cứ cuối.
        final_punctuation=None,
        reference=f"{_PL1} mục II.6.a",
    ),
    open_points=(
        OpenPoint(
            topic="legal_basis_final_punctuation",
            citation=f"{_PL1} mục II.6.a. OCR không đọc chắc dấu kết thúc căn cứ cuối.",
        ),
        OpenPoint(
            topic="body_terminal_mark",
            citation=f"{_PL1} mục II.6.b. OCR không đọc chắc dấu kết thúc nội dung.",
        ),
        OpenPoint(
            topic="copy_samples_21_22",
            citation=(
                "Phụ lục I Phần II dẫn Mẫu 21 và Mẫu 22 của Phụ lục III; "
                "Phụ lục III mục II dừng ở Mẫu 20."
            ),
            last_defined_sample=20,
            cited_missing_samples=(21, 22),
        ),
    ),
)

# Mục II.6.b cho phép giãn dòng từ đơn đến 1,5. 1,15 không có trong thông tư;
# đây là đích sửa đã dùng từ trước, không phải thông số được dẫn.
_FIXER_LINE_SPACING = 1.15

# Mục II.5.b says "khoảng 1/3" and does not give a second bound.
# 0.05 is the tool band for that word. It is not a length in the circular.
_APPROXIMATE_BAND = 0.05


def _rule_line(spec: FormatSpec) -> RuleLine | None:
    """The stored underline pair is a fraction of the text, not a character underline.

    The circular gives the length and says the line is under that text. It does
    not give a separate millimetre offset, so a shorter line is centered on the text.
    A range has no single length; the fixer draws the lower bound the clause names.
    """
    if spec.underline is None:
        return None
    low, high = spec.underline
    return RuleLine(
        length_ratio_min=low,
        length_ratio_max=high,
        length_ratio_fix=low,
        centered=True,
        approximate=spec.underline_approximate,
        approximate_tolerance=_APPROXIMATE_BAND if spec.underline_approximate else None,
        reference=spec.reference,
    )

BQP_STANDARD = DocumentStandard(
    id="bqp_tt68_2023",
    name="Thông tư 68/2023/TT-BQP (Văn bản Bộ Quốc phòng)",
    short_name="TT 68/2023/TT-BQP",
    reference="Phụ lục I, Thông tư 68/2023/TT-BQP",
    description="Quy chuẩn thể thức văn bản trong Bộ Quốc phòng, hiệu lực 09/11/2023.",
    page_width_mm=TT68_RULES.page_width_mm,
    page_height_mm=TT68_RULES.page_height_mm,
    # Sai số đo của công cụ, không phải khổ giấy trong mục I.1.
    page_tolerance_mm=2.0,
    margins=MarginRule(
        top_mm_min=TT68_RULES.margins_recto.top_mm_min,
        top_mm_max=TT68_RULES.margins_recto.top_mm_max,
        top_mm_default=TT68_RULES.margins_recto.top_mm_min,
        bottom_mm_min=TT68_RULES.margins_recto.bottom_mm_min,
        bottom_mm_max=TT68_RULES.margins_recto.bottom_mm_max,
        bottom_mm_default=TT68_RULES.margins_recto.bottom_mm_min,
        left_mm_min=TT68_RULES.margins_recto.left_mm_min,
        left_mm_max=TT68_RULES.margins_recto.left_mm_max,
        left_mm_default=TT68_RULES.margins_recto.left_mm_min,
        right_mm_min=TT68_RULES.margins_recto.right_mm_min,
        right_mm_max=TT68_RULES.margins_recto.right_mm_max,
        right_mm_default=TT68_RULES.margins_recto.right_mm_min,
    ),
    font_name=TT68_RULES.font_name,
    body_size_pt_min=TT68_RULES.body.size_pt,
    body_size_pt_max=TT68_RULES.body.size_pt,
    body_size_pt_default=TT68_RULES.body.size_pt,
    line_spacing_min=TT68_RULES.body.line_spacing[0],
    line_spacing_max=TT68_RULES.body.line_spacing[1],
    line_spacing_default=_FIXER_LINE_SPACING,
    space_after_pt_min=TT68_RULES.body.space_after_pt_min,
    space_after_pt_default=TT68_RULES.body.space_after_pt_min,
    first_line_indent_mm_min=TT68_RULES.body.indent_mm[0],
    first_line_indent_mm_max=TT68_RULES.body.indent_mm[1],
    # Mục II.6.b cho phép 10 mm hoặc 12,7 mm. Công cụ sửa giữ 12,7 mm.
    first_line_indent_mm_default=TT68_RULES.body.indent_mm[1],
    national_motto_top=TT68_RULES.national_name.text,
    national_motto_sub=TT68_RULES.national_motto.text,
    motto_rule=_rule_line(TT68_RULES.national_motto),
    issuing_agency_rule=_rule_line(TT68_RULES.issuing_agency),
    abstract_rule=_rule_line(TT68_RULES.subject),
)
