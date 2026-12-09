"""VNI-WIN sequences. One character, or a base character plus a mark."""

from __future__ import annotations

import unicodedata

from app.engine.converters.base import load_entries


class VniCodec:
    """Greedy longest match over the VNI-WIN table.

    VNI-WIN stores uppercase and lowercase as different sequences. The table
    does not describe a caps-only font family, so the TCVN3 trailing-H rule
    is not applied here.
    """

    codec_id = "vni"
    groups_adjacent_runs = True

    def __init__(self, by_seq: dict[str, str]) -> None:
        self._by_seq = by_seq
        self._max_len = max((len(key) for key in by_seq), default=1)

    @classmethod
    def load(cls) -> VniCodec:
        by_seq: dict[str, str] = {}
        for entry in load_entries("vni.json"):
            sequence = str(entry["sequence"])
            letter = str(entry["letter"])
            if not sequence:
                raise ValueError("empty VNI sequence")
            previous = by_seq.get(sequence)
            if previous is not None and previous != letter:
                raise ValueError("duplicate VNI sequence")
            by_seq[sequence] = letter
        return cls(by_seq)

    def matches(self, font_name: str) -> bool:
        return bool(font_name) and font_name.strip().casefold().startswith("vni-")

    def tokens(self, text: str) -> list[tuple[str, int, int]]:
        out: list[tuple[str, int, int]] = []
        index = 0
        length = len(text)
        while index < length:
            matched = False
            upper = min(self._max_len, length - index)
            for size in range(upper, 0, -1):
                replacement = self._by_seq.get(text[index : index + size])
                if replacement is None:
                    continue
                out.append((replacement, index, index + size))
                index += size
                matched = True
                break
            if not matched:
                out.append((text[index], index, index + 1))
                index += 1
        return out

    def finish(self, text: str, font_name: str) -> str:
        """NFC only. Case stays in the sequence; font_name does not change it."""
        del font_name
        return unicodedata.normalize("NFC", text)
