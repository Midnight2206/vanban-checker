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

export function DocumentCompare({
  original,
  fixed,
  pending,
  revision,
  selectedIssueId,
  onPickIssue,
}: {
  original: CompareSheet;
  fixed: CompareSheet | null;
  pending: boolean;
  revision: number;
  selectedIssueId: string | null;
  onPickIssue: (id: string) => void;
}) {
  const open = pending || fixed != null;
  return (
    <div className={open ? "compare compare-open" : "compare"}>
      <section className="compare-sheet" data-sheet="original" aria-label={open ? "Trang gốc" : undefined}>
        {open ? <h2 className="compare-label">Trang gốc</h2> : null}
        <div className="compare-frame">
          <DocumentPreview
            preview={original.preview}
            issues={original.issues}
            pages={original.pages}
            sections={original.sections}
            selectedIssueId={selectedIssueId}
            onPickIssue={onPickIssue}
            controlsLabel={open ? "Trang gốc" : undefined}
          />
        </div>
      </section>
      {fixed ? (
        <section className="compare-sheet" data-sheet="fixed" aria-label="Trang đã sửa">
          <h2 className="compare-label">Trang đã sửa</h2>
          <div className="compare-frame">
            <FixedSheet key={revision} sheet={fixed} />
          </div>
        </section>
      ) : null}
      {pending && !fixed ? (
        <section className="compare-sheet" data-sheet="fixed" aria-label="Trang đã sửa">
          <h2 className="compare-label">Trang đã sửa</h2>
          <p className="text-sm leading-snug text-muted-foreground">Đang xem…</p>
        </section>
      ) : null}
    </div>
  );
}
