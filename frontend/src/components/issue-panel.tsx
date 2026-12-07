"use client";

import { componentChecklist, groupIssues, type AnalysisResult, type IssueItem } from "@/lib/analysis";

export function IssuePanel({
  result,
  selectedId,
  onPick,
}: {
  result: AnalysisResult | null;
  selectedId: string | null;
  onPick: (id: string) => void;
}) {
  if (!result) {
    return <p className="px-5 py-8 text-sm leading-snug text-muted-foreground">Danh sách lỗi hiện sau khi tải văn bản.</p>;
  }
  const rows = componentChecklist(result.roles, result.issues);
  const passed = rows.filter((row) => row.ok).length;
  const groups = groupIssues(result.issues);
  const openChecklist = rows.some((row) => !row.ok);

  return (
    <div className="issue-scroll">
      {rows.length > 0 ? (
        <details className="check-list" open={openChecklist}>
          <summary>
            Bảng kiểm thành phần · đạt {passed}/{rows.length}
          </summary>
          <ul className="mt-2 grid gap-x-4 gap-y-1 sm:grid-cols-2">
            {rows.map((row) => (
              <li key={row.id} className="min-w-0 text-sm leading-snug">
                <span className={row.ok ? "text-success" : "text-danger"} aria-hidden>
                  {row.ok ? "✓" : "✗"}
                </span>{" "}
                <span className="sr-only">{row.ok ? "Đạt. " : "Thiếu hoặc chưa đúng. "}</span>
                {row.label}
                {row.ok ? null : <span className="mt-0.5 block text-xs text-muted-foreground">{row.reason}</span>}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
      {result.summary.total_issues === 0 ? (
        <p className="px-1 py-6 text-sm leading-snug text-success">Không phát hiện lỗi.</p>
      ) : (
        groups.map((group) => (
          <section key={group.id} className="mt-4" aria-labelledby={`nhom-${group.id}`}>
            <h3 id={`nhom-${group.id}`} className="text-xs font-bold leading-snug text-muted-foreground">
              {group.label} ({group.items.length})
            </h3>
            <ul>
              {group.items.map((issue) => (
                <li key={issue.id}>
                  <IssueRow issue={issue} selected={selectedId === issue.id} onPick={onPick} />
                </li>
              ))}
            </ul>
          </section>
        ))
      )}
    </div>
  );
}

function IssueRow({
  issue,
  selected,
  onPick,
}: {
  issue: IssueItem;
  selected: boolean;
  onPick: (id: string) => void;
}) {
  const excerpt =
    issue.current_value && issue.current_value !== issue.title && issue.current_value !== "Không có"
      ? issue.current_value
      : "";
  return (
    <button
      type="button"
      data-issue={issue.id}
      aria-pressed={selected}
      onClick={() => onPick(issue.id)}
      className={`finding ${selected ? "spot-on" : ""}`}
    >
      <span className="finding-code" title={issue.rule_id}>
        {issue.rule_id}
      </span>
      <span className="min-w-0">
        <span className="block text-sm font-semibold leading-snug">
          <span className={`sev-dot ${issue.severity === "error" ? "is-error" : "is-warn"}`} aria-hidden />
          <span className="sr-only">{issue.severity === "error" ? "Lỗi. " : "Cảnh báo. "}</span>
          {issue.title}
        </span>
        {issue.message !== issue.title ? (
          <span className="mt-0.5 block text-sm leading-snug text-muted-foreground">{issue.message}</span>
        ) : null}
        {excerpt ? <span className="finding-excerpt mt-1 block">“{excerpt}”</span> : null}
        {issue.expected_value ? <span className="finding-suggest mt-1 block">Đề xuất: {issue.expected_value}</span> : null}
        <span className="mt-1 block text-xs leading-snug text-muted-foreground">{issue.location}</span>
      </span>
    </button>
  );
}
