"""Giá trị thể thức quân sự trích Thông tư 68/2023/TT-BQP.

Kỳ vọng viết từ bản OCR và bản đối chiếu ảnh, không lấy từ mã hiện tại.
"""

from __future__ import annotations

from io import BytesIO

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt

from fastapi.testclient import TestClient

from app.engine.analyzer import analyze_docx_bytes
from app.main import app
from app.standards import bqp, get_standard, list_standards

BODY = "Cơ quan hoàn thành báo cáo quý I theo đúng tiến độ được giao trong kế hoạch."


def _rules():
    found = getattr(bqp, "TT68_RULES", None)
    assert found is not None
    return found


def _body_docx(size_pt: float) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(15)
    paragraph = doc.add_paragraph(BODY)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.first_line_indent = Mm(12.7)
    run = paragraph.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_registry_replaces_circular_183_with_tt68():
    ids = {item.id for item in list_standards()}
    assert ids == {"nd30_2020", "bqp_tt68_2023"}
    with pytest.raises(ValueError):
        get_standard("bqp_183_2020")


def test_standards_api_lists_tt68_and_drops_circular_183():
    response = TestClient(app).get("/api/standards")
    assert response.status_code == 200
    listed = {item["id"]: item for item in response.json()["standards"]}
    assert set(listed) == {"nd30_2020", "bqp_tt68_2023"}
    military = listed["bqp_tt68_2023"]
    assert military["short_name"] == "TT 68/2023/TT-BQP"
    assert military["reference"] == "Phụ lục I, Thông tư 68/2023/TT-BQP"
    assert "183" not in military["name"]
    assert "183" not in military["description"]


def test_instrument_identity_quotes_dieu_2():
    rules = _rules()
    standard = get_standard("bqp_tt68_2023")
    assert rules.number == "68/2023/TT-BQP"
    assert rules.issued_on == "25/9/2023"
    assert rules.effective_on == "09/11/2023"
    assert rules.replaces == (
        "Thông tư 22/2021/TT-BQP",
        "Thông tư 217/2013/TT-BQP",
    )
    assert rules.identity_reference == "Thông tư 68/2023/TT-BQP, Điều 2"
    assert standard.id == "bqp_tt68_2023"
    assert standard.short_name == "TT 68/2023/TT-BQP"
    assert "68/2023/TT-BQP" in standard.reference
    assert "183" not in standard.name
    assert "183" not in standard.reference
    assert "183" not in standard.short_name


def test_fixed_component_sizes_quote_phu_luc_i():
    rules = _rules()
    quoted = {
        "national_name": (13, True, False, True, "II.1.a"),
        "national_motto": (13, True, False, False, "II.1.b"),
        "supervising_agency": (13, False, False, True, "II.2.b"),
        "issuing_agency": (13, True, False, True, "II.2.b"),
        "document_symbol": (13, False, False, False, "II.3.c"),
        "place_and_date": (13, False, True, False, "II.4"),
        "document_type": (14, True, False, True, "II.5.b"),
        "subject": (14, True, False, False, "II.5.b"),
        "letter_subject": (12, False, False, False, "II.5.b"),
        "body": (14, False, False, False, "II.6.b"),
        "signing_authority": (14, True, False, True, "II.7.đ"),
        "signer_name": (14, True, False, False, "II.7"),
        "salutation": (14, False, False, False, "II.9"),
        "recipients_label": (12, True, True, False, "II.9.đ"),
        "recipients_list": (11, False, False, False, "II.9.đ"),
        "page_number": (14, False, False, False, "I.7"),
        "urgency_stamp": (13, True, False, True, "III.2.b"),
    }
    for name, (size, bold, italic, uppercase, cite) in quoted.items():
        spec = getattr(rules, name)
        assert spec.size_pt == size
        assert spec.bold is bold
        assert spec.italic is italic
        assert spec.uppercase is uppercase
        assert cite in spec.reference
        assert "Phụ lục I" in spec.reference


def test_signer_name_includes_rank_and_omits_academic_title():
    rules = _rules()
    signer = rules.signer_name
    assert signer.includes_rank is True
    assert signer.omit_academic_title is True
    assert signer.academic_title_exception == "văn bản khoa học, văn bằng, chứng chỉ"
    assert "II.7" in signer.reference
    assert rules.signing_authority.marks == ("TM.", "Q.", "KT.", "TL.", "TUQ.")
    assert rules.national_name.text == "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
    assert rules.national_motto.text == "Độc lập - Tự do - Hạnh phúc"
    assert rules.national_motto.underline == (1.0, 1.0)
    assert rules.issuing_agency.underline == (1 / 3, 1 / 2)
    assert rules.subject.underline == (1 / 3, 1 / 3)
    assert rules.subject.underline_approximate is True
    assert rules.letter_subject.space_before_pt == 6
    assert rules.recipients_label.text == "Nơi nhận"
    assert rules.salutation.text == "Kính gửi"


def test_urgency_levels_include_scheduled_hoa_toc():
    rules = _rules()
    assert rules.urgency_levels == (
        "Thượng khẩn",
        "Khẩn",
        "Hỏa tốc hẹn giờ",
        "Hỏa tốc",
    )
    assert "III.2.b" in rules.urgency_reference


