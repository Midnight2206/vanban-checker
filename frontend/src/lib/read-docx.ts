export interface DocRun {
  kind: "text" | "tab" | "break";
  text: string;
  bold: boolean;
  italic: boolean;
  underline: boolean;
  sizePt: number | null;
  font: string | null;
}

export interface DocTabStop {
  posTwip: number;
  align: "left" | "center" | "right";
}

export interface DocParagraph {
  kind: "paragraph";
  index: number;
  sectionIndex: number;
  align: "left" | "center" | "right" | "justify";
  /** True when the Word style name looks like a heading. Display uses resolved run formatting. */
  heading: boolean;
  runs: DocRun[];
  plain: string;
  spaceBeforePt: number;
  spaceAfterPt: number;
  /** CSS line-height: a unitless multiple, or a pt length for exact / atLeast. */
  lineHeight: string | null;
  indentLeftMm: number;
  indentRightMm: number;
  textIndentMm: number;
  tabs: DocTabStop[];
  borderBottomPt: number | null;
  sizePt: number | null;
  font: string | null;
  /** Paragraph whose only job is an explicit page break. It should not draw a blank line. */
  pageBreakOnly: boolean;
}

export interface DocPageBreak {
  kind: "page-break";
  sectionIndex: number;
}

export interface DocBorders {
  top: boolean;
  right: boolean;
  bottom: boolean;
  left: boolean;
}

export interface DocTableCell {
  paragraphs: DocParagraph[];
  widthMm: number | null;
  colspan: number;
  rowspan: number;
  vAlign: "top" | "middle" | "bottom";
  borders: DocBorders;
  padTopMm: number;
  padRightMm: number;
  padBottomMm: number;
  padLeftMm: number;
}

export interface DocTable {
  kind: "table";
  sectionIndex: number;
  widthMm: number | null;
  rows: DocTableCell[][];
}

export type DocBlock = DocParagraph | DocTable | DocPageBreak;

