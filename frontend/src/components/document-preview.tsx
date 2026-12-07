"use client";

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  paragraphSpot,
  sectionSpot,
  type DocBlock,
  type DocParagraph,
  type DocPreview,
  type DocRun,
  type DocTable,
} from "@/lib/read-docx";

export interface SpotIssue {
  id: string;
  severity: "error" | "warning";
  title: string;
  location: string;
  paragraph_index: number | null;
  section_index: number | null;
  start: number | null;
  end: number | null;
  component?: string | null;
  current_value?: string;
}

const BOTTOM_COMPONENTS = new Set(["recipients", "signature"]);

function isMissingMark(issue: SpotIssue): boolean {
  return issue.paragraph_index == null && Boolean(issue.component) && issue.current_value === "Không có";
}

function markSlot(issue: SpotIssue): "top" | "bottom" {
  return issue.component && BOTTOM_COMPONENTS.has(issue.component) ? "bottom" : "top";
}

const A4_WIDTH_MM = 210;
const A4_HEIGHT_MM = 297;
const READABLE_PAGE_PX = 460;
const WIDE_PAGE_CAP_PX = 640;

function fitA4Width(frameWidth: number, frameHeight: number): number {
  if (frameWidth <= 0 || frameHeight <= 0) return 0;
  const fitted = Math.min(frameWidth, frameHeight * (A4_WIDTH_MM / A4_HEIGHT_MM));
  const width = fitted >= READABLE_PAGE_PX || frameWidth < READABLE_PAGE_PX ? fitted : Math.min(frameWidth, WIDE_PAGE_CAP_PX);
  return Math.floor(width);
}

function viewportSize(slot: HTMLElement): { width: number; height: number } {
  const width = Math.floor(slot.clientWidth);
  const desk = slot.closest<HTMLElement>(".desk");
  if (!desk) return { width, height: Math.floor(slot.clientHeight) };
  // The desk is the stable viewport. The scrollport above the page controls is
  // shorter, so the sheet can move inside it without the page measuring itself.
  const deskStyle = getComputedStyle(desk);
  const padY = (parseFloat(deskStyle.paddingTop) || 0) + (parseFloat(deskStyle.paddingBottom) || 0);
  return { width, height: Math.max(0, Math.floor(desk.clientHeight - padY)) };
}

export interface WordPage {
  page: number;
  paragraph_index: number;
  start: number;
  section_index: number | null;
}

export interface WordSection {
  section_index: number;
  width_mm: number | null;
  height_mm: number | null;
  top_mm: number | null;
  right_mm: number | null;
  bottom_mm: number | null;
  left_mm: number | null;
}

const DEFAULT_MARGINS = { top: 20, right: 15, bottom: 20, left: 30 };

interface RangeMark {
  start: number;
  end: number;
  severity: "error" | "warning";
  id: string;
}

function wholeMark(issues: SpotIssue[]): "error" | "warning" | null {
  const uncovered = issues.filter((issue) => issue.start == null || issue.end == null);
  if (uncovered.some((issue) => issue.severity === "error")) return "error";
  if (uncovered.some((issue) => issue.severity === "warning")) return "warning";
  return null;
}

function rangeMarks(plain: string, issues: SpotIssue[]): RangeMark[] {
  const marks: RangeMark[] = [];
  for (const issue of issues) {
    if (issue.start == null || issue.end == null) continue;
    if (issue.start < 0 || issue.end > plain.length || issue.start >= issue.end) continue;
    marks.push({ start: issue.start, end: issue.end, severity: issue.severity, id: issue.id });
  }
  marks.sort((a, b) => a.start - b.start || a.end - b.end);
  return marks;
}

const CSS_PX_PER_MM = 96 / 25.4;
const DEFAULT_TAB_TWIP = 720;

function runStyle(run: DocRun): React.CSSProperties {
  const size = run.sizePt && run.sizePt >= 8 && run.sizePt <= 72 ? `${run.sizePt}pt` : undefined;
  return {
    fontWeight: run.bold ? 700 : 400,
    fontStyle: run.italic ? "italic" : "normal",
    textDecoration: run.underline ? "underline" : "none",
    fontSize: size,
    fontFamily: run.font ? `"${run.font}", "Times New Roman", "Liberation Serif", serif` : undefined,
  };
}

