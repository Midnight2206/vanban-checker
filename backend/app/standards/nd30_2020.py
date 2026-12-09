from __future__ import annotations

from app.standards.base import ComponentFormat, DocumentStandard, MarginRule, PageNumberRule, RuleLine

_APPENDIX = "Phụ lục I, Nghị định 30/2020/NĐ-CP"

ND30_2020 = DocumentStandard(
    id="nd30_2020",
    name="Nghị định 30/2020/NĐ-CP về công tác văn thư",
    short_name="NĐ 30/2020/NĐ-CP",
    reference="Phụ lục I, Nghị định 30/2020/NĐ-CP",
    description="Quy chuẩn thể thức và kỹ thuật trình bày văn bản hành chính nhà nước.",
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
    body_size_pt_min=13.0,
    body_size_pt_max=14.0,
    body_size_pt_default=14.0,
    # Phần I, Mục II, khoản 6, điểm e: khoảng cách giữa các dòng tối thiểu là dòng đơn,
    # tối đa là 1,5 lines. 1.15 is the existing fixer default inside that range.
    # The decree does not name 1.15; do not replace it without asking.
    line_spacing_min=1.0,
    line_spacing_max=1.5,
    line_spacing_default=1.15,
    line_spacing_reference=f"{_APPENDIX}, Phần I, Mục II, khoản 6, điểm e",
    space_after_pt_min=6.0,
    space_after_pt_default=6.0,
    first_line_indent_mm_min=10.0,
    first_line_indent_mm_max=12.7,
    first_line_indent_mm_default=12.7,
    # Mục 3.c: từ "Số" rồi dấu hai chấm. Mục 9: nhãn "Nơi nhận". Mục 5: trích yếu công văn sau "V/v".
    document_symbol_prefix="Số:",
    recipients_label="Nơi nhận",
    document_title_prefix="V/v",
    salutation_prefix="Kính gửi",
    # Phụ lục I mục 7 không giới hạn số ký tự. Ngưỡng này chỉ để không đoán chữ ký cho một đoạn dài.
    signature_max_chars=80,
    required_components=(
        "national_name",
        "national_motto",
        "document_symbol",
        "recipients",
        "signature",
    ),
    # Mục 1.a, Mục V: in hoa, 12–13, đứng, đậm. Cỡ 13 đi với tiêu ngữ 14 (chú thích Mục V).
    # Căn "bên phải" là vị trí ô, không phải một căn lề đoạn; alignment để trống.
    national_name_format=ComponentFormat(
        size_pt_min=12,
        size_pt_max=13,
        size_pt_default=13,
        bold=True,
        italic=False,
        alignment=None,
        reference=f"{_APPENDIX}, Mục 1.a và Mục V",
    ),
    # Mục 1.b, Mục V: in thường, 13–14, đứng, đậm, canh giữa dưới Quốc hiệu.
    national_motto_format=ComponentFormat(
        size_pt_min=13,
        size_pt_max=14,
        size_pt_default=14,
        bold=True,
        italic=False,
        alignment="center",
        reference=f"{_APPENDIX}, Mục 1.b và Mục V",
    ),
    # Mục 3.c, Mục V: cỡ 13, đứng, canh giữa dưới tên cơ quan.
    document_symbol_format=ComponentFormat(
        size_pt_min=13,
        size_pt_max=13,
        size_pt_default=13,
        bold=False,
        italic=False,
        alignment="center",
        reference=f"{_APPENDIX}, Mục 3.c và Mục V",
    ),
    # Mục 4.c, Mục V: 13–14, nghiêng. "Canh giữa so với Quốc hiệu" không đổi thành căn giữa trang.
    place_and_date_format=ComponentFormat(
        size_pt_min=13,
        size_pt_max=14,
        size_pt_default=14,
        bold=False,
        italic=True,
        alignment=None,
        reference=f"{_APPENDIX}, Mục 4.c và Mục V",
    ),
    # Mục 5, phần công văn: sau "V/v", 12–13, đứng, canh giữa dưới số và ký hiệu.
    document_title_format=ComponentFormat(
        size_pt_min=12,
        size_pt_max=13,
        size_pt_default=13,
        bold=False,
        italic=False,
        alignment="center",
        reference=f"{_APPENDIX}, Mục 5 và Mục V",
    ),
    # Mục 9.d ô 9b, Mục V: cỡ 12, nghiêng, đậm, sát lề trái.
    recipients_format=ComponentFormat(
        size_pt_min=12,
        size_pt_max=12,
        size_pt_default=12,
        bold=True,
        italic=True,
        alignment="left",
        reference=f"{_APPENDIX}, Mục 9.d và Mục V",
    ),
    # Mục 7.đ, Mục V: quyền hạn và chức vụ in hoa, 13–14, đứng, đậm.
    # Khối chữ ký nằm bên phải; căn trong ô không được đoán thành một căn lề.
    signature_format=ComponentFormat(
        size_pt_min=13,
        size_pt_max=14,
        size_pt_default=14,
        bold=True,
        italic=False,
        alignment=None,
        reference=f"{_APPENDIX}, Mục 7.đ và Mục V",
    ),
    # Mục 1.b: đường kẻ ngang, nét liền, dài bằng dòng chữ tiêu ngữ.
    # Mục 2.b names 1/3 to 1/2 and "cân đối". It does not name one length.
    # The fixer draws the lower bound the clause already states.
    # Mục 5.b gives the same range under the abstract of a document type.
    # The công văn sentence in that point does not give a line.
    # None of these points states a stroke weight, so none is stored.
    motto_rule=RuleLine(
        length_ratio_min=1.0,
        length_ratio_max=1.0,
        length_ratio_fix=1.0,
        centered=True,
        reference=f"{_APPENDIX}, Mục 1.b",
    ),
    issuing_agency_rule=RuleLine(
        length_ratio_min=1 / 3,
        length_ratio_max=1 / 2,
        length_ratio_fix=1 / 3,
        centered=True,
        reference=f"{_APPENDIX}, Mục 2.b",
    ),
    abstract_rule=RuleLine(
        length_ratio_min=1 / 3,
        length_ratio_max=1 / 2,
        length_ratio_fix=1 / 3,
        centered=True,
        reference=f"{_APPENDIX}, Mục 5.b",
    ),
    # Mục I khoản 7: đánh từ số 1, chữ số Ả Rập, 13–14, đứng, canh giữa phần lề trên,
    # không hiển thị số trang thứ nhất. Mục V cột mẫu dùng 14, nằm trong khoảng đó.
    page_number=PageNumberRule(
        start_number=1,
        show_from_page=2,
        position="header",
        alignment="center",
        size_pt_min=13,
        size_pt_max=14,
        size_pt_default=14,
        bold=False,
        italic=False,
        arabic=True,
        reference=f"{_APPENDIX}, Phần I, Mục I, khoản 7",
    ),
)
