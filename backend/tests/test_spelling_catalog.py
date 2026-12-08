"""The owned catalog stays inside the decree text already stored in the repo."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "data" / "spelling" / "vi-admin" / "catalog.json"
SCHEMA_PATH = ROOT / "data" / "spelling" / "vi-admin" / "schema.json"

PERSON_NAMES = {"Trần Quốc Toản", "Quang Trung"}
TABLE_SAMPLE_ENTRIES = {"punct.dateline", "punct.symbol-tight", "punct.recipient"}
SPECIAL_FORMS = {"Thủ đô Hà Nội", "Thành phố Hồ Chí Minh"}
UNDECIDED = (
    "thành phố Hà Nội",
    "Thành phố Hà Nội",
    "sông Hồng",
    "Sông Hồng",
    "đèo Hải Vân",
    "Đèo Hải Vân",
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve(node: dict, root: dict) -> dict:
    if "$ref" not in node:
        return node
    target: dict = root
    for part in node["$ref"][2:].split("/"):
        target = target[part]
    return target


def _fails(instance, schema: dict, root: dict) -> bool:
    try:
        _validate(instance, schema, root)
    except AssertionError:
        return True
    return False


def _validate(instance, schema: dict, root: dict) -> None:
    schema = _resolve(schema, root)
    if "allOf" in schema:
        for sub in schema["allOf"]:
            _validate(instance, sub, root)
    if "if" in schema and not _fails(instance, schema["if"], root):
        if "then" in schema:
            _validate(instance, schema["then"], root)
    if "const" in schema:
        assert instance == schema["const"]
    if "enum" in schema:
        assert instance in schema["enum"]
    expected = schema.get("type")
    if expected == "object" or "properties" in schema or "required" in schema:
        assert isinstance(instance, dict)
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            assert set(instance) <= set(properties)
        for key in schema.get("required", []):
            assert key in instance
        for key, sub in properties.items():
            if key in instance:
                _validate(instance[key], sub, root)
        return
    if expected == "array" or "minItems" in schema or "maxItems" in schema or "items" in schema:
        assert isinstance(instance, list)
        assert len(instance) >= schema.get("minItems", 0)
        if "maxItems" in schema:
            assert len(instance) <= schema["maxItems"]
        item_schema = schema.get("items")
        if item_schema is not None:
            for item in instance:
                _validate(item, item_schema, root)
        return
    if expected == "string" or "minLength" in schema or "maxLength" in schema or "pattern" in schema:
        assert isinstance(instance, str)
        assert len(instance) >= schema.get("minLength", 0)
        if "maxLength" in schema:
            assert len(instance) <= schema["maxLength"]
        if "pattern" in schema:
            assert re.search(schema["pattern"], instance)
        return
    if expected is not None:
        raise AssertionError(expected)


def _vi_du_forms(quote: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r"(?:Ví dụ|Thí dụ)\s*:\s*(.+?)(?:\.\.\.|…|$)", quote, flags=re.S):
        blob = re.split(r"\s{2,}|Tên địa lý|Trường hợp|Đối với", match.group(1).strip())[0]
        for piece in blob.split(","):
            piece = piece.strip(" .;")
            if piece and piece not in found:
                found.append(piece)
    return found


def _place_example_agrees(text: str) -> bool:
    if text in SPECIAL_FORMS:
        return True
    if " " not in text and "-" in text:
        return text[0].isupper()
    seen_proper = False
    for word in text.split():
        head = word[0]
        if head.isdigit() or head.isupper():
            seen_proper = True
            continue
        if head.islower() and not seen_proper:
            continue
        return False
    return seen_proper


def test_catalog_matches_schema():
    schema = _load(SCHEMA_PATH)
    catalog = _load(CATALOG_PATH)
    _validate(catalog, schema, schema)


def test_entry_ids_are_unique():
    catalog = _load(CATALOG_PATH)
    ids = [entry["id"] for entry in catalog["entries"]]
    assert len(ids) == len(set(ids))
    source_ids = [source["id"] for source in catalog["sources"]]
    assert len(source_ids) == len(set(source_ids))


def test_every_entry_cites_nd30_or_qd240():
    catalog = _load(CATALOG_PATH)
    known = {source["id"] for source in catalog["sources"]}
    assert known == {"nd30-2020", "qd240-1984", "owner-2026-12-08"}
    for entry in catalog["entries"]:
        assert set(entry["source_ids"]) <= known
        locator = entry["source_locator"]
        if "nd30-2020" in entry["source_ids"]:
            assert re.search(r"Phụ lục\s+[IVX]+|Điều\s+\d+", locator)
            assert re.search(r"Mục|điểm|Điều\s+\d+", locator)
        if "qd240-1984" in entry["source_ids"]:
            assert re.search(r"Điều\s+\d+|Quy định kèm theo|điểm\s+[0-9a-zđ.]+", locator, re.I)
        if "owner-2026-12-08" in entry["source_ids"]:
            assert "Khánh Trần" in locator
            assert "Không phải câu Công báo" in entry["statement"]


def test_disposition_stays_reference():
    catalog = _load(CATALOG_PATH)
    assert catalog["disposition"] == "reference"
    assert {entry["disposition"] for entry in catalog["entries"]} == {"reference"}


def test_vi_du_forms_are_the_quoted_examples():
    catalog = _load(CATALOG_PATH)
    for entry in catalog["entries"]:
        forms = [form for form in _vi_du_forms(entry.get("source_quote") or "") if form not in PERSON_NAMES]
        if not forms:
            continue
        examples = [example["text"] for example in entry.get("examples") or []]
        assert set(examples) == set(forms)
        assert PERSON_NAMES.isdisjoint(examples)


def test_quoted_examples_agree_with_the_rule_and_not_their_case_flip():
    catalog = _load(CATALOG_PATH)
    listed = {
        example["text"]
        for entry in catalog["entries"]
        for example in entry.get("examples") or []
    }
    for entry in catalog["entries"]:
        for example in entry.get("examples") or []:
            text = example["text"]
            assert example["role"] == "quoted"
            quote = entry.get("source_quote") or ""
            if text not in quote:
                assert entry["id"] in TABLE_SAMPLE_ENTRIES
            if entry["group"] == "place-name-capitalization" or entry["id"] == "place.qd240.syllables":
                assert _place_example_agrees(text), text
                flipped = (text[0].lower() if text[0].isupper() else text[0].upper()) + text[1:]
                assert flipped.casefold() == text.casefold()
                assert flipped not in listed
            if entry["id"] == "punct.dateline":
                place, _, rest = text.partition(",")
                assert rest.strip().startswith("ngày")
                assert place in {"Hà Nội", "Thành phố Hồ Chí Minh"}
            if entry["id"] == "punct.symbol-tight":
                assert re.fullmatch(r"Số: \d+/[A-ZĐ0-9]+(?:-[A-ZĐ0-9]+)+", text)
            if entry["id"] == "punct.recipient":
                assert text.startswith("Kính gửi:") or (
                    text.startswith("- ") and text.endswith((";", "."))
                )


def test_special_forms_are_only_the_two_printed_names():
    catalog = _load(CATALOG_PATH)
    entry = next(item for item in catalog["entries"] if item["id"] == "place.special-cases")
    assert {example["text"] for example in entry["examples"]} == SPECIAL_FORMS
    for form in SPECIAL_FORMS:
        assert form in entry["source_quote"]


def test_owner_decisions_are_established_and_not_gazette_sentences():
    catalog = _load(CATALOG_PATH)
    by_id = {entry["id"]: entry for entry in catalog["entries"]}
    decided = {
        "place.hanoi-generic-form": "thành phố Hà Nội",
        "place.terrain-unlisted": "đèo Hải Vân",
        "cap.after-colon": "dấu hai chấm",
        "cap.line-break": "đoạn mới",
        "cap.unlisted-marks": "dấu phẩy",
    }
    for entry_id, marker in decided.items():
        entry = by_id[entry_id]
        assert entry["certainty"] == "established"
        assert entry["disposition"] == "reference"
        assert "owner-2026-12-08" in entry["source_ids"]
        assert "Không phải câu Công báo" in entry["statement"]
        assert marker in entry["statement"] or marker in entry.get("source_quote", "")
    hanoi = {example["text"] for example in by_id["place.hanoi-generic-form"]["examples"]}
    assert hanoi == {"thành phố Hà Nội"}
    terrain = {example["text"] for example in by_id["place.terrain-unlisted"]["examples"]}
    assert terrain == {"sông Hồng", "đèo Hải Vân"}
    assert "Thành phố Hà Nội" not in hanoi
    spacing = by_id["punct.body-spacing"]
    assert spacing["certainty"] == "uncertain"
    assert "owner-2026-12-08" not in spacing["source_ids"]


def test_dateline_and_symbol_statements_follow_their_quotes():
    catalog = _load(CATALOG_PATH)
    by_id = {entry["id"]: entry for entry in catalog["entries"]}
    dateline = by_id["punct.dateline"]
    assert "dấu phẩy" in dateline["statement"]
    assert "viết hoa" in dateline["statement"]
    assert "viết hoa" in dateline["source_quote"]
    symbol = by_id["punct.symbol-tight"]
    assert "hai chấm" in symbol["statement"]
    assert "không cách chữ" in symbol["statement"]
    assert "không cách chữ" in symbol["source_quote"]


def test_catalog_does_not_label_tt_183_or_invent_body_spacing():
    raw = CATALOG_PATH.read_text(encoding="utf-8")
    assert "183" not in raw
    catalog = _load(CATALOG_PATH)
    spacing = next(entry for entry in catalog["entries"] if entry["id"] == "punct.body-spacing")
    assert spacing["certainty"] == "uncertain"
    assert not spacing.get("examples")


def test_print_errors_are_not_rules():
    catalog = _load(CATALOG_PATH)
    by_id = {entry["id"]: entry for entry in catalog["entries"]}
    can_cu = by_id["punct.can-cu"]
    assert "chẩm" in can_cu["source_quote"]
    assert "chẩm" not in can_cu["statement"]
    region = by_id["place.region"]
    assert "Cấu tạo" in region["source_quote"]
    assert "Cấu tạo" not in region["statement"]
