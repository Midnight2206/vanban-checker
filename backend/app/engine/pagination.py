"""Word pagination stored in the docx, not a new layout engine.

Explicit ``w:br w:type="page"`` and ``w:lastRenderedPageBreak`` are the breaks
Word saved. Soft breaks exist only after Word has paginated the file.
"""

from __future__ import annotations

from docx.document import Document as DocumentObject
from docx.oxml.ns import qn

from app.engine.models import PageStart, SectionLayout

_EMU_PER_MM = 36000.0


def _mm(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(int(emu) / _EMU_PER_MM, 1)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _mark(pages: list[PageStart], paragraph_index: int, start: int, section_index: int, kind: str) -> None:
    if (
        kind == "rendered"
        and pages
        and pages[-1].paragraph_index == paragraph_index
        and pages[-1].start == start
    ):
        return
    pages.append(
        PageStart(
            page=len(pages) + 1,
            paragraph_index=paragraph_index,
            start=start,
            section_index=section_index,
        )
    )


def _walk(node, pages: list[PageStart], paragraph_index: int, offset: int, section_index: int) -> tuple[int, bool]:
    saw_rendered = False
    for child in node:
        name = _local(child.tag)
        if name in ("r", "hyperlink"):
            offset, nested = _walk(child, pages, paragraph_index, offset, section_index)
            saw_rendered = saw_rendered or nested
            continue
        if name == "t":
            offset += len(child.text or "")
        elif name in ("tab", "ptab", "noBreakHyphen", "cr"):
            offset += 1
        elif name == "br":
            kind = child.get(qn("w:type"))
            if kind == "page":
                _mark(pages, paragraph_index, offset, section_index, "page")
            else:
                offset += 1
        elif name == "lastRenderedPageBreak":
            saw_rendered = True
            _mark(pages, paragraph_index, offset, section_index, "rendered")
    return offset, saw_rendered


def _collapse_boundary(pages: list[PageStart], lengths: dict[int, int]) -> list[PageStart]:
    """Một ranh giới Word thường có cả ngắt cuối đoạn và lastRenderedPageBreak đầu đoạn sau."""
    if len(pages) < 2:
        return pages
    collapsed = [pages[0]]
    for page in pages[1:]:
        prev = collapsed[-1]
        prev_len = lengths.get(prev.paragraph_index)
        same_edge = (
            prev_len is not None
            and prev.start == prev_len
            and page.paragraph_index == prev.paragraph_index + 1
            and page.start == 0
        )
        if same_edge:
            collapsed[-1] = PageStart(
                page=prev.page,
                paragraph_index=page.paragraph_index,
                start=0,
                section_index=page.section_index,
            )
            continue
        collapsed.append(page)
    return [
        PageStart(
            page=index,
            paragraph_index=item.paragraph_index,
            start=item.start,
            section_index=item.section_index,
        )
        for index, item in enumerate(collapsed, start=1)
    ]


def read_pagination(doc: DocumentObject) -> tuple[list[PageStart], list[SectionLayout], str]:
    pages: list[PageStart] = []
    lengths: dict[int, int] = {}
    section_index = 1
    saw_rendered = False
    for paragraph_index, paragraph in enumerate(doc.paragraphs, start=1):
        if not pages:
            pages.append(
                PageStart(page=1, paragraph_index=paragraph_index, start=0, section_index=section_index)
            )
        offset, rendered = _walk(paragraph._p, pages, paragraph_index, 0, section_index)
        lengths[paragraph_index] = offset
        saw_rendered = saw_rendered or rendered
        p_pr = paragraph._p.pPr
        if p_pr is not None and p_pr.sectPr is not None:
            section_index += 1
    pages = _collapse_boundary(pages, lengths)
    if not pages:
        pages.append(PageStart(page=1, paragraph_index=1, start=0, section_index=1))

    sections = [
        SectionLayout(
            section_index=index,
            width_mm=_mm(section.page_width),
            height_mm=_mm(section.page_height),
            top_mm=_mm(section.top_margin),
            right_mm=_mm(section.right_margin),
            bottom_mm=_mm(section.bottom_margin),
            left_mm=_mm(section.left_margin),
        )
        for index, section in enumerate(doc.sections, start=1)
    ]
    return pages, sections, "word" if saw_rendered else "explicit"
