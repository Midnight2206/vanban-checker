"use client";

import { Check, ClipboardPaste } from "lucide-react";
import type { AnalysisResult, StandardItem } from "@/lib/analysis";

const SAMPLES = [
  { href: "/mau/quyet-dinh.docx", name: "quyet-dinh-mau.docx", label: "Quyết định" },
  { href: "/mau/cong-van.docx", name: "cong-van-mau.docx", label: "Công văn" },
  { href: "/mau/bao-cao.docx", name: "bao-cao-mau.docx", label: "Báo cáo" },
] as const;

function StepMark({ n, state }: { n: number; state: "current" | "done" | "wait" }) {
  return (
    <span className={`step-index is-${state}`} aria-hidden>
      {state === "done" ? <Check className="h-4 w-4" /> : n}
    </span>
  );
}

export function StepColumn({
  standards,
  standardId,
  onStandard,
  file,
  dragOver,
  onDragEnter,
  onDragOver,
  onDragLeave,
  onDrop,
  onFile,
  onClear,
  onPaste,
  onSample,
  result,
  fixedCounts,
  fixableRules,
  selectedRules,
  onToggleRule,
  canNormalize,
  normalizing,
  onNormalize,
}: {
  standards: StandardItem[];
  standardId: string;
  onStandard: (id: string) => void;
  file: File | null;
  dragOver: boolean;
  onDragEnter: (event: React.DragEvent) => void;
  onDragOver: (event: React.DragEvent) => void;
  onDragLeave: (event: React.DragEvent) => void;
  onDrop: (event: React.DragEvent) => void;
  onFile: (file: File | null) => void;
  onClear: () => void;
  onPaste: () => void;
  onSample: (href: string, name: string) => void;
  result: AnalysisResult | null;
  fixedCounts: { errors: number; warnings: number } | null;
  fixableRules: [string, string][];
  selectedRules: Set<string>;
  onToggleRule: (ruleId: string) => void;
  canNormalize: boolean;
  normalizing: boolean;
  onNormalize: () => void;
}) {
  const loaded = file != null;
  const step1 = loaded ? "done" : "current";
  const step2 = !loaded ? "wait" : result && (result.summary.total_issues === 0 || fixedCounts != null) ? "done" : "current";
  const count = result?.summary.total_issues ?? 0;
  const clean = result != null && count === 0;

  return (
    <div className="step-column">
      <section className={`step-card sheet ${step1 === "current" ? "is-current" : ""}`} aria-labelledby="buoc-1">
        <div className="flex items-start gap-3">
          <StepMark n={1} state={step1} />
          <div className="min-w-0">
            <h2 id="buoc-1" className="text-base font-bold leading-snug">
              Bước 1 · Nạp văn bản
            </h2>
            <p className="text-xs leading-snug text-muted-foreground">Tệp .doc hoặc .docx, kéo thả hoặc dán nội dung.</p>
          </div>
        </div>

        <div className="mt-3 grid gap-1.5">
          <label htmlFor="quy-chuan" className="text-sm font-medium leading-snug">
            Quy chuẩn
          </label>
          <select
            id="quy-chuan"
            name="standard_id"
            autoComplete="off"
            value={standardId}
            onChange={(event) => onStandard(event.target.value)}
            className="select-field"
          >
            {standards.map((item) => (
              <option key={item.id} value={item.id}>
                {item.short_name} — {item.name}
              </option>
            ))}
          </select>
        </div>

        <div className={`mt-3 ${loaded ? "flex items-start gap-2" : ""}`}>
          <label
            htmlFor="tep-docx"
            className={`drop ${loaded ? "is-collapsed" : ""} ${dragOver ? "is-over" : ""}`}
            onDragEnter={onDragEnter}
            onDragOver={onDragOver}
            onDragLeave={onDragLeave}
            onDrop={onDrop}
          >
            {loaded ? null : (
              <div className="a4-thumb" aria-hidden>
                <span />
                <span />
                <span />
                <span />
                <span />
              </div>
            )}
            <span className="min-w-0">
              <span className="block text-sm font-semibold leading-snug">
                {loaded ? "Đổi tệp" : "Chọn văn bản Word"}
              </span>
              <span id="tep-trang-thai" className="mt-1 block truncate text-sm leading-snug text-muted-foreground">
                {file ? file.name : "Kéo .doc hoặc .docx vào đây"}
              </span>
            </span>
            <input
              id="tep-docx"
              name="file"
              type="file"
              accept=".doc,.docx,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              aria-describedby="tep-trang-thai"
              className="sr-only"
              onChange={(event) => {
                const picked = event.target.files?.[0] ?? null;
                event.target.value = "";
                onFile(picked);
              }}
            />
          </label>
          {loaded ? (
            <button type="button" className="shrink-0 text-sm font-medium text-primary" onClick={onClear}>
              Bỏ
            </button>
          ) : null}
        </div>

        <button type="button" className="paste-btn mt-2" onClick={onPaste}>
          <ClipboardPaste className="h-4 w-4 shrink-0 text-primary" aria-hidden />
          <span className="font-semibold">Dán nội dung</span>
        </button>

        {loaded ? null : (
          <div className="sample-box mt-3">
            <p className="text-xs leading-snug text-muted-foreground">Văn bản mẫu</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {SAMPLES.map((sample) => (
                <button
                  key={sample.href}
                  type="button"
                  className="sample-btn"
                  onClick={() => onSample(sample.href, sample.name)}
                >
                  {sample.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </section>

      <section
        className={`step-card sheet ${step2 === "current" ? "is-current" : ""} ${step2 === "wait" ? "is-wait" : ""}`}
        aria-labelledby="buoc-2"
      >
        <div className="flex items-start gap-3">
          <StepMark n={2} state={step2} />
          <div className="min-w-0">
            <h2 id="buoc-2" className="text-base font-bold leading-snug">
              Bước 2 · Chuẩn hóa
            </h2>
          </div>
        </div>
        <button
          type="button"
          className="btn-normalize mt-3"
          aria-busy={normalizing}
          disabled={!canNormalize}
          onClick={onNormalize}
        >
          <span className="normalize-mark" aria-hidden>
            <Check className="h-5 w-5" />
          </span>
          <span>{normalizing ? "Đang chuẩn hóa…" : "Chuẩn hóa thể thức"}</span>
        </button>
        <p className="mt-2 text-xs leading-snug text-warning">Chỉ đổi định dạng, không đổi chữ.</p>
        {fixableRules.length > 0 ? (
          <details className="rule-fold">
            <summary>Sửa {fixableRules.length} nhóm</summary>
            <ul className="mt-2 grid gap-1.5">
              {fixableRules.map(([ruleId, title]) => {
                const active = selectedRules.has(ruleId);
                return (
                  <li key={ruleId}>
                    <label className={`rule-pick ${active ? "is-on" : ""}`}>
                      <input type="checkbox" checked={active} onChange={() => onToggleRule(ruleId)} />
                      <span className="min-w-0 leading-snug">{title}</span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </details>
        ) : null}
      </section>

      {result ? (
        <section className="step-card sheet" aria-label="Kết quả rà soát">
          <div className="flex items-start gap-3">
            <div
              className={`stamp ${clean ? "is-ok" : result.summary.errors > 0 ? "is-error" : "is-warn"}`}
              aria-label={clean ? "Đạt thể thức" : `${count} chỗ cần xem`}
            >
              <span className="stamp-num">{clean ? "✓" : count}</span>
              <span className="stamp-label">{clean ? "đạt" : "chỗ"}</span>
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-bold leading-snug">{file?.name}</p>
              <p className="mt-1 text-xs leading-snug text-muted-foreground">Đối chiếu: {result.standard_name}</p>
              <p className="mt-2 flex flex-wrap gap-1.5">
                <span className="count-chip is-error">{result.summary.errors} lỗi</span>
                <span className="count-chip is-warn">{result.summary.warnings} cảnh báo</span>
              </p>
              {fixedCounts ? (
                <p className="mt-2 text-xs leading-snug">
                  Sau chuẩn hóa: {fixedCounts.errors} lỗi, {fixedCounts.warnings} cảnh báo
                </p>
              ) : null}
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
