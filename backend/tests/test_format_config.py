from __future__ import annotations

import re
from pathlib import Path

from app.engine.format_config import load_format_config
from app.standards import get_standard
from app.standards.bqp import TT68_RULES

_FORBIDDEN_TOKENS = ("12.7", "13", "14")


def _source_without_comments(path: Path) -> str:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "#" in line:
            line = line[: line.index("#")]
        lines.append(line)
    return "\n".join(lines)


def test_nd30_targets_come_from_the_selected_pack():
    standard = get_standard("nd30_2020")
    config = load_format_config(standard, rebuild_header=False)

    assert config.standard_id == standard.id
    assert config.indent_mm == standard.first_line_indent_mm_default
    assert config.body_size_pt == standard.body_size_pt_default
    assert config.national_name_pt == standard.national_name_format.size_pt_default
    assert config.national_motto_pt == standard.national_motto_format.size_pt_default
    assert config.supervising_pt is None
    assert config.unit_pt is None
    assert config.font_name == standard.font_name
    assert config.motto_top == standard.national_motto_top
    assert config.motto_sub == standard.national_motto_sub
    assert config.motto_top != ""
    assert config.rebuild_header is False
    assert config.confidence_threshold == 0.8
    assert config.header_scan_paragraphs == 8


def test_tt68_header_sizes_come_from_rules_not_a_second_table():
    standard = get_standard("bqp_tt68_2023")
    config = load_format_config(standard, rebuild_header=True)

    assert config.indent_mm == standard.first_line_indent_mm_default
    assert config.body_size_pt == standard.body_size_pt_default
    assert config.national_name_pt == TT68_RULES.national_name.size_pt
    assert config.national_motto_pt == TT68_RULES.national_motto.size_pt
    assert config.supervising_pt == TT68_RULES.supervising_agency.size_pt
    assert config.unit_pt == TT68_RULES.issuing_agency.size_pt
    assert config.font_name == standard.font_name
    assert config.motto_top == standard.national_motto_top
    assert config.motto_sub == standard.national_motto_sub
    assert config.rebuild_header is True


def test_heading_regex_is_the_tool_default():
    config = load_format_config(get_standard("nd30_2020"), rebuild_header=False)

    assert config.heading_regex.search("Điều 1")
    assert config.heading_regex.search("Chương IV")
    assert config.heading_regex.search("IV. Mục")
    assert config.heading_regex.search("2. Khoản")
    assert config.heading_regex.search("Nội dung thường") is None


def test_format_config_source_has_no_hardcoded_pack_numbers():
    source_path = Path(__file__).resolve().parents[1] / "app" / "engine" / "format_config.py"
    source = _source_without_comments(source_path)
    for token in _FORBIDDEN_TOKENS:
        assert token not in source
