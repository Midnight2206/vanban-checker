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
      <span id={labelId} className="text-sm font-medium text-foreground">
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
          className="relative h-8 w-14 cursor-pointer rounded-full bg-muted"
        >
          <span
            className={`absolute top-1 h-6 w-6 rounded-full bg-primary shadow-sm ${
              checked ? "left-7" : "left-1"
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
    <header className="sticky top-0 z-20 bg-header text-header-foreground">
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:absolute focus:left-10 focus:top-3 focus:z-30 focus:rounded-md focus:bg-card focus:px-3 focus:py-2 focus:text-foreground"
      >
        Bỏ qua phần đầu
      </a>
      <div className="flex items-center justify-between gap-4 py-3 pl-10 pr-8">
        <a href="#noi-dung" className="flex min-h-11 cursor-pointer flex-col items-start gap-1 rounded-md">
          <span className="flex items-center gap-3">
            <img
              src="/midnight_favicon_transparent_final.png"
              alt=""
              width={40}
              height={40}
              className="h-10 w-10"
            />
            <span className="text-base font-semibold leading-tight tracking-tight">Văn bản Checker</span>
          </span>
          <span className="text-sm leading-tight opacity-90">Chuẩn hoá thể thức văn bản hành chính</span>
        </a>

        <div className="relative" ref={rootRef}>
          <button
            type="button"
            aria-haspopup="dialog"
            aria-expanded={open}
            aria-controls={menuId}
            onClick={() => setOpen((value) => !value)}
            className="inline-flex h-11 cursor-pointer items-center gap-2 rounded-full border border-white/30 bg-white/15 px-4 text-sm font-medium text-header-foreground hover:bg-white/25"
          >
            <Palette className="h-4 w-4" aria-hidden />
            Màu
          </button>
          {open ? (
            <div
              id={menuId}
              role="dialog"
              aria-label="Chọn màu giao diện"
              className="absolute right-0 z-30 mt-2 w-80 rounded-2xl border border-border bg-card p-4 text-card-foreground shadow-lg"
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
                          className="inline-flex h-11 w-11 cursor-pointer items-center justify-center rounded-full"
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
