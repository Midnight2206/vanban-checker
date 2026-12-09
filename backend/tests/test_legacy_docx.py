"""Built documents: legacy fonts convert, everything else stays."""

from __future__ import annotations

import zipfile
from io import BytesIO

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.opc.constants import CONTENT_TYPE as CT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import XmlPart
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from lxml import etree

from app.engine.converters.registry import CodecRegistry
from app.engine.docx_walker import convert_document, convert_legacy_docx
from app.engine.legacy_config import load_legacy_config

SAMPLE = "Céng hßa x· héi chñ nghÜa ViÖt Nam"
EXPECTED = "Cộng hòa xã hội chủ nghĩa Việt Nam"
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def _font(run, name: str) -> None:
    element = run._element
    r_pr = element.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        element.insert(0, r_pr)
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        r_pr.append(fonts)
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), name)


def _clear_run_font(run) -> None:
    r_pr = run._element.find(qn("w:rPr"))
    if r_pr is None:
        return
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is not None:
        r_pr.remove(fonts)


def _style_font(style, name: str) -> None:
    r_pr = style.element.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        style.element.append(r_pr)
    fonts = OxmlElement("w:rFonts")
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), name)
    r_pr.append(fonts)


def _save(document: Document) -> bytes:
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _open(blob: bytes) -> Document:
    return Document(BytesIO(blob))


def _fonts(run) -> dict[str, str | None]:
    fonts = run._element.find(qn("w:rPr")).find(qn("w:rFonts"))
    return {slot: fonts.get(qn(f"w:{slot}")) for slot in ("ascii", "hAnsi", "cs", "eastAsia")}


def _zip_text(blob: bytes, name: str) -> str:
    with zipfile.ZipFile(BytesIO(blob)) as package:
        root = etree.fromstring(package.read(name))
    return "".join(root.xpath("//w:t/text()", namespaces=NS))


def test_vntime_on_the_run_converts_and_sets_only_the_run_font():
    document = Document()
    run = document.add_paragraph().add_run(SAMPLE)
    run.bold = True
    run.italic = True
    run.underline = True
    run.font.color.rgb = RGBColor(0x11, 0x22, 0x33)
    run.font.size = Pt(14)
    _font(run, ".VnTime")
    result = convert_legacy_docx(_save(document))
    opened = _open(result.docx_bytes)
    converted = opened.paragraphs[0].runs[0]
    assert converted.text == EXPECTED
    assert _fonts(converted) == {slot: "Times New Roman" for slot in ("ascii", "hAnsi", "cs", "eastAsia")}
    assert converted.bold is True
    assert converted.italic is True
    assert converted.underline is True
    assert converted.font.size == Pt(14)
    assert str(converted.font.color.rgb) == "112233"
    assert result.report.converted_runs["tcvn3"] == 1
    assert result.report.converted_chars == sum(a != b for a, b in zip(SAMPLE, EXPECTED))


def test_font_on_the_paragraph_style_is_not_edited():
    document = Document()
    style = document.styles.add_style("LegacyBody", WD_STYLE_TYPE.PARAGRAPH)
    _style_font(style, ".VnTime")
    before = style.element.xml
    paragraph = document.add_paragraph(style=style)
    run = paragraph.add_run(SAMPLE)
    _clear_run_font(run)
    result = convert_legacy_docx(_save(document))
    opened = _open(result.docx_bytes)
    assert opened.paragraphs[0].runs[0].text == EXPECTED
    assert _fonts(opened.paragraphs[0].runs[0])["hAnsi"] == "Times New Roman"
    style_fonts = opened.styles["LegacyBody"].element.find(qn("w:rPr")).find(qn("w:rFonts"))
    assert style_fonts.get(qn("w:ascii")) == ".VnTime"
    assert style_fonts.get(qn("w:hAnsi")) == ".VnTime"
    assert ".VnTime" in before


