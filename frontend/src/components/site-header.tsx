"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Circle, Contrast, Moon, Palette, Sun } from "lucide-react";
import { PALETTES, type PaletteId } from "@/theme/theme";
import { useTheme } from "@/components/theme-provider";

function ThemeSwitch({
  checked,
  label,
  onChange,
  leftIcon,
  rightIcon,
}: {
  checked: boolean;
  label: string;
  onChange: (next: boolean) => void;
  leftIcon: React.ReactNode;
  rightIcon: React.ReactNode;
}) {
  const labelId = useId();
  return (
    <div className="flex items-center justify-between gap-3">
      <span id={labelId} className="text-sm font-medium leading-snug text-foreground">
        {label}
      </span>
      <div className="flex items-center gap-2">
        <span className={checked ? "text-muted-foreground" : "text-foreground"} aria-hidden>
          {leftIcon}
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={checked}
          aria-labelledby={labelId}
          onClick={() => onChange(!checked)}
          className="hit relative w-16 cursor-pointer rounded-full bg-muted"
        >
          <span
            className={`absolute left-1 top-1 h-9 w-9 rounded-full bg-primary shadow-sm transition-transform duration-150 ${
              checked ? "translate-x-5" : "translate-x-0"
            }`}
          />
        </button>
        <span className={checked ? "text-foreground" : "text-muted-foreground"} aria-hidden>
          {rightIcon}
        </span>
      </div>
    </div>
  );
}

export function SiteHeader() {
  const { theme, setMode, setContrast, setPalette } = useTheme();
  const [open, setOpen] = useState(false);
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const dark = theme.mode === "dark";
  const high = theme.contrast === "high";

  useEffect(() => {
    if (!open) return;
    function onPointerDown(event: PointerEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <header className="sticky top-0 z-20 border-b border-border bg-background">
      <div className="h-1 bg-header" aria-hidden />
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-40 focus:bg-card focus:px-3 focus:py-2 focus:text-foreground"
      >
        Bỏ qua phần đầu
      </a>
      <div className="bar-safe flex items-center justify-between gap-3 py-2">
        <a href="#noi-dung" className="flex min-h-11 min-w-0 cursor-pointer items-center gap-2.5">
          <img
            src="/midnight_favicon_transparent_final.png"
            alt=""
            width={32}
            height={32}
            className="h-8 w-8 shrink-0"
          />
          <span className="truncate text-base font-semibold leading-snug">Văn bản Checker</span>
        </a>

        <div className="relative" ref={rootRef}>
          <button
            type="button"
            aria-haspopup="dialog"
            aria-expanded={open}
            aria-controls={menuId}
            onClick={() => setOpen((value) => !value)}
            className="hit inline-flex items-center gap-2 border border-border bg-card px-3 text-sm font-medium text-foreground transition-colors duration-150 hover:bg-muted"
          >
            <Palette className="h-4 w-4" aria-hidden />
            Màu
          </button>
          {open ? (
            <div
              id={menuId}
              role="dialog"
              aria-label="Chọn màu giao diện"
              className="sheet absolute right-0 z-30 mt-2 w-[min(18.5rem,calc(100vw-2rem))] p-4 shadow-lg"
            >
              <div className="flex flex-col gap-4">
                <ThemeSwitch
                  checked={dark}
                  label="Sáng / tối"
                  onChange={(next) => setMode(next ? "dark" : "light")}
                  leftIcon={<Sun className="h-4 w-4" />}
                  rightIcon={<Moon className="h-4 w-4" />}
                />
                <ThemeSwitch
                  checked={high}
                  label="Tương phản"
                  onChange={(next) => setContrast(next ? "high" : "normal")}
                  leftIcon={<Circle className="h-4 w-4" />}
                  rightIcon={<Contrast className="h-4 w-4" />}
                />
                <div>
                  <p className="mb-2 text-sm font-medium text-foreground">Bộ màu</p>
                  <div className="flex items-center justify-between gap-1">
                    {PALETTES.map((palette) => {
                      const selected = theme.palette === palette.id;
                      return (
                        <button
                          key={palette.id}
                          type="button"
                          aria-pressed={selected}
                          aria-label={palette.name}
                          onClick={() => setPalette(palette.id as PaletteId)}
                          className="inline-flex h-11 w-11 cursor-pointer items-center justify-center"
                        >
                          <span
                            className={`h-7 w-7 rounded-full ${
                              selected ? "ring-2 ring-foreground ring-offset-2 ring-offset-card" : ""
                            }`}
                            style={{ backgroundColor: palette.swatch }}
                          />
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
}