export interface DocMarginsMm {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface DocSectionLayout {
  sectionIndex: number;
  widthMm: number | null;
  heightMm: number | null;
  topMm: number;
  rightMm: number;
  bottomMm: number;
  leftMm: number;
}

export interface DocPageStart {
  paragraphIndex: number;
  start: number;
  sectionIndex: number;
}

export interface DocPreview {
  blocks: DocBlock[];
  sectionCount: number;
  marginsMm: DocMarginsMm;
  sections: DocSectionLayout[];
  pageStarts: DocPageStart[];
}

const DEFAULT_MARGINS: DocMarginsMm = { top: 20, right: 15, bottom: 20, left: 30 };

const W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";

const EMPTY_BORDERS: DocBorders = { top: false, right: false, bottom: false, left: false };

function findEocd(bytes: Uint8Array): number {
  const min = Math.max(0, bytes.length - 22 - 65535);
  for (let i = bytes.length - 22; i >= min; i -= 1) {
    if (bytes[i] === 0x50 && bytes[i + 1] === 0x4b && bytes[i + 2] === 0x05 && bytes[i + 3] === 0x06) {
      return i;
    }
  }
  return -1;
}

export async function readZipText(buffer: ArrayBuffer, wanted: string): Promise<string | null> {
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  const eocd = findEocd(bytes);
  if (eocd < 0) return null;
  const count = view.getUint16(eocd + 10, true);
  let cursor = view.getUint32(eocd + 16, true);
  for (let n = 0; n < count; n += 1) {
    if (cursor + 46 > bytes.length || view.getUint32(cursor, true) !== 0x02014b50) return null;
    const method = view.getUint16(cursor + 10, true);
    const compSize = view.getUint32(cursor + 20, true);
    const nameLen = view.getUint16(cursor + 28, true);
    const extraLen = view.getUint16(cursor + 30, true);
    const commentLen = view.getUint16(cursor + 32, true);
    const localOff = view.getUint32(cursor + 42, true);
    const name = new TextDecoder().decode(bytes.subarray(cursor + 46, cursor + 46 + nameLen));
    if (name === wanted) {
      if (localOff + 30 > bytes.length) return null;
      const localNameLen = view.getUint16(localOff + 26, true);
      const localExtraLen = view.getUint16(localOff + 28, true);
      const dataOff = localOff + 30 + localNameLen + localExtraLen;
      const comp = bytes.slice(dataOff, dataOff + compSize);
      if (method === 0) return new TextDecoder().decode(comp);
      if (method === 8) {
        const stream = new Blob([comp]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
        return new TextDecoder().decode(await new Response(stream).arrayBuffer());
      }
      return null;
    }
    cursor += 46 + nameLen + extraLen + commentLen;
  }
  return null;
}

function attr(el: Element | null, local: string): string | null {
  if (!el) return null;
  for (const item of Array.from(el.attributes)) {
    if (item.localName === local) return item.value;
  }
  return null;
}

function child(el: Element | null, local: string): Element | null {
  if (!el) return null;
  for (const item of Array.from(el.children)) {
    if (item.localName === local) return item;
  }
  return null;
}

function childrenNamed(el: Element, local: string): Element[] {
  return Array.from(el.children).filter((item) => item.localName === local);
}

function num(raw: string | null): number | null {
  if (raw == null || raw === "") return null;
  const value = Number(raw);
  return Number.isFinite(value) ? value : null;
}

function twipToMm(twip: number): number {
  return (twip / 1440) * 25.4;
}

function twipToPt(twip: number): number {
  return twip / 20;
}

interface RunFormat {
  bold: boolean | null;
  italic: boolean | null;
  underline: boolean | null;
  sizePt: number | null;
  font: string | null;
}

interface ParaFormat {
  align: DocParagraph["align"] | null;
  spaceBeforePt: number | null;
  spaceAfterPt: number | null;
  line: number | null;
  lineRule: "auto" | "exact" | "atLeast" | null;
  leftTwip: number | null;
  rightTwip: number | null;
  firstTwip: number | null;
  hangTwip: number | null;
  tabs: DocTabStop[] | null;
  borderBottomPt: number | null;
}

interface StyleDef {
  basedOn: string | null;
  para: ParaFormat;
  run: RunFormat;
}

interface BorderSpec {
  top: boolean | null;
  right: boolean | null;
  bottom: boolean | null;
  left: boolean | null;
  insideH: boolean | null;
  insideV: boolean | null;
}

interface CellPad {
  top: number | null;
  right: number | null;
  bottom: number | null;
  left: number | null;
}

interface TableStyleDef {
  basedOn: string | null;
  borders: BorderSpec;
  pad: CellPad;
}

interface StyleSheet {
  para: ParaFormat;
  run: RunFormat;
  styles: Map<string, StyleDef>;
  tables: Map<string, TableStyleDef>;
  defaultParagraphId: string | null;
}

function emptyRun(): RunFormat {
  return { bold: null, italic: null, underline: null, sizePt: null, font: null };
}

function emptyPara(): ParaFormat {
  return {
    align: null,
    spaceBeforePt: null,
    spaceAfterPt: null,
    line: null,
    lineRule: null,
    leftTwip: null,
    rightTwip: null,
    firstTwip: null,
    hangTwip: null,
    tabs: null,
    borderBottomPt: null,
  };
}

function emptyBorders(): BorderSpec {
  return { top: null, right: null, bottom: null, left: null, insideH: null, insideV: null };
}

function emptyPad(): CellPad {
  return { top: null, right: null, bottom: null, left: null };
}

function readToggle(el: Element | null): boolean | null {
  if (!el) return null;
  const value = attr(el, "val");
  if (value == null || value === "" || value === "1" || value === "true" || value === "on") return true;
  if (value === "0" || value === "false" || value === "off") return false;
  return true;
}

function readUnderline(el: Element | null): boolean | null {
  if (!el) return null;
  const value = attr(el, "val");
  if (value == null || value === "" || value === "1" || value === "true" || value === "single" || value === "double" || value === "thick" || value === "words" || value === "wave") {
    return true;
  }
  if (value === "0" || value === "false" || value === "none" || value === "off") return false;
  return true;
}

function safeFont(name: string | null): string | null {
  if (!name) return null;
  return /^[\p{L}\p{N} ._-]+$/u.test(name) ? name : null;
}

function readRunFormat(rPr: Element | null): RunFormat {
  const format = emptyRun();
  if (!rPr) return format;
  format.bold = readToggle(child(rPr, "b"));
  format.italic = readToggle(child(rPr, "i"));
  format.underline = readUnderline(child(rPr, "u"));
  const size = num(attr(child(rPr, "sz"), "val"));
  format.sizePt = size == null ? null : size / 2;
  format.font = safeFont(attr(child(rPr, "rFonts"), "ascii") || attr(child(rPr, "rFonts"), "hAnsi"));
  return format;
}

function readTabs(tabs: Element | null): DocTabStop[] | null {
  if (!tabs) return null;
  const stops: DocTabStop[] = [];
  for (const tab of childrenNamed(tabs, "tab")) {
    const pos = num(attr(tab, "pos"));
    const value = attr(tab, "val");
    if (pos == null || value === "clear" || value === "bar") continue;
    const align = value === "center" || value === "right" ? value : "left";
    stops.push({ posTwip: pos, align });
  }
  stops.sort((a, b) => a.posTwip - b.posTwip);
  return stops;
}

function readParaFormat(pPr: Element | null): ParaFormat {
  const format = emptyPara();
  if (!pPr) return format;
  const jc = attr(child(pPr, "jc"), "val");
  if (jc === "center") format.align = "center";
  else if (jc === "right" || jc === "end") format.align = "right";
  else if (jc === "both" || jc === "justify" || jc === "distribute") format.align = "justify";
  else if (jc === "left" || jc === "start") format.align = "left";
  const spacing = child(pPr, "spacing");
  if (spacing) {
    const before = num(attr(spacing, "before"));
    const after = num(attr(spacing, "after"));
    const line = num(attr(spacing, "line"));
    const rule = attr(spacing, "lineRule");
    if (before != null) format.spaceBeforePt = twipToPt(before);
    if (after != null) format.spaceAfterPt = twipToPt(after);
    if (line != null) format.line = line;
    if (rule === "exact" || rule === "atLeast" || rule === "auto") format.lineRule = rule;
    else if (line != null) format.lineRule = "auto";
  }
  const ind = child(pPr, "ind");
  if (ind) {
    const left = num(attr(ind, "left") ?? attr(ind, "start"));
    const right = num(attr(ind, "right") ?? attr(ind, "end"));
    const first = num(attr(ind, "firstLine"));
    const hang = num(attr(ind, "hanging"));
    if (left != null) format.leftTwip = left;
    if (right != null) format.rightTwip = right;
    if (first != null) {
      format.firstTwip = first;
      format.hangTwip = null;
    }
    if (hang != null) {
      format.hangTwip = hang;
      format.firstTwip = null;
    }
  }
  format.tabs = readTabs(child(pPr, "tabs"));
  const bottom = child(child(pPr, "pBdr"), "bottom");
  if (bottom) {
    const value = attr(bottom, "val");
    if (value && value !== "nil" && value !== "none") {
      const sz = num(attr(bottom, "sz"));
      format.borderBottomPt = sz == null ? 0.5 : sz / 8;
    } else if (value === "nil" || value === "none") {
      format.borderBottomPt = 0;
    }
  }
  return format;
}

function mergeRun(base: RunFormat, extra: RunFormat): RunFormat {
  return {
    bold: extra.bold ?? base.bold,
    italic: extra.italic ?? base.italic,
    underline: extra.underline ?? base.underline,
    sizePt: extra.sizePt ?? base.sizePt,
    font: extra.font ?? base.font,
  };
}

function mergePara(base: ParaFormat, extra: ParaFormat): ParaFormat {
  return {
    align: extra.align ?? base.align,
    spaceBeforePt: extra.spaceBeforePt ?? base.spaceBeforePt,
    spaceAfterPt: extra.spaceAfterPt ?? base.spaceAfterPt,
    line: extra.line ?? base.line,
    lineRule: extra.lineRule ?? base.lineRule,
    leftTwip: extra.leftTwip ?? base.leftTwip,
    rightTwip: extra.rightTwip ?? base.rightTwip,
    firstTwip: extra.hangTwip != null ? null : (extra.firstTwip ?? base.firstTwip),
    hangTwip: extra.firstTwip != null ? null : (extra.hangTwip ?? base.hangTwip),
    tabs: extra.tabs ?? base.tabs,
    borderBottomPt: extra.borderBottomPt === 0 ? null : (extra.borderBottomPt ?? base.borderBottomPt),
  };
}

function readBorderSpec(borders: Element | null): BorderSpec {
  const spec = emptyBorders();
  if (!borders) return spec;
  const side = (local: keyof BorderSpec) => {
    const el = child(borders, local);
    if (!el) return;
    const value = attr(el, "val");
    if (value == null) return;
    spec[local] = value !== "nil" && value !== "none";
  };
  side("top");
  side("right");
  side("bottom");
  side("left");
  side("insideH");
  side("insideV");
  return spec;
}

function mergeBorders(base: BorderSpec, extra: BorderSpec): BorderSpec {
  return {
    top: extra.top ?? base.top,
    right: extra.right ?? base.right,
    bottom: extra.bottom ?? base.bottom,
    left: extra.left ?? base.left,
    insideH: extra.insideH ?? base.insideH,
    insideV: extra.insideV ?? base.insideV,
  };
}

function readPad(mar: Element | null): CellPad {
  const pad = emptyPad();
  if (!mar) return pad;
  const edge = (local: keyof CellPad) => {
    const el = child(mar, local);
    const value = num(attr(el, "w"));
    const type = attr(el, "type");
    if (value == null) return;
    pad[local] = type === "dxa" || type == null ? value : null;
  };
  edge("top");
  edge("right");
  edge("bottom");
  edge("left");
  return pad;
}

function mergePad(base: CellPad, extra: CellPad): CellPad {
  return {
    top: extra.top ?? base.top,
    right: extra.right ?? base.right,
    bottom: extra.bottom ?? base.bottom,
    left: extra.left ?? base.left,
  };
}

function parseStyles(xml: string | null): StyleSheet {
  const sheet: StyleSheet = {
    para: emptyPara(),
    run: emptyRun(),
    styles: new Map(),
    tables: new Map(),
    defaultParagraphId: null,
  };
  if (!xml) return sheet;
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  const defaults = doc.getElementsByTagNameNS(W_NS, "docDefaults")[0] ?? null;
  if (defaults) {
    sheet.run = readRunFormat(child(child(defaults, "rPrDefault"), "rPr"));
    sheet.para = readParaFormat(child(child(defaults, "pPrDefault"), "pPr"));
  }
  const styles = doc.getElementsByTagNameNS(W_NS, "style");
  for (const style of Array.from(styles)) {
    const id = attr(style, "styleId");
    if (!id) continue;
    const type = attr(style, "type");
    const basedOn = attr(child(style, "basedOn"), "val");
    if (type === "table") {
      const tblPr = child(style, "tblPr");
      sheet.tables.set(id, {
        basedOn,
        borders: readBorderSpec(child(tblPr, "tblBorders")),
        pad: readPad(child(tblPr, "tblCellMar")),
      });
      continue;
    }
    if (type != null && type !== "paragraph") continue;
    sheet.styles.set(id, {
      basedOn,
      para: readParaFormat(child(style, "pPr")),
      run: readRunFormat(child(style, "rPr")),
    });
    if (attr(style, "default") === "1" && (type == null || type === "paragraph")) {
      sheet.defaultParagraphId = id;
    }
  }
  return sheet;
}

function styleChain(sheet: StyleSheet, id: string | null): StyleDef[] {
  const chain: StyleDef[] = [];
  const seen = new Set<string>();
  let current = id;
  while (current && !seen.has(current)) {
    seen.add(current);
    const style = sheet.styles.get(current);
    if (!style) break;
    chain.push(style);
    current = style.basedOn;
  }
  chain.reverse();
  return chain;
}

function tableChain(sheet: StyleSheet, id: string | null): TableStyleDef[] {
  const chain: TableStyleDef[] = [];
  const seen = new Set<string>();
  let current = id;
  while (current && !seen.has(current)) {
    seen.add(current);
    const style = sheet.tables.get(current);
    if (!style) break;
    chain.push(style);
    current = style.basedOn;
  }
  chain.reverse();
  return chain;
}

interface ResolvedPara {
  align: DocParagraph["align"];
  spaceBeforePt: number;
  spaceAfterPt: number;
  lineHeight: string | null;
  indentLeftMm: number;
  indentRightMm: number;
  textIndentMm: number;
  tabs: DocTabStop[];
  borderBottomPt: number | null;
  bold: boolean;
  italic: boolean;
  underline: boolean;
  sizePt: number | null;
  font: string | null;
}

function lineHeightCss(line: number | null, rule: ParaFormat["lineRule"]): string | null {
  if (line == null) return null;
  if ((rule ?? "auto") === "auto") {
    const multiple = Math.round((line / 240) * 1000) / 1000;
    return String(multiple);
  }
  return `${line / 20}pt`;
}

function resolveParagraph(sheet: StyleSheet, pPr: Element | null): ResolvedPara {
  const styleId = attr(child(pPr, "pStyle"), "val") ?? sheet.defaultParagraphId;
  let para = sheet.para;
  let run = sheet.run;
  for (const style of styleChain(sheet, styleId)) {
    para = mergePara(para, style.para);
    run = mergeRun(run, style.run);
  }
  para = mergePara(para, readParaFormat(pPr));
  const left = para.leftTwip ?? 0;
  const first = para.firstTwip ?? 0;
  const hang = para.hangTwip ?? 0;
  const border = para.borderBottomPt && para.borderBottomPt > 0 ? para.borderBottomPt : null;
  return {
    align: para.align ?? "left",
    spaceBeforePt: para.spaceBeforePt ?? 0,
    spaceAfterPt: para.spaceAfterPt ?? 0,
    lineHeight: lineHeightCss(para.line, para.lineRule),
    indentLeftMm: twipToMm(left),
    indentRightMm: twipToMm(para.rightTwip ?? 0),
    textIndentMm: twipToMm(first - hang),
    tabs: para.tabs ?? [],
    borderBottomPt: border,
    bold: run.bold ?? false,
    italic: run.italic ?? false,
    underline: run.underline ?? false,
    sizePt: run.sizePt,
    font: run.font,
  };
}

interface CollectedParagraph {
  paragraph: DocParagraph;
  length: number;
  breaks: { offset: number; kind: "page" | "rendered" }[];
}

function readParagraph(paragraph: Element, sheet: StyleSheet, index: number, sectionIndex: number): CollectedParagraph {
  const resolved = resolveParagraph(sheet, child(paragraph, "pPr"));
  const runs: DocRun[] = [];
  const breaks: { offset: number; kind: "page" | "rendered" }[] = [];
  let offset = 0;
  const pushRun = (kind: DocRun["kind"], text: string, direct: RunFormat) => {
    runs.push({
      kind,
      text,
      bold: direct.bold ?? resolved.bold,
      italic: direct.italic ?? resolved.italic,
      underline: direct.underline ?? resolved.underline,
      sizePt: direct.sizePt ?? resolved.sizePt,
      font: direct.font ?? resolved.font,
    });
    offset += text.length;
  };
  const visit = (el: Element) => {
    if (el.localName === "lastRenderedPageBreak") {
      breaks.push({ offset, kind: "rendered" });
      return;
    }
    if (el.localName === "r") {
      const direct = readRunFormat(child(el, "rPr"));
      for (const node of Array.from(el.children)) {
        if (node.localName === "t") {
          const text = node.textContent ?? "";
          if (text) pushRun("text", text, direct);
        } else if (node.localName === "tab" || node.localName === "ptab") {
          pushRun("tab", "\t", direct);
        } else if (node.localName === "noBreakHyphen") {
          pushRun("text", "-", direct);
        } else if (node.localName === "cr" || (node.localName === "br" && attr(node, "type") !== "page")) {
          pushRun("break", "\n", direct);
        } else if (node.localName === "br" && attr(node, "type") === "page") {
          breaks.push({ offset, kind: "page" });
        } else if (node.localName === "lastRenderedPageBreak") {
          breaks.push({ offset, kind: "rendered" });
        }
      }
      return;
    }
    if (el.localName === "hyperlink" || el.localName === "ins" || el.localName === "smartTag") {
      for (const item of Array.from(el.children)) visit(item);
    }
  };
  for (const item of Array.from(paragraph.children)) visit(item);
  const plain = runs.map((run) => run.text).join("");
  const pageBreakOnly = breaks.some((item) => item.kind === "page") && plain.length === 0;
  return {
    length: offset,
    breaks,
    paragraph: {
      kind: "paragraph",
      index,
      sectionIndex,
      align: resolved.align,
      heading: isHeading(paragraph),
      runs,
      plain,
      spaceBeforePt: resolved.spaceBeforePt,
      spaceAfterPt: resolved.spaceAfterPt,
      lineHeight: resolved.lineHeight,
      indentLeftMm: resolved.indentLeftMm,
      indentRightMm: resolved.indentRightMm,
      textIndentMm: resolved.textIndentMm,
      tabs: resolved.tabs,
      borderBottomPt: resolved.borderBottomPt,
      sizePt: resolved.sizePt,
      font: resolved.font,
      pageBreakOnly,
    },
  };
}

function isHeading(paragraph: Element): boolean {
  const props = child(paragraph, "pPr");
  const style = props ? child(props, "pStyle") : null;
  const value = style ? attr(style, "val") ?? "" : "";
  return /heading|title|tieude/i.test(value);
}

function endsSection(paragraph: Element): boolean {
  const props = child(paragraph, "pPr");
  return Boolean(props && child(props, "sectPr"));
}

function readSections(doc: Document): DocSectionLayout[] {
  const sects = Array.from(doc.getElementsByTagNameNS(W_NS, "sectPr"));
  return sects.map((sect, index) => {
    const mar = child(sect, "pgMar");
    const size = child(sect, "pgSz");
    const mm = (el: Element | null, local: string): number | null => {
      const value = num(attr(el, local));
      return value == null ? null : twipToMm(value);
    };
    return {
      sectionIndex: index + 1,
      widthMm: mm(size, "w"),
      heightMm: mm(size, "h"),
      topMm: mm(mar, "top") ?? DEFAULT_MARGINS.top,
      rightMm: mm(mar, "right") ?? DEFAULT_MARGINS.right,
      bottomMm: mm(mar, "bottom") ?? DEFAULT_MARGINS.bottom,
      leftMm: mm(mar, "left") ?? DEFAULT_MARGINS.left,
    };
  });
}

function markPage(
  pages: DocPageStart[],
  paragraphIndex: number,
  start: number,
  sectionIndex: number,
  kind: "page" | "rendered",
) {
  const prev = pages[pages.length - 1];
  if (kind === "rendered" && prev && prev.paragraphIndex === paragraphIndex && prev.start === start) return;
  pages.push({ paragraphIndex, start, sectionIndex });
}

function collapsePages(pages: DocPageStart[], lengths: Map<number, number>): DocPageStart[] {
  if (pages.length < 2) return pages;
  const collapsed: DocPageStart[] = [pages[0]];
  for (const page of pages.slice(1)) {
    const prev = collapsed[collapsed.length - 1];
    const prevLen = lengths.get(prev.paragraphIndex);
    const sameEdge = prevLen != null && prev.start === prevLen && page.paragraphIndex === prev.paragraphIndex + 1 && page.start === 0;
    if (sameEdge) {
      collapsed[collapsed.length - 1] = page;
      continue;
    }
    collapsed.push(page);
  }
  return collapsed;
}

function edgeBorder(spec: BorderSpec, row: number, col: number, rowCount: number, colCount: number): DocBorders {
  const on = (value: boolean | null) => value === true;
  return {
    top: on(row === 0 ? spec.top : spec.insideH),
    bottom: on(row === rowCount - 1 ? spec.bottom : spec.insideH),
    left: on(col === 0 ? spec.left : spec.insideV),
    right: on(col + 1 >= colCount ? spec.right : spec.insideV),
  };
}

function cellBorders(spec: BorderSpec, tcPr: Element | null, row: number, col: number, colspan: number, rowCount: number, colCount: number): DocBorders {
  const borders = edgeBorder(spec, row, col, rowCount, colCount);
  const own = child(tcPr, "tcBorders");
  if (!own) return borders;
  const apply = (local: keyof DocBorders, fallback: boolean) => {
    const el = child(own, local);
    if (!el) return fallback;
    const value = attr(el, "val");
    if (value == null) return fallback;
    return value !== "nil" && value !== "none";
  };
  return {
    top: apply("top", borders.top),
    right: apply("right", borders.right),
    bottom: apply("bottom", borders.bottom),
    left: apply("left", borders.left),
  };
}

function readTable(table: Element, sheet: StyleSheet, sectionIndex: number): DocTable {
  const tblPr = child(table, "tblPr");
  let borders = emptyBorders();
  let pad = emptyPad();
  for (const style of tableChain(sheet, attr(child(tblPr, "tblStyle"), "val"))) {
    borders = mergeBorders(borders, style.borders);
    pad = mergePad(pad, style.pad);
  }
  borders = mergeBorders(borders, readBorderSpec(child(tblPr, "tblBorders")));
  pad = mergePad(pad, readPad(child(tblPr, "tblCellMar")));
  const padMm = {
    top: twipToMm(pad.top ?? 0),
    right: twipToMm(pad.right ?? 108),
    bottom: twipToMm(pad.bottom ?? 0),
    left: twipToMm(pad.left ?? 108),
  };
  const grid = childrenNamed(child(table, "tblGrid") ?? table, "gridCol").map((col) => num(attr(col, "w")) ?? 0);
  const gridWidth = grid.reduce((sum, width) => sum + width, 0);
  const tblW = child(tblPr, "tblW");
  const tblType = attr(tblW, "type");
  const tblValue = num(attr(tblW, "w"));
  let widthMm: number | null = null;
  if (tblType === "dxa" && tblValue != null) widthMm = twipToMm(tblValue);
  else if (gridWidth > 0) widthMm = twipToMm(gridWidth);

  const trs = childrenNamed(table, "tr");
  const placed: { tc: Element; row: number; col: number; colspan: number; vMerge: string | null }[] = [];
  trs.forEach((tr, row) => {
    let col = 0;
    for (const tc of childrenNamed(tr, "tc")) {
      const tcPr = child(tc, "tcPr");
      const colspan = Math.max(1, num(attr(child(tcPr, "gridSpan"), "val")) ?? 1);
      const merge = child(tcPr, "vMerge");
      const vMerge = merge ? attr(merge, "val") ?? "continue" : null;
      placed.push({ tc, row, col, colspan, vMerge });
      col += colspan;
    }
  });
  const rowCount = trs.length;
  const colCount = placed.reduce((max, cell) => Math.max(max, cell.col + cell.colspan), 0);
  const rows: DocTableCell[][] = trs.map(() => []);
  for (const cell of placed) {
    if (cell.vMerge === "continue") continue;
    let rowspan = 1;
    if (cell.vMerge === "restart") {
      for (let next = cell.row + 1; next < rowCount; next += 1) {
        const below = placed.find((item) => item.row === next && item.col === cell.col);
        if (!below || below.vMerge !== "continue") break;
        rowspan += 1;
      }
    }
    const tcPr = child(cell.tc, "tcPr");
    let widthTwip = 0;
    for (let index = 0; index < cell.colspan; index += 1) widthTwip += grid[cell.col + index] ?? 0;
    const tcW = num(attr(child(tcPr, "tcW"), "w"));
    const tcType = attr(child(tcPr, "tcW"), "type");
    if (widthTwip <= 0 && tcType === "dxa" && tcW != null) widthTwip = tcW;
    const vAlign = attr(child(tcPr, "vAlign"), "val");
    const paragraphs = childrenNamed(cell.tc, "p").map(
      (paragraph) => readParagraph(paragraph, sheet, -1, sectionIndex).paragraph,
    );
    const ownMar = readPad(child(tcPr, "tcMar"));
    rows[cell.row].push({
      paragraphs: paragraphs.length > 0 ? paragraphs : [],
      widthMm: widthTwip > 0 ? twipToMm(widthTwip) : null,
      colspan: cell.colspan,
      rowspan,
      vAlign: vAlign === "center" ? "middle" : vAlign === "bottom" ? "bottom" : "top",
      borders: cellBorders(borders, tcPr, cell.row, cell.col, cell.colspan, rowCount, colCount),
      padTopMm: ownMar.top != null ? twipToMm(ownMar.top) : padMm.top,
      padRightMm: ownMar.right != null ? twipToMm(ownMar.right) : padMm.right,
      padBottomMm: ownMar.bottom != null ? twipToMm(ownMar.bottom) : padMm.bottom,
      padLeftMm: ownMar.left != null ? twipToMm(ownMar.left) : padMm.left,
    });
  }
  return { kind: "table", sectionIndex, widthMm, rows };
}

function emptyPreview(): DocPreview {
  return {
    blocks: [],
    sectionCount: 1,
    marginsMm: DEFAULT_MARGINS,
    sections: [],
    pageStarts: [{ paragraphIndex: 1, start: 0, sectionIndex: 1 }],
  };
}

export function parseDocumentXml(xml: string, stylesXml?: string | null): DocPreview {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  const body = doc.getElementsByTagNameNS(W_NS, "body")[0] ?? doc.getElementsByTagName("w:body")[0];
  if (!body) return emptyPreview();
  const sheet = parseStyles(stylesXml ?? null);
  const sections = readSections(doc);
  const blocks: DocBlock[] = [];
  const pageStarts: DocPageStart[] = [];
  const lengths = new Map<number, number>();
  let sectionIndex = 1;
  let paragraphIndex = 0;
  for (const node of Array.from(body.children)) {
    if (node.localName === "p") {
      paragraphIndex += 1;
      if (pageStarts.length === 0) markPage(pageStarts, paragraphIndex, 0, sectionIndex, "page");
      const collected = readParagraph(node, sheet, paragraphIndex, sectionIndex);
      blocks.push(collected.paragraph);
      for (const item of collected.breaks) markPage(pageStarts, paragraphIndex, item.offset, sectionIndex, item.kind);
      lengths.set(paragraphIndex, collected.length);
      if (collected.paragraph.pageBreakOnly) blocks.push({ kind: "page-break", sectionIndex });
      if (endsSection(node)) sectionIndex += 1;
    } else if (node.localName === "tbl") {
      blocks.push(readTable(node, sheet, sectionIndex));
    }
  }
  const collapsed = collapsePages(pageStarts, lengths);
  const margins = sections.length > 0 ? {
    top: sections[sections.length - 1].topMm,
    right: sections[sections.length - 1].rightMm,
    bottom: sections[sections.length - 1].bottomMm,
    left: sections[sections.length - 1].leftMm,
  } : DEFAULT_MARGINS;
  return {
    blocks,
    sectionCount: Math.max(1, sectionIndex, sections.length),
    marginsMm: margins,
    sections,
    pageStarts: collapsed.length > 0 ? collapsed : [{ paragraphIndex: 1, start: 0, sectionIndex: 1 }],
  };
}

export async function readDocxPreview(buffer: ArrayBuffer): Promise<DocPreview> {
  const xml = await readZipText(buffer, "word/document.xml");
  if (!xml) throw new Error("missing document.xml");
  const stylesXml = await readZipText(buffer, "word/styles.xml");
  return parseDocumentXml(xml, stylesXml);
}

export function paragraphSpot(index: number): string {
  return `Đoạn ${index}`;
}

export function sectionSpot(index: number): string {
  return `Phần (Section) ${index}`;
}