def test_character_style_beats_the_paragraph_style():
    document = Document()
    paragraph_style = document.styles.add_style("PlainBody", WD_STYLE_TYPE.PARAGRAPH)
    _style_font(paragraph_style, "Times New Roman")
    character_style = document.styles.add_style("LegacyRun", WD_STYLE_TYPE.CHARACTER)
    _style_font(character_style, ".VnTime")
    paragraph = document.add_paragraph(style=paragraph_style)
    run = paragraph.add_run(SAMPLE)
    run.style = character_style
    _clear_run_font(run)
    result = convert_legacy_docx(_save(document))
    assert _open(result.docx_bytes).paragraphs[0].runs[0].text == EXPECTED


def test_doc_defaults_font_is_used_when_the_run_has_none():
    document = Document()
    paragraph = document.add_paragraph()
    run = paragraph.add_run(SAMPLE)
    _clear_run_font(run)
    p_pr = paragraph._p.find(qn("w:pPr"))
    if p_pr is not None:
        p_style = p_pr.find(qn("w:pStyle"))
        if p_style is not None:
            p_pr.remove(p_style)
    styles = document.part.part_related_by(
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"
    )
    defaults = styles.element.find(qn("w:docDefaults"))
    rpr_default = defaults.find(qn("w:rPrDefault"))
    if rpr_default is None:
        rpr_default = OxmlElement("w:rPrDefault")
        defaults.append(rpr_default)
    r_pr = rpr_default.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        rpr_default.append(r_pr)
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        r_pr.append(fonts)
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), ".VnTime")
    result = convert_legacy_docx(_save(document))
    assert _open(result.docx_bytes).paragraphs[0].runs[0].text == EXPECTED


def test_vntimeh_uppercases_after_mapping():
    document = Document()
    run = document.add_paragraph().add_run(SAMPLE)
    _font(run, ".VnTimeH")
    result = convert_legacy_docx(_save(document))
    assert _open(result.docx_bytes).paragraphs[0].runs[0].text == EXPECTED.upper()


def test_mixed_tcvn3_and_unicode_in_one_run():
    document = Document()
    run = document.add_paragraph().add_run(f"Céng Việt")
    _font(run, ".VnTime")
    result = convert_legacy_docx(_save(document))
    assert _open(result.docx_bytes).paragraphs[0].runs[0].text == "Cộng Việt"


def test_vni_mark_split_across_runs_merges_when_it_cannot_split():
    document = Document()
    paragraph = document.add_paragraph()
    first = paragraph.add_run("Vie")
    second = paragraph.add_run("ät")
    _font(first, "VNI-Times")
    _font(second, "VNI-Times")
    result = convert_legacy_docx(_save(document))
    assert _open(result.docx_bytes).paragraphs[0].text == "Việt"
    assert any(warning.code == "run_merged" for warning in result.report.warnings)
    assert result.report.converted_runs["vni"] == 2


def test_adjacent_vni_runs_stay_split_when_each_sequence_fits():
    document = Document()
    paragraph = document.add_paragraph()
    first = paragraph.add_run("aù")
    second = paragraph.add_run("aù")
    _font(first, "VNI-Times")
    _font(second, "VNI-Times")
    result = convert_legacy_docx(_save(document))
    opened = _open(result.docx_bytes)
    assert opened.paragraphs[0].text == "áá"
    assert [run.text for run in opened.paragraphs[0].runs] == ["á", "á"]
    assert not any(warning.code == "run_merged" for warning in result.report.warnings)


