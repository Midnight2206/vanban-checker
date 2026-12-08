"""Read-only spelling warnings. Uncertain catalog items never become a correction."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.engine.spelling_check import check_docx_bytes, check_paragraphs

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads(
    (ROOT / "data" / "spelling" / "vi-admin" / "catalog.json").read_text(encoding="utf-8")
)
EXAMPLES = {
    example["text"]
    for entry in CATALOG["entries"]
    for example in entry.get("examples") or []
}
MANUAL = "cần kiểm tra thủ công"


def _warnings(text: str, entry_id: str | None = None):
    report = check_paragraphs([text])
    hits = report.warnings
    if entry_id is not None:
        hits = [hit for hit in hits if hit.entry_id == entry_id]
    return hits


def _manual(text: str, entry_id: str | None = None):
    report = check_paragraphs([text])
    hits = report.manual_checks
    if entry_id is not None:
        hits = [hit for hit in hits if hit.entry_id == entry_id]
    return hits


def _assert_located(text: str, hit) -> None:
    assert hit.paragraph_index == 1
    assert text[hit.start : hit.end] == hit.excerpt
    assert hit.excerpt
    assert hit.quoted_form is None or hit.quoted_form in EXAMPLES
    assert hit.message != text


@pytest.mark.parametrize(
    ("text", "entry_id", "quoted"),
    [
        ("Thành phố Thái Nguyên", "place.admin-unit.generic-lowercase", "thành phố Thái Nguyên"),
        ("Tỉnh Nam Định", "place.admin-unit.generic-lowercase", "tỉnh Nam Định"),
        ("quận 1", "place.admin-unit.generic-capitalized", "Quận 1"),
        ("phường Điện Biên Phủ", "place.admin-unit.generic-capitalized", "Phường Điện Biên Phủ"),
        ("thủ đô Hà Nội", "place.special-cases", "Thủ đô Hà Nội"),
        ("thành phố Hồ Chí Minh", "place.special-cases", "Thành phố Hồ Chí Minh"),
        ("cửa Lò", "place.terrain", "Cửa Lò"),
        ("Biển Cửa Lò", "place.terrain", "biển Cửa Lò"),
        ("vũng Tàu", "place.terrain", "Vũng Tàu"),
        ("Sông Vàm Cỏ", "place.terrain", "sông Vàm Cỏ"),
        ("Chợ Bến Thành", "place.terrain", "chợ Bến Thành"),
        ("tây Bắc", "place.region", "Tây Bắc"),
        ("bắc Kinh", "place.foreign", "Bắc Kinh"),
        ("mát-xcơ-va", "place.foreign", "Mát-xcơ-va"),
        ("men-bơn", "place.foreign", "Men-bơn"),
        ("Thành phố Hà Nội", "place.hanoi-generic-form", "thành phố Hà Nội"),
        ("Sông Hồng", "place.terrain-unlisted", "sông Hồng"),
        ("Đèo Hải Vân", "place.terrain-unlisted", "đèo Hải Vân"),
    ],
)
def test_wrong_case_warns_with_the_quoted_form(text, entry_id, quoted):
    hits = _warnings(text, entry_id)
    assert len(hits) == 1
    hit = hits[0]
    _assert_located(text, hit)
    assert hit.certainty == "established"
    assert hit.quoted_form == quoted
    assert hit.excerpt.casefold() == quoted.casefold()
    assert _manual(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "thành phố Thái Nguyên",
        "tỉnh Nam Định",
        "Quận 1",
        "Phường Điện Biên Phủ",
        "Thủ đô Hà Nội",
        "Thành phố Hồ Chí Minh",
        "Cửa Lò",
        "Vũng Tàu",
        "Lạch Trường",
        "Vàm Cỏ",
        "Cầu Giấy",
        "biển Cửa Lò",
        "chợ Bến Thành",
        "sông Vàm Cỏ",
        "vịnh Hạ Long",
        "thành phố Hà Nội",
        "sông Hồng",
        "đèo Hải Vân",
        "Tây Bắc",
        "Đông Bắc",
        "Bắc Bộ",
        "Bắc Kinh",
        "Bình Nhưỡng",
        "Mát-xcơ-va",
        "Men-bơn",
        "Hà Nội",
        "Xem bình trị thiên",
        "Xem anh em làm việc theo pháp luật",
        "Xem được Cấu tạo bằng từ chỉ phương hướng",
        "Xem được cấu tạo bằng từ chỉ phương hướng",
    ],
)
def test_quoted_forms_and_out_of_scope_text_do_not_warn(text):
    assert _warnings(text) == []
    assert _manual(text) == []


def test_thu_do_ha_noi_is_not_rewritten_to_the_owner_form():
    assert _warnings("Thủ đô Hà Nội") == []
    assert _warnings("Thành phố Hồ Chí Minh") == []


@pytest.mark.parametrize(
    "text",
    [
        "Xong. Hôm nay",
        "Xong? Hôm nay",
        "Xong! Hôm nay",
        "Xong: Hôm nay",
        "TP. hà nội",
    ],
)
def test_marks_the_decree_does_not_list_are_not_sentence_warnings(text):
    assert _warnings(text, "cap.sentence-end") == []
    assert _warnings(text, "cap.after-colon") == []
    assert _warnings(text, "cap.unlisted-marks") == []


def test_lowercase_after_sentence_stop_warns_without_a_rewritten_sentence():
    text = "Xong. hôm nay"
    hits = _warnings(text, "cap.sentence-end")
    assert len(hits) == 1
    hit = hits[0]
    _assert_located(text, hit)
    assert hit.excerpt == "h"
    assert hit.quoted_form is None
    assert "Hôm" not in hit.message


@pytest.mark.parametrize("text", ["Xong? hôm nay", "Xong! hôm nay"])
def test_question_and_exclamation_use_the_same_sentence_rule(text):
    hits = _warnings(text, "cap.sentence-end")
    assert len(hits) == 1
    assert hits[0].excerpt == "h"


def test_a_new_paragraph_capitalizes_its_first_letter():
    hits = _warnings("hôm nay họp", "cap.line-break")
    assert len(hits) == 1
    assert hits[0].excerpt == "h"
    assert "Không phải câu Công báo" in hits[0].message or "chủ dự án" in hits[0].message
    assert _warnings("Hôm nay họp", "cap.line-break") == []
    assert _warnings("thành phố Thái Nguyên", "cap.line-break") == []


def test_owner_punctuation_rules_do_not_touch_body_spacing():
    colon = _warnings("Xong: hôm nay", "cap.after-colon")
    assert len(colon) == 1
    assert colon[0].excerpt == "h"
    assert "chủ dự án" in colon[0].message
    assert _warnings("Xong: Hôm nay", "cap.after-colon") == []
    label = _warnings("Kính gửi: bộ Nội vụ", "cap.after-colon")
    assert len(label) == 1
    assert label[0].excerpt == "b"
    comma = _warnings("Xong, Hôm nay", "cap.unlisted-marks")
    assert len(comma) == 1
    assert comma[0].excerpt == "H"
    semicolon = _warnings("Xong; Hôm nay", "cap.unlisted-marks")
    assert len(semicolon) == 1
    assert _warnings("Xong, hôm nay", "cap.unlisted-marks") == []
    assert _warnings("Xong; hôm nay", "cap.unlisted-marks") == []
    assert _warnings("Xong, Hà Nội", "cap.unlisted-marks") == []
    assert _warnings("chữ,chữ", "punct.body-spacing") == []
    assert _manual("chữ , chữ", "punct.body-spacing") == []


def test_dateline_samples_and_their_violations():
    assert _warnings("Hà Nội, ngày 05 tháng 01 năm 2020") == []
    assert _warnings("Thành phố Hồ Chí Minh, ngày 29 tháng 6 năm 2019") == []

    wrong_case = _warnings("hà nội, ngày 05 tháng 01 năm 2020", "punct.dateline")
    assert len(wrong_case) == 1
    assert wrong_case[0].quoted_form == "Hà Nội, ngày 05 tháng 01 năm 2020"

    missing_comma = _warnings("Hà Nội ngày 05 tháng 01 năm 2020", "punct.dateline")
    assert len(missing_comma) == 1
    assert missing_comma[0].quoted_form == "Hà Nội, ngày 05 tháng 01 năm 2020"
    assert "," not in missing_comma[0].excerpt

    ho_chi_minh = _warnings("Thành phố Hồ Chí Minh ngày 29 tháng 6 năm 2019", "punct.dateline")
    assert len(ho_chi_minh) == 1
    assert ho_chi_minh[0].quoted_form == "Thành phố Hồ Chí Minh, ngày 29 tháng 6 năm 2019"

    assert _warnings("Cơ quan hoàn thành ngày 05 tháng 01 năm 2020", "punct.dateline") == []


def test_symbol_spacing_and_missing_colon():
    assert _warnings("Số: 15/QĐ-BNV") == []
    assert _warnings("Số: 05/BNV-VP") == []
    assert _warnings("Số: 12/UBND-VX") == []
    spaced = _warnings("Số: 15 / QĐ-BNV", "punct.symbol-tight")
    assert len(spaced) == 1
    assert spaced[0].quoted_form == "Số: 15/QĐ-BNV"
    hyphen = _warnings("Số: 15/QĐ - BNV", "punct.symbol-tight")
    assert len(hyphen) == 1
    missing = _warnings("Số 15/QĐ-BNV", "punct.symbol-tight")
    assert len(missing) == 1
    assert missing[0].quoted_form == "Số: 15/QĐ-BNV"
    short = _warnings("Số: 5/BNV-VP", "punct.symbol-tight")
    assert len(short) == 1
    assert short[0].quoted_form == "Số: 05/BNV-VP"
    other = _warnings("Số: 5/QĐ-BNV", "punct.symbol-tight")
    assert len(other) == 1
    assert other[0].quoted_form is None


def test_recipient_labels_need_a_colon_and_ordinary_luu_y_does_not():
    assert _warnings("Kính gửi: Bộ Nội vụ") == []
    assert _warnings("- Lưu: VT, TCCB.") == []
    assert _warnings("- Bộ Nội vụ;") == []
    missing = _warnings("Kính gửi Bộ Nội vụ", "punct.recipient")
    assert len(missing) == 1
    assert missing[0].quoted_form == "Kính gửi: Bộ Nội vụ"
    luu = _warnings("- Lưu VT, TCCB.", "punct.recipient")
    assert len(luu) == 1
    assert luu[0].quoted_form == "- Lưu: VT, TCCB."
    where = _warnings("Nơi nhận Bộ Nội vụ", "punct.recipient")
    assert len(where) == 1
    assert where[0].quoted_form is None
    assert _warnings("Lưu ý cuộc họp ngày mai.") == []


def test_can_cu_line_needs_a_terminal_mark_without_adopting_the_misprint():
    assert _warnings("Căn cứ Luật Tổ chức chính quyền địa phương;") == []
    assert _warnings("Căn cứ Luật Tổ chức chính quyền địa phương.") == []
    hits = _warnings("Căn cứ Luật Tổ chức chính quyền địa phương", "punct.can-cu")
    assert len(hits) == 1
    assert hits[0].quoted_form is None
    assert "chẩm" not in hits[0].message


def test_motto_keeps_spaces_around_the_hyphen():
    assert _warnings("Độc lập - Tự do - Hạnh phúc") == []
    tight = _warnings("Độc lập-Tự do-Hạnh phúc", "punct.motto-hyphen")
    assert len(tight) == 1
    assert tight[0].quoted_form == "Độc lập - Tự do - Hạnh phúc"
    lower = _warnings("độc lập - tự do - hạnh phúc", "punct.motto-hyphen")
    assert len(lower) == 1
    assert lower[0].quoted_form == "Độc lập - Tự do - Hạnh phúc"


def test_body_spacing_is_not_a_warning():
    assert _warnings("Xong chữ,chữ") == []
    assert _warnings("Xong chữ , chữ") == []
    assert _manual("Xong chữ , chữ", "punct.body-spacing") == []


def test_locations_use_paragraph_numbers_and_do_not_rewrite_the_list():
    paragraphs = ["Đủ rồi.", "Họp tại Thành phố Thái Nguyên xong."]
    snapshot = list(paragraphs)
    report = check_paragraphs(paragraphs)
    assert paragraphs == snapshot
    assert not hasattr(report, "corrected_text")
    assert len(report.warnings) == 1
    hit = report.warnings[0]
    assert hit.paragraph_index == 2
    assert paragraphs[1][hit.start : hit.end] == hit.excerpt
    assert hit.excerpt == "Thành phố Thái Nguyên"


def test_docx_bytes_are_not_returned_as_a_rewritten_file():
    from io import BytesIO

    from docx import Document

    document = Document()
    document.add_paragraph("Thành phố Thái Nguyên")
    buffer = BytesIO()
    document.save(buffer)
    raw = buffer.getvalue()
    report = check_docx_bytes(raw)
    assert report.warnings[0].entry_id == "place.admin-unit.generic-lowercase"
    assert not hasattr(report, "docx_base64")
    assert raw[:2] == b"PK"
