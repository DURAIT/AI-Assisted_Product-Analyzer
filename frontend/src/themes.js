import { applyNativeChrome } from "./native";

export const THEMES = [
  { id: "aurora", label: "Aurora Indigo", swatch: ["#4f46e5", "#7c3aed", "#10b981"] },
  { id: "midnight", label: "Midnight Neon", swatch: ["#0b1220", "#22d3ee", "#a78bfa"] },
  { id: "sunset", label: "Warm Sunset", swatch: ["#c2410c", "#d97706", "#166534"] },
  { id: "emerald", label: "Emerald Breeze", swatch: ["#0f766e", "#14b8a6", "#059669"] },
];

export function applyTheme(id) {
  const theme = THEMES.some((t) => t.id === id) ? id : "aurora";
  document.documentElement.setAttribute("data-theme", theme);
  try { localStorage.setItem("rl_theme", theme); } catch { /* ignore */ }
  applyNativeChrome(theme);
  return theme;
}

export function loadStoredTheme() {
  try { return localStorage.getItem("rl_theme") || "aurora"; } catch { return "aurora"; }
}