def test_table_header_footnote_endnote_textbox_and_sdt():
    document = Document()
    nested = document.add_table(1, 1).cell(0, 0).add_table(1, 1)
    nested_run = nested.cell(0, 0).paragraphs[0].add_run(SAMPLE)
    _font(nested_run, ".VnTime")
    header = document.sections[0].header
    header.is_linked_to_previous = False
    header_run = header.paragraphs[0].add_run(SAMPLE)
    _font(header_run, ".VnTime")
    footer = document.sections[0].footer
    footer.is_linked_to_previous = False
    footer_run = footer.paragraphs[0].add_run("aù")
    _font(footer_run, "VNI-Times")
    box = parse_xml(
        """
        <w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:r>
            <w:pict>
              <w:txbxContent>
                <w:p>
                  <w:r>
                    <w:rPr>
                      <w:rFonts w:ascii=".VnTime" w:hAnsi=".VnTime" w:cs=".VnTime" w:eastAsia=".VnTime"/>
                    </w:rPr>
                    <w:t>Céng</w:t>
                  </w:r>
                </w:p>
              </w:txbxContent>
            </w:pict>
          </w:r>
        </w:p>
        """
    )
    document.element.body.append(box)
    sdt = parse_xml(
        """
        <w:sdt xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:sdtContent>
            <w:p>
              <w:r>
                <w:rPr>
                  <w:rFonts w:ascii=".VnTime" w:hAnsi=".VnTime" w:cs=".VnTime" w:eastAsia=".VnTime"/>
                </w:rPr>
                <w:t>ViÖt</w:t>
              </w:r>
            </w:p>
          </w:sdtContent>
        </w:sdt>
        """
    )
    document.element.body.append(sdt)
    _add_note(document, "/word/footnotes.xml", CT.WML_FOOTNOTES, RT.FOOTNOTES, "footnotes", SAMPLE, ".VnTime")
    _add_note(document, "/word/endnotes.xml", CT.WML_ENDNOTES, RT.ENDNOTES, "endnotes", "aù", "VNI-Times")
    result = convert_legacy_docx(_save(document))
    blob = result.docx_bytes
    opened = _open(blob)
    assert nested_text(opened) == EXPECTED
    assert opened.sections[0].header.paragraphs[0].text == EXPECTED
    assert opened.sections[0].footer.paragraphs[0].text == "á"
    document_text = _zip_text(blob, "word/document.xml")
    assert "Cộng hòa" in document_text
    assert document_text.count("Cộng") >= 2
    assert "Việt" in document_text
    assert _zip_text(blob, "word/footnotes.xml") == EXPECTED
    assert _zip_text(blob, "word/endnotes.xml") == "á"


def nested_text(document: Document) -> str:
    table = document.tables[0]
    inner = table.cell(0, 0).tables[0]
    return inner.cell(0, 0).paragraphs[0].text


def _add_note(document, path: str, content_type: str, reltype: str, tag: str, text: str, font: str) -> None:
    xml = f"""
        <w:{tag} xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:{tag[:-1]} w:id="1">
            <w:p>
              <w:r>
                <w:rPr>
                  <w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="{font}"/>
                </w:rPr>
                <w:t>{text}</w:t>
              </w:r>
            </w:p>
          </w:{tag[:-1]}>
        </w:{tag}>
        """
    part = XmlPart(PackURI(path), content_type, parse_xml(xml), document.part.package)
    document.part.relate_to(part, reltype)