def test_abbreviations_include_giay_cong_tac_gct():
    rules = _rules()
    assert ("Giấy công tác", "GCT") in rules.type_abbreviations
    assert "Công văn" not in {name for name, _abbr in rules.type_abbreviations}
    assert set(rules.copy_abbreviations) == {
        ("Bản sao y", "SY"),
        ("Bản sao lục", "SL"),
        ("Bản trích sao", "TrS"),
    }
    assert "Phụ lục III" in rules.abbreviation_reference
    assert "mục I" in rules.abbreviation_reference


def test_page_font_and_recto_margins_quote_muc_i():
    rules = _rules()
    standard = get_standard("bqp_tt68_2023")
    assert rules.page_width_mm == 210
    assert rules.page_height_mm == 297
    assert "I.1" in rules.page_reference
    assert standard.page_width_mm == 210
    assert standard.page_height_mm == 297
    assert rules.font_name == "Times New Roman"
    assert "TCVN 6909:2001" in rules.font_reference
    assert "đen" in rules.font_reference
    assert standard.font_name == "Times New Roman"
    recto = rules.margins_recto
    assert (recto.top_mm_min, recto.top_mm_max) == (20, 25)
    assert (recto.bottom_mm_min, recto.bottom_mm_max) == (20, 25)
    assert (recto.left_mm_min, recto.left_mm_max) == (30, 35)
    assert (recto.right_mm_min, recto.right_mm_max) == (15, 20)
    assert "I.3.a" in recto.reference
    assert standard.margins.left_mm_min == 30
    assert standard.margins.right_mm_min == 15
    verso = rules.margins_verso
    assert (verso.top_mm_min, verso.top_mm_max) == (20, 25)
    assert (verso.bottom_mm_min, verso.bottom_mm_max) == (20, 25)
    assert (verso.left_mm_min, verso.left_mm_max) == (15, 20)
    assert (verso.right_mm_min, verso.right_mm_max) == (30, 35)
    assert "I.3.a" in verso.reference


def test_body_paragraph_quotes_indent_spacing_without_a_115_default():
    body = _rules().body
    standard = get_standard("bqp_tt68_2023")
    assert body.indent_mm == (10, 12.7)
    assert body.space_after_pt_min == 6
    assert body.line_spacing == (1, 1.5)
    assert "II.6.b" in body.reference
    assert standard.body_size_pt_min == 14
    assert standard.body_size_pt_max == 14
    assert standard.body_size_pt_default == 14
    assert standard.first_line_indent_mm_min == 10
    assert standard.first_line_indent_mm_max == 12.7
    assert standard.space_after_pt_min == 6
    assert standard.line_spacing_min == 1
    assert standard.line_spacing_max == 1.5
    assert 1.15 not in body.line_spacing


def test_legal_basis_has_no_leading_dash_and_no_final_mark():
    basis = _rules().legal_basis
    assert basis.size_pt == 14
    assert basis.italic is True
    assert basis.leading_dash is False
    assert basis.final_punctuation is None
    assert "II.6.a" in basis.reference


def test_open_points_stay_unspecified():
    rules = _rules()
    assert rules.body.terminal_mark is None
    topics = {item.topic: item for item in rules.open_points}
    assert set(topics) == {
        "legal_basis_final_punctuation",
        "body_terminal_mark",
        "copy_samples_21_22",
    }
    assert topics["copy_samples_21_22"].last_defined_sample == 20
    assert topics["copy_samples_21_22"].cited_missing_samples == (21, 22)
    assert "Phụ lục III" in topics["copy_samples_21_22"].citation


def test_nd30_body_range_stays_13_to_14():
    nd30 = get_standard("nd30_2020")
    assert nd30.body_size_pt_min == 13
    assert nd30.body_size_pt_max == 14
    assert nd30.id == "nd30_2020"


def test_thirteen_point_body_is_an_error_only_under_tt68():
    raw = _body_docx(13)
    military = analyze_docx_bytes(raw, "co-chu-13.docx", get_standard("bqp_tt68_2023"))
    font_issues = [issue for issue in military.issues if issue.rule_id == "font_size"]
    assert len(font_issues) == 1
    assert font_issues[0].expected_value == "14pt"
    assert "68/2023/TT-BQP" in font_issues[0].reference
    assert "183" not in font_issues[0].reference

    civilian = analyze_docx_bytes(raw, "co-chu-13.docx", get_standard("nd30_2020"))
    assert "font_size" not in {issue.rule_id for issue in civilian.issues}


def test_face_margin_does_not_accept_the_verso_left_edge():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(15)
    section.right_margin = Mm(35)
    paragraph = doc.add_paragraph(BODY)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.first_line_indent = Mm(12.7)
    run = paragraph.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    buf = BytesIO()
    doc.save(buf)
    result = analyze_docx_bytes(buf.getvalue(), "le-mat-sau.docx", get_standard("bqp_tt68_2023"))
    assert "margin_left" in {issue.rule_id for issue in result.issues}


def test_fourteen_point_body_passes_tt68_size_check():
    raw = _body_docx(14)
    result = analyze_docx_bytes(raw, "co-chu-14.docx", get_standard("bqp_tt68_2023"))
    assert "font_size" not in {issue.rule_id for issue in result.issues}


def test_rules_do_not_cite_circular_183():
    blob = repr(_rules())
    standard = get_standard("bqp_tt68_2023")
    blob += standard.name + standard.short_name + standard.reference + standard.description
    assert "183" not in blob
