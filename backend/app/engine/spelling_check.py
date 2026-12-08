"""Read the owned spelling catalog and return warnings. Never edit the text."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from docx import Document
from pydantic import BaseModel, Field

MANUAL_MESSAGE = "cần kiểm tra thủ công"
AMBIGUOUS_EXAMPLES = frozenset({"Anh", "Pháp"})
PHRASE_ENTRY_IDS = frozenset(
    {
        "place.admin-unit.generic-lowercase",
        "place.admin-unit.generic-capitalized",
        "place.special-cases",
        "place.terrain",
        "place.terrain-unlisted",
        "place.hanoi-generic-form",
        "place.region",
        "place.foreign",
    }
)
OWNER_DECIDED = (
    "place.hanoi-generic-form",
    "place.terrain-unlisted",
    "cap.after-colon",
    "cap.line-break",
    "cap.unlisted-marks",
)
UNCERTAIN_REQUIRED = ("punct.body-spacing",)
MESSAGES = {
    "place.admin-unit.generic-lowercase": (
        "Danh từ chung của đơn vị hành chính viết thường; tên riêng viết hoa từng âm tiết."
    ),
    "place.admin-unit.generic-capitalized": (
        "Danh từ chung viết hoa khi đi với số, tên người hoặc sự kiện."
    ),
    "place.special-cases": "Giữ đúng dạng đặc biệt Thủ đô Hà Nội và Thành phố Hồ Chí Minh.",
    "place.terrain": "Địa danh địa hình viết theo ví dụ của nghị định.",
    "place.region": "Tên vùng miền viết hoa chữ cái đầu mỗi âm tiết.",
    "place.foreign": "Địa danh nước ngoài viết theo ví dụ của nghị định.",
    "cap.sentence-end": "Viết hoa chữ cái đầu câu hoàn chỉnh sau dấu chấm, dấu hỏi hoặc dấu than.",
    "cap.after-colon": "Viết hoa chữ cái đầu sau dấu hai chấm. Quyết định của chủ dự án, không phải câu Công báo.",
    "cap.line-break": "Xuống dòng là đoạn mới: viết hoa chữ cái đầu đoạn. Quyết định của chủ dự án, không phải câu Công báo.",
    "cap.unlisted-marks": "Sau dấu phẩy và dấu chấm phẩy, viết thường chữ cái tiếp theo. Quyết định của chủ dự án, không phải câu Công báo.",
    "place.hanoi-generic-form": "Dạng đã chốt: thành phố Hà Nội. Quyết định của chủ dự án, không phải câu Công báo.",
    "place.terrain-unlisted": "Danh từ địa hình viết thường: sông Hồng, đèo Hải Vân. Quyết định của chủ dự án, không phải câu Công báo.",
    "punct.dateline": "Dòng ban hành viết hoa chữ cái đầu địa danh và có dấu phẩy sau địa danh.",
    "punct.symbol-tight": (
        "Sau Số có dấu hai chấm; số nhỏ hơn 10 có số 0 phía trước; "
        "gạch chéo và gạch nối trong ký hiệu không cách chữ."
    ),
    "punct.motto-hyphen": "Tiêu ngữ viết hoa chữ cái đầu mỗi cụm từ, gạch nối có cách chữ.",
    "punct.recipient": "Kính gửi, Nơi nhận và Lưu có dấu hai chấm.",
    "punct.can-cu": "Dòng căn cứ kết thúc bằng dấu chấm phẩy hoặc dấu chấm.",
}

_LETTER = "A-Za-zĐĂÂÊÔƠƯđăâêôơư0-9"
_SYMBOL = re.compile(
    rf"(?<!\w)Số(?P<gap>\s*:?\s*)(?P<body>\d+\s*/\s*[{_LETTER}]+(?:\s*-\s*[{_LETTER}]+)*)"
)
_WITH_COMMA = re.compile(
    r"^(?P<place>.+?),\s*ngày\s+(?P<date>\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4})\s*$"
)
_NO_COMMA = re.compile(
    r"^(?P<place>.+?)\s+ngày\s+(?P<date>\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4})\s*$"
)
_SENTENCE = re.compile(r"[.?!]([ \t]+)([^\W\d_])")
_COLON_LETTER = re.compile(r":([ \t]+)([^\W\d_])")
_COMMA_LETTER = re.compile(r"[,;]([ \t]+)([^\W\d_])")
_LUU = re.compile(r"^(-+\s*)?Lưu(?!\s*ý\b)(?!\s*:)")
_MOTTO = re.compile(
    r"(?<!\w)[Đđ]ộc\s+lập\s*-\s*[Tt]ự\s+do\s*-\s*[Hh]ạnh\s+phúc(?!\w)"
)


class SpellingHit(BaseModel):
    entry_id: str
    certainty: str
    message: str
    paragraph_index: int = Field(description="Chỉ số đoạn, bắt đầu từ 1.")
    start: int
    end: int
    excerpt: str
    quoted_form: str | None = None


class SpellingReport(BaseModel):
    warnings: list[SpellingHit]
    manual_checks: list[SpellingHit]


def catalog_path() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "data" / "spelling" / "vi-admin" / "catalog.json"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("data/spelling/vi-admin/catalog.json")


@lru_cache(maxsize=1)
def load_catalog() -> dict:
    catalog = json.loads(catalog_path().read_text(encoding="utf-8"))
    by_id = {entry["id"]: entry for entry in catalog["entries"]}
    for entry_id in UNCERTAIN_REQUIRED:
        entry = by_id.get(entry_id)
        if entry is None or entry["certainty"] != "uncertain":
            raise ValueError(entry_id)
    for entry_id in OWNER_DECIDED:
        entry = by_id.get(entry_id)
        if entry is None or entry["certainty"] != "established":
            raise ValueError(entry_id)
        if "Không phải câu Công báo" not in entry["statement"]:
            raise ValueError(entry_id)
    return catalog


def check_docx_bytes(data: bytes) -> SpellingReport:
    document = Document(BytesIO(data))
    return check_paragraphs([paragraph.text for paragraph in document.paragraphs])


def check_paragraphs(paragraphs: list[str]) -> SpellingReport:
    catalog = load_catalog()
    by_id = {entry["id"]: entry for entry in catalog["entries"]}
    phrases = _phrase_rules(catalog)
    lower_forms, upper_forms = _boundary_forms(catalog)
    dateline_samples = _examples(by_id["punct.dateline"])
    symbol_samples = _examples(by_id["punct.symbol-tight"])
    recipient_samples = _examples(by_id["punct.recipient"])
    warnings: list[SpellingHit] = []
    manual_checks: list[SpellingHit] = []
    for index, text in enumerate(paragraphs, start=1):
        if not text:
            continue
        _line_break_hits(text, index, lower_forms, warnings)
        _phrase_hits(text, index, phrases, [], warnings)
        _colon_hits(text, index, warnings)
        _comma_hits(text, index, upper_forms, warnings)
        _sentence_hits(text, index, warnings)
        _dateline_hits(text, index, dateline_samples, warnings)
        _symbol_hits(text, index, symbol_samples, warnings)
        _recipient_hits(text, index, recipient_samples, warnings)
        _can_cu_hits(text, index, warnings)
        motto = by_id.get("punct.motto-hyphen")
        if motto is not None and motto["certainty"] == "established":
            _motto_hits(text, index, _examples(motto), warnings)
    warnings.sort(key=_order)
    manual_checks.sort(key=_order)
    return SpellingReport(warnings=warnings, manual_checks=manual_checks)


def _examples(entry: dict) -> list[str]:
    return [example["text"] for example in entry.get("examples") or []]


def _order(hit: SpellingHit) -> tuple[int, int, str]:
    return (hit.paragraph_index, hit.start, hit.entry_id)


def _boundary_forms(catalog: dict) -> tuple[list[str], list[str]]:
    lower_forms: list[str] = []
    upper_forms: list[str] = []
    for entry in catalog["entries"]:
        if entry["certainty"] != "established":
            continue
        texts = _examples(entry)
        if entry["id"] == "punct.dateline":
            texts = [text.split(",")[0] for text in texts]
        elif entry["group"] != "place-name-capitalization":
            continue
        for text in texts:
            if text[:1].islower():
                lower_forms.append(text)
            elif text[:1].isupper():
                upper_forms.append(text)
    lower_forms.sort(key=len, reverse=True)
    upper_forms.sort(key=len, reverse=True)
    return lower_forms, upper_forms


def _is_abbreviation(text: str) -> bool:
    end = 0
    while end < len(text) and text[end].isalpha():
        end += 1
    word = text[:end]
    return len(word) >= 2 and word.isupper()


def _starts_form(text: str, form: str) -> bool:
    if not text.startswith(form):
        return False
    end = len(form)
    return end == len(text) or not text[end].isalnum()


def _line_break_hits(text: str, index: int, lower_forms: list[str], sink: list[SpellingHit]) -> None:
    stripped = text.lstrip()
    if not stripped or any(_starts_form(stripped, form) for form in lower_forms):
        return
    offset = text.find(stripped)
    for cursor, char in enumerate(stripped):
        if not char.isalpha():
            continue
        if char.islower():
            start = offset + cursor
            sink.append(
                _hit(
                    "cap.line-break",
                    paragraph_index=index,
                    text=text,
                    start=start,
                    end=start + 1,
                    quoted_form=None,
                )
            )
        return


def _colon_hits(text: str, index: int, sink: list[SpellingHit]) -> None:
    for match in _COLON_LETTER.finditer(text):
        letter = match.group(2)
        if not letter.islower():
            continue
        sink.append(
            _hit(
                "cap.after-colon",
                paragraph_index=index,
                text=text,
                start=match.start(2),
                end=match.end(2),
                quoted_form=None,
            )
        )


def _comma_hits(text: str, index: int, upper_forms: list[str], sink: list[SpellingHit]) -> None:
    for match in _COMMA_LETTER.finditer(text):
        letter = match.group(2)
        if not letter.isupper():
            continue
        rest = text[match.start(2) :]
        if any(_starts_form(rest, form) for form in upper_forms):
            continue
        if _is_abbreviation(rest):
            continue
        sink.append(
            _hit(
                "cap.unlisted-marks",
                paragraph_index=index,
                text=text,
                start=match.start(2),
                end=match.end(2),
                quoted_form=None,
            )
        )


def _pattern(phrase: str) -> re.Pattern[str]:
    parts: list[str] = []
    for char in phrase:
        if char.isspace():
            parts.append(r"\s+")
            continue
        variants: list[str] = []
        for item in (char, char.lower(), char.upper()):
            if item not in variants:
                variants.append(item)
        if len(variants) == 1:
            parts.append(re.escape(char))
        else:
            parts.append("[" + "".join(re.escape(item) for item in variants) + "]")
    return re.compile(r"(?<!\w)" + "".join(parts) + r"(?!\w)")


def _phrase_rules(catalog: dict) -> list[tuple[str, str, re.Pattern[str]]]:
    rules: list[tuple[str, str, re.Pattern[str]]] = []
    for entry in catalog["entries"]:
        if entry["id"] not in PHRASE_ENTRY_IDS or entry["certainty"] != "established":
            continue
        for text in _examples(entry):
            if text in AMBIGUOUS_EXAMPLES:
                continue
            rules.append((entry["id"], text, _pattern(text)))
    rules.sort(key=lambda item: len(item[1]), reverse=True)
    return rules


def _hit(
    entry_id: str,
    *,
    paragraph_index: int,
    text: str,
    start: int,
    end: int,
    quoted_form: str | None,
    certainty: str = "established",
    message: str | None = None,
) -> SpellingHit:
    return SpellingHit(
        entry_id=entry_id,
        certainty=certainty,
        message=message if message is not None else MESSAGES[entry_id],
        paragraph_index=paragraph_index,
        start=start,
        end=end,
        excerpt=text[start:end],
        quoted_form=quoted_form,
    )


def _overlaps(start: int, end: int, occupied: list[tuple[int, int]]) -> bool:
    return any(start < stop and end > begin for begin, stop in occupied)


def _manual_hits(
    text: str,
    index: int,
    patterns: tuple[tuple[str, re.Pattern[str]], ...],
    sink: list[SpellingHit],
) -> list[tuple[int, int]]:
    occupied: list[tuple[int, int]] = []
    for entry_id, pattern in patterns:
        for match in pattern.finditer(text):
            sink.append(
                _hit(
                    entry_id,
                    paragraph_index=index,
                    text=text,
                    start=match.start(),
                    end=match.end(),
                    quoted_form=None,
                    certainty="uncertain",
                    message=MANUAL_MESSAGE,
                )
            )
            occupied.append((match.start(), match.end()))
    return occupied


def _phrase_hits(
    text: str,
    index: int,
    rules: list[tuple[str, str, re.Pattern[str]]],
    occupied: list[tuple[int, int]],
    sink: list[SpellingHit],
) -> None:
    for entry_id, form, pattern in rules:
        for match in pattern.finditer(text):
            if _overlaps(match.start(), match.end(), occupied):
                continue
            excerpt = text[match.start() : match.end()]
            if excerpt == form:
                continue
            sink.append(
                _hit(
                    entry_id,
                    paragraph_index=index,
                    text=text,
                    start=match.start(),
                    end=match.end(),
                    quoted_form=form,
                )
            )


def _abbreviation(text: str, index: int) -> bool:
    start = index
    while start > 0 and text[start - 1].isalpha():
        start -= 1
    token = text[start:index]
    return bool(token) and len(token) <= 4 and token.isupper()


def _sentence_hits(text: str, index: int, sink: list[SpellingHit]) -> None:
    for match in _SENTENCE.finditer(text):
        punct_at = match.start()
        if punct_at > 0 and text[punct_at - 1] == ".":
            continue
        if _abbreviation(text, punct_at):
            continue
        letter = match.group(2)
        if not letter.islower():
            continue
        sink.append(
            _hit(
                "cap.sentence-end",
                paragraph_index=index,
                text=text,
                start=match.start(2),
                end=match.end(2),
                quoted_form=None,
            )
        )


def _sample_for(place: str, date: str, samples: list[str]) -> str | None:
    for sample in samples:
        sample_place, _, rest = sample.partition(",")
        sample_date = rest.strip().removeprefix("ngày").strip()
        if place.casefold() == sample_place.casefold() and date == sample_date:
            return sample
    return None


def _dateline_hits(text: str, index: int, samples: list[str], sink: list[SpellingHit]) -> None:
    stripped = text.strip()
    if not stripped:
        return
    offset = text.find(stripped)
    matched = _WITH_COMMA.fullmatch(stripped)
    if matched:
        place = matched.group("place")
        sample = _sample_for(place, matched.group("date"), samples)
        if sample is not None and place != sample.split(",")[0]:
            sink.append(
                _hit(
                    "punct.dateline",
                    paragraph_index=index,
                    text=text,
                    start=offset + matched.start("place"),
                    end=offset + matched.end("place"),
                    quoted_form=sample,
                )
            )
        return
    matched = _NO_COMMA.fullmatch(stripped)
    if matched is None:
        return
    sample = _sample_for(matched.group("place"), matched.group("date"), samples)
    if sample is None:
        return
    sink.append(
        _hit(
            "punct.dateline",
            paragraph_index=index,
            text=text,
            start=offset,
            end=offset + len(stripped),
            quoted_form=sample,
        )
    )


def _symbol_hits(text: str, index: int, samples: list[str], sink: list[SpellingHit]) -> None:
    bodies = {re.sub(r"\s+", "", sample.split(":", 1)[-1].strip()): sample for sample in samples}
    for match in _SYMBOL.finditer(text):
        body = match.group("body")
        tight = re.sub(r"\s+", "", body)
        number = re.match(r"\d+", tight)
        missing_zero = number is not None and len(number.group()) == 1
        missing_colon = ":" not in match.group("gap")
        if not missing_colon and body == tight and not missing_zero:
            continue
        padded = re.sub(r"^\d+", lambda item: item.group().zfill(2), tight, count=1)
        sink.append(
            _hit(
                "punct.symbol-tight",
                paragraph_index=index,
                text=text,
                start=match.start(),
                end=match.end(),
                quoted_form=bodies.get(tight) or bodies.get(padded),
            )
        )


def _label_span(text: str, label: str) -> tuple[int, int]:
    stripped = text.strip()
    offset = text.find(stripped)
    start = offset + stripped.find(label)
    return start, start + len(label)


def _recipient_hits(text: str, index: int, samples: list[str], sink: list[SpellingHit]) -> None:
    stripped = text.strip()
    for label in ("Kính gửi", "Nơi nhận"):
        if not stripped.startswith(label) or stripped[len(label) :].startswith(":"):
            continue
        start, end = _label_span(text, label)
        quoted = next((sample for sample in samples if sample.startswith(label + ":")), None)
        sink.append(
            _hit(
                "punct.recipient",
                paragraph_index=index,
                text=text,
                start=start,
                end=end,
                quoted_form=quoted,
            )
        )
    if _LUU.match(stripped):
        start, end = _label_span(text, "Lưu")
        quoted = next((sample for sample in samples if "Lưu:" in sample), None)
        sink.append(
            _hit(
                "punct.recipient",
                paragraph_index=index,
                text=text,
                start=start,
                end=end,
                quoted_form=quoted,
            )
        )


def _motto_hits(text: str, index: int, samples: list[str], sink: list[SpellingHit]) -> None:
    form = samples[0] if samples else None
    for match in _MOTTO.finditer(text):
        excerpt = text[match.start() : match.end()]
        if form is not None and excerpt == form:
            continue
        sink.append(
            _hit(
                "punct.motto-hyphen",
                paragraph_index=index,
                text=text,
                start=match.start(),
                end=match.end(),
                quoted_form=form,
            )
        )


def _can_cu_hits(text: str, index: int, sink: list[SpellingHit]) -> None:
    stripped = text.strip()
    if not stripped.startswith("Căn cứ") or stripped.endswith((";", ".")):
        return
    offset = text.find(stripped)
    sink.append(
        _hit(
            "punct.can-cu",
            paragraph_index=index,
            text=text,
            start=offset,
            end=offset + len(stripped),
            quoted_form=None,
        )
    )
