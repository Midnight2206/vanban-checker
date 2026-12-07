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

function runStyle(run: DocRun): React.CSSProperties {
  return {
    fontWeight: run.bold ? 700 : undefined,
    fontStyle: run.italic ? "italic" : undefined,
    fontSize: run.sizePt && run.sizePt >= 8 && run.sizePt <= 72 ? `${run.sizePt}pt` : undefined,
    fontFamily: run.font ? `"${run.font}", "Times New Roman", "Liberation Serif", serif` : undefined,
  };
}

function MarkedText({
  run,
  plainStart,
  marks,
  onPickIssue,
  selectedId,
  interactive,
  spot,
}: {
  run: DocRun;
  plainStart: number;
  marks: RangeMark[];
  onPickIssue: (id: string) => void;
  selectedId: string | null;
  interactive: boolean;
  spot: string;
}) {
  if (run.kind === "tab") {
    const covered = marks.some((mark) => mark.start <= plainStart && mark.end > plainStart);
    return <span className={`inline-block w-8 ${covered ? "mark-error" : ""}`} />;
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

function ParagraphView({
  block,
  issues,
  selectedId,
  onPickIssue,
}: {
  block: DocParagraph;
  issues: SpotIssue[];
  selectedId: string | null;
  onPickIssue: (id: string) => void;
}) {
  const whole = wholeMark(issues);
  const marks = rangeMarks(block.plain, issues);
  const location = paragraphSpot(block.index);
  const wholeIssue = issues.find((issue) => issue.start == null || issue.end == null);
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
        interactive={hasRanges || !whole}
        spot={location}
      />
    );
  });
  const content = body.length > 0 ? body : "\u00a0";
  const style = { textAlign: block.align, fontSize: block.heading ? "1.25rem" : undefined };
  if (whole && wholeIssue && !hasRanges) {
    const selected = selectedId === wholeIssue.id;
    return (
      <button
        type="button"
        data-spot={location}
        data-issue={wholeIssue.id}
        aria-pressed={selected}
        aria-label={`${location}. ${issues.map((issue) => issue.title).join(". ")}`}
        className={`doc-p ${block.heading ? "font-semibold" : ""} ${whole === "error" ? "mark-error" : "mark-warning"} ${selected ? "spot-on" : ""}`}
        style={style}
        onClick={() => onPickIssue(wholeIssue.id)}
      >
        {content}
      </button>
    );
  }
  return (
    <p className={`doc-p ${block.heading ? "font-semibold" : ""}`} style={style} data-paragraph={block.index}>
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
    // The slot is the viewport. Measuring the sheet itself fed its height
    // back into the next scale and the page resized forever.
    const measure = () => {
      const width = Math.floor(node.clientWidth);
      const height = Math.floor(node.clientHeight);
      setFrame((prev) => (prev.width === width && prev.height === height ? prev : { width, height }));
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const pageWidth = useMemo(() => fitA4Width(frame.width, frame.height), [frame.height, frame.width]);

  const wordPages = pages.length > 0 ? pages : [{ page: 1, paragraph_index: 1, start: 0, section_index: 1 }];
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
  const margins = {
    top: layout?.top_mm ?? DEFAULT_MARGINS.top,
    right: layout?.right_mm ?? DEFAULT_MARGINS.right,
    bottom: layout?.bottom_mm ?? DEFAULT_MARGINS.bottom,
    left: layout?.left_mm ?? DEFAULT_MARGINS.left,
  };
  const scale = pageWidth > 0 ? pageWidth / A4_WIDTH_MM : 0;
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
  const pad = {
    paddingTop: margins.top * scale,
    paddingRight: margins.right * scale,
    paddingBottom: margins.bottom * scale,
    paddingLeft: margins.left * scale,
  };
  const visible: { block: DocParagraph | DocTable; from: number; to: number }[] = [];
  let previousOnPage = current.paragraph_index === 1 && current.start === 0;
  for (const block of preview.blocks) {
    if (block.kind === "page-break") continue;
    if (block.kind === "table") {
      if (previousOnPage) visible.push({ block, from: 0, to: 0 });
      continue;
    }
    const window = paragraphWindow(block, current, nextPage);
    previousOnPage = window != null && window.to >= block.plain.length;
    if (window) visible.push({ block, from: window.from, to: window.to });
  }

  return (
    <div ref={stageRef} className="flex min-h-0 min-w-0 flex-1 flex-col gap-2 outline-none" tabIndex={0} onKeyDown={onKeyDown}>
      <div ref={frameRef} className="preview-slot">
        {pageWidth > 0 ? (
          <article
            key={safePage}
            className={`a4-page ${sectionMark === "error" ? "paper-error" : ""} ${reduced.current || !turn ? "" : turn === "next" ? "page-turn-next" : "page-turn-prev"}`}
            style={{ width: pageWidth, height: pageWidth * (A4_HEIGHT_MM / A4_WIDTH_MM) }}
          >
            <div
              className="box-border h-full overflow-auto"
              style={pad}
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
                  return (
                    <table key={`t-${index}`} className="doc-table">
                      <tbody>
                        {block.rows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            {row.map((cell, cellIndex) => (
                              <td key={cellIndex}>{cell}</td>
                            ))}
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
                return (
                  <ParagraphView
                    key={`${block.index}-${from}`}
                    block={{ ...block, runs: clipRuns(block.runs, from, to), plain: block.plain.slice(from, to) }}
                    issues={related}
                    selectedId={selectedIssueId}
                    onPickIssue={onPickIssue}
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
