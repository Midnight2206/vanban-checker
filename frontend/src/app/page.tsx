"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Download, FileText, Sparkles, Upload } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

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
  category: "page_layout" | "typography" | "paragraph" | "administrative";
  severity: "error" | "warning";
  title: string;
  message: string;
  location: string;
  current_value: string;
  expected_value: string;
  reference: string;
  auto_fixable: boolean;
}

interface AnalysisResult {
  filename: string;
  standard_id: string;
  standard_name: string;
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

const CATEGORY_LABELS: Record<string, string> = {
  all: "Tất cả",
  page_layout: "Trang & lề",
  typography: "Phông & cỡ chữ",
  paragraph: "Đoạn văn",
  administrative: "Thể thức hành chính",
};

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
    setAnalyzing(true);
    setErrorMsg("");
    setResult(null);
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

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <header className="mb-8 flex flex-col gap-2">
        <div className="inline-flex w-fit items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
          <Sparkles className="h-3.5 w-3.5" />
          Chuẩn hoá thể thức văn bản hành chính
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          Kiểm tra &amp; Tự động sửa lỗi văn bản (.docx)
        </h1>
        <p className="text-sm text-slate-600">
          Tải lên file Word để rà soát lề trang, phông chữ, cỡ chữ, căn lề, ngày tháng và tự động chuẩn hoá theo thông tư.
        </p>
      </header>

      <section className="mb-6 grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <label htmlFor="standard-select" className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Bộ quy chuẩn áp dụng
          </label>
          <select
            id="standard-select"
            value={standardId}
            onChange={(e) => {
              const next = e.target.value;
              setStandardId(next);
              if (file) void runAnalyze(file, next);
            }}
            className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          >
            {standards.map((s) => (
              <option key={s.id} value={s.id}>
                {s.short_name} — {s.name}
              </option>
            ))}
          </select>
          <p className="text-xs text-slate-500">
            {standards.find((s) => s.id === standardId)?.description}
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Tệp văn bản (.docx)
          </span>
          <label className="flex cursor-pointer items-center justify-center gap-3 rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-4 text-sm font-medium text-slate-700 transition hover:border-blue-500 hover:bg-blue-50/40">
            <Upload className="h-5 w-5 text-blue-600" />
            <span className="truncate">
              {file ? file.name : "Chọn hoặc kéo thả file .docx vào đây"}
            </span>
            <input
              type="file"
              accept=".docx"
              className="hidden"
              onChange={(e) => {
                const picked = e.target.files?.[0];
                if (!picked) return;
                setFile(picked);
                void runAnalyze(picked, standardId);
              }}
            />
          </label>
        </div>
      </section>

      {errorMsg ? (
        <div className="mb-6 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      ) : null}

      {analyzing ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          Đang phân tích văn bản…
        </div>
      ) : null}

      {result ? (
        <section className="space-y-5">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs text-slate-500">Tổng phát hiện</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{result.summary.total_issues}</p>
            </div>
            <div className="rounded-xl border border-red-200 bg-red-50/60 p-4">
              <p className="text-xs text-red-600">Lỗi thể thức</p>
              <p className="mt-1 text-2xl font-bold text-red-700">{result.summary.errors}</p>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4">
              <p className="text-xs text-amber-700">Cảnh báo</p>
              <p className="mt-1 text-2xl font-bold text-amber-800">{result.summary.warnings}</p>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
              <p className="text-xs text-emerald-700">Tự sửa được</p>
              <p className="mt-1 text-2xl font-bold text-emerald-800">{result.summary.auto_fixable}</p>
            </div>
          </div>

          {result.summary.total_issues === 0 ? (
            <div className="flex flex-col items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-8 text-center">
              <CheckCircle2 className="h-10 w-10 text-emerald-600" />
              <h2 className="text-lg font-semibold text-emerald-900">Văn bản đạt chuẩn!</h2>
              <p className="text-sm text-emerald-700">
                Không phát hiện lỗi thể thức theo {result.standard_name}.
              </p>
            </div>
          ) : (
            <>
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold text-slate-900">Chọn nhóm lỗi để tự động sửa</h2>
                    <p className="text-xs text-slate-500">
                      Hệ thống giữ nguyên nội dung, bảng biểu và xuất ra file .docx mới.
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={fixing || selectedRules.size === 0}
                    onClick={() => void handleFixAndDownload()}
                    className="inline-flex h-10 items-center gap-2 rounded-lg bg-blue-600 px-4 text-sm font-medium text-white transition hover:bg-blue-700 disabled:opacity-50"
                  >
                    <Download className="h-4 w-4" />
                    {fixing ? "Đang chuẩn hoá…" : `Tự động sửa (${selectedRules.size} nhóm) & Tải .docx`}
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {uniqueFixableRules.map(([ruleId, title]) => {
                    const active = selectedRules.has(ruleId);
                    return (
                      <label
                        key={ruleId}
                        className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                          active
                            ? "border-blue-600 bg-blue-50 text-blue-800"
                            : "border-slate-200 bg-white text-slate-600"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={active}
                          onChange={() => toggleRule(ruleId)}
                          className="h-3.5 w-3.5 accent-blue-600"
                        />
                        {title}
                      </label>
                    );
                  })}
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                {Object.entries(CATEGORY_LABELS).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setCategory(key)}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                      category === key
                        ? "bg-slate-900 text-white"
                        : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="space-y-2.5">
                {filteredIssues.map((issue) => (
                  <article
                    key={issue.id}
                    className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex items-start gap-2.5">
                        {issue.severity === "error" ? (
                          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
                        ) : (
                          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                        )}
                        <div>
                          <h3 className="text-sm font-semibold text-slate-900">{issue.title}</h3>
                          <p className="mt-0.5 text-xs text-slate-600">{issue.message}</p>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        <FileText className="h-3 w-3" />
                        {issue.location}
                      </span>
                    </div>
                    <div className="mt-3 grid gap-2 rounded-lg bg-slate-50 p-2.5 text-xs sm:grid-cols-2">
                      <div>
                        <span className="text-slate-500">Hiện tại: </span>
                        <span className="font-medium text-red-700">{issue.current_value}</span>
                      </div>
                      <div>
                        <span className="text-slate-500">Chuẩn: </span>
                        <span className="font-medium text-emerald-700">{issue.expected_value}</span>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </>
          )}
        </section>
      ) : null}
    </main>
  );
}