def test_tab_break_and_symbol_are_preserved():
    document = Document()
    run = document.add_paragraph().add_run()
    _font(run, ".VnTime")
    element = run._element
    first = OxmlElement("w:t")
    first.text = "Céng"
    tab = OxmlElement("w:tab")
    second = OxmlElement("w:t")
    second.text = "hßa"
    element.append(first)
    element.append(tab)
    element.append(second)
    element.append(OxmlElement("w:br"))
    symbol = document.add_paragraph().add_run()
    _font(symbol, ".VnTime")
    kept = OxmlElement("w:t")
    kept.text = SAMPLE
    sym = OxmlElement("w:sym")
    sym.set(qn("w:font"), "Wingdings")
    sym.set(qn("w:char"), "F0FC")
    symbol._element.append(kept)
    symbol._element.append(sym)
    field = document.add_paragraph().add_run()
    _font(field, ".VnTime")
    instr = OxmlElement("w:instrText")
    instr.text = SAMPLE
    deleted = OxmlElement("w:delText")
    deleted.text = SAMPLE
    field._element.append(instr)
    field._element.append(deleted)
    result = convert_legacy_docx(_save(document))
    opened = _open(result.docx_bytes)
    body = opened.element.body
    texts = body.findall(".//" + qn("w:t"))
    assert texts[0].text == "Cộng"
    assert texts[1].text == "hòa"
    assert body.find(".//" + qn("w:tab")) is not None
    assert body.find(".//" + qn("w:br")) is not None
    assert texts[2].text == SAMPLE
    assert body.find(".//" + qn("w:sym")) is not None
    assert body.find(".//" + qn("w:instrText")).text == SAMPLE
    assert body.find(".//" + qn("w:delText")).text == SAMPLE
    assert any(warning.code == "symbol_run" for warning in result.report.warnings)


def test_no_legacy_font_warns_and_does_not_convert():
    document = Document()
    run = document.add_paragraph().add_run(SAMPLE)
    _font(run, "Times New Roman")
    original = _save(document)
    result = convert_legacy_docx(original)
    opened = _open(result.docx_bytes)
    assert opened.paragraphs[0].runs[0].text == SAMPLE
    assert _fonts(opened.paragraphs[0].runs[0])["ascii"] == "Times New Roman"
    assert result.report.converted_runs == {"tcvn3": 0, "vni": 0}
    assert result.report.suspected_unconverted
    assert "Times New Roman" in result.report.skipped_unknown_fonts
    assert SAMPLE not in result.report.model_dump_json()


def test_unicode_is_idempotent_and_a_second_pass_is_a_no_op():
    document = Document()
    run = document.add_paragraph().add_run(EXPECTED)
    _font(run, "Times New Roman")
    first = convert_legacy_docx(_save(document))
    assert _open(first.docx_bytes).paragraphs[0].text == EXPECTED
    assert first.report.converted_chars == 0
    assert first.report.warnings == []
    second = convert_legacy_docx(first.docx_bytes)
    assert _open(second.docx_bytes).paragraphs[0].text == EXPECTED
    assert second.report.converted_runs == {"tcvn3": 0, "vni": 0}
    assert second.report.converted_chars == 0


def test_a_registered_codec_converts_without_a_walker_edit():
    class Echo:
        codec_id = "echo"
        groups_adjacent_runs = False

        def matches(self, font_name: str) -> bool:
            return font_name == "ECHO"

        def tokens(self, text: str) -> list[tuple[str, int, int]]:
            return [("Z" if char == "A" else char, index, index + 1) for index, char in enumerate(text)]

        def finish(self, text: str, font_name: str) -> str:
            return text

    document = Document()
    run = document.add_paragraph().add_run("A")
    _font(run, "ECHO")
    report = convert_document(document, registry=CodecRegistry([Echo()], [Echo()]))
    assert document.paragraphs[0].runs[0].text == "Z"
    assert report.converted_runs["echo"] == 1


def test_dry_run_does_not_return_file_bytes():
    document = Document()
    run = document.add_paragraph().add_run(SAMPLE)
    _font(run, ".VnTime")
    blob = _save(document)
    result = convert_legacy_docx(blob, dry_run=True)
    assert result.docx_bytes is None
    assert result.report.converted_runs["tcvn3"] == 1
    assert _open(blob).paragraphs[0].runs[0].text == SAMPLE


def test_conversion_does_not_log_document_text(caplog):
    document = Document()
    run = document.add_paragraph().add_run(SAMPLE + " ZZSECRET8891")
    _font(run, ".VnTime")
    with caplog.at_level(0):
        convert_legacy_docx(_save(document))
    assert "ZZSECRET8891" not in caplog.text
    assert SAMPLE not in caplog.text
    assert EXPECTED not in caplog.text
