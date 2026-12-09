"""Round-trip the verified tables. No code point is invented here."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from app.engine.converters.base import apply_codec
from app.engine.converters.registry import CodecRegistry, build_registry
from app.engine.converters.tcvn3 import TcvnCodec
from app.engine.converters.vni import VniCodec
from app.engine.legacy_config import legacy_dir, load_legacy_config

SAMPLE = "Céng hßa x· héi chñ nghÜa ViÖt Nam"
EXPECTED = "Cộng hòa xã hội chủ nghĩa Việt Nam"


def _entries(name: str) -> list[dict]:
    payload = json.loads((legacy_dir() / name).read_text(encoding="utf-8"))
    assert payload["omitted"] == []
    return payload["entries"]


def _canonical(entries: list[dict]) -> dict[int, str]:
    by_byte: dict[int, str] = {}
    for entry in entries:
        letter = entry["letter"]
        byte = int(entry["byte"])
        current = by_byte.get(byte)
        if current is None or (letter.islower() and not current.islower()):
            by_byte[byte] = letter
    return by_byte


def test_tcvn3_round_trip_uses_lowercase_unless_the_font_ends_with_h():
    codec = TcvnCodec.load()
    entries = _entries("tcvn3.json")
    by_byte = _canonical(entries)
    assert len(entries) == 134
    for entry in entries:
        glyph = bytes([int(entry["byte"])]).decode("cp1252")
        canonical = by_byte[int(entry["byte"])]
        font = ".VnTime" if entry["letter"] == canonical else ".VnTimeH"
        assert apply_codec(codec, glyph, font) == entry["letter"]


def test_tcvn3_sample_sentence_and_private_use_low_byte():
    codec = TcvnCodec.load()
    assert apply_codec(codec, SAMPLE, ".VnTime") == EXPECTED
    assert apply_codec(codec, SAMPLE, ".VnTimeH") == EXPECTED.upper()
    assert apply_codec(codec, "ABC abc", ".VnTime") == "ABC abc"
    assert apply_codec(codec, "abc", ".VnTimeH") == "ABC"
    acute = chr(0xF000 + 184)
    assert apply_codec(codec, acute, ".VnTime") == "á"
    assert apply_codec(codec, acute, ".vntimeh") == "Á"
    assert unicodedata.is_normalized("NFC", apply_codec(codec, SAMPLE, ".VnTime"))


def test_vni_round_trip_is_greedy_and_does_not_use_the_h_rule():
    codec = VniCodec.load()
    entries = _entries("vni.json")
    assert len(entries) == 134
    by_seq = {entry["sequence"]: entry["letter"] for entry in entries}
    assert len(by_seq) == 134
    for entry in entries:
        assert apply_codec(codec, entry["sequence"], "VNI-Times") == entry["letter"]
        assert apply_codec(codec, entry["sequence"], "VNI-TimesH") == entry["letter"]
    ordered = sorted(by_seq, key=lambda sequence: by_seq[sequence])
    joined = "".join(ordered)
    expect = "".join(by_seq[sequence] for sequence in ordered)
    assert apply_codec(codec, joined, "VNI-Times") == expect
    reverse = {letter: sequence for sequence, letter in by_seq.items()}
    encoded = "".join(reverse.get(char, char) for char in EXPECTED)
    assert apply_codec(codec, encoded, "vni-times") == EXPECTED


def test_registry_matches_font_prefixes_and_accepts_a_later_codec():
    registry = build_registry(load_legacy_config())
    assert registry.match(".VnTime").codec_id == "tcvn3"
    assert registry.match("VNI-Times").codec_id == "vni"
    assert registry.match("Times New Roman") is None

    class Viscii:
        codec_id = "viscii"
        groups_adjacent_runs = False

        def matches(self, font_name: str) -> bool:
            return font_name.casefold().startswith("viscii")

        def tokens(self, text: str) -> list[tuple[str, int, int]]:
            return [(char, index, index + 1) for index, char in enumerate(text)]

        def finish(self, text: str, font_name: str) -> str:
            return text

    extended = CodecRegistry([Viscii()], [Viscii()])
    assert extended.match("VISCII-ABC").codec_id == "viscii"
