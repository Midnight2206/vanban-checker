"use client";

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  paragraphSpot,
  sectionSpot,
  type DocBlock,
  type DocParagraph,
  type DocPreview,
  type DocRun,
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
}

const A4_WIDTH_MM = 210;
const A4_HEIGHT_MM = 297;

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

function paginate(blocks: DocBlock[], heights: number[], contentHeight: number): number[][] {
  const pages: number[][] = [[]];
  let used = 0;
  blocks.forEach((block, index) => {
    if (block.kind === "page-break") {
      if (pages[pages.length - 1].length > 0) pages.push([]);
      used = 0;
      return;
    }
    const height = heights[index] ?? 0;
    if (used > 0 && used + height > contentHeight + 1) {
      pages.push([]);
      used = 0;
    }
    pages[pages.length - 1].push(index);
    used += height;
  });
  const filled = pages.filter((page) => page.length > 0);
  return filled.length > 0 ? filled : [[]];
}

export function DocumentPreview({
  preview,
  issues,
  selectedIssueId,
  onPickIssue,
}: {
  preview: DocPreview;
  issues: SpotIssue[];
  selectedIssueId: string | null;
  onPickIssue: (id: string) => void;
}) {
  const frameRef = useRef<HTMLDivElement>(null);
  const measureRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const [frame, setFrame] = useState({ width: 0, height: 0 });
  const [heights, setHeights] = useState<number[]>([]);
  const [page, setPage] = useState(0);
  const [turn, setTurn] = useState<"next" | "prev" | null>(null);
  const reduced = useRef(false);

  useEffect(() => {
    reduced.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }, []);

  useLayoutEffect(() => {
    const node = frameRef.current;
    if (!node) return;
    const measure = () => setFrame({ width: node.clientWidth, height: node.clientHeight });
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  const pageWidth = useMemo(() => {
    const availH = Math.max(0, frame.height - 56);
    if (frame.width <= 0 || availH <= 0) return 0;
    return Math.min(frame.width, availH * (A4_WIDTH_MM / A4_HEIGHT_MM));
  }, [frame.height, frame.width]);

  const scale = pageWidth > 0 ? pageWidth / A4_WIDTH_MM : 0;
  const contentWidth = pageWidth - (preview.marginsMm.left + preview.marginsMm.right) * scale;
  const contentHeight = pageWidth * (A4_HEIGHT_MM / A4_WIDTH_MM) - (preview.marginsMm.top + preview.marginsMm.bottom) * scale;

  useLayoutEffect(() => {
    const node = measureRef.current;
    if (!node || contentWidth <= 0) return;
    const next = Array.from(node.children).map((child) => (child as HTMLElement).offsetHeight);
    setHeights((prev) => (prev.length === next.length && prev.every((value, index) => value === next[index]) ? prev : next));
  }, [contentWidth, preview.blocks]);

  const pages = useMemo(
    () => (heights.length === preview.blocks.length && contentHeight > 0 ? paginate(preview.blocks, heights, contentHeight) : [preview.blocks.map((_, index) => index).filter((index) => preview.blocks[index].kind !== "page-break")]),
    [contentHeight, heights, preview.blocks],
  );
  const pageCount = Math.max(1, pages.length);
  const safePage = Math.min(page, pageCount - 1);

  const pageOfParagraph = useMemo(() => {
    const map = new Map<number, number>();
    pages.forEach((indexes, pageIndex) => {
      for (const index of indexes) {
        const block = preview.blocks[index];
        if (block?.kind === "paragraph") map.set(block.index, pageIndex);
      }
    });
    return map;
  }, [pages, preview.blocks]);

  const selected = issues.find((issue) => issue.id === selectedIssueId) ?? null;
  const jumpedId = useRef<string | null>(null);

  function pageFor(issue: SpotIssue): number {
    if (issue.paragraph_index != null && pageOfParagraph.has(issue.paragraph_index)) {
      return pageOfParagraph.get(issue.paragraph_index) ?? 0;
    }
    const match = /^Đoạn (\d+)$/.exec(issue.location);
    if (match && pageOfParagraph.has(Number(match[1]))) return pageOfParagraph.get(Number(match[1])) ?? 0;
    if (issue.section_index != null) {
      const found = pages.findIndex((indexes) =>
        indexes.some((index) => preview.blocks[index]?.sectionIndex === issue.section_index),
      );
      if (found >= 0) return found;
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
    spot?.focus({ preventScroll: true });
  }, [selected, safePage, pages]);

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

  const visible = pages[safePage] ?? [];
  const pageSection = visible
    .map((index) => preview.blocks[index])
    .find((block) => block && block.kind !== "page-break")?.sectionIndex;
  const sectionIssues = issues.filter(
    (issue) => issue.paragraph_index == null && issue.section_index != null && issue.section_index === pageSection,
  );
  const sectionMark = wholeMark(sectionIssues);
  const pad = {
    paddingTop: preview.marginsMm.top * scale,
    paddingRight: preview.marginsMm.right * scale,
    paddingBottom: preview.marginsMm.bottom * scale,
    paddingLeft: preview.marginsMm.left * scale,
  };

  return (
    <div ref={stageRef} className="flex h-full min-h-0 flex-col gap-2 outline-none" tabIndex={0} onKeyDown={onKeyDown}>
      <div ref={frameRef} className="relative flex min-h-0 flex-1 items-start justify-center">
        {pageWidth > 0 ? (
          <article
            key={safePage}
            className={`a4-page ${sectionMark === "error" ? "paper-error" : ""} ${reduced.current || !turn ? "" : turn === "next" ? "page-turn-next" : "page-turn-prev"}`}
            style={{ width: pageWidth, height: pageWidth * (A4_HEIGHT_MM / A4_WIDTH_MM) }}
          >
            <div
              className="box-border h-full overflow-hidden"
              style={pad}
              data-spot={sectionIssues[0] ? sectionSpot(sectionIssues[0].section_index ?? 1) : undefined}
              data-issue={sectionIssues[0]?.id}
            >
              {visible.map((index) => {
                const block = preview.blocks[index];
                if (!block || block.kind === "page-break") return null;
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
                const related = issues.filter(
                  (issue) => issue.paragraph_index === block.index || issue.location === paragraphSpot(block.index),
                );
                return (
                  <ParagraphView
                    key={block.index}
                    block={block}
                    issues={related}
                    selectedId={selectedIssueId}
                    onPickIssue={onPickIssue}
                  />
                );
              })}
            </div>
          </article>
        ) : null}
        <div
          ref={measureRef}
          className="pointer-events-none absolute left-0 top-0 -z-10 opacity-0"
          style={{
            width: Math.max(contentWidth, 0),
            fontFamily: '"Times New Roman", "Liberation Serif", "Nimbus Roman", serif',
            fontSize: "1.0625rem",
            lineHeight: 1.45,
          }}
          aria-hidden
        >
          {preview.blocks.map((block, index) =>
            block.kind === "paragraph" ? (
              <p key={index} className={`doc-p ${block.heading ? "font-semibold" : ""}`} style={{ textAlign: block.align, fontSize: block.heading ? "1.25rem" : undefined }}>
                {block.runs.length > 0
                  ? block.runs.map((run, runIndex) =>
                      run.kind === "break" ? (
                        <br key={runIndex} />
                      ) : (
                        <span key={runIndex} style={runStyle(run)}>
                          {run.kind === "tab" ? "\u00a0\u00a0\u00a0\u00a0" : run.text}
                        </span>
                      ),
                    )
                  : "\u00a0"}
              </p>
            ) : block.kind === "table" ? (
              <table key={index} className="doc-table">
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
            ) : (
              <div key={index} />
            ),
          )}
        </div>
      </div>
      <div className="page-controls">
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
