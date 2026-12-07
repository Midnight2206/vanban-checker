"use client";

import { useState } from "react";
import {
  DocumentPreview,
  type SpotIssue,
  type WordPage,
  type WordSection,
} from "@/components/document-preview";
import type { DocPreview } from "@/lib/read-docx";

export interface CompareSheet {
  preview: DocPreview;
  issues: SpotIssue[];
  pages: WordPage[];
  sections: WordSection[];
}

function FixedSheet({ sheet }: { sheet: CompareSheet }) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  return (
    <DocumentPreview
      preview={sheet.preview}
      issues={sheet.issues}
      pages={sheet.pages}
      sections={sheet.sections}
      selectedIssueId={selectedId}
      onPickIssue={setSelectedId}
      controlsLabel="Trang đã sửa"
    />
  );
}

export type CompareMode = "original" | "fixed" | "both";

export function DocumentCompare({
  mode,
  original,
  fixed,
  pending,
  revision,
  selectedIssueId,
  onPickIssue,
}: {
  mode: CompareMode;
  original: CompareSheet;
  fixed: CompareSheet | null;
  pending: boolean;
  revision: number;
  selectedIssueId: string | null;
  onPickIssue: (id: string) => void;
}) {
  const showOriginal = mode !== "fixed";
  const sideBySide = mode === "both" && (pending || fixed != null);
  return (
    <div className={sideBySide ? "compare compare-open" : "compare"}>
      {showOriginal ? (
        <section className="compare-sheet" data-sheet="original" aria-label={sideBySide ? "Bản gốc" : undefined}>
          {sideBySide ? <h2 className="compare-label">Bản gốc</h2> : null}
          <div className="compare-frame">
            <DocumentPreview
              preview={original.preview}
              issues={original.issues}
              pages={original.pages}
              sections={original.sections}
              selectedIssueId={selectedIssueId}
              onPickIssue={onPickIssue}
              controlsLabel={sideBySide ? "Bản gốc" : undefined}
            />
          </div>
        </section>
      ) : null}
      {mode !== "original" && fixed ? (
        <section className="compare-sheet" data-sheet="fixed" aria-label="Sau chuẩn hóa">
          {sideBySide ? <h2 className="compare-label">Sau chuẩn hóa</h2> : null}
          <div className="compare-frame">
            <FixedSheet key={revision} sheet={fixed} />
          </div>
        </section>
      ) : null}
      {mode !== "original" && pending && !fixed ? (
        <section className="compare-sheet" data-sheet="fixed" aria-label="Sau chuẩn hóa">
          {sideBySide ? <h2 className="compare-label">Sau chuẩn hóa</h2> : null}
          <p className="text-sm leading-snug text-muted-foreground">Đang chuẩn hóa…</p>
        </section>
      ) : null}
    </div>
  );
}
