"""Drawing-shape rules under the motto, the issuing unit, and the abstract.

Length is a fraction of the measured text, read from the selected pack.
Position is the pack's centered flag applied to that text. This module does
not contain a millimetre from a decree. A pack field that is missing is
reported and not drawn.
"""

from __future__ import annotations

from dataclasses import dataclass

from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from lxml import etree

from app.engine.roles import (
    DATE_PATTERN,
    ParagraphRole,
    classify_paragraphs,
    component_ids_in_text,
    paragraph_alignment_token,
)
from app.engine.text_measure import measure_text
from app.standards.base import DocumentStandard, RuleLine

# English Metric Units per point. A unit conversion, not a length from a pack.
EMU_PER_PT = 12700

_WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_WPS_URI = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

_LABEL = {
    "national_motto": "tiêu ngữ",
    "issuing_agency": "tên cơ quan ban hành",
    "document_abstract": "trích yếu",
}

_LINE_PRESETS = {"line", "straightConnector1", "straightConnector2"}


@dataclass(frozen=True)
class RuleLineFinding:
    component: str
    paragraph_index: int | None
    location: str
    title: str
    message: str
    current_value: str
    expected_value: str
    reference: str
    auto_fixable: bool


@dataclass(frozen=True)
class _Shape:
    anchor: etree._Element
    cx: int
    x: int | None
    y: int | None
    h_align: str | None


def measure_paragraph(paragraph) -> tuple[int, int] | None:
    """Return ``(text_width_emu, glyph_bottom_emu)`` or None when a run cannot be measured."""
    width_pt = 0.0
    box_pt = 0.0
    seen = False
    for run in paragraph.runs:
        text = run.text
        if text == "":
            continue
        if run.font.size is None:
            return None
        measured = measure_text(text, run.font.size.pt, bold=run.bold is True)
        if measured is None:
            return None
        width, box = measured
        width_pt += width
        box_pt = max(box_pt, box)
        seen = True
    if not seen:
        return None
    return round(width_pt * EMU_PER_PT), round(box_pt * EMU_PER_PT)


def rule_line_findings(doc, standard: DocumentStandard) -> list[RuleLineFinding]:
    indexes = {id(paragraph._p): index for index, paragraph in enumerate(doc.paragraphs, start=1)}
    findings: list[RuleLineFinding] = []
    for paragraph, component in find_rule_targets(doc, standard):
        described = _describe(doc, paragraph, standard, component)
        if described is None:
            continue
        paragraph_index = indexes.get(id(paragraph._p))
        findings.append(
            RuleLineFinding(
                component=component,
                paragraph_index=paragraph_index,
                location=f"Đoạn {paragraph_index}" if paragraph_index is not None else "Ô bảng",
                **described,
            )
        )
    return findings


def apply_rule_lines(doc, standard: DocumentStandard) -> None:
    for paragraph, component in find_rule_targets(doc, standard):
        rule = _rule_for(standard, component)
        if rule is None:
            continue
        _fix_paragraph(doc, paragraph, rule)


def ensure_rule_line(doc, paragraph, standard: DocumentStandard, component: str) -> None:
    """Draw one pack line on a paragraph the caller already chose. No-op when the pack has no number."""
    rule = _rule_for(standard, component)
    if rule is None:
        return
    _fix_paragraph(doc, paragraph, rule)


def set_paragraph_text_keep_shapes(paragraph, text: str) -> None:
    """Replace the paragraph's words and leave drawing shapes in place."""
    saved = _detach_shapes(paragraph._p)
    paragraph.text = text
    _restore_shapes(paragraph, saved)


def set_run_text_keep_shapes(run, text: str) -> None:
    """Replace one run's words and leave a drawing in that run in place."""
    saved = _detach_shapes(run._r)
    run.text = text
    for node in saved:
        run._r.append(node)


def find_rule_targets(doc, standard: DocumentStandard) -> list[tuple[Paragraph, str]]:
    paragraphs = list(_iter_paragraphs(doc))
    targets: list[tuple[Paragraph, str]] = []
    for paragraph in paragraphs:
        if _is_motto(paragraph.text, standard):
            targets.append((paragraph, "national_motto"))

    ordered = _through_first_body(doc, standard, paragraphs)
    agency = _issuing_paragraph(ordered, standard)
    if agency is not None:
        targets.append((agency, "issuing_agency"))
    abstract = _abstract_paragraph(ordered, standard)
    if abstract is not None:
        targets.append((abstract, "document_abstract"))
    return targets


