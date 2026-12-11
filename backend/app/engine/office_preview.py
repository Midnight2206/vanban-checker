"""Render an uploaded .docx through LibreOffice so pages match Word layout."""

from __future__ import annotations

import base64
import re
import subprocess
import tempfile
from pathlib import Path

_PAGE_SIZE = re.compile(
    r"Page\s+(\d+)\s+size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts",
)
_PT_TO_MM = 25.4 / 72
_DEFAULT_PAGE_MM = (210.0, 297.0)


class OfficePreviewError(Exception):
    pass


def points_to_mm(points: float) -> float:
    return round(points * _PT_TO_MM, 2)


def parse_pdfinfo(text: str) -> dict[int, tuple[float, float]]:
    sizes: dict[int, tuple[float, float]] = {}
    for match in _PAGE_SIZE.finditer(text):
        number = int(match.group(1))
        sizes[number] = (points_to_mm(float(match.group(2))), points_to_mm(float(match.group(3))))
    return sizes


def soffice_command(profile: Path, outdir: Path, src: Path) -> list[str]:
    return [
        "soffice",
        "--headless",
        "--nologo",
        "--nofirststartwizard",
        "--norestore",
        f"-env:UserInstallation={profile.as_uri()}",
        "--convert-to",
        "pdf",
        "--outdir",
        str(outdir),
        str(src),
    ]


def render_docx(data: bytes, dpi: int = 144) -> list[dict]:
    """Convert docx bytes to one PNG per page. The stored name is never the user's filename."""
    if not data:
        raise OfficePreviewError("File tải lên đang trống.")
    if dpi < 72 or dpi > 216:
        dpi = 144
    with tempfile.TemporaryDirectory(prefix="vb-preview-") as tmp:
        root = Path(tmp)
        src = root / "input.docx"
        src.write_bytes(data)
        profile = root / "profile"
        profile.mkdir()
        converted = subprocess.run(
            soffice_command(profile, root, src),
            capture_output=True,
            timeout=90,
            check=False,
        )
        pdf = root / "input.pdf"
        if converted.returncode != 0 or not pdf.is_file():
            raise OfficePreviewError("LibreOffice không đọc được file .docx.")
        info = subprocess.run(
            ["pdfinfo", "-f", "1", "-l", "500", str(pdf)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        sizes = parse_pdfinfo(info.stdout or "")
        rendered = subprocess.run(
            ["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(root / "page")],
            capture_output=True,
            timeout=90,
            check=False,
        )
        images = sorted(root.glob("page-*.png"), key=_page_number)
        if rendered.returncode != 0 or not images:
            raise OfficePreviewError("Không xuất được trang văn bản.")
        pages: list[dict] = []
        for path in images:
            number = _page_number(path)
            width_mm, height_mm = sizes.get(number, _DEFAULT_PAGE_MM)
            pages.append(
                {
                    "number": number,
                    "width_mm": width_mm,
                    "height_mm": height_mm,
                    "png_base64": base64.b64encode(path.read_bytes()).decode("ascii"),
                }
            )
        return pages


def _page_number(path: Path) -> int:
    return int(path.stem.rsplit("-", 1)[-1])
