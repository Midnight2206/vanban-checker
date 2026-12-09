"""TCVN3 (ABC) byte map. One byte becomes one Unicode character."""

from __future__ import annotations

import unicodedata

from app.engine.converters.base import legacy_byte, load_entries


class TcvnCodec:
    """Map one TCVN3 byte to one character.

    Docx stores the cp1252 character for that byte. Bytes under 0x80 stay.
    A font whose name ends with H, such as .VnTimeH, is an all-caps face:
    upper() runs after the byte map. That rule is not a UniKey cell.
    """

    codec_id = "tcvn3"
    groups_adjacent_runs = False

    def __init__(self, by_byte: dict[int, str], letters: frozenset[str]) -> None:
        self._by_byte = by_byte
        self._letters = letters

    @classmethod
    def load(cls) -> TcvnCodec:
        by_byte: dict[int, str] = {}
        letters: set[str] = set()
        for entry in load_entries("tcvn3.json"):
            letter = str(entry["letter"])
            byte = int(entry["byte"])
            letters.add(letter)
            current = by_byte.get(byte)
            if current is None or (letter.islower() and not current.islower()):
                by_byte[byte] = letter
        return cls(by_byte, frozenset(letters))

    def matches(self, font_name: str) -> bool:
        return bool(font_name) and font_name.strip().casefold().startswith(".vn")

    def tokens(self, text: str) -> list[tuple[str, int, int]]:
        return [(self._map_char(char), index, index + 1) for index, char in enumerate(text)]

    def finish(self, text: str, font_name: str) -> str:
        if font_name and font_name.strip().casefold().endswith("h"):
            text = text.upper()
        return unicodedata.normalize("NFC", text)

    def is_suspicious(self, char: str, markers: str) -> bool:
        """True for configured noise or a TCVN3 glyph that is not itself a Vietnamese letter."""
        if char in markers:
            return True
        if char in self._letters or char.isascii():
            return False
        byte = legacy_byte(char)
        return byte is not None and byte >= 0x80 and byte in self._by_byte

    def _map_char(self, char: str) -> str:
        byte = legacy_byte(char)
        if byte is None or byte < 0x80:
            return char
        return self._by_byte.get(byte, char)