def _describe(doc, paragraph, standard: DocumentStandard, component: str) -> dict[str, str | bool] | None:
    label = _LABEL[component]
    rule = _rule_for(standard, component)
    if rule is None:
        return {
            "title": f"Đường kẻ dưới {label} chưa được mã hóa",
            "message": "Bộ quy chuẩn chưa có số cho đường kẻ này.",
            "current_value": "Không có số",
            "expected_value": "Chưa mã hóa",
            "reference": standard.reference,
            "auto_fixable": False,
        }
    measured = measure_paragraph(paragraph)
    if measured is None:
        return {
            "title": f"Đường kẻ dưới {label} chưa đo được",
            "message": "Chưa đo được độ dài dòng chữ, nên không vẽ đường kẻ.",
            "current_value": "Không đo được",
            "expected_value": _expected(rule),
            "reference": rule.reference,
            "auto_fixable": False,
        }
    text_width, box = measured
    shapes = _line_shapes(paragraph)
    if not shapes:
        if _has_underline(paragraph):
            current = "Gạch chân chữ"
        elif _has_bottom_border(paragraph):
            current = "Viền dưới đoạn"
        else:
            current = "Không có"
        return _wrong(label, rule, current)
    shape = shapes[0]
    problems: list[str] = []
    if not _length_ok(shape.cx, text_width, rule):
        ratio = shape.cx / text_width if text_width else 0
        problems.append(f"Dài {ratio:.2f} lần dòng chữ")
    if not _position_ok(doc, paragraph, shape, text_width, box, rule):
        problems.append("Lệch khỏi dòng chữ")
    if _has_underline(paragraph):
        problems.append("Gạch chân chữ")
    if _has_bottom_border(paragraph):
        problems.append("Viền dưới đoạn")
    if not problems:
        return None
    return _wrong(label, rule, ", ".join(problems))


def _wrong(label: str, rule: RuleLine, current: str) -> dict[str, str | bool]:
    return {
        "title": f"Đường kẻ dưới {label} chưa đúng",
        "message": f"Đường kẻ dưới {label} phải là hình vẽ đúng độ dài và vị trí của bộ quy chuẩn.",
        "current_value": current,
        "expected_value": _expected(rule),
        "reference": rule.reference,
        "auto_fixable": True,
    }


def _expected(rule: RuleLine) -> str:
    if rule.length_ratio_min == rule.length_ratio_max:
        span = _fmt_ratio(rule.length_ratio_min)
        text = f"Hình vẽ dài {span} lần dòng chữ"
    else:
        text = (
            f"Hình vẽ dài {_fmt_ratio(rule.length_ratio_min)}–{_fmt_ratio(rule.length_ratio_max)} lần dòng chữ"
        )
    if rule.approximate:
        text += " (khoảng)"
    if rule.centered:
        text += ", cân đối với dòng chữ"
    return text


def _fmt_ratio(value: float) -> str:
    for denominator in (1, 2, 3):
        numerator = round(value * denominator)
        if abs(value * denominator - numerator) < 1e-6 and numerator > 0:
            if denominator == 1:
                return str(numerator)
            return f"{numerator}/{denominator}"
    return f"{value:.2f}"


def _fix_paragraph(doc, paragraph, rule: RuleLine) -> None:
    measured = measure_paragraph(paragraph)
    if measured is None:
        return
    text_width, box = measured
    shapes = _line_shapes(paragraph)
    if shapes:
        shape = shapes[0]
        keep_length = _length_ok(shape.cx, text_width, rule)
        cx = shape.cx if keep_length else round(text_width * rule.length_ratio_fix)
        x = _line_left(doc, paragraph, text_width, cx)
        if x is None:
            return
        already = (
            keep_length
            and _position_ok(doc, paragraph, shape, text_width, box, rule)
            and not _has_underline(paragraph)
            and not _has_bottom_border(paragraph)
        )
        if not already:
            _write_geometry(shape, cx, x, box)
    else:
        cx = round(text_width * rule.length_ratio_fix)
        x = _line_left(doc, paragraph, text_width, cx)
        if x is None:
            return
        _append_shape(doc, paragraph, cx, x, box)
    _strip_underline(paragraph)
    _strip_bottom_border(paragraph)


