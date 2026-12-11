from pathlib import Path

from app.engine.office_preview import parse_pdfinfo, points_to_mm, soffice_command


def test_page_size_converts_a4_points_to_millimetres():
    assert points_to_mm(72) == 25.4
    assert points_to_mm(210 * 72 / 25.4) == 210.0
    assert points_to_mm(297 * 72 / 25.4) == 297.0


def test_parse_pdfinfo_reads_every_page_size():
    text = """Title:           
Pages:           2
Page    1 size:  595.32 x 841.92 pts (A4)
Page    2 size:  612 x 792 pts (letter)
"""
    sizes = parse_pdfinfo(text)
    assert sizes[1] == (points_to_mm(595.32), points_to_mm(841.92))
    assert sizes[2] == (points_to_mm(612), points_to_mm(792))


def test_soffice_command_uses_a_fixed_name_and_no_shell():
    command = soffice_command(Path("/tmp/profile"), Path("/tmp/out"), Path("/tmp/out/input.docx"))
    assert command[0] == "soffice"
    assert "--headless" in command
    assert command[-1] == "/tmp/out/input.docx"
    assert all(isinstance(part, str) for part in command)
