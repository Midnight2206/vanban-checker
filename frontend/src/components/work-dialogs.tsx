"use client";

import { useEffect, useRef } from "react";
import { Loader2 } from "lucide-react";

export function ProgressDialog({ title, detail }: { title: string; detail: string }) {
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    headingRef.current?.focus();
  }, [title]);

  return (
    <div className="busy-layer" role="alertdialog" aria-modal="true" aria-labelledby="tien-do-tieu-de" aria-busy="true">
      <div className="busy-card sheet">
        <div className="flex items-center gap-2">
          <Loader2 className="h-5 w-5 shrink-0 animate-spin text-primary" aria-hidden />
          <h2 id="tien-do-tieu-de" ref={headingRef} tabIndex={-1} className="text-base font-bold leading-snug outline-none">
            {title}
          </h2>
        </div>
        <div className="busy-bar mt-4" aria-hidden />
        <p className="mt-3 truncate text-sm text-muted-foreground">{detail}</p>
      </div>
    </div>
  );
}

export function PasteDialog({
  text,
  onText,
  onClose,
  onConfirm,
}: {
  text: string;
  onText: (value: string) => void;
  onClose: () => void;
  onConfirm: () => void;
}) {
  const areaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    areaRef.current?.focus();
  }, []);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-layer" role="presentation" onMouseDown={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="dan-tieu-de"
        className="sheet w-[min(36rem,calc(100vw-2rem))] p-5"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <h2 id="dan-tieu-de" className="text-base font-bold leading-snug">
          Dán nội dung
        </h2>
        <textarea
          ref={areaRef}
          value={text}
          onChange={(event) => onText(event.target.value)}
          className="paste-area mt-3"
          aria-label="Nội dung văn bản"
        />
        <div className="mt-3 flex justify-end gap-2">
          <button type="button" className="btn-secondary w-auto px-4" onClick={onClose}>
            Hủy
          </button>
          <button type="button" className="btn-primary w-auto px-4" disabled={!text.trim()} onClick={onConfirm}>
            Kiểm tra
          </button>
        </div>
      </div>
    </div>
  );
}