def _length_ok(cx: int, text_width: int, rule: RuleLine) -> bool:
    if text_width <= 0:
        return False
    ratio = cx / text_width
    slack = EMU_PER_PT / text_width
    extra = rule.approximate_tolerance or 0.0
    return (rule.length_ratio_min - extra - slack) <= ratio <= (rule.length_ratio_max + extra + slack)


def _position_ok(doc, paragraph, shape: _Shape, text_width: int, box: int, rule: RuleLine) -> bool:
    if shape.y is None or abs(shape.y - box) > EMU_PER_PT:
        return False
    if not rule.centered:
        return True
    expected = _line_left(doc, paragraph, text_width, shape.cx)
    if expected is None:
        return shape.h_align == "center" and paragraph_alignment_token(paragraph) == "center"
    if shape.x is None:
        return False
    return abs(shape.x - expected) <= EMU_PER_PT


def _line_left(doc, paragraph, text_width: int, line_length: int) -> int | None:
    alignment = paragraph_alignment_token(paragraph)
    if alignment == "left":
        return (text_width - line_length) // 2
    column = _content_width(doc, paragraph)
    if column is None:
        return None
    if alignment == "center":
        return (column - line_length) // 2
    return column - text_width + (text_width - line_length) // 2


def _content_width(doc, paragraph) -> int | None:
    cell_width = _cell_width(paragraph)
    if cell_width is not None:
        return cell_width
    if not doc.sections:
        return None
    section = doc.sections[0]
    if section.page_width is None or section.left_margin is None or section.right_margin is None:
        return None
    return int(section.page_width) - int(section.left_margin) - int(section.right_margin)


def _cell_width(paragraph) -> int | None:
    cell = paragraph._p.getparent()
    while cell is not None and cell.tag != qn("w:tc"):
        cell = cell.getparent()
    if cell is None:
        return None
    props = cell.find(qn("w:tcPr"))
    if props is None:
        return None
    tc_w = props.find(qn("w:tcW"))
    if tc_w is None or tc_w.get(qn("w:type")) != "dxa":
        return None
    raw = tc_w.get(qn("w:w"))
    if raw is None or not raw.isdigit():
        return None
    # One twip is 635 EMU. A unit conversion, not a pack length.
    return int(raw) * 635


def _rule_for(standard: DocumentStandard, component: str) -> RuleLine | None:
    return {
        "national_motto": standard.motto_rule,
        "issuing_agency": standard.issuing_agency_rule,
        "document_abstract": standard.abstract_rule,
    }.get(component)


def _iter_paragraphs(doc):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            for node in child.iter(qn("w:p")):
                yield Paragraph(node, doc)


def _through_first_body(doc, standard: DocumentStandard, paragraphs: list[Paragraph]) -> list[Paragraph]:
    first_body = None
    for paragraph, role in zip(doc.paragraphs, classify_paragraphs(doc, standard)):
        if role == ParagraphRole.BODY:
            first_body = paragraph._p
            break
    if first_body is None:
        return paragraphs
    ordered: list[Paragraph] = []
    for paragraph in paragraphs:
        ordered.append(paragraph)
        if paragraph._p is first_body:
            break
    return ordered


def _issuing_paragraph(ordered: list[Paragraph], standard: DocumentStandard) -> Paragraph | None:
    symbol_or_date = [
        index
        for index, paragraph in enumerate(ordered)
        if _is_symbol(paragraph.text, standard) or _is_date(paragraph.text)
    ]
    motto_indexes = [index for index, paragraph in enumerate(ordered) if _is_motto(paragraph.text, standard)]
    if symbol_or_date:
        end = min(symbol_or_date)
    elif motto_indexes:
        end = min(motto_indexes)
    else:
        return None
    candidates = [ordered[index] for index in range(end) if _is_agency_text(ordered[index].text, standard)]
    bold = [paragraph for paragraph in candidates if _is_bold(paragraph)]
    if bold:
        return bold[-1]
    if candidates:
        return candidates[-1]
    return None


