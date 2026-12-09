"""Runtime settings for legacy conversion. Call sites read this file, not literals."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LegacyConfig:
    """Values from data/legacy/config.json, with COLLABORA_URL filling an empty URL."""

    enabled: bool
    destination_font: str
    heuristic_threshold: int
    heuristic_chars: str
    codecs: dict[str, bool]
    collabora_url: str
    collabora_timeout_seconds: float
    collabora_connect_seconds: float
    collabora_retries: int
    collabora_backoff_seconds: float
    max_upload_bytes: int
    max_concurrency: int
    performance_budget_seconds: float

    def codec_enabled(self, codec_id: str) -> bool:
        return bool(self.codecs.get(codec_id, False))


def legacy_dir() -> Path:
    """Directory that holds the mapping tables and config.json."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "data" / "legacy" / "config.json"
        if candidate.is_file():
            return candidate.parent
    raise FileNotFoundError("data/legacy/config.json")


def load_legacy_config() -> LegacyConfig:
    """Read config.json. An empty Collabora URL falls back to COLLABORA_URL."""
    raw = json.loads((legacy_dir() / "config.json").read_text(encoding="utf-8"))
    url = str(raw["collabora_url"]).strip().rstrip("/")
    if not url:
        url = os.environ.get("COLLABORA_URL", "").strip().rstrip("/")
    codecs = raw["codecs"]
    if not isinstance(codecs, dict) or not codecs:
        raise ValueError("codecs")
    destination = str(raw["destination_font"])
    if not destination:
        raise ValueError("destination_font")
    retries = int(raw["collabora_retries"])
    limit = int(raw["max_upload_bytes"])
    concurrency = int(raw["max_concurrency"])
    budget = float(raw["performance_budget_seconds"])
    if retries < 0 or limit <= 0 or concurrency < 1 or budget <= 0:
        raise ValueError("legacy config")
    return LegacyConfig(
        enabled=bool(raw["enabled"]),
        destination_font=destination,
        heuristic_threshold=int(raw["heuristic_threshold"]),
        heuristic_chars=str(raw["heuristic_chars"]),
        codecs={str(key): bool(value) for key, value in codecs.items()},
        collabora_url=url,
        collabora_timeout_seconds=float(raw["collabora_timeout_seconds"]),
        collabora_connect_seconds=float(raw["collabora_connect_seconds"]),
        collabora_retries=retries,
        collabora_backoff_seconds=float(raw["collabora_backoff_seconds"]),
        max_upload_bytes=limit,
        max_concurrency=concurrency,
        performance_budget_seconds=budget,
    )
