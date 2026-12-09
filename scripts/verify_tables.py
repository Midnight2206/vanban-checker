#!/usr/bin/env python3
"""Check the legacy tables: 134 letters, unique keys, and a round trip.

The expected alphabet is the Vietnamese letters that are not plain ASCII.
It is not read from UniKey. A missing or unverified cell fails this script.
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "legacy"

_TONE_GROUPS = (
    "àáảãạ",
    "ăằắẳẵặ",
    "âầấẩẫậ",
    "èéẻẽẹ",
    "êềếểễệ",
    "ìíỉĩị",
    "òóỏõọ",
    "ôồốổỗộ",
    "ơờớởỡợ",
    "ùúủũụ",
    "ưừứửữự",
    "ỳýỷỹỵ",
    "đ",
)
SAMPLE_TCVN3 = "Céng hßa x· héi chñ nghÜa ViÖt Nam"
EXPECTED_PHRASE = "Cộng hòa xã hội chủ nghĩa Việt Nam"


def expected_letters() -> set[str]:
    letters: set[str] = set()
    for group in _TONE_GROUPS:
        for char in group:
            letters.add(char)
            letters.add(char.upper())
    return letters


def _load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _canonical_bytes(entries: list[dict]) -> dict[int, str]:
    by_byte: dict[int, str] = {}
    for entry in entries:
        letter = entry["letter"]
        byte = int(entry["byte"])
        current = by_byte.get(byte)
        if current is None or (letter.islower() and not current.islower()):
            by_byte[byte] = letter
    return by_byte


def _check_coverage(label: str, entries: list[dict], omitted: list) -> list[str]:
    errors: list[str] = []
    if omitted:
        errors.append(f"{label}: omitted cells {omitted}")
    letters = [entry["letter"] for entry in entries]
    found = set(letters)
    expected = expected_letters()
    if len(letters) != len(found):
        errors.append(f"{label}: duplicate letter keys")
    missing = sorted(expected - found)
    extra = sorted(found - expected)
    if missing or extra or len(found) != 134:
        errors.append(f"{label}: expected 134 letters, missing={missing} extra={extra}")
    return errors


def _check_tcvn3(payload: dict) -> list[str]:
    entries = payload["entries"]
    errors = _check_coverage("tcvn3", entries, payload.get("omitted", []))
    by_letter = {entry["letter"]: int(entry["byte"]) for entry in entries}
    if len(by_letter) != len(entries):
        errors.append("tcvn3: letter keys are not unique")
    by_byte = _canonical_bytes(entries)
    for byte, chars in _grouped(entries).items():
        if byte == 0:
            errors.append("tcvn3: zero byte")
            continue
        if len(chars) > 2 or (len(chars) == 2 and chars[0].casefold() != chars[1].casefold()):
            errors.append(f"tcvn3: byte {byte} is not a case pair: {chars}")
    for letter, byte in by_letter.items():
        canonical = by_byte[byte]
        decoded = canonical.upper() if letter != canonical else canonical
        decoded = unicodedata.normalize("NFC", decoded)
        if decoded != letter:
            errors.append(f"tcvn3: {letter!r} round-trip got {decoded!r}")
        if by_letter[decoded] != byte:
            errors.append(f"tcvn3: {letter!r} does not map back to its byte")
    phrase = []
    for char in SAMPLE_TCVN3:
        try:
            byte = char.encode("cp1252")[0]
        except UnicodeEncodeError:
            phrase.append(char)
            continue
        if byte < 0x80 or byte not in by_byte:
            phrase.append(char)
        else:
            phrase.append(by_byte[byte])
    if "".join(phrase) != EXPECTED_PHRASE:
        errors.append("tcvn3: national-name sample did not round-trip")
    return errors


def _grouped(entries: list[dict]) -> dict[int, list[str]]:
    groups: dict[int, list[str]] = {}
    for entry in entries:
        groups.setdefault(int(entry["byte"]), []).append(entry["letter"])
    return groups


def _check_vni(payload: dict) -> list[str]:
    entries = payload["entries"]
    errors = _check_coverage("vni", entries, payload.get("omitted", []))
    by_seq: dict[str, str] = {}
    for entry in entries:
        sequence = entry["sequence"]
        letter = entry["letter"]
        if not sequence:
            errors.append(f"vni: empty sequence for {letter}")
            continue
        if sequence in by_seq:
            errors.append(f"vni: duplicate sequence for {letter} and {by_seq[sequence]}")
        by_seq[sequence] = letter
    for entry in entries:
        if _greedy(entry["sequence"], by_seq) != entry["letter"]:
            errors.append(f"vni: {entry['letter']!r} does not round-trip")
    ordered = sorted(by_seq, key=lambda sequence: by_seq[sequence])
    joined = "".join(ordered)
    expect = "".join(by_seq[sequence] for sequence in ordered)
    if _greedy(joined, by_seq) != expect:
        errors.append("vni: concatenated table does not round-trip")
    reverse = {letter: sequence for sequence, letter in by_seq.items()}
    encoded = "".join(reverse.get(char, char) for char in EXPECTED_PHRASE)
    if _greedy(encoded, by_seq) != EXPECTED_PHRASE:
        errors.append("vni: national-name sample did not round-trip")
    return errors


def _greedy(text: str, by_seq: dict[str, str]) -> str:
    max_len = max((len(key) for key in by_seq), default=1)
    index = 0
    out: list[str] = []
    while index < len(text):
        matched = False
        for size in range(min(max_len, len(text) - index), 0, -1):
            piece = text[index : index + size]
            if piece in by_seq:
                out.append(by_seq[piece])
                index += size
                matched = True
                break
        if not matched:
            out.append(text[index])
            index += 1
    return unicodedata.normalize("NFC", "".join(out))


def main() -> int:
    errors = _check_tcvn3(_load("tcvn3.json"))
    errors.extend(_check_vni(_load("vni.json")))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("verified 134/134 tcvn3, 134/134 vni, omitted=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