def _abstract_paragraph(ordered: list[Paragraph], standard: DocumentStandard) -> Paragraph | None:
    anchors = [
        index
        for index, paragraph in enumerate(ordered)
        if _is_motto(paragraph.text, standard) or _is_symbol(paragraph.text, standard) or _is_date(paragraph.text)
    ]
    if not anchors:
        return None
    for index in range(max(anchors) + 1, len(ordered)):
        paragraph = ordered[index]
        if not _is_all_caps(paragraph.text) or _is_national_name(paragraph.text, standard):
            continue
        nxt = _next_text(ordered, index)
        if nxt is None:
            return None
        if paragraph_alignment_token(nxt) != "center":
            return None
        if (
            _is_all_caps(nxt.text)
            or _is_motto(nxt.text, standard)
            or _is_national_name(nxt.text, standard)
            or _is_symbol(nxt.text, standard)
            or _is_date(nxt.text)
        ):
            return None
        return nxt
    return None


def _next_text(paragraphs: list[Paragraph], index: int) -> Paragraph | None:
    for paragraph in paragraphs[index + 1 :]:
        if paragraph.text.strip():
            return paragraph
    return None


def _is_motto(text: str, standard: DocumentStandard) -> bool:
    stripped = text.strip()
    if not stripped or not standard.national_motto_markers:
        return False
    lower = stripped.lower()
    return all(marker.lower() in lower for marker in standard.national_motto_markers)


def _is_national_name(text: str, standard: DocumentStandard) -> bool:
    folded = " ".join(text.split()).upper()
    return any(marker.upper() in folded for marker in standard.national_name_markers)


def _is_symbol(text: str, standard: DocumentStandard) -> bool:
    return "document_symbol" in component_ids_in_text(text, standard)


def _is_date(text: str) -> bool:
    match = DATE_PATTERN.search(text)
    if match is None:
        return False
    return text[match.end() :].strip(" \t.,;") == ""


def _is_agency_text(text: str, standard: DocumentStandard) -> bool:
    stripped = text.strip()
    if not stripped or not _is_all_caps(stripped):
        return False
    if _is_national_name(stripped, standard) or _is_motto(stripped, standard):
        return False
    return True


