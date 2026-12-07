import { useMemo } from "react";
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
}

function markOf(issues: SpotIssue[]): "error" | "warning" | null {
  if (issues.some((issue) => issue.severity === "error")) return "error";
  if (issues.some((issue) => issue.severity === "warning")) return "warning";
  return null;
}

function markClass(mark: "error" | "warning" | null, selected: boolean): string {
  const tone = mark === "error" ? "mark-error" : mark === "warning" ? "mark-warning" : "";
  return `${tone} ${selected ? "spot-on" : ""}`.trim();
}

function RunText({ run }: { run: DocRun }) {
  const style = {
    fontWeight: run.bold ? 700 : undefined,
    fontStyle: run.italic ? "italic" : undefined,
    fontSize: run.sizePt && run.sizePt >= 8 && run.sizePt <= 72 ? `${run.sizePt}pt` : undefined,
    fontFamily: run.font ? `"${run.font}", "Times New Roman", "Liberation Serif", serif` : undefined,
  };
  const lines = run.text.split("\n");
  return (
    <span style={style}>
      {lines.map((line, index) => (
        <span key={index}>
          {index > 0 ? <br /> : null}
          {line}
        </span>
      ))}
    </span>
  );
}

function ParagraphBlock({
  block,
  issues,
  selected,
  onPick,
}: {
  block: DocParagraph;
  issues: SpotIssue[];
  selected: boolean;
  onPick: (location: string) => void;
}) {
  const location = paragraphSpot(block.index);
  const mark = markOf(issues);
  const className = `doc-p ${block.heading ? "font-semibold" : ""} ${markClass(mark, selected)}`.trim();
  const style = { textAlign: block.align, fontSize: block.heading ? "1.25rem" : undefined };
  const body = block.runs.length > 0 ? block.runs.map((run, index) => <RunText key={index} run={run} />) : "\u00a0";
  if (!mark) {
    return (
      <p className={className} style={style}>
        {body}
      </p>
    );
  }
  const label = `${location}. ${issues.map((issue) => issue.title).join(". ")}`;
  return (
    <button
      type="button"
      className={className}
      style={style}
      data-spot={location}
      aria-pressed={selected}
      aria-label={label}
      onClick={() => onPick(location)}
    >
      {body}
    </button>
  );
}

export function DocumentPreview({
  preview,
  issues,
  selectedLocation,
  onPickLocation,
}: {
  preview: DocPreview;
  issues: SpotIssue[];
  selectedLocation: string | null;
  onPickLocation: (location: string) => void;
}) {
  const byLocation = useMemo(() => {
    const map = new Map<string, SpotIssue[]>();
    for (const issue of issues) {
      const list = map.get(issue.location) ?? [];
      list.push(issue);
      map.set(issue.location, list);
    }
    return map;
  }, [issues]);

  const sections = useMemo(() => {
    const map = new Map<number, DocBlock[]>();
    for (const block of preview.blocks) {
      const list = map.get(block.sectionIndex) ?? [];
      list.push(block);
      map.set(block.sectionIndex, list);
    }
    if (map.size === 0) map.set(1, []);
    return Array.from(map.entries());
  }, [preview.blocks]);

  return (
    <div className="grid gap-4">
      {sections.map(([sectionIndex, blocks]) => {
        const location = sectionSpot(sectionIndex);
        const sectionIssues = byLocation.get(location) ?? [];
        const mark = markOf(sectionIssues);
        const selected = selectedLocation === location;
        return (
          <article key={sectionIndex} className={`paper ${mark === "error" ? "paper-error" : ""}`}>
            {mark ? (
              <button
                type="button"
                data-spot={location}
                aria-pressed={selected}
                aria-label={`${location}. ${sectionIssues.map((issue) => issue.title).join(". ")}`}
                onClick={() => onPickLocation(location)}
                className={`doc-p mb-3 text-left text-sm ${markClass(mark, selected)}`}
              >
                {location}
              </button>
            ) : null}
            {blocks.map((block, index) =>
              block.kind === "table" ? (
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
              ) : (
                <ParagraphBlock
                  key={block.index}
                  block={block}
                  issues={byLocation.get(paragraphSpot(block.index)) ?? []}
                  selected={selectedLocation === paragraphSpot(block.index)}
                  onPick={onPickLocation}
                />
              ),
            )}
          </article>
        );
      })}
    </div>
  );
}
