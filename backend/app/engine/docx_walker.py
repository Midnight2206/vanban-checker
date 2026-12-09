"""Convert legacy runs in a copy of a docx. Does not normalize paragraphs."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.oxml import serialize_part_xml
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from pydantic import BaseModel, ConfigDict

from app.engine.converters.base import LegacyCodec
from app.engine.converters.registry import CodecRegistry, build_registry
from app.engine import legacy_config
from app.engine.legacy_config import LegacyConfig

_XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_SLOTS = ("ascii", "hAnsi", "cs", "eastAsia")
_THEMES = ("asciiTheme", "hAnsiTheme", "cstheme", "csTheme", "eastAsiaTheme")
_STORY_RELS = {RT.HEADER, RT.FOOTER, RT.FOOTNOTES, RT.ENDNOTES}
_RUN_PARENTS = {qn("w:hyperlink"), qn("w:ins"), qn("w:smartTag")}


class LegacyWarning(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    location: str
    message: str


class LegacyReport(BaseModel):
    """JSON report. Locations name runs. Document text is not included."""

    model_config = ConfigDict(extra="forbid")

    converted_runs: dict[str, int]
    converted_chars: int
    skipped_unknown_fonts: list[str]
    warnings: list[LegacyWarning]
    suspected_unconverted: list[str]


@dataclass
class LegacyConversion:
    report: LegacyReport
    docx_bytes: bytes | None


@dataclass
class _RunInfo:
    run: object
    location: str
    kind: str
    text: str
    nodes: list


def convert_legacy_docx(
    content: bytes,
    *,
    dry_run: bool = False,
    config: LegacyConfig | None = None,
) -> LegacyConversion:
    """Convert a copy. A dry run returns the report and does not serialize the file."""
    settings = config or legacy_config.load_legacy_config()
    document = Document(BytesIO(content))
    report = convert_document(document, config=settings)
    if dry_run:
        return LegacyConversion(report, None)
    buffer = BytesIO()
    document.save(buffer)
    return LegacyConversion(report, buffer.getvalue())


def convert_document(
    document: Document,
    config: LegacyConfig | None = None,
    registry: CodecRegistry | None = None,
) -> LegacyReport:
    """Rewrite legacy runs in this document. Shared styles are not edited."""
    settings = config or legacy_config.load_legacy_config()
    registry = registry or build_registry(settings)
    counts = {codec_id: 0 for codec_id in settings.codecs}
    warnings: list[LegacyWarning] = []
    suspected: list[str] = []
    unknown: set[str] = set()
    styles, defaults = _load_styles(document)
    state = _State(settings, registry, counts, warnings, suspected, unknown, styles, defaults)
    for part in _story_parts(document):
        root, from_blob = _root(part)
        _walk_part(root, _stem(part), state)
        if from_blob:
            part._blob = serialize_part_xml(root)
    return LegacyReport(
        converted_runs=counts,
        converted_chars=state.converted_chars,
        skipped_unknown_fonts=sorted(unknown),
        warnings=warnings,
        suspected_unconverted=suspected,
    )


@dataclass
class _State:
    config: LegacyConfig
    registry: CodecRegistry
    counts: dict[str, int]
    warnings: list[LegacyWarning]
    suspected: list[str]
    unknown: set[str]
    styles: dict
    defaults: object | None
    converted_chars: int = 0


def _story_parts(document: Document) -> list:
    parts = [document.part]
    seen = {document.part.partname}
    for rel in document.part.rels.values():
        if rel.reltype not in _STORY_RELS or rel.is_external:
            continue
        part = rel.target_part
        if part.partname in seen:
            continue
        seen.add(part.partname)
        parts.append(part)
    return parts


def _root(part) -> tuple[object, bool]:
    element = getattr(part, "element", None)
    if element is not None:
        return element, False
    blob = part.blob
    if blob.startswith(b"<?xml"):
        blob = blob.split(b"?>", 1)[1].lstrip()
    return parse_xml(blob), True


def _stem(part) -> str:
    name = str(part.partname)
    return name.rsplit("/", 1)[-1].removesuffix(".xml")


def _walk_part(root, part_name: str, state: _State) -> None:
    paragraphs = root.findall(".//" + qn("w:p"))
    for paragraph_index, paragraph in enumerate(paragraphs):
        runs = _paragraph_runs(paragraph)
        items: list[_RunInfo] = []
        for run_index, run in enumerate(runs):
            info = _describe(run, f"{part_name}/p[{paragraph_index}]/r[{run_index}]")
            if info is None:
                continue
            items.append(info)
        _convert_items(paragraph, items, state)


def _paragraph_runs(paragraph) -> list:
    runs = []
    for child in paragraph:
        if child.tag == qn("w:r"):
            runs.append(child)
        elif child.tag in _RUN_PARENTS:
            runs.extend(node for node in child if node.tag == qn("w:r"))
        elif child.tag == qn("w:sdt"):
            content = child.find(qn("w:sdtContent"))
            if content is None or content.find(".//" + qn("w:p")) is not None:
                continue
            runs.extend(
                node
                for node in content.iter(qn("w:r"))
                if not _inside_paragraph(node, content)
            )
    return runs


def _describe(run, location: str) -> _RunInfo | None:
    nodes = _text_nodes(run)
    if _has(run, "sym"):
        kind = "sym"
    elif _has(run, "tab") or _has(run, "br"):
        kind = "broken"
    elif nodes:
        kind = "text"
    else:
        return None
    text = "".join(node.text or "" for node in nodes)
    return _RunInfo(run, location, kind, text, nodes)


def _convert_items(paragraph, items: list[_RunInfo], state: _State) -> None:
    index = 0
    while index < len(items):
        item = items[index]
        if item.kind == "sym":
            state.warnings.append(
                LegacyWarning(
                    code="symbol_run",
                    location=item.location,
                    message="Run có ký hiệu, chưa chuyển.",
                )
            )
            index += 1
            continue
        font, codec = _choose_font(item.run, paragraph, state)
        if codec is None:
            _note_unknown(item, font, state)
            index += 1
            continue
        if item.kind == "broken":
            _convert_broken(item, codec, font or "", state)
            index += 1
            continue
        group = [item]
        fonts = [font or ""]
        if codec.groups_adjacent_runs:
            cursor = index + 1
            while cursor < len(items):
                nxt = items[cursor]
                if nxt.kind != "text":
                    break
                nxt_font, nxt_codec = _choose_font(nxt.run, paragraph, state)
                if nxt_codec is None or nxt_codec.codec_id != codec.codec_id:
                    break
                if not nxt_codec.groups_adjacent_runs:
                    break
                if (nxt_font or "").casefold() != (font or "").casefold():
                    break
                group.append(nxt)
                fonts.append(nxt_font or "")
                cursor += 1
            index = cursor
        else:
            index += 1
        _apply_group(group, codec, fonts[0], state)


def _convert_broken(item: _RunInfo, codec: LegacyCodec, font: str, state: _State) -> None:
    changed = 0
    for node in item.nodes:
        source = node.text or ""
        mapped = "".join(piece for piece, _start, _end in codec.tokens(source))
        target = codec.finish(mapped, font)
        _set_text(node, target)
        changed += _changed(source, target)
    _set_run_font(item.run, state.config.destination_font)
    state.counts[codec.codec_id] = state.counts.get(codec.codec_id, 0) + 1
    state.converted_chars += changed


def _apply_group(group: list[_RunInfo], codec: LegacyCodec, font: str, state: _State) -> None:
    source = "".join(item.text for item in group)
    tokens = list(codec.tokens(source))
    ranges: list[tuple[int, int]] = []
    cursor = 0
    for item in group:
        ranges.append((cursor, cursor + len(item.text)))
        cursor += len(item.text)
    outputs: list[str] = []
    crossed = False
    for start, end in ranges:
        bits: list[str] = []
        for piece, token_start, token_end in tokens:
            if token_end <= start or token_start >= end:
                continue
            if token_start < start or token_end > end:
                crossed = True
            else:
                bits.append(piece)
        outputs.append(codec.finish("".join(bits), font))
    whole = codec.finish("".join(piece for piece, _start, _end in tokens), font)
    if crossed or "".join(outputs) != whole:
        _write_run(group[0], whole)
        for item in group[1:]:
            _clear_text(item)
        for item in group:
            _set_run_font(item.run, state.config.destination_font)
            state.counts[codec.codec_id] = state.counts.get(codec.codec_id, 0) + 1
        state.warnings.append(
            LegacyWarning(
                code="run_merged",
                location=group[0].location,
                message="Không tách được run, đã gộp.",
            )
        )
        state.converted_chars += _changed(source, whole)
        return
    for item, output in zip(group, outputs):
        _write_run(item, output)
        _set_run_font(item.run, state.config.destination_font)
        state.counts[codec.codec_id] = state.counts.get(codec.codec_id, 0) + 1
    state.converted_chars += _changed(source, "".join(outputs))


def _note_unknown(item: _RunInfo, font: str | None, state: _State) -> None:
    if font and state.registry.is_known(font):
        return
    if not item.text:
        return
    suspicious = sum(
        1 for char in item.text if state.registry.is_suspicious(char, state.config.heuristic_chars)
    )
    if suspicious <= 0 or suspicious < state.config.heuristic_threshold:
        return
    state.suspected.append(item.location)
    state.warnings.append(
        LegacyWarning(
            code="suspected_unconverted",
            location=item.location,
            message="Có dấu hiệu bảng mã cũ nhưng không có font legacy.",
        )
    )
    if font:
        state.unknown.add(font)


def _choose_font(run, paragraph, state: _State) -> tuple[str | None, LegacyCodec | None]:
    slots = _effective_slots(run, paragraph, state.styles, state.defaults)
    names = [slots[slot] for slot in _SLOTS if slots.get(slot)]
    for name in names:
        codec = state.registry.match(name)
        if codec is not None:
            return name, codec
    for name in names:
        if state.registry.is_known(name):
            return name, None
    return (names[0] if names else None), None


def _effective_slots(run, paragraph, styles: dict, defaults) -> dict[str, str]:
    found: dict[str, str] = {}
    r_pr = run.find(qn("w:rPr"))
    _fill(found, _rfonts(r_pr))
    if r_pr is not None:
        r_style = r_pr.find(qn("w:rStyle"))
        if r_style is not None:
            _fill(found, _style_fonts(r_style.get(qn("w:val")), styles))
    p_pr = paragraph.find(qn("w:pPr"))
    if p_pr is not None:
        p_style = p_pr.find(qn("w:pStyle"))
        if p_style is not None:
            _fill(found, _style_fonts(p_style.get(qn("w:val")), styles))
    _fill(found, _default_fonts(defaults))
    return found


def _fill(found: dict[str, str], incoming: dict[str, str]) -> None:
    for slot, value in incoming.items():
        found.setdefault(slot, value)


def _rfonts(r_pr) -> dict[str, str]:
    if r_pr is None:
        return {}
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        return {}
    found = {}
    for slot in _SLOTS:
        value = r_fonts.get(qn(f"w:{slot}"))
        if value:
            found[slot] = value
    return found


def _style_fonts(style_id: str | None, styles: dict) -> dict[str, str]:
    found: dict[str, str] = {}
    seen: set[str] = set()
    current = style_id
    while current and current not in seen:
        seen.add(current)
        style = styles.get(current)
        if style is None:
            break
        _fill(found, _rfonts(style.find(qn("w:rPr"))))
        based = style.find(qn("w:basedOn"))
        current = based.get(qn("w:val")) if based is not None else None
    return found


def _default_fonts(defaults) -> dict[str, str]:
    if defaults is None:
        return {}
    rpr_default = defaults.find(qn("w:rPrDefault"))
    if rpr_default is None:
        return {}
    return _rfonts(rpr_default.find(qn("w:rPr")))


def _load_styles(document: Document) -> tuple[dict, object | None]:
    try:
        styles_part = document.part.part_related_by(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"
        )
    except KeyError:
        return {}, None
    styles = {}
    for style in styles_part.element.findall(qn("w:style")):
        style_id = style.get(qn("w:styleId"))
        if style_id:
            styles[style_id] = style
    return styles, styles_part.element.find(qn("w:docDefaults"))


def _text_nodes(run) -> list:
    return [node for node in run.iter(qn("w:t")) if not _inside_paragraph(node, run)]


def _has(run, tag: str) -> bool:
    return any(not _inside_paragraph(node, run) for node in run.iter(qn(f"w:{tag}")))


def _inside_paragraph(node, stop) -> bool:
    parent = node.getparent()
    while parent is not None and parent is not stop:
        if parent.tag == qn("w:p"):
            return True
        parent = parent.getparent()
    return False


def _write_run(item: _RunInfo, text: str) -> None:
    if not item.nodes:
        node = OxmlElement("w:t")
        item.run.append(node)
        item.nodes.append(node)
    _set_text(item.nodes[0], text)
    for extra in item.nodes[1:]:
        parent = extra.getparent()
        if parent is not None:
            parent.remove(extra)
    del item.nodes[1:]


def _clear_text(item: _RunInfo) -> None:
    for node in list(item.nodes):
        parent = node.getparent()
        if parent is not None:
            parent.remove(node)
    item.nodes.clear()


def _set_text(node, text: str) -> None:
    node.text = text
    if text[:1].isspace() or text[-1:].isspace():
        node.set(_XML_SPACE, "preserve")


def _set_run_font(run, font_name: str) -> None:
    r_pr = run.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        run.insert(0, r_pr)
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for slot in _SLOTS:
        r_fonts.set(qn(f"w:{slot}"), font_name)
    for theme in _THEMES:
        key = qn(f"w:{theme}")
        if key in r_fonts.attrib:
            del r_fonts.attrib[key]


def _changed(source: str, target: str) -> int:
    if len(source) == len(target):
        return sum(left != right for left, right in zip(source, target))
    if source == target:
        return 0
    return len(source)
