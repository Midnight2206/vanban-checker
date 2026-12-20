"use client";

import { Download, Info, Pencil, Settings, X } from "lucide-react";
import { CollaboraEditor } from "@/components/collabora-editor";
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
  canEdit,
  editorOpen,
  editorSrc,
  editorBusy,
  editorError,
  onOpenEditor,
  onCloseEditor,
  onDownloadEdited,
  onReanalyze,
  onEditorFail,
  onOpenSettings,
  idleLabel,
  onContinueIdle,
  onEditorActivity,
  editorClosing,
  flushId,
  onFlushed,
  autosaveSeconds,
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
  canEdit: boolean;
  editorOpen: boolean;
  editorSrc: string | null;
  editorBusy: boolean;
  editorError: string;
  onOpenEditor: () => void;
  onCloseEditor: () => void;
  onDownloadEdited: () => void;
  onReanalyze: () => void;
  onEditorFail: (message: string) => void;
  onOpenSettings: () => void;
  idleLabel: string | null;
  onContinueIdle: () => void;
  onEditorActivity: () => void;
  editorClosing: boolean;
  flushId: number;
  onFlushed: (ok: boolean) => void;
  autosaveSeconds: number;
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
      {idleLabel ? (
        <div className="idle-banner" role="status" aria-live="polite">
          <span>{idleLabel}</span>
          <button type="button" className="btn-secondary w-auto px-3" onClick={onContinueIdle}>
            Tiếp tục
          </button>
        </div>
      ) : null}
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
          <button type="button" className="btn-ink" onClick={onOpenSettings}>
            <Settings className="h-4 w-4" aria-hidden />
            Cài đặt
          </button>
          {editorOpen ? (
            <>
              <button type="button" className="btn-ink" disabled={editorClosing} onClick={onDownloadEdited}>
                <Download className="h-4 w-4" aria-hidden />
                Tải bản sửa
              </button>
              <button type="button" className="btn-ink" disabled={editorClosing} onClick={onCloseEditor}>
                <X className="h-4 w-4" aria-hidden />
                {editorClosing ? "Đang đóng…" : "Đóng sửa"}
              </button>
            </>
          ) : (
            <button type="button" className="btn-ink" disabled={!canEdit || editorBusy} onClick={onOpenEditor}>
              <Pencil className="h-4 w-4" aria-hidden />
              {editorBusy ? "Đang mở…" : "Sửa chữ"}
            </button>
          )}
        </div>
        <p className="review-note">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
          <span>Đọc lại và kiểm duyệt trước khi ký, ban hành.</span>
        </p>
        {editorError ? (
          <p role="alert" className="px-4 py-2 text-sm text-danger">
            {editorError}
          </p>
        ) : null}
        <div ref={docRef} className="desk">
          {editorOpen && editorSrc ? (
            <CollaboraEditor
              src={editorSrc}
              autosaveSeconds={autosaveSeconds}
              flushId={flushId}
              onReanalyze={onReanalyze}
              onClose={onCloseEditor}
              onFail={onEditorFail}
              onActivity={onEditorActivity}
              onFlushed={onFlushed}
            />
          ) : null}
          {!editorOpen && previewReading ? <p className="desk-empty">Đang đọc…</p> : null}
          {!editorOpen && previewError ? (
            <p role="alert" className="px-4 text-sm text-danger">
              Không đọc được nội dung tệp.
            </p>
          ) : null}
          {!editorOpen && !fileName && !previewReading ? <p className="desk-empty">Chưa có văn bản</p> : null}
          {!editorOpen && previewReady && original ? (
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
