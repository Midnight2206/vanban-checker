"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Circle, Contrast, FileSearch, Moon, Palette, Sun } from "lucide-react";
import { useTheme } from "@/components/theme-provider";
import { PALETTES, type PaletteId } from "@/theme/theme";

const NAV = [
  {
    id: "ra-soat",
    label: "Rà soát thể thức",
    description: "Nạp tệp, xem lỗi, sửa và tải về.",
  },
] as const;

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

function ThemeMenu() {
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
    <div className="relative" ref={rootRef}>
      <button
        type="button"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
        className="hit inline-flex w-full items-center justify-center gap-2 border border-border bg-card px-3 text-sm font-medium text-foreground hover:bg-muted"
      >
        <Palette className="h-4 w-4" aria-hidden />
        Màu
      </button>
      {open ? (
        <div
          id={menuId}
          role="dialog"
          aria-label="Chọn màu giao diện"
          className="theme-pop sheet z-30 w-[min(18.5rem,calc(100vw-2rem))] p-4 shadow-lg"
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
  );
}

export function AppSidebar() {
  return (
    <aside className="side-nav" aria-label="Chức năng">
      <div className="brand">
        <img src="/midnight_favicon_transparent_final.png" alt="" width={40} height={40} className="h-10 w-10 shrink-0" />
        <div className="min-w-0">
          <p className="truncate text-[17px] font-bold leading-tight">Văn bản Checker</p>
          <p className="truncate text-xs leading-snug text-muted-foreground">Thể thức hành chính</p>
        </div>
      </div>
      <nav className="grid gap-1">
        {NAV.map((item) => (
          <button key={item.id} type="button" className="nav-item" aria-current="page">
            <FileSearch className="h-5 w-5" aria-hidden />
            <span className="min-w-0">
              <span className="block text-sm font-medium leading-snug">{item.label}</span>
              <span className="nav-desc">{item.description}</span>
            </span>
          </button>
        ))}
      </nav>
      <div className="side-foot">
        <ThemeMenu />
      </div>
    </aside>
  );
}
