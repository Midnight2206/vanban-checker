"""Paragraph roles for an administrative document.

Markers, prefixes, and the signature length cap come from DocumentStandard.
This module does not contain millimetres, points, or the motto sentences.
"""

from __future__ import annotations

import re
from enum import Enum

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.standards.base import DocumentStandard

DATE_PATTERN = re.compile(
    r"\b(ngày)\s+(\d{1,2})\s+(tháng)\s+(\d{1,2})\s+(năm)\s+(\d{4})\b",
    re.IGNORECASE,
)

_ALIGNMENT = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


class ParagraphRole(str, Enum):
    NATIONAL_NAME = "national_name"
    NATIONAL_MOTTO = "national_motto"
    ISSUING_AGENCY = "issuing_agency"
    DOCUMENT_SYMBOL = "document_symbol"
    PLACE_AND_DATE = "place_and_date"
    DOCUMENT_TITLE = "document_title"
    BODY = "body"
    SIGNATURE = "signature"
    RECIPIENTS = "recipients"
    UNKNOWN = "unknown"


def paragraph_alignment_token(paragraph) -> str:
    alignment = paragraph.alignment
    for token, value in _ALIGNMENT.items():
        if alignment == value:
            return token
    return "left"


def set_paragraph_alignment(paragraph, token: str) -> None:
    value = _ALIGNMENT.get(token)
    if value is not None:
        paragraph.alignment = value


def component_format(standard: DocumentStandard, role: ParagraphRole):
    formats = {
        ParagraphRole.NATIONAL_NAME: standard.national_name_format,
        ParagraphRole.NATIONAL_MOTTO: standard.national_motto_format,
        ParagraphRole.DOCUMENT_SYMBOL: standard.document_symbol_format,
        ParagraphRole.PLACE_AND_DATE: standard.place_and_date_format,
        ParagraphRole.DOCUMENT_TITLE: standard.document_title_format,
        ParagraphRole.RECIPIENTS: standard.recipients_format,
        ParagraphRole.SIGNATURE: standard.signature_format,
    }
    return formats.get(role)


def classify_paragraphs(doc: DocumentObject, standard: DocumentStandard) -> list[ParagraphRole]:
    paragraphs = list(doc.paragraphs)
    roles = [_marker_role(paragraph.text, standard) for paragraph in paragraphs]
    _assign_body(paragraphs, roles, standard)
    _assign_signatures(paragraphs, roles, standard)
    return roles


def _marker_role(text: str, standard: DocumentStandard) -> ParagraphRole:
    stripped = text.strip()
    if not stripped:
        return ParagraphRole.UNKNOWN
    folded = " ".join(stripped.split()).upper()
    if any(marker.upper() in folded for marker in standard.national_name_markers):
        return ParagraphRole.NATIONAL_NAME
    lower = stripped.lower()
    if standard.national_motto_markers and all(marker.lower() in lower for marker in standard.national_motto_markers):
        return ParagraphRole.NATIONAL_MOTTO
    if _starts_with_label(stripped, standard.document_symbol_prefix):
        return ParagraphRole.DOCUMENT_SYMBOL
    if _starts_with_label(stripped, standard.recipients_label):
        return ParagraphRole.RECIPIENTS
    if _starts_with_label(stripped, standard.document_title_prefix):
        return ParagraphRole.DOCUMENT_TITLE
    return ParagraphRole.UNKNOWN


def _starts_with_label(text: str, label: str | None) -> bool:
    if not label:
        return False
    return _compact(text).startswith(_compact(label))


def _compact(text: str) -> str:
    return "".join(text.split()).casefold()


def _assign_body(paragraphs, roles: list[ParagraphRole], standard: DocumentStandard) -> None:
    recipient_at = next((index for index, role in enumerate(roles) if role == ParagraphRole.RECIPIENTS), len(roles))
    seen_body = False
    for index, paragraph in enumerate(paragraphs):
        if index >= recipient_at or roles[index] != ParagraphRole.UNKNOWN:
            continue
        text = paragraph.text.strip()
        if not text:
            continue
        if not seen_body:
            if _is_place_and_date(text):
                roles[index] = ParagraphRole.PLACE_AND_DATE
                continue
            if _starts_with_label(text, standard.salutation_prefix) or _is_all_caps(text):
                continue
        roles[index] = ParagraphRole.BODY
        seen_body = True


def _is_place_and_date(text: str) -> bool:
    match = DATE_PATTERN.search(text)
    if match is None:
        return False
    tail = text[match.end() :].strip(" \t.,;")
    return tail == ""


def _is_all_caps(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    return bool(letters) and text.isupper()


def _assign_signatures(paragraphs, roles: list[ParagraphRole], standard: DocumentStandard) -> None:
    if standard.signature_max_chars is None:
        return
    body_indexes = [index for index, role in enumerate(roles) if role == ParagraphRole.BODY]
    while len(body_indexes) > 1 and _is_short_right(paragraphs[body_indexes[-1]], standard):
        roles[body_indexes[-1]] = ParagraphRole.SIGNATURE
        body_indexes.pop()
    if not body_indexes:
        return
    first_body = body_indexes[0]
    for index in range(first_body + 1, len(paragraphs)):
        if roles[index] != ParagraphRole.UNKNOWN:
            continue
        if _is_short_right(paragraphs[index], standard):
            roles[index] = ParagraphRole.SIGNATURE


def _is_short_right(paragraph, standard: DocumentStandard) -> bool:
    text = paragraph.text.strip()
    if not text or standard.signature_max_chars is None or len(text) > standard.signature_max_chars:
        return False
    return paragraph.alignment == WD_ALIGN_PARAGRAPH.RIGHT
