"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle } from "lucide-react";
import { AppSidebar } from "@/components/app-sidebar";
import { type CompareMode, type CompareSheet } from "@/components/document-compare";
import { StepColumn } from "@/components/step-column";
import { ViewerPanel } from "@/components/viewer-panel";
import { PasteDialog, ProgressDialog } from "@/components/work-dialogs";
import { type AnalysisResult, type IssueItem, type StandardItem } from "@/lib/analysis";
import { docxFromPlainText, DOCX_MIME } from "@/lib/plain-docx";
import { asDocx } from "@/lib/office-file";
import { readDocxPreview, type DocPreview } from "@/lib/read-docx";

type EditorSession = {
  fileId: string;
  accessToken: string;
  iframePath: string;
  fileName: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
const countFormat = new Intl.NumberFormat("vi-VN");

const FALLBACK_STANDARDS: StandardItem[] = [
  {
    id: "nd30_2020",
    name: "Nghị định 30/2020/NĐ-CP về công tác văn thư",
    short_name: "NĐ 30/2020/NĐ-CP",
    reference: "Phụ lục I, Nghị định 30/2020/NĐ-CP",
    description: "Quy chuẩn thể thức và kỹ thuật trình bày văn bản hành chính nhà nước.",
  },
  {
    id: "bqp_tt68_2023",
    name: "Thông tư 68/2023/TT-BQP (Văn bản Bộ Quốc phòng)",
    short_name: "TT 68/2023/TT-BQP",
    reference: "Phụ lục I, Thông tư 68/2023/TT-BQP",
    description: "Quy chuẩn thể thức văn bản trong Bộ Quốc phòng, hiệu lực 09/11/2023.",
  },
];

function firstFile(list: FileList | null | undefined): File | null {
  if (!list || list.length === 0) return null;
  return list[0] ?? null;
}

function rulesKeyOf(rules: Set<string>): string {
  return Array.from(rules).sort().join(",");
}

export default function HomePage() {
  const [standards, setStandards] = useState<StandardItem[]>(FALLBACK_STANDARDS);
  const [standardId, setStandardId] = useState<string>("nd30_2020");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [selectedRules, setSelectedRules] = useState<Set<string>>(new Set());
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState<DocPreview | null>(null);
  const [previewState, setPreviewState] = useState<"idle" | "reading" | "ready" | "error">("idle");
  const [fixedSheet, setFixedSheet] = useState<CompareSheet | null>(null);
  const [fixedBlob, setFixedBlob] = useState<Blob | null>(null);
  const [fixedName, setFixedName] = useState("");
  const [fixedCounts, setFixedCounts] = useState<{ errors: number; warnings: number } | null>(null);
  const [fixedRevision, setFixedRevision] = useState(0);
  const [viewing, setViewing] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [focusTarget, setFocusTarget] = useState<"spot" | "issue" | null>(null);
  const [panel, setPanel] = useState<"doc" | "issues">("doc");
  const [mode, setMode] = useState<CompareMode>("original");
  const [pasteOpen, setPasteOpen] = useState(false);
  const [pasteText, setPasteText] = useState("");
  const [editor, setEditor] = useState<EditorSession | null>(null);
  const [editorBusy, setEditorBusy] = useState(false);
  const [editorError, setEditorError] = useState("");
  const viewToken = useRef(0);
  const standardRef = useRef(standardId);
  const docPaneRef = useRef<HTMLDivElement>(null);
  const issuePaneRef = useRef<HTMLDivElement>(null);
  const fixedRulesKey = useRef<string | null>(null);
  const rulesKeyRef = useRef("");
  standardRef.current = standardId;

  const rulesKey = useMemo(() => rulesKeyOf(selectedRules), [selectedRules]);
  rulesKeyRef.current = rulesKey;

  useEffect(() => {
    fetch(`${API_BASE}/api/standards`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data?.standards?.length) {
          setStandards(data.standards);
        }
      })
      .catch(() => {
        // Giữ danh sách fallback nếu backend chưa chạy
      });
  }, []);

  useEffect(() => {
    if (fixedRulesKey.current == null || fixedRulesKey.current === rulesKey) return;
    fixedRulesKey.current = null;
    viewToken.current += 1;
    setFixedSheet(null);
    setFixedBlob(null);
    setFixedName("");
    setFixedCounts(null);
    setMode("original");
  }, [rulesKey]);

  function clearFixed() {
    fixedRulesKey.current = null;
    setFixedSheet(null);
    setFixedBlob(null);
    setFixedName("");
    setFixedCounts(null);
  }

  async function runAnalyze(targetFile: File, targetStandardId: string) {
    viewToken.current += 1;
    setAnalyzing(true);
    setViewing(false);
    clearFixed();
    setErrorMsg("");
    setResult(null);
    setSelectedId(null);
    setFocusTarget(null);
    setMode("original");
    setPanel("doc");
    try {
      const form = new FormData();
      form.append("file", targetFile);
      form.append("standard_id", targetStandardId);
      const res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || "Không phân tích được văn bản.");
      }
      if (data?.converted === false) {
        setErrorMsg(typeof data.warning === "string" ? data.warning : "Chưa chuyển được file .doc.");
        return;
      }
      setResult(data);
      const fixableRules = new Set<string>(
        (data.issues as IssueItem[]).filter((issue) => issue.auto_fixable).map((issue) => issue.rule_id),
      );
      setSelectedRules(fixableRules);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Đã xảy ra lỗi khi kiểm tra.");
    } finally {
      setAnalyzing(false);
    }
  }

  const analyzeRef = useRef(runAnalyze);
  analyzeRef.current = runAnalyze;

  async function acceptFile(picked: File | null) {
    if (!picked) return;
    setEditor(null);
    setEditorError("");
    setErrorMsg("");
    try {
      const ready = await asDocx(picked, API_BASE);
      setFile(ready.file);
      setPanel("doc");
      setMode("original");
      if (ready.warning) {
        setErrorMsg(ready.warning);
        return;
      }
      void analyzeRef.current(ready.file, standardRef.current);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không mở được tệp.");
    }
  }

  const acceptRef = useRef(acceptFile);
  acceptRef.current = acceptFile;

  useEffect(() => {
    function onPaste(event: ClipboardEvent) {
      const target = event.target;
      if (
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement ||
        (target instanceof HTMLElement && target.isContentEditable)
      ) {
        return;
      }
      const picked = firstFile(event.clipboardData?.files);
      if (picked) {
        event.preventDefault();
        acceptRef.current(picked);
        return;
      }
      const text = event.clipboardData?.getData("text/plain") ?? "";
      if (!text.trim()) return;
      event.preventDefault();
      setPasteText(text);
      setPasteOpen(true);
    }
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, []);

  useEffect(() => {
    if (!file) {
      setPreview(null);
      setPreviewState("idle");
      return;
    }
    const lowerName = file.name.toLowerCase();
    if (lowerName.endsWith(".doc") && !lowerName.endsWith(".docx")) {
      setPreview(null);
      setPreviewState("idle");
      return;
    }
    let cancel = false;
    setPreviewState("reading");
    file
      .arrayBuffer()
      .then((buffer) => readDocxPreview(buffer))
      .then((doc) => {
        if (cancel) return;
        setPreview(doc);
        setPreviewState("ready");
      })
      .catch(() => {
        if (cancel) return;
        setPreview(null);
        setPreviewState("error");
      });
    return () => {
      cancel = true;
    };
  }, [file]);

  useEffect(() => {
    if (!selectedId || !focusTarget || !result) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const behavior: ScrollBehavior = reduce ? "auto" : "smooth";
    if (focusTarget === "spot") {
      const issue = result.issues.find((item) => item.id === selectedId);
      const sheet = docPaneRef.current?.querySelector<HTMLElement>('[data-sheet="original"]') ?? docPaneRef.current;
      const spot = issue
        ? sheet?.querySelector<HTMLElement>(`[data-issue="${CSS.escape(issue.id)}"]`) ??
          sheet?.querySelector<HTMLElement>(`[data-spot="${CSS.escape(issue.location)}"]`)
        : null;
      spot?.scrollIntoView({ block: "center", behavior });
      spot?.focus({ preventScroll: true });
      return;
    }
    if (panel !== "issues") return;
    const row = issuePaneRef.current?.querySelector<HTMLElement>(`[data-issue="${CSS.escape(selectedId)}"]`);
    row?.scrollIntoView({ block: "nearest", behavior });
    row?.focus({ preventScroll: true });
  }, [focusTarget, panel, result, selectedId]);

  function chooseIssue(id: string) {
    setSelectedId(id);
    setPanel("doc");
    setMode((current) => (current === "fixed" ? "original" : current));
    setFocusTarget("spot");
  }

  function chooseFromDocument(id: string) {
    setSelectedId(id);
    setFocusTarget("issue");
  }

  function clearFile() {
    viewToken.current += 1;
    setFile(null);
    setResult(null);
    clearFixed();
    setErrorMsg("");
    setSelectedId(null);
    setFocusTarget(null);
    setMode("original");
    setPanel("doc");
    setAnalyzing(false);
    setViewing(false);
    setSelectedRules(new Set());
    setEditor(null);
    setEditorError("");
    setEditorBusy(false);
  }

  async function loadSample(href: string, name: string) {
    setErrorMsg("");
    try {
      const res = await fetch(href);
      if (!res.ok) throw new Error("Không mở được văn bản mẫu.");
      const blob = await res.blob();
      acceptFile(new File([blob], name, { type: DOCX_MIME }));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không mở được văn bản mẫu.");
    }
  }

  function confirmPaste() {
    if (!pasteText.trim()) return;
    const next = docxFromPlainText(pasteText);
    setPasteOpen(false);
    acceptFile(next);
  }

  async function handleViewFixed() {
    if (!file || !result || selectedRules.size === 0) return;
    const token = viewToken.current + 1;
    viewToken.current = token;
    const rulesAtStart = rulesKeyRef.current;
    const targetFile = file;
    const targetStandardId = standardId;
    const rules = Array.from(selectedRules).join(",");
    setViewing(true);
    clearFixed();
    setErrorMsg("");
    try {
      const form = new FormData();
      form.append("file", targetFile);
      form.append("standard_id", targetStandardId);
      form.append("rules", rules);
      const res = await fetch(`${API_BASE}/api/fix`, { method: "POST", body: form });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || "Không xem được bản sửa.");
      }
      const buffer = await res.arrayBuffer();
      if (token !== viewToken.current || rulesKeyRef.current !== rulesAtStart) return;
      const doc = await readDocxPreview(buffer.slice(0));
      const base = targetFile.name.replace(/\.docx$/i, "");
      const name = `${base}_da_chuan_hoa.docx`;
      const blob = new Blob([buffer], { type: DOCX_MIME });
      const fixedFile = new File([buffer], name, { type: DOCX_MIME });
      const analyzedForm = new FormData();
      analyzedForm.append("file", fixedFile);
      analyzedForm.append("standard_id", targetStandardId);
      const analyzed = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: analyzedForm });
      const data = await analyzed.json().catch(() => null);
      if (token !== viewToken.current || rulesKeyRef.current !== rulesAtStart) return;
      if (!analyzed.ok) {
        throw new Error(data?.detail || "Không xem được bản sửa.");
      }
      setFixedSheet({
        preview: doc,
        issues: data.issues ?? [],
        pages: data.pages ?? [],
        sections: data.sections ?? [],
      });
      setFixedBlob(blob);
      setFixedName(name);
      setFixedCounts({
        errors: data.summary?.errors ?? 0,
        warnings: data.summary?.warnings ?? 0,
      });
      fixedRulesKey.current = rulesAtStart;
      setFixedRevision((value) => value + 1);
      const wide = window.matchMedia("(min-width: 1251px)").matches;
      setMode(wide ? "both" : "fixed");
      setPanel("doc");
    } catch (err) {
      if (token !== viewToken.current) return;
      clearFixed();
      setErrorMsg(err instanceof Error ? err.message : "Không xem được bản sửa.");
    } finally {
      if (token === viewToken.current) setViewing(false);
    }
  }

  async function openEditor() {
    if (!file) return;
    setEditorBusy(true);
    setEditorError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/api/editor/session`, { method: "POST", body: form });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const detail = data && typeof data.detail === "string" ? data.detail : "Không mở được soạn thảo.";
        throw new Error(detail);
      }
      if (data?.converted === false) {
        setEditorError(typeof data.warning === "string" ? data.warning : "Chưa chuyển được file .doc.");
        return;
      }
      setEditor({
        fileId: data.file_id,
        accessToken: data.access_token,
        iframePath: data.iframe_path,
        fileName: typeof data.file_name === "string" ? data.file_name : file.name,
      });
      setPanel("doc");
    } catch (err) {
      setEditorError(err instanceof Error ? err.message : "Không mở được soạn thảo.");
    } finally {
      setEditorBusy(false);
    }
  }

  async function fetchEdited(): Promise<File | null> {
    if (!editor) return null;
    const res = await fetch(`${API_BASE}/api/editor/files/${editor.fileId}`, {
      headers: { Authorization: `Bearer ${editor.accessToken}` },
    });
    if (!res.ok) {
      setEditorError("Không tải được bản sửa.");
      return null;
    }
    const buffer = await res.arrayBuffer();
    const name = editor.fileName.toLowerCase().endsWith(".docx") ? editor.fileName : "vanban.docx";
    return new File([buffer], name, { type: DOCX_MIME });
  }

  async function downloadEdited() {
    const edited = await fetchEdited();
    if (!edited) return;
    const url = URL.createObjectURL(edited);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = edited.name;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  async function reanalyzeEdited() {
    const edited = await fetchEdited();
    if (!edited) return;
    setFile(edited);
    await analyzeRef.current(edited, standardRef.current);
  }

  function downloadFixed() {
    if (!fixedBlob || !fixedName) return;
    const url = URL.createObjectURL(fixedBlob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = fixedName;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  const uniqueFixableRules = useMemo(() => {
    if (!result) return [];
    const map = new Map<string, string>();
    for (const issue of result.issues) {
      if (issue.auto_fixable && !map.has(issue.rule_id)) {
        map.set(issue.rule_id, issue.title);
      }
    }
    return Array.from(map.entries());
  }, [result]);

  function toggleRule(ruleId: string) {
    setSelectedRules((prev) => {
      const next = new Set(prev);
      if (next.has(ruleId)) next.delete(ruleId);
      else next.add(ruleId);
      return next;
    });
  }

  const liveStatus = viewing
    ? "Đang chuẩn hóa…"
    : analyzing
      ? "Đang kiểm tra…"
      : result
        ? result.summary.total_issues === 0
          ? "Đạt thể thức"
          : `${countFormat.format(result.summary.errors)} lỗi, ${countFormat.format(result.summary.warnings)} cảnh báo`
        : "";

  const originalSheet: CompareSheet | null = preview
    ? {
        preview,
        issues: result?.issues ?? [],
        pages: result?.pages ?? [],
        sections: result?.sections ?? [],
      }
    : null;

  function openPanel(next: "doc" | "issues") {
    setPanel(next);
    if (next === "issues" && selectedId) setFocusTarget("issue");
  }

  return (
    <div className="app-frame">
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-40 focus:bg-card focus:px-3 focus:py-2 focus:text-foreground"
      >
        Bỏ qua phần đầu
      </a>
      <AppSidebar />
      <main id="noi-dung" className="app-main">
        <h1 className="sr-only">Rà soát thể thức</h1>
        <p className="sr-only" aria-live="polite">
          {liveStatus}
        </p>
        {errorMsg ? (
          <div role="alert" className="mb-3 flex items-start gap-2 rounded-md border border-danger bg-danger-soft px-3 py-2 text-sm text-danger">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            <p className="min-w-0 leading-snug">{errorMsg}</p>
          </div>
        ) : null}
        <div className="work-grid">
          <StepColumn
            standards={standards}
            standardId={standardId}
            onStandard={(next) => {
              setStandardId(next);
              if (file) void runAnalyze(file, next);
            }}
            file={file}
            dragOver={dragOver}
            onDragEnter={(event) => {
              event.preventDefault();
              setDragOver(true);
            }}
            onDragOver={(event) => {
              event.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={(event) => {
              if (event.currentTarget.contains(event.relatedTarget as Node)) return;
              setDragOver(false);
            }}
            onDrop={(event) => {
              event.preventDefault();
              setDragOver(false);
              acceptFile(firstFile(event.dataTransfer.files));
            }}
            onFile={acceptFile}
            onClear={clearFile}
            onPaste={() => setPasteOpen(true)}
            onSample={(href, name) => void loadSample(href, name)}
            result={result}
            fixedCounts={fixedCounts}
            fixableRules={uniqueFixableRules}
            selectedRules={selectedRules}
            onToggleRule={toggleRule}
            canNormalize={Boolean(result && result.summary.total_issues > 0 && selectedRules.size > 0 && !viewing && !analyzing)}
            normalizing={viewing}
            onNormalize={() => void handleViewFixed()}
          />
          <ViewerPanel
            panel={panel}
            onPanel={openPanel}
            mode={mode}
            onMode={setMode}
            fileName={file?.name ?? null}
            issueCount={result ? result.summary.total_issues : null}
            errorCount={result?.summary.errors ?? 0}
            canCompare={fixedSheet != null || viewing}
            canDownload={fixedBlob != null}
            downloading={false}
            onDownload={downloadFixed}
            canEdit={Boolean(file) && !analyzing && !viewing}
            editorOpen={editor != null}
            editorSrc={editor?.iframePath ?? null}
            editorBusy={editorBusy}
            editorError={editorError}
            onOpenEditor={() => void openEditor()}
            onCloseEditor={() => {
              setEditor(null);
              setEditorError("");
            }}
            onDownloadEdited={() => void downloadEdited()}
            onReanalyze={() => void reanalyzeEdited()}
            onEditorFail={setEditorError}
            previewReady={previewState === "ready"}
            previewReading={previewState === "reading"}
            previewError={previewState === "error"}
            original={originalSheet}
            fixed={fixedSheet}
            pending={viewing}
            revision={fixedRevision}
            selectedId={selectedId}
            onPickIssue={chooseFromDocument}
            result={result}
            onPickList={chooseIssue}
            docRef={docPaneRef}
            issueRef={issuePaneRef}
          />
        </div>
      </main>
      {analyzing || viewing ? (
        <ProgressDialog title={viewing ? "Đang chuẩn hóa" : "Đang kiểm tra"} detail={file?.name ?? ""} />
      ) : null}
      {pasteOpen ? (
        <PasteDialog text={pasteText} onText={setPasteText} onClose={() => setPasteOpen(false)} onConfirm={confirmPaste} />
      ) : null}
    </div>
  );
}
