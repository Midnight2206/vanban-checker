export const THEME_STORAGE_KEY = "vanban-theme";

export const PALETTES = [
  { id: "cong-vu", name: "Công vụ", swatch: "#1E40AF" },
  { id: "quoc-phong", name: "Quốc phòng", swatch: "#166534" },
  { id: "son", name: "Sơn", swatch: "#334155" },
  { id: "an-tin", name: "Ấn tín", swatch: "#9F1239" },
  { id: "midnight", name: "Midnight", swatch: "#4C1D95" },
] as const;

export type PaletteId = (typeof PALETTES)[number]["id"];
export type ColorMode = "light" | "dark";
export type ContrastMode = "normal" | "high";

export interface ThemeChoice {
  mode: ColorMode;
  contrast: ContrastMode;
  palette: PaletteId;
}

export const DEFAULT_THEME: ThemeChoice = {
  mode: "light",
  contrast: "normal",
  palette: "cong-vu",
};

const PALETTE_IDS = new Set<string>(PALETTES.map((item) => item.id));

export function isThemeChoice(value: unknown): value is ThemeChoice {
  if (!value || typeof value !== "object") return false;
  const choice = value as ThemeChoice;
  return (
    (choice.mode === "light" || choice.mode === "dark") &&
    (choice.contrast === "normal" || choice.contrast === "high") &&
    PALETTE_IDS.has(choice.palette)
  );
}

export function readStoredTheme(): ThemeChoice {
  if (typeof window === "undefined") return DEFAULT_THEME;
  try {
    const raw = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (!raw) return DEFAULT_THEME;
    const parsed: unknown = JSON.parse(raw);
    return isThemeChoice(parsed) ? parsed : DEFAULT_THEME;
  } catch {
    return DEFAULT_THEME;
  }
}

export function applyTheme(choice: ThemeChoice) {
  const root = document.documentElement;
  root.dataset.mode = choice.mode;
  root.dataset.contrast = choice.contrast;
  root.dataset.palette = choice.palette;
  root.style.colorScheme = choice.mode;
  const themeColor = document.querySelector('meta[name="theme-color"]');
  if (themeColor) {
    const styles = getComputedStyle(root);
    themeColor.setAttribute("content", styles.getPropertyValue("--background").trim());
  }
}

export function storeTheme(choice: ThemeChoice) {
  window.localStorage.setItem(THEME_STORAGE_KEY, JSON.stringify(choice));
  applyTheme(choice);
}

export const themeBootScript = `(function(){try{var raw=localStorage.getItem("${THEME_STORAGE_KEY}");var t=raw?JSON.parse(raw):null;var mode=t&&(t.mode==="dark"||t.mode==="light")?t.mode:"light";var contrast=t&&t.contrast==="high"?"high":"normal";var allowed={${PALETTES.map((item) => `"${item.id}":1`).join(",")}};var palette=t&&allowed[t.palette]?t.palette:"cong-vu";var el=document.documentElement;el.dataset.mode=mode;el.dataset.contrast=contrast;el.dataset.palette=palette;el.style.colorScheme=mode;var bg=contrast==="high"?(mode==="dark"?"#000000":"#ffffff"):(mode==="dark"?"#101614":"#D5DEE3");var meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.setAttribute("content",bg);}catch(e){}})();`;