let measureCanvas: HTMLCanvasElement | null = null;

function textWidthPx(text: string, run: DocRun, fallbackSize: number | null, fallbackFont: string | null): number {
  const size = run.sizePt && run.sizePt >= 8 && run.sizePt <= 72 ? run.sizePt : (fallbackSize ?? 14);
  if (typeof document === "undefined") return text.length * size * 0.45;
  if (!measureCanvas) measureCanvas = document.createElement("canvas");
  const ctx = measureCanvas.getContext("2d");
  if (!ctx) return text.length * size * 0.45;
  const family = run.font ?? fallbackFont ?? "Times New Roman";
  ctx.font = `${run.italic ? "italic" : "normal"} ${run.bold ? 700 : 400} ${size}pt "${family}", "Liberation Serif", serif`;
  return ctx.measureText(text).width;
}

function tabWidthsPx(block: DocParagraph, contentWidthPx: number, fontTick: number): number[] {
  if (fontTick < 0) return [];
  const stops = block.tabs
    .filter((tab) => tab.posTwip > 0)
    .map((tab) => ({ pos: tab.posTwip / 15, align: tab.align }))
    .sort((a, b) => a.pos - b.pos);
  const lastCustom = stops.length > 0 ? stops[stops.length - 1].pos : 0;
  const step = DEFAULT_TAB_TWIP / 15;
  const limit = Math.max(contentWidthPx, lastCustom) + step;
  for (let pos = step; pos < limit; pos += step) {
    if (pos > lastCustom + 0.5) stops.push({ pos, align: "left" });
  }
  const widths = block.runs.map(() => 0);
  const nextLine = block.indentLeftMm * CSS_PX_PER_MM;
  let x = (block.indentLeftMm + block.textIndentMm) * CSS_PX_PER_MM;
  const widthOf = (run: DocRun) => (run.kind === "text" ? textWidthPx(run.text, run, block.sizePt, block.font) : 0);
  for (let index = 0; index < block.runs.length; index += 1) {
    const run = block.runs[index];
    if (run.kind === "break") {
      x = nextLine;
      continue;
    }
    if (run.kind !== "tab") {
      x += widthOf(run);
      continue;
    }
    let following = 0;
    for (let next = index + 1; next < block.runs.length; next += 1) {
      if (block.runs[next].kind === "tab" || block.runs[next].kind === "break") break;
      following += widthOf(block.runs[next]);
    }
    const stop = stops.find((item) => item.pos > x + 0.75);
    if (!stop) {
      widths[index] = 24;
      x += 24;
      continue;
    }
    let target = stop.pos;
    if (stop.align === "right") target = stop.pos - following;
    else if (stop.align === "center") target = stop.pos - following / 2;
    const gap = Math.max(0, target - x);
    widths[index] = gap;
    x += gap;
  }
  return widths;
}

function MarkedText({
  run,
  plainStart,
  marks,
  onPickIssue,
  selectedId,
  interactive,
  spot,
  tabWidth,
}: {
  run: DocRun;
  plainStart: number;
  marks: RangeMark[];
  onPickIssue: (id: string) => void;
  selectedId: string | null;
  interactive: boolean;
  spot: string;
  tabWidth: number;
}) {
  if (run.kind === "tab") {
    const covered = marks.some((mark) => mark.start <= plainStart && mark.end > plainStart);
    return <span className={`doc-tab ${covered ? "mark-error" : ""}`} style={{ width: Math.max(0, tabWidth) }} />;
  }
  if (run.kind === "break") return <br />;
  const plainEnd = plainStart + run.text.length;
  const cuts = new Set<number>([plainStart, plainEnd]);
  for (const mark of marks) {
    if (mark.end <= plainStart || mark.start >= plainEnd) continue;
    cuts.add(Math.max(mark.start, plainStart));
    cuts.add(Math.min(mark.end, plainEnd));
  }
  const points = Array.from(cuts).sort((a, b) => a - b);
  return (
    <span style={runStyle(run)}>
      {points.slice(0, -1).map((start, index) => {
        const end = points[index + 1];
        const text = run.text.slice(start - plainStart, end - plainStart);
        const mark = marks.find((item) => item.start <= start && item.end >= end);
        if (!mark) return <span key={`${start}-${end}`}>{text}</span>;
        const tone = mark.severity === "error" ? "mark-error" : "mark-warning";
        const selected = selectedId === mark.id;
        if (!interactive) {
          return (
            <span key={`${start}-${end}`} className={tone}>
              {text}
            </span>
          );
        }
        return (
          <button
            key={`${start}-${end}`}
            type="button"
            data-spot={spot}
            data-issue={mark.id}
            aria-pressed={selected}
            className={`doc-mark ${tone} ${selected ? "spot-on" : ""}`}
            onClick={() => onPickIssue(mark.id)}
          >
            {text}
          </button>
        );
      })}
    </span>
  );
}

