"use client";

import { createContext, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  DEFAULT_THEME,
  type ContrastMode,
  type ColorMode,
  type PaletteId,
  type ThemeChoice,
  applyTheme,
  readStoredTheme,
  storeTheme,
} from "@/theme/theme";

interface ThemeContextValue {
  theme: ThemeChoice;
  ready: boolean;
  setMode: (mode: ColorMode) => void;
  setContrast: (contrast: ContrastMode) => void;
  setPalette: (palette: PaletteId) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<ThemeChoice>(DEFAULT_THEME);
  const themeRef = useRef(theme);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const stored = readStoredTheme();
    themeRef.current = stored;
    applyTheme(stored);
    setTheme(stored);
    setReady(true);
  }, []);

  function update(partial: Partial<ThemeChoice>) {
    const next = { ...themeRef.current, ...partial };
    themeRef.current = next;
    storeTheme(next);
    setTheme(next);
  }

  const value = useMemo<ThemeContextValue>(
    () => ({
      theme,
      ready,
      setMode: (mode) => update({ mode }),
      setContrast: (contrast) => update({ contrast }),
      setPalette: (palette) => update({ palette }),
    }),
    [ready, theme],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const value = useContext(ThemeContext);
  if (!value) {
    throw new Error("useTheme must be used within ThemeProvider");
  }
  return value;
}