def _is_all_caps(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    return bool(letters) and text.strip().isupper()


def _is_bold(paragraph) -> bool:
    runs = [run for run in paragraph.runs if run.text.strip()]
    return bool(runs) and all(run.bold is True for run in runs)


def _line_shapes(paragraph) -> list[_Shape]:
    found: list[_Shape] = []
    for anchor in paragraph._p.iter(f"{_WP}anchor"):
        shape = _read_anchor(anchor)
        if shape is not None:
            found.append(shape)
    return found


def _read_anchor(anchor) -> _Shape | None:
    extent = anchor.find(f"{_WP}extent")
    if extent is None:
        return None
    try:
        cx = int(extent.get("cx") or 0)
        cy = int(extent.get("cy") or 0)
    except ValueError:
        return None
    preset = anchor.find(f".//{_A}prstGeom")
    name = preset.get("prst") if preset is not None else ""
    horizontal = name in _LINE_PRESETS and cy <= max(cx, 1)
    flat_rect = name == "rect" and cy <= EMU_PER_PT and cx > cy
    if not horizontal and not flat_rect:
        return None
    position_h = anchor.find(f"{_WP}positionH")
    position_v = anchor.find(f"{_WP}positionV")
    return _Shape(
        anchor=anchor,
        cx=cx,
        x=_offset(position_h),
        y=_offset(position_v),
        h_align=_align(position_h),
    )


def _offset(position) -> int | None:
    if position is None:
        return None
    node = position.find(f"{_WP}posOffset")
    if node is None or node.text is None:
        return None
    try:
        return int(node.text)
    except ValueError:
        return None


def _align(position) -> str | None:
    if position is None:
        return None
    node = position.find(f"{_WP}align")
    if node is None or node.text is None:
        return None
    return node.text


def _write_geometry(shape: _Shape, cx: int, x: int, y: int) -> None:
    extent = shape.anchor.find(f"{_WP}extent")
    if extent is not None:
        extent.set("cx", str(cx))
    for node in shape.anchor.iter(f"{_A}ext"):
        node.set("cx", str(cx))
    _set_offset(shape.anchor.find(f"{_WP}positionH"), x)
    _set_offset(shape.anchor.find(f"{_WP}positionV"), y)


def _set_offset(position, value: int) -> None:
    if position is None:
        return
    align = position.find(f"{_WP}align")
    if align is not None:
        position.remove(align)
    node = position.find(f"{_WP}posOffset")
    if node is None:
        node = etree.SubElement(position, f"{_WP}posOffset")
    node.text = str(value)


def _append_shape(doc, paragraph, cx: int, x: int, y: int) -> None:
    doc_id = _next_doc_pr_id(doc)
    xml = f"""
    <w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
         xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
         xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
         xmlns:r="{_R_NS}"
         xmlns:wps="{_WPS_URI}">
      <w:drawing>
        <wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="251658240"
                   behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">
          <wp:simplePos x="0" y="0"/>
          <wp:positionH relativeFrom="column"><wp:posOffset>{x}</wp:posOffset></wp:positionH>
          <wp:positionV relativeFrom="paragraph"><wp:posOffset>{y}</wp:posOffset></wp:positionV>
          <wp:extent cx="{cx}" cy="0"/>
          <wp:effectExtent l="0" t="0" r="0" b="0"/>
          <wp:wrapNone/>
          <wp:docPr id="{doc_id}" name="rule-line"/>
          <wp:cNvGraphicFramePr>
            <a:graphicFrameLocks noChangeAspect="0"/>
          </wp:cNvGraphicFramePr>
          <a:graphic>
            <a:graphicData uri="{_WPS_URI}">
              <wps:wsp>
                <wps:cNvCnPr/>
                <wps:spPr>
                  <a:xfrm>
                    <a:off x="0" y="0"/>
                    <a:ext cx="{cx}" cy="0"/>
                  </a:xfrm>
                  <a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>
                  <a:ln>
                    <a:solidFill><a:srgbClr val="000000"/></a:solidFill>
                  </a:ln>
                </wps:spPr>
                <wps:bodyPr/>
              </wps:wsp>
            </a:graphicData>
          </a:graphic>
        </wp:anchor>
      </w:drawing>
    </w:r>
    """
    paragraph._p.append(etree.fromstring(xml))


def _next_doc_pr_id(doc) -> int:
    ids: list[int] = []
    for node in doc.element.iter(f"{_WP}docPr"):
        raw = node.get("id")
        if raw and raw.isdigit():
            ids.append(int(raw))
    return max(ids, default=0) + 1


def _detach_shapes(element) -> list:
    saved = []
    for node in list(element.iter(qn("w:drawing"))) + list(element.iter(qn("w:pict"))):
        parent = node.getparent()
        if parent is not None:
            parent.remove(node)
        saved.append(node)
    return saved


def _restore_shapes(paragraph, saved) -> None:
    if not saved:
        return
    run = paragraph.add_run()
    for node in saved:
        run._r.append(node)


def _has_underline(paragraph) -> bool:
    for node in paragraph._p.iter(qn("w:u")):
        value = node.get(qn("w:val"))
        if value not in {"none", "0", "false"}:
            return True
    return False


def _has_bottom_border(paragraph) -> bool:
    return paragraph._p.find(f"{qn('w:pPr')}/{qn('w:pBdr')}/{qn('w:bottom')}") is not None


def _strip_underline(paragraph) -> None:
    for node in list(paragraph._p.iter(qn("w:u"))):
        parent = node.getparent()
        if parent is not None:
            parent.remove(node)


def _strip_bottom_border(paragraph) -> None:
    for border in list(paragraph._p.iter(qn("w:pBdr"))):
        bottom = border.find(qn("w:bottom"))
        if bottom is not None:
            border.remove(bottom)
        if len(border) == 0:
            parent = border.getparent()
            if parent is not None:
                parent.remove(border)