function MissingMarks({
  issues,
  selectedId,
  onPickIssue,
}: {
  issues: SpotIssue[];
  selectedId: string | null;
  onPickIssue: (id: string) => void;
}) {
  if (issues.length === 0) return null;
  return (
    <div className="miss-list">
      {issues.map((issue) => {
        const selected = selectedId === issue.id;
        return (
          <button
            key={issue.id}
            type="button"
            data-spot={issue.location}
            data-issue={issue.id}
            aria-pressed={selected}
            className={`miss-mark ${issue.severity === "warning" ? "is-warning" : "is-error"} ${selected ? "spot-on" : ""}`}
            onClick={() => onPickIssue(issue.id)}
          >
            ▲ {issue.title}
          </button>
        );
      })}
    </div>
  );
}

function paragraphBox(block: DocParagraph): React.CSSProperties {
  const textSize = block.runs.find((run) => run.kind === "text" && run.sizePt)?.sizePt ?? block.sizePt;
  return {
    textAlign: block.align,
    textJustify: block.align === "justify" ? "inter-word" : undefined,
    paddingTop: block.spaceBeforePt ? `${block.spaceBeforePt}pt` : 0,
    paddingBottom: block.spaceAfterPt ? `${block.spaceAfterPt}pt` : 0,
    marginLeft: block.indentLeftMm ? `${block.indentLeftMm}mm` : 0,
    marginRight: block.indentRightMm ? `${block.indentRightMm}mm` : 0,
    textIndent: block.textIndentMm ? `${block.textIndentMm}mm` : 0,
    lineHeight: block.lineHeight ?? "normal",
    fontSize: textSize && textSize >= 8 && textSize <= 72 ? `${textSize}pt` : undefined,
    fontFamily: block.font ? `"${block.font}", "Times New Roman", "Liberation Serif", serif` : undefined,
  };
}

function ParagraphView({
  block,
  issues,
  selectedId,
  onPickIssue,
  contentWidthPx,
  fontTick,
}: {
  block: DocParagraph;
  issues: SpotIssue[];
  selectedId: string | null;
  onPickIssue: (id: string) => void;
  contentWidthPx: number;
  fontTick: number;
}) {
  const whole = wholeMark(issues);
  const marks = rangeMarks(block.plain, issues);
  const location = block.index > 0 ? paragraphSpot(block.index) : "";
  const wholeIssue = issues.find((issue) => issue.start == null || issue.end == null);
  const tabs = tabWidthsPx(block, contentWidthPx, fontTick);
  let cursor = 0;
  const hasRanges = marks.length > 0;
  const body = block.runs.map((run, index) => {
    const plainStart = cursor;
    cursor += run.text.length;
    return (
      <MarkedText
        key={index}
        run={run}
        plainStart={plainStart}
        marks={marks}
        onPickIssue={onPickIssue}
        selectedId={selectedId}
        interactive={Boolean(location) && (hasRanges || !whole)}
        spot={location}
        tabWidth={tabs[index] ?? 0}
      />
    );
  });
  const text = body.length > 0 ? body : "\u00a0";
  const content = block.borderBottomPt ? (
    <span className="doc-rule" style={{ borderBottomWidth: `${block.borderBottomPt}pt` }}>
      {text}
    </span>
  ) : (
    text
  );
  const style = paragraphBox(block);
  if (whole && wholeIssue && !hasRanges) {
    const selected = selectedId === wholeIssue.id;
    return (
      <button
        type="button"
        data-spot={location}
        data-issue={wholeIssue.id}
        aria-pressed={selected}
        aria-label={`${location}. ${issues.map((issue) => issue.title).join(". ")}`}
        className={`doc-p ${whole === "error" ? "mark-error" : "mark-warning"} ${selected ? "spot-on" : ""}`}
        style={style}
        onClick={() => onPickIssue(wholeIssue.id)}
      >
        {content}
      </button>
    );
  }
  return (
    <p className="doc-p" style={style} data-paragraph={block.index > 0 ? block.index : undefined}>
      {content}
    </p>
  );
}

