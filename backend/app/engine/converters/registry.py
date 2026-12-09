"""Codec lookup. A new charset is registered here; the walker does not change."""

from __future__ import annotations

from app.engine.converters.base import LegacyCodec
from app.engine.converters.tcvn3 import TcvnCodec
from app.engine.converters.vni import VniCodec
from app.engine import legacy_config
from app.engine.legacy_config import LegacyConfig


class CodecRegistry:
    """Enabled codecs, plus every known codec so a disabled one is left alone."""

    def __init__(self, enabled: list[LegacyCodec], known: list[LegacyCodec]) -> None:
        self.codecs = enabled
        self._known = known

    def match(self, font_name: str | None) -> LegacyCodec | None:
        if not font_name:
            return None
        for codec in self.codecs:
            if codec.matches(font_name):
                return codec
        return None

    def is_known(self, font_name: str | None) -> bool:
        if not font_name:
            return False
        return any(codec.matches(font_name) for codec in self._known)

    def is_suspicious(self, char: str, markers: str) -> bool:
        for codec in self._known:
            checker = getattr(codec, "is_suspicious", None)
            if checker is not None and checker(char, markers):
                return True
        return False


def build_registry(config: LegacyConfig | None = None) -> CodecRegistry:
    """Load the built-in codecs and keep only the ones config enables."""
    if config is None:
        config = legacy_config.load_legacy_config()
    known: list[LegacyCodec] = [TcvnCodec.load(), VniCodec.load()]
    enabled = [codec for codec in known if config.codec_enabled(codec.codec_id)]
    return CodecRegistry(enabled, known)
