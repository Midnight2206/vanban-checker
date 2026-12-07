"use client";

import { Download, Info } from "lucide-react";
import { DocumentCompare, type CompareMode, type CompareSheet } from "@/components/document-compare";
import { IssuePanel } from "@/components/issue-panel";
import type { AnalysisResult } from "@/lib/analysis";

export function ViewerPanel({
  panel,
  onPanel,
  mode,
  onMode,
  fileName,
  issueCount,
  errorCount,
  canCompare,
  canDownload,
  downloading,
  onDownload,
  previewReady,
  previewReading,
  previewError,
  original,
  fixed,
  pending,
  revision,
  selectedId,
  onPickIssue,
  result,
  onPickList,
  docRef,
  issueRef,
}: {
  panel: "doc" | "issues";
  onPanel: (panel: "doc" | "issues") => void;
  mode: CompareMode;
  onMode: (mode: CompareMode) => void;
  fileName: string | null;
  issueCount: number | null;
  errorCount: number;
  canCompare: boolean;
  canDownload: boolean;
  downloading: boolean;
  onDownload: () => void;
  previewReady: boolean;
  previewReading: boolean;
  previewError: boolean;
  original: CompareSheet | null;
  fixed: CompareSheet | null;
  pending: boolean;
  revision: number;
  selectedId: string | null;
  onPickIssue: (id: string) => void;
  result: AnalysisResult | null;
  onPickList: (id: string) => void;
  docRef: React.RefObject<HTMLDivElement | null>;
  issueRef: React.RefObject<HTMLDivElement | null>;
}) {
  const modes: { id: CompareMode; label: string }[] = [
    { id: "original", label: "Bản gốc · tô lỗi" },
    { id: "fixed", label: "Sau chuẩn hóa" },
    { id: "both", label: "Đặt cạnh nhau" },
  ];

  return (
    <section className="viewer-sheet" aria-label="Văn bản">
      <div className="viewer-tabs" role="tablist" aria-label="Khung xem">
        <button
          type="button"
          role="tab"
          id="tab-van-ban"
          aria-selected={panel === "doc"}
          aria-controls="panel-van-ban"
          onClick={() => onPanel("doc")}
        >
          Văn bản
        </button>
        <button
          type="button"
          role="tab"
          id="tab-loi"
          aria-selected={panel === "issues"}
          aria-controls="panel-loi"
          onClick={() => onPanel("issues")}
        >
          Danh sách lỗi
          {issueCount != null && issueCount > 0 ? (
            <span className={`count-badge ${errorCount > 0 ? "is-error" : "is-warn"}`}>{issueCount}</span>
          ) : null}
        </button>
      </div>

      <div
        role="tabpanel"
        id="panel-van-ban"
        aria-labelledby="tab-van-ban"
        hidden={panel !== "doc"}
        className="viewer-body"
      >
        <div className="vbar">
          <p className="vbar-name">{fileName ?? "Chưa chọn văn bản"}</p>
          <div className="seg" role="group" aria-label="Cách xem">
            {modes.map((item) => (
              <button
                key={item.id}
                type="button"
                aria-pressed={mode === item.id}
                disabled={item.id !== "original" && !canCompare}
                onClick={() => onMode(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <button type="button" className="btn-ink" disabled={!canDownload || downloading} onClick={onDownload}>
            <Download className="h-4 w-4" aria-hidden />
            Tải về
          </button>
        </div>
        <p className="review-note">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
          <span>Đọc lại và kiểm duyệt trước khi ký, ban hành.</span>
        </p>
        <div ref={docRef} className="desk">
          {previewReading ? <p className="desk-empty">Đang đọc…</p> : null}
          {previewError ? (
            <p role="alert" className="px-4 text-sm text-danger">
              Không đọc được nội dung tệp.
            </p>
          ) : null}
          {!fileName && !previewReading ? <p className="desk-empty">Chưa có văn bản</p> : null}
          {previewReady && original ? (
            <DocumentCompare
              mode={mode}
              original={original}
              fixed={fixed}
              pending={pending}
              revision={revision}
              selectedIssueId={selectedId}
              onPickIssue={onPickIssue}
            />
          ) : null}
        </div>
      </div>

      <div
        role="tabpanel"
        id="panel-loi"
        aria-labelledby="tab-loi"
        hidden={panel !== "issues"}
        ref={issueRef}
        className="viewer-body"
      >
        <IssuePanel result={result} selectedId={selectedId} onPick={onPickList} />
      </div>
    </section>
  );
}