function clipRuns(runs: DocRun[], from: number, to: number): DocRun[] {
  let cursor = 0;
  const clipped: DocRun[] = [];
  for (const run of runs) {
    const start = cursor;
    const end = cursor + run.text.length;
    cursor = end;
    if (end <= from || start >= to) continue;
    if (run.kind !== "text") {
      if (start >= from && start < to) clipped.push(run);
      continue;
    }
    const text = run.text.slice(Math.max(0, from - start), Math.min(run.text.length, to - start));
    if (text) clipped.push({ ...run, text });
  }
  return clipped;
}

function shiftIssue(issue: SpotIssue, from: number, to: number): SpotIssue | null {
  if (issue.start == null || issue.end == null) return issue;
  if (issue.end <= from || issue.start >= to) return null;
  return {
    ...issue,
    start: Math.max(0, issue.start - from),
    end: Math.min(to, issue.end) - from,
  };
}

function comparePos(paragraph: number, start: number, otherParagraph: number, otherStart: number): number {
  if (paragraph !== otherParagraph) return paragraph - otherParagraph;
  return start - otherStart;
}

function paragraphWindow(
  block: DocParagraph,
  page: WordPage,
  next: WordPage | null,
): { from: number; to: number } | null {
  const length = block.plain.length;
  if (length === 0) {
    const startsHere = page.paragraph_index === block.index && page.start === 0;
    const nextClaims = Boolean(next && comparePos(next.paragraph_index, next.start, block.index, 0) <= 0);
    return startsHere && !nextClaims ? { from: 0, to: 0 } : null;
  }
  if (next && comparePos(next.paragraph_index, next.start, block.index, 0) <= 0) return null;
  if (comparePos(page.paragraph_index, page.start, block.index, length) >= 0) return null;
  const from = comparePos(page.paragraph_index, page.start, block.index, 0) > 0 ? page.start : 0;
  const to = next && comparePos(next.paragraph_index, next.start, block.index, length) < 0 ? next.start : length;
  if (from >= to && length > 0) return null;
  if (length === 0 && from > 0) return null;
  return { from, to };
}

