"""Shared contract for a legacy Vietnamese codec."""

from __future__ import annotations

import json
from typing import Protocol

from app.engine.legacy_config import legacy_dir


class LegacyCodec(Protocol):
    """One charset. The walker only calls this surface."""

    codec_id: str
    groups_adjacent_runs: bool

    def matches(self, font_name: str) -> bool:
        """Return True when this codec owns the font."""

    def tokens(self, text: str) -> list[tuple[str, int, int]]:
        """Map text to (replacement, start, end) spans. end is exclusive."""

    def finish(self, text: str, font_name: str) -> str:
        """Apply codec-specific case, then NFC."""


def load_entries(filename: str) -> list[dict]:
    """Load verified mapping rows. Raises if the file or the entries are missing."""
    payload = json.loads((legacy_dir() / filename).read_text(encoding="utf-8"))
    entries = payload["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError(filename)
    return entries


def apply_codec(codec: LegacyCodec, text: str, font_name: str) -> str:
    """Tokenize one string, then finish it. Grouped runs share one tokenization instead."""
    mapped = "".join(piece for piece, _start, _end in codec.tokens(text))
    return codec.finish(mapped, font_name)


def legacy_byte(char: str) -> int | None:
    """cp1252 byte for a docx character. Private-use U+F000–U+F0FF uses the low byte."""
    code = ord(char)
    if 0xF000 <= code <= 0xF0FF:
        return code & 0xFF
    try:
        raw = char.encode("cp1252")
    except UnicodeEncodeError:
        return None
    if len(raw) != 1:
        return None
    return raw[0]
