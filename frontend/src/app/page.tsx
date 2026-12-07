"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Download } from "lucide-react";
import { DocumentCompare, type CompareSheet } from "@/components/document-compare";
import { readDocxPreview, type DocPreview } from "@/lib/read-docx";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
const countFormat = new Intl.NumberFormat("vi-VN");

interface StandardItem {
  id: string;
  name: string;
  short_name: string;
  reference: string;
  description: string;
}

interface IssueItem {
  id: string;
  rule_id: string;
  category: string;
  severity: "error" | "warning";
  title: string;
  message: string;
  location: string;
  current_value: string;
  expected_value: string;
  reference: string;
  auto_fixable: boolean;
  paragraph_index: number | null;
  section_index: number | null;
  start: number | null;
  end: number | null;
}

interface PageStart {
  page: number;
  paragraph_index: number;
  start: number;
  section_index: number | null;
}

interface SectionLayout {
  section_index: number;
  width_mm: number | null;
  height_mm: number | null;
  top_mm: number | null;
  right_mm: number | null;
  bottom_mm: number | null;
  left_mm: number | null;
}

interface AnalysisResult {
  filename: string;
  standard_id: string;
  standard_name: string;
  page_count?: number;
  pages?: PageStart[];
  sections?: SectionLayout[];
  summary: {
    total_issues: number;
    errors: number;
    warnings: number;
    auto_fixable: number;
    paragraph_count: number;
    section_count: number;
  };
  issues: IssueItem[];
}

const CATEGORY_TABS: { key: string; label: string }[] = [
  { key: "all", label: "Tất cả" },
  { key: "page_layout", label: "Trang & lề" },
  { key: "typography", label: "Phông & cỡ chữ" },
  { key: "paragraph", label: "Đoạn văn" },
  { key: "administrative", label: "Thể thức hành chính" },
];

const FALLBACK_STANDARDS: StandardItem[] = [
  {
    id: "nd30_2020",
    name: "Nghị định 30/2020/NĐ-CP về công tác văn thư",
    short_name: "NĐ 30/2020/NĐ-CP",
    reference: "Phụ lục I, Nghị định 30/2020/NĐ-CP",
    description: "Quy chuẩn thể thức và kỹ thuật trình bày văn bản hành chính nhà nước.",
  },
  {
    id: "bqp_183_2020",
    name: "Thông tư 183/2020/TT-BQP (Văn bản Bộ Quốc phòng)",
    short_name: "TT 183/2020/TT-BQP",
    reference: "Thông tư 183/2020/TT-BQP & Nghị định 30/2020/NĐ-CP",
    description: "Quy chuẩn thể thức và kỹ thuật trình bày văn bản trong Bộ Quốc phòng (cỡ chữ nội dung 14pt).",
  },
];

function firstFile(list: FileList | null | undefined): File | null {
  if (!list || list.length === 0) return null;
  return list[0] ?? null;
}