export function DocumentPreview({
  preview,
  issues,
  pages,
  sections,
  selectedIssueId,
  onPickIssue,
  controlsLabel,
}: {
  preview: DocPreview;
  issues: SpotIssue[];
  pages: WordPage[];
  sections: WordSection[];
  selectedIssueId: string | null;
  onPickIssue: (id: string) => void;
  controlsLabel?: string;
}) {
  const frameRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const [frame, setFrame] = useState({ width: 0, height: 0 });
  const [page, setPage] = useState(0);
  const [turn, setTurn] = useState<"next" | "prev" | null>(null);
  const reduced = useRef(false);

  useEffect(() => {
    reduced.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }, []);

  useEffect(() => {
    setPage(0);
  }, [preview]);

  useLayoutEffect(() => {
    const node = frameRef.current;
    if (!node) return;
    // Scale from the scrollport, never from the sheet. Measuring the page
    // fed its own height back into the next scale and it resized forever.
    const measure = () => {
      const next = viewportSize(node);
      if (next.width <= 0 || next.height <= 0) return;
      setFrame((prev) => (prev.width === next.width && prev.height === next.height ? prev : next));
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    const desk = node.closest<HTMLElement>(".desk");
    if (desk) observer.observe(desk);
    return () => observer.disconnect();
  }, []);

  const pageWidth = useMemo(() => fitA4Width(frame.width, frame.height), [frame.height, frame.width]);

  const [fontTick, setFontTick] = useState(0);
  useEffect(() => {
    const fonts = document.fonts;
    let cancel = false;
    const refresh = () => {
      if (!cancel) setFontTick((value) => value + 1);
    };
    fonts.ready.then(refresh).catch(() => undefined);
    fonts.addEventListener("loadingdone", refresh);
    return () => {
      cancel = true;
      fonts.removeEventListener("loadingdone", refresh);
    };
  }, []);

  const localPages: WordPage[] =
    preview.pageStarts.length > 0
      ? preview.pageStarts.map((item, index) => ({
          page: index + 1,
          paragraph_index: item.paragraphIndex,
          start: item.start,
          section_index: item.sectionIndex,
        }))
      : [{ page: 1, paragraph_index: 1, start: 0, section_index: 1 }];
  const wordPages = pages.length > 0 ? pages : localPages;
  const pageCount = wordPages.length;
  const safePage = Math.min(page, pageCount - 1);
  const current = wordPages[safePage];
  const nextPage = wordPages[safePage + 1] ?? null;

  const selected = issues.find((issue) => issue.id === selectedIssueId) ?? null;
  const jumpedId = useRef<string | null>(null);

  function pageFor(issue: SpotIssue): number {
    if (isMissingMark(issue)) return markSlot(issue) === "bottom" ? pageCount - 1 : 0;
    const paragraph = issue.paragraph_index ?? Number(/^Đoạn (\d+)$/.exec(issue.location)?.[1] ?? 0);
    const start = issue.start ?? 0;
    if (paragraph > 0) {
      let found = 0;
      wordPages.forEach((item, index) => {
        if (comparePos(item.paragraph_index, item.start, paragraph, start) <= 0) found = index;
      });
      return found;
    }
    if (issue.section_index != null) {
      const index = wordPages.findIndex((item) => item.section_index === issue.section_index);
      if (index >= 0) return index;
    }
    return 0;
  }

  useEffect(() => {
    if (!selected) {
      jumpedId.current = null;
      return;
    }
    if (jumpedId.current !== selected.id) {
      jumpedId.current = selected.id;
      const next = pageFor(selected);
      if (next !== safePage) {
        setPage(next);
        return;
      }
    }
    const spot =
      stageRef.current?.querySelector<HTMLElement>(`[data-issue="${CSS.escape(selected.id)}"]`) ??
      stageRef.current?.querySelector<HTMLElement>(`[data-spot="${CSS.escape(selected.location)}"]`);
    const reduce = reduced.current;
    spot?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    spot?.focus({ preventScroll: true });
  }, [selected, safePage, wordPages]);

  function go(next: number) {
    const target = Math.max(0, Math.min(pageCount - 1, next));
    if (target === safePage) return;
    setTurn(target > safePage ? "next" : "prev");
    setPage(target);
  }

  function onKeyDown(event: React.KeyboardEvent) {
    const target = event.target;
    if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement) return;
    if (event.key === "ArrowRight" || event.key === "PageDown") {
      event.preventDefault();
      go(safePage + 1);
    } else if (event.key === "ArrowLeft" || event.key === "PageUp") {
      event.preventDefault();
      go(safePage - 1);
    }
  }

  const layout = sections.find((item) => item.section_index === current.section_index) ?? sections[0];
  const localSection =
    preview.sections.find((item) => item.sectionIndex === current.section_index) ??
    preview.sections[preview.sections.length - 1];
  const margins = {
    top: layout?.top_mm ?? localSection?.topMm ?? DEFAULT_MARGINS.top,
    right: layout?.right_mm ?? localSection?.rightMm ?? DEFAULT_MARGINS.right,
    bottom: layout?.bottom_mm ?? localSection?.bottomMm ?? DEFAULT_MARGINS.bottom,
    left: layout?.left_mm ?? localSection?.leftMm ?? DEFAULT_MARGINS.left,
  };
  const pageMmW = layout?.width_mm ?? localSection?.widthMm ?? A4_WIDTH_MM;
  const pageMmH = layout?.height_mm ?? localSection?.heightMm ?? A4_HEIGHT_MM;
  const naturalPx = (pageMmW * 96) / 25.4;
  const pageZoom = pageWidth > 0 && naturalPx > 0 ? pageWidth / naturalPx : 1;
  const contentWidthPx = Math.max(20, pageMmW - margins.left - margins.right) * CSS_PX_PER_MM;
  const sectionIssues = issues.filter(
    (issue) => issue.paragraph_index == null && issue.section_index != null && issue.section_index === current.section_index,
  );
  const layoutIssue = sectionIssues.find((issue) => !isMissingMark(issue));
  const sectionMark = wholeMark(sectionIssues.filter((issue) => !isMissingMark(issue)));
  const missingOnPage = issues.filter((issue) => {
    if (!isMissingMark(issue)) return false;
    if (issue.section_index != null && current.section_index != null && issue.section_index !== current.section_index) {
      return false;
    }
    const slot = markSlot(issue);
    return slot === "top" ? safePage === 0 : safePage === pageCount - 1;
  });
  const visible: { block: DocParagraph | DocTable; from: number; to: number }[] = [];
  let prevParagraph: DocParagraph | null = null;
  let prevFullyOnPage = false;
  for (let index = 0; index < preview.blocks.length; index += 1) {
    const block = preview.blocks[index];
    if (block.kind === "page-break") continue;
    if (block.kind === "table") {
      let next: DocParagraph | null = null;
      for (let cursor = index + 1; cursor < preview.blocks.length; cursor += 1) {
        const candidate = preview.blocks[cursor];
        if (candidate.kind === "paragraph") {
          next = candidate;
          break;
        }
      }
      const nextWindow = next ? paragraphWindow(next, current, nextPage) : null;
      const nextStartsHere = Boolean(nextWindow && nextWindow.from === 0);
      const breakBeforeNext = Boolean(nextPage && next && nextPage.paragraph_index === next.index && nextPage.start === 0);
      let show = false;
      if (!prevParagraph) show = next ? nextStartsHere : safePage === 0;
      else if (breakBeforeNext) show = nextStartsHere;
      else if (nextStartsHere) show = true;
      else show = prevFullyOnPage;
      if (show) visible.push({ block, from: 0, to: 0 });
      continue;
    }
    const window = paragraphWindow(block, current, nextPage);
    prevParagraph = block;
    prevFullyOnPage = window != null && window.to >= block.plain.length;
    if (window && !block.pageBreakOnly) visible.push({ block, from: window.from, to: window.to });
  }

  return (
    <div ref={stageRef} className="preview-stage" tabIndex={0} onKeyDown={onKeyDown}>
      <div ref={frameRef} className="sheet-scroll">
      <div className="preview-slot">
        {pageWidth > 0 ? (
          <article
            key={safePage}
            className={`a4-page ${sectionMark === "error" ? "paper-error" : ""} ${reduced.current || !turn ? "" : turn === "next" ? "page-turn-next" : "page-turn-prev"}`}
            style={{ width: pageWidth, height: pageWidth * (pageMmH / pageMmW) }}
          >
            <div
              className="a4-sheet"
              style={{
                width: `${pageMmW}mm`,
                minHeight: `${pageMmH}mm`,
                boxSizing: "border-box",
                paddingTop: `${margins.top}mm`,
                paddingRight: `${margins.right}mm`,
                paddingBottom: `${margins.bottom}mm`,
                paddingLeft: `${margins.left}mm`,
                zoom: pageZoom,
              }}
              data-spot={layoutIssue ? sectionSpot(layoutIssue.section_index ?? 1) : undefined}
              data-issue={layoutIssue?.id}
            >
              <MissingMarks
                issues={missingOnPage.filter((issue) => markSlot(issue) === "top")}
                selectedId={selectedIssueId}
                onPickIssue={onPickIssue}
              />
              {visible.map(({ block, from, to }, index) => {
                if (block.kind === "table") {
                  const totalMm = block.rows.reduce((max, row) => {
                    const rowMm = row.reduce((sum, cell) => sum + (cell.widthMm ?? 0), 0);
                    return Math.max(max, rowMm);
                  }, 0);
                  const contentMm = Math.max(1, pageMmW - margins.left - margins.right);
                  const tableWidth = block.widthMm != null && block.widthMm < contentMm - 1 ? `${block.widthMm}mm` : "100%";
                  return (
                    <table key={`t-${index}`} className="doc-table" style={{ width: tableWidth }}>
                      <tbody>
                        {block.rows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            {row.map((cell, cellIndex) => {
                              const cellPx = cell.widthMm && totalMm > 0 ? contentWidthPx * (cell.widthMm / totalMm) : contentWidthPx;
                              const border = (on: boolean) => (on ? "0.5pt solid #1a1a1a" : undefined);
                              return (
                                <td
                                  key={cellIndex}
                                  colSpan={cell.colspan > 1 ? cell.colspan : undefined}
                                  rowSpan={cell.rowspan > 1 ? cell.rowspan : undefined}
                                  style={{
                                    width: totalMm > 0 && cell.widthMm ? `${(cell.widthMm / totalMm) * 100}%` : undefined,
                                    verticalAlign: cell.vAlign,
                                    borderTop: border(cell.borders.top),
                                    borderRight: border(cell.borders.right),
                                    borderBottom: border(cell.borders.bottom),
                                    borderLeft: border(cell.borders.left),
                                    padding: `${cell.padTopMm}mm ${cell.padRightMm}mm ${cell.padBottomMm}mm ${cell.padLeftMm}mm`,
                                  }}
                                >
                                  {cell.paragraphs.map((paragraph, paragraphIndex) => (
                                    <ParagraphView
                                      key={paragraphIndex}
                                      block={paragraph}
                                      issues={[]}
                                      selectedId={selectedIssueId}
                                      onPickIssue={onPickIssue}
                                      contentWidthPx={cellPx}
                                      fontTick={fontTick}
                                    />
                                  ))}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  );
                }
                const related = issues.flatMap((issue) => {
                  const same = issue.paragraph_index === block.index || issue.location === paragraphSpot(block.index);
                  return same ? [shiftIssue(issue, from, to)].filter((item): item is SpotIssue => item != null) : [];
                });
                const continued = from > 0;
                const openEnded = to < block.plain.length;
                return (
                  <ParagraphView
                    key={`${block.index}-${from}`}
                    block={{
                      ...block,
                      runs: clipRuns(block.runs, from, to),
                      plain: block.plain.slice(from, to),
                      textIndentMm: continued ? 0 : block.textIndentMm,
                      spaceBeforePt: continued ? 0 : block.spaceBeforePt,
                      spaceAfterPt: openEnded ? 0 : block.spaceAfterPt,
                    }}
                    issues={related}
                    selectedId={selectedIssueId}
                    onPickIssue={onPickIssue}
                    contentWidthPx={contentWidthPx}
                    fontTick={fontTick}
                  />
                );
              })}
              <MissingMarks
                issues={missingOnPage.filter((issue) => markSlot(issue) === "bottom")}
                selectedId={selectedIssueId}
                onPickIssue={onPickIssue}
              />
            </div>
          </article>
        ) : null}
      </div>
      </div>
      <div className="page-controls" role={controlsLabel ? "group" : undefined} aria-label={controlsLabel}>
        <button type="button" className="hit border border-border bg-card px-3 text-sm" onClick={() => go(safePage - 1)} disabled={safePage === 0}>
          Trước
        </button>
        <span className="min-w-16 text-center text-sm tabular-nums" aria-live="polite">
          {safePage + 1} / {pageCount}
        </span>
        <button
          type="button"
          className="hit border border-border bg-card px-3 text-sm"
          onClick={() => go(safePage + 1)}
          disabled={safePage >= pageCount - 1}
        >
          Sau
        </button>
      </div>
    </div>
  );
}
