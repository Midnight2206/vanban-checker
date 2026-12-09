"""Owner decisions live in the config file, not in the engine."""

from __future__ import annotations

from app.engine.legacy_config import load_legacy_config
from app.limits import MAX_UPLOAD_BYTES


def test_legacy_config_records_the_owner_thresholds():
    config = load_legacy_config()
    assert config.enabled is False
    assert config.destination_font == "Times New Roman"
    assert config.max_upload_bytes == MAX_UPLOAD_BYTES == 15 * 1024 * 1024
    assert config.performance_budget_seconds == 30
    assert config.heuristic_threshold == 1
    assert config.codec_enabled("tcvn3") is True
    assert config.codec_enabled("vni") is True