export default function HomePage() {
  const [standards, setStandards] = useState<StandardItem[]>(FALLBACK_STANDARDS);
  const [standardId, setStandardId] = useState<string>("nd30_2020");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [category, setCategory] = useState<string>("all");
  const [selectedRules, setSelectedRules] = useState<Set<string>>(new Set());
  const [analyzing, setAnalyzing] = useState(false);
  const [fixing, setFixing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState<DocPreview | null>(null);
  const [previewState, setPreviewState] = useState<"idle" | "reading" | "ready" | "error">("idle");
  const [fixedSheet, setFixedSheet] = useState<CompareSheet | null>(null);
  const [fixedRevision, setFixedRevision] = useState(0);
  const [viewing, setViewing] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [focusTarget, setFocusTarget] = useState<"spot" | "issue" | null>(null);
  const viewToken = useRef(0);
  const standardRef = useRef(standardId);
  const docPaneRef = useRef<HTMLDivElement>(null);
  const issuePaneRef = useRef<HTMLDivElement>(null);
  standardRef.current = standardId;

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

  async function runAnalyze(targetFile: File, targetStandardId: string) {
    viewToken.current += 1;
    setAnalyzing(true);
    setViewing(false);
    setFixedSheet(null);
    setErrorMsg("");
    setResult(null);
    setSelectedId(null);
    setFocusTarget(null);
    try {
      const form = new FormData();
      form.append("file", targetFile);
      form.append("standard_id", targetStandardId);
      const res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || "Không phân tích được văn bản.");
      }
      setResult(data);
      const fixableRules = new Set<string>(
        (data.issues as IssueItem[]).filter((i) => i.auto_fixable).map((i) => i.rule_id),
      );
      setSelectedRules(fixableRules);
      setCategory("all");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Đã xảy ra lỗi khi kiểm tra.");
    } finally {
      setAnalyzing(false);
    }
  }

  const analyzeRef = useRef(runAnalyze);
  analyzeRef.current = runAnalyze;

  useEffect(() => {
    function onPaste(event: ClipboardEvent) {
      const target = event.target;
      if (
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement
      ) {
        return;
      }
      const picked = firstFile(event.clipboardData?.files);
      if (!picked) return;
      event.preventDefault();
      setFile(picked);
      void analyzeRef.current(picked, standardRef.current);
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
    const row = issuePaneRef.current?.querySelector<HTMLElement>(`[data-issue="${CSS.escape(selectedId)}"]`);
    row?.scrollIntoView({ block: "nearest", behavior });
    row?.focus({ preventScroll: true });
  }, [focusTarget, result, selectedId]);

  function chooseIssue(id: string) {
    setSelectedId(id);
    setFocusTarget("spot");
  }

  function acceptFile(picked: File | null) {
    if (!picked) return;
    setFile(picked);
    void runAnalyze(picked, standardId);
  }

  async function handleViewFixed() {
    if (!file || !result || selectedRules.size === 0) return;
    const token = viewToken.current + 1;
    viewToken.current = token;
    const targetFile = file;
    const targetStandardId = standardId;
    const rules = Array.from(selectedRules).join(",");
    setViewing(true);
    setFixedSheet(null);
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
      if (token !== viewToken.current) return;
      const doc = await readDocxPreview(buffer.slice(0));
      const base = targetFile.name.replace(/\.docx$/i, "");
      const fixedFile = new File([buffer], `${base}_da_chuan_hoa.docx`, {
        type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      });
      const analyzedForm = new FormData();
      analyzedForm.append("file", fixedFile);
      analyzedForm.append("standard_id", targetStandardId);
      const analyzed = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: analyzedForm });
      const data = await analyzed.json().catch(() => null);
      if (token !== viewToken.current) return;
      if (!analyzed.ok) {
        throw new Error(data?.detail || "Không xem được bản sửa.");
      }
      setFixedSheet({
        preview: doc,
        issues: data.issues ?? [],
        pages: data.pages ?? [],
        sections: data.sections ?? [],
      });
      setFixedRevision((value) => value + 1);
    } catch (err) {
      if (token !== viewToken.current) return;
      setFixedSheet(null);
      setErrorMsg(err instanceof Error ? err.message : "Không xem được bản sửa.");
    } finally {
      if (token === viewToken.current) setViewing(false);
    }
  }

  async function handleFixAndDownload() {
    if (!file || !result) return;
    setFixing(true);
    setErrorMsg("");
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("standard_id", standardId);
      form.append("rules", Array.from(selectedRules).join(","));
      const res = await fetch(`${API_BASE}/api/fix`, { method: "POST", body: form });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || "Không thể chuẩn hoá văn bản.");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const base = file.name.replace(/\.docx$/i, "");
      a.href = url;
      a.download = `${base}_da_chuan_hoa.docx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Đã xảy ra lỗi khi tải file đã sửa.");
    } finally {
      setFixing(false);
    }
  }

  const categoryTabs = useMemo(() => {
    if (!result?.issues.some((issue) => issue.category === "component")) return CATEGORY_TABS;
    return [...CATEGORY_TABS, { key: "component", label: "Thành phần" }];
  }, [result]);

  const filteredIssues = useMemo(() => {
    if (!result) return [];
    if (category === "all") return result.issues;
    return result.issues.filter((i) => i.category === category);
  }, [result, category]);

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

  function chooseFromDocument(id: string) {
    if (result && !filteredIssues.some((issue) => issue.id === id)) setCategory("all");
    setSelectedId(id);
    setFocusTarget("issue");
  }

  const liveStatus = viewing
    ? "Đang xem…"
    : analyzing
      ? "Đang kiểm tra…"
      : result
        ? result.summary.total_issues === 0
          ? "Đạt thể thức"
          : `${countFormat.format(result.summary.errors)} lỗi, ${countFormat.format(result.summary.warnings)} cảnh báo`
        : "";

  const fileField = (
    <div className="grid min-w-0 grid-cols-1 gap-1.5">
      <label htmlFor="tep-docx" className="text-sm font-medium leading-snug text-foreground">
        Tệp .docx
      </label>
      <div
        className={`relative min-h-11 w-full min-w-0 ${dragOver ? "sheet border-primary" : "sheet"}`}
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
      >
        <input
          id="tep-docx"
          name="file"
          type="file"
          accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          aria-describedby="tep-trang-thai"
          className="absolute inset-0 z-10 cursor-pointer opacity-0"
          onChange={(e) => {
            const picked = e.target.files?.[0] ?? null;
            e.target.value = "";
            acceptFile(picked);
          }}
        />
        <div className="pointer-events-none flex min-h-11 min-w-0 items-center justify-between gap-3 px-3">
          <p id="tep-trang-thai" className="min-w-0 truncate text-sm leading-snug text-foreground">
            {file ? file.name : "Chưa có tệp"}
          </p>
          <span className="shrink-0 text-sm font-medium text-primary">Chọn tệp</span>
        </div>
      </div>
    </div>
  );

  const standardField = (
    <div className="grid min-w-0 grid-cols-1 gap-1.5">
      <label htmlFor="quy-chuan" className="text-sm font-medium leading-snug text-foreground">
        Quy chuẩn
      </label>
      <select
        id="quy-chuan"
        name="standard_id"
        autoComplete="off"
        value={standardId}
        onChange={(e) => {
          const next = e.target.value;
          setStandardId(next);
          if (file) void runAnalyze(file, next);
        }}
        className="select-field"
      >
        {standards.map((s) => (
          <option key={s.id} value={s.id}>
            {s.short_name} — {s.name}
          </option>
        ))}
      </select>
    </div>
  );

  return (
    <main
      id="noi-dung"
      className={`page-shell ${file ? "lg:flex lg:h-[calc(100dvh-2.75rem)] lg:flex-col lg:overflow-hidden" : ""}`}
    >
      <p className="sr-only" aria-live="polite">
        {liveStatus}
      </p>

      {file ? (
        <>
          <div className="desk-bar">
            <div className="min-w-0">
              <h1 className="text-balance text-lg font-semibold leading-snug">Kiểm tra thể thức</h1>
              {result ? (
                <p className="mt-1 flex flex-wrap gap-x-3 text-sm leading-snug">
                  <span className={result.summary.errors > 0 ? "font-medium text-danger" : "font-medium text-success"}>
                    {countFormat.format(result.summary.errors)} lỗi
                  </span>
                  <span>
                    <span className="font-medium tabular-nums text-warning">{countFormat.format(result.summary.warnings)}</span> cảnh báo
                  </span>
                  <span>
                    <span className="font-medium tabular-nums text-success">{countFormat.format(result.summary.auto_fixable)}</span> sửa được
                  </span>
                </p>
              ) : null}
            </div>
            <div className="grid min-w-0 gap-3 lg:grid-cols-2">
              {standardField}
              {fileField}
            </div>
            <div className="min-w-0">
              <p className="mb-1 text-sm leading-snug text-warning">Chỉ đổi định dạng, không đổi chữ.</p>
              <div className="desk-actions">
                <button
                  type="button"
                  aria-busy={viewing}
                  disabled={!result || result.summary.total_issues === 0 || fixing || viewing || selectedRules.size === 0}
                  onClick={() => void handleViewFixed()}
                  className="btn-secondary"
                >
                  {viewing ? "Đang xem…" : "Xem bản sửa"}
                </button>
                <button
                  type="button"
                  disabled={!result || result.summary.total_issues === 0 || fixing || viewing || selectedRules.size === 0}
                  onClick={() => void handleFixAndDownload()}
                  className="btn-primary"
                >
                  <Download className="h-4 w-4" aria-hidden />
                  {fixing ? "Đang sửa…" : "Sửa và tải về"}
                </button>
              </div>
            </div>
          </div>

          <div className="workspace mt-2 min-h-0">
            <div ref={docPaneRef} className="pane pane-doc">
              {previewState === "reading" ? <p className="text-sm text-muted-foreground">Đang đọc…</p> : null}
              {previewState === "error" ? (
                <p role="alert" className="text-sm text-danger">
                  Không đọc được nội dung tệp.
                </p>
              ) : null}
              {preview ? (
                <DocumentCompare
                  original={{
                    preview,
                    issues: result?.issues ?? [],
                    pages: result?.pages ?? [],
                    sections: result?.sections ?? [],
                  }}
                  fixed={fixedSheet}
                  pending={viewing}
                  revision={fixedRevision}
                  selectedIssueId={selectedId}
                  onPickIssue={chooseFromDocument}
                />
              ) : null}
            </div>

            <div ref={issuePaneRef} className="pane pane-issues sheet">
              {errorMsg ? (
                <div role="alert" className="flex items-start gap-2 border-b border-danger bg-danger-soft px-3 py-3 text-sm text-danger">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                  <p className="min-w-0 leading-snug">{errorMsg}</p>
                </div>
              ) : null}
              {analyzing ? <p className="px-4 py-8 text-center text-sm text-muted-foreground">Đang kiểm tra…</p> : null}
              {result && result.summary.total_issues === 0 ? (
                <div className="flex items-start gap-3 px-4 py-5">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-success" aria-hidden />
                  <div className="min-w-0">
                    <h2 className="text-base font-semibold leading-snug text-success">Đạt thể thức</h2>
                    <p className="text-pretty text-sm leading-snug text-success">Không có lỗi theo {result.standard_name}.</p>
                  </div>
                </div>
              ) : null}
              {result && result.summary.total_issues > 0 ? (
                <>
                  {uniqueFixableRules.length > 0 ? (
                    <ul className="flex min-w-0 gap-2 overflow-x-auto overscroll-x-contain border-b border-border px-3 py-3">
                      {uniqueFixableRules.map(([ruleId, title]) => {
                        const active = selectedRules.has(ruleId);
                        return (
                          <li key={ruleId} className="shrink-0">
                            <label
                              className={`hit inline-flex items-center gap-2 border px-3 text-sm leading-snug ${
                                active ? "border-primary bg-primary-soft text-foreground" : "border-border bg-card text-foreground"
                              }`}
                            >
                              <input type="checkbox" checked={active} onChange={() => toggleRule(ruleId)} />
                              {title}
                            </label>
                          </li>
                        );
                      })}
                    </ul>
                  ) : null}
                  <div className="flex min-w-0 gap-1 overflow-x-auto overscroll-x-contain border-b border-border px-2">
                    {categoryTabs.map(({ key, label }) => {
                      const active = category === key;
                      return (
                        <button
                          key={key}
                          type="button"
                          aria-pressed={active}
                          onClick={() => setCategory(key)}
                          className={`hit shrink-0 cursor-pointer border-b-2 bg-transparent px-3 text-sm font-medium leading-snug ${
                            active ? "border-foreground text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"
                          }`}
                        >
                          {label}
                        </button>
                      );
                    })}
                  </div>
                  {filteredIssues.length === 0 ? (
                    <p className="px-4 py-6 text-sm leading-snug text-muted-foreground">Không có mục trong nhóm này.</p>
                  ) : (
                    <ul className="divide-y divide-border">
                      {filteredIssues.map((issue) => {
                        const selected = selectedId === issue.id;
                        return (
                          <li key={issue.id}>
                            <button
                              type="button"
                              data-issue={issue.id}
                              aria-pressed={selected}
                              onClick={() => chooseIssue(issue.id)}
                              className={`flex w-full cursor-pointer gap-0 bg-transparent p-0 text-left text-foreground ${selected ? "spot-on" : ""}`}
                            >
                              <span
                                className={`w-1 shrink-0 ${issue.severity === "error" ? "bg-danger" : "bg-warning"}`}
                                aria-hidden
                              />
                              <span className="min-w-0 flex-1 px-3 py-1.5">
                                <span className="flex items-start gap-2">
                                  {issue.severity === "error" ? (
                                    <AlertCircle className="mt-1 h-4 w-4 shrink-0 text-danger" aria-hidden />
                                  ) : (
                                    <AlertTriangle className="mt-1 h-4 w-4 shrink-0 text-warning" aria-hidden />
                                  )}
                                  <span className="min-w-0">
                                    <span className="block text-pretty text-sm font-semibold leading-snug">
                                      <span className="sr-only">{issue.severity === "error" ? "Lỗi. " : "Cảnh báo. "}</span>
                                      {issue.title}
                                    </span>
                                    <span className="block text-pretty text-sm leading-snug text-muted-foreground">{issue.message}</span>
                                    <span className="mt-1 block text-sm leading-snug">{issue.location}</span>
                                  </span>
                                </span>
                                <span className="mt-3 grid gap-2 text-sm leading-snug sm:grid-cols-2">
                                  <span className="min-w-0">
                                    <span className="block text-muted-foreground">Hiện tại</span>
                                    <span className="block break-words font-medium text-danger">{issue.current_value}</span>
                                  </span>
                                  <span className="min-w-0">
                                    <span className="block text-muted-foreground">Chuẩn</span>
                                    <span className="block break-words font-medium text-success">{issue.expected_value}</span>
                                  </span>
                                </span>
                              </span>
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </>
              ) : null}
            </div>
          </div>
        </>
      ) : (
        <div className="mx-auto mt-6 grid w-full max-w-3xl gap-4">
          <h1 className="text-balance text-[1.75rem] font-semibold leading-snug lg:text-[2rem]">Kiểm tra thể thức</h1>
          {standardField}
          {fileField}
        </div>
      )}
    </main>
  );
}
