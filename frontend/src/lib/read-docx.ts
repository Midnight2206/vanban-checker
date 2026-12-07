export interface DocRun {
  kind: "text" | "tab" | "break";
  text: string;
  bold: boolean;
  italic: boolean;
  sizePt: number | null;
  font: string | null;
}

export interface DocParagraph {
  kind: "paragraph";
  index: number;
  sectionIndex: number;
  align: "left" | "center" | "right" | "justify";
  heading: boolean;
  runs: DocRun[];
  plain: string;
}

export interface DocPageBreak {
  kind: "page-break";
  sectionIndex: number;
}

export interface DocTable {
  kind: "table";
  sectionIndex: number;
  rows: string[][];
}

export type DocBlock = DocParagraph | DocTable | DocPageBreak;

export interface DocMarginsMm {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface DocPreview {
  blocks: DocBlock[];
  sectionCount: number;
  marginsMm: DocMarginsMm;
}

const DEFAULT_MARGINS: DocMarginsMm = { top: 20, right: 15, bottom: 20, left: 30 };

const W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";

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

function attr(el: Element, local: string): string | null {
  for (const item of Array.from(el.attributes)) {
    if (item.localName === local) return item.value;
  }
  return null;
}

function child(el: Element, local: string): Element | null {
  for (const item of Array.from(el.children)) {
    if (item.localName === local) return item;
  }
  return null;
}

function readPieces(el: Element): DocRun[] {
  const props = child(el, "rPr");
  const fonts = props ? child(props, "rFonts") : null;
  const size = props ? child(props, "sz") : null;
  const boldEl = props ? child(props, "b") : null;
  const italicEl = props ? child(props, "i") : null;
  const sizeVal = size ? Number(attr(size, "val")) : NaN;
  const fontName = fonts ? attr(fonts, "ascii") || attr(fonts, "hAnsi") : null;
  const style = {
    bold: Boolean(boldEl) && attr(boldEl as Element, "val") !== "0",
    italic: Boolean(italicEl) && attr(italicEl as Element, "val") !== "0",
    sizePt: Number.isFinite(sizeVal) ? sizeVal / 2 : null,
    font: fontName && /^[\p{L}\p{N} ._-]+$/u.test(fontName) ? fontName : null,
  };
  const pieces: DocRun[] = [];
  for (const node of Array.from(el.children)) {
    if (node.localName === "t") {
      const text = node.textContent ?? "";
      if (text) pieces.push({ kind: "text", text, ...style });
    } else if (node.localName === "tab" || node.localName === "ptab") {
      pieces.push({ kind: "tab", text: "\t", ...style });
    } else if (node.localName === "noBreakHyphen") {
      pieces.push({ kind: "text", text: "-", ...style });
    } else if (node.localName === "cr" || (node.localName === "br" && attr(node, "type") !== "page")) {
      pieces.push({ kind: "break", text: "\n", ...style });
    }
  }
  return pieces;
}

function collectRuns(paragraph: Element): { runs: DocRun[]; pageBreak: boolean } {
  const runs: DocRun[] = [];
  let pageBreak = false;
  const visit = (el: Element) => {
    if (el.localName === "r") {
      if (Array.from(el.children).some((node) => node.localName === "br" && attr(node, "type") === "page")) {
        pageBreak = true;
      }
      runs.push(...readPieces(el));
      return;
    }
    if (el.localName === "hyperlink" || el.localName === "ins" || el.localName === "smartTag") {
      for (const item of Array.from(el.children)) visit(item);
    }
  };
  for (const item of Array.from(paragraph.children)) visit(item);
  return { runs, pageBreak };
}

function readAlign(paragraph: Element): DocParagraph["align"] {
  const props = child(paragraph, "pPr");
  const jc = props ? child(props, "jc") : null;
  const value = jc ? attr(jc, "val") : null;
  if (value === "center") return "center";
  if (value === "right" || value === "end") return "right";
  if (value === "both" || value === "justify") return "justify";
  return "left";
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

function readMargins(doc: Document): DocMarginsMm {
  const sects = Array.from(doc.getElementsByTagNameNS(W_NS, "sectPr"));
  const sect = sects[sects.length - 1];
  if (!sect) return DEFAULT_MARGINS;
  const mar = Array.from(sect.children).find((item) => item.localName === "pgMar");
  if (!mar) return DEFAULT_MARGINS;
  const mm = (local: string, fallback: number) => {
    const raw = attr(mar, local);
    const value = raw ? Number(raw) : NaN;
    return Number.isFinite(value) ? (value / 1440) * 25.4 : fallback;
  };
  return {
    top: mm("top", DEFAULT_MARGINS.top),
    right: mm("right", DEFAULT_MARGINS.right),
    bottom: mm("bottom", DEFAULT_MARGINS.bottom),
    left: mm("left", DEFAULT_MARGINS.left),
  };
}

function tableRows(table: Element): string[][] {
  const rows: string[][] = [];
  for (const row of Array.from(table.children)) {
    if (row.localName !== "tr") continue;
    const cells: string[] = [];
    for (const cell of Array.from(row.children)) {
      if (cell.localName !== "tc") continue;
      cells.push(cell.textContent?.replace(/\s+/g, " ").trim() ?? "");
    }
    rows.push(cells);
  }
  return rows;
}

export function parseDocumentXml(xml: string): DocPreview {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  const body = doc.getElementsByTagNameNS(W_NS, "body")[0] ?? doc.getElementsByTagName("w:body")[0];
  if (!body) return { blocks: [], sectionCount: 1, marginsMm: DEFAULT_MARGINS };
  const blocks: DocBlock[] = [];
  let sectionIndex = 1;
  let paragraphIndex = 0;
  for (const node of Array.from(body.children)) {
    if (node.localName === "p") {
      paragraphIndex += 1;
      const collected = collectRuns(node);
      const plain = collected.runs.map((run) => run.text).join("");
      blocks.push({
        kind: "paragraph",
        index: paragraphIndex,
        sectionIndex,
        align: readAlign(node),
        heading: isHeading(node),
        runs: collected.runs,
        plain,
      });
      if (collected.pageBreak) blocks.push({ kind: "page-break", sectionIndex });
      if (endsSection(node)) sectionIndex += 1;
    } else if (node.localName === "tbl") {
      blocks.push({ kind: "table", sectionIndex, rows: tableRows(node) });
    }
  }
  return { blocks, sectionCount: Math.max(1, sectionIndex), marginsMm: readMargins(doc) };
}

export async function readDocxPreview(buffer: ArrayBuffer): Promise<DocPreview> {
  const xml = await readZipText(buffer, "word/document.xml");
  if (!xml) throw new Error("missing document.xml");
  return parseDocumentXml(xml);
}

export function paragraphSpot(index: number): string {
  return `Đoạn ${index}`;
}

export function sectionSpot(index: number): string {
  return `Phần (Section) ${index}`;
}
