"use client";

import { useEffect, useState } from "react";

const IDLE_OPTIONS = [
  { value: 0, label: "Không" },
  { value: 300, label: "5 phút" },
  { value: 600, label: "10 phút" },
  { value: 900, label: "15 phút" },
  { value: 1800, label: "30 phút" },
];

export function EditorSettingsDialog({
  autosave,
  autosaveSeconds,
  idleSeconds,
  onClose,
  onSave,
}: {
  autosave: boolean;
  autosaveSeconds: number;
  idleSeconds: number;
  onClose: () => void;
  onSave: (next: { autosave: boolean; autosaveSeconds: number; idleSeconds: number }) => Promise<void>;
}) {
  const [saveOn, setSaveOn] = useState(autosave);
  const [seconds, setSeconds] = useState(String(autosaveSeconds));
  const [idle, setIdle] = useState(idleSeconds);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const options = IDLE_OPTIONS.some((item) => item.value === idle)
    ? IDLE_OPTIONS
    : [...IDLE_OPTIONS, { value: idle, label: `${Math.round(idle / 60)} phút` }];

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function submit() {
    const parsed = Number(seconds);
    if (!Number.isInteger(parsed) || parsed < 15 || parsed > 300) {
      setError("Thời gian không hợp lệ.");
      return;
    }
    setPending(true);
    setError("");
    try {
      await onSave({ autosave: saveOn, autosaveSeconds: parsed, idleSeconds: idle });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không lưu được cài đặt.");
      setPending(false);
    }
  }

  return (
    <div className="modal-layer" role="presentation" onMouseDown={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="soan-thao-tieu-de"
        className="sheet w-[min(28rem,calc(100vw-2rem))] p-5"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <h2 id="soan-thao-tieu-de" className="text-base font-bold leading-snug">
          Soạn thảo
        </h2>
        <form
          className="editor-settings"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
        >
          <label>
            <input type="checkbox" checked={saveOn} onChange={(event) => setSaveOn(event.target.checked)} />
            Tự lưu
          </label>
          <label>
            Mỗi
            <input
              className="editor-num"
              type="number"
              min={15}
              max={300}
              step={1}
              inputMode="numeric"
              aria-label="Số giây mỗi lần tự lưu"
              value={seconds}
              disabled={!saveOn}
              onChange={(event) => setSeconds(event.target.value)}
            />
            giây
          </label>
          <label>
            Đóng khi không dùng
            <select
              className="select-field"
              aria-label="Đóng khi không dùng"
              value={idle}
              onChange={(event) => setIdle(Number(event.target.value))}
            >
              {options.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          {error ? (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          ) : null}
          <div className="flex justify-end gap-2">
            <button type="button" className="btn-secondary w-auto px-4" onClick={onClose}>
              Hủy
            </button>
            <button type="submit" className="btn-primary w-auto px-4" disabled={pending}>
              Lưu
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
