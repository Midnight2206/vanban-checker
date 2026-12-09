"""Text width for the pack font.

Advances come from Liberation Serif, which is metric-compatible with Times New
Roman. They are font units. Callers scale by the run's point size. This module
does not contain a millimetre from a rule pack.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_METRICS = Path(__file__).with_name("data") / "liberation_serif_metrics.json"


@dataclass(frozen=True)
class _Face:
    units_per_em: int
    ascender: int
    descender: int
    advances: dict[int, int]
    kerning: dict[tuple[int, int], int]


@lru_cache(maxsize=1)
def _faces() -> tuple[_Face, _Face]:
    payload = json.loads(_METRICS.read_text(encoding="utf-8"))
    units = int(payload["units_per_em"])

    def load(name: str) -> _Face:
        raw = payload[name]
        kerning: dict[tuple[int, int], int] = {}
        for key, value in raw["kerning"].items():
            left, right = key.split(",")
            kerning[(int(left), int(right))] = int(value)
        return _Face(
            units_per_em=units,
            ascender=int(raw["ascender"]),
            descender=int(raw["descender"]),
            advances={int(code): int(width) for code, width in raw["advances"].items()},
            kerning=kerning,
        )

    return load("regular"), load("bold")


def measure_text(text: str, size_pt: float, *, bold: bool) -> tuple[float, float] | None:
    """Return ``(width_pt, glyph_box_pt)`` or None when a character has no advance.

    ``glyph_box_pt`` is the distance from the top of the em box to the bottom
    of the descenders. A rule sits on that line, under the letters.
    """
    if size_pt <= 0:
        return None
    face = _faces()[1 if bold else 0]
    total = 0
    previous: int | None = None
    for char in text:
        code = ord(char)
        advance = face.advances.get(code)
        if advance is None:
            return None
        if previous is not None:
            total += face.kerning.get((previous, code), 0)
        total += advance
        previous = code
    if previous is None:
        return None
    scale = size_pt / face.units_per_em
    width_pt = total * scale
    box_pt = (face.ascender - face.descender) * scale
    return width_pt, box_pt
