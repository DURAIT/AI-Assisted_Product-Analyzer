import { Capacitor } from "@capacitor/core";
import { App } from "@capacitor/app";
import { Browser } from "@capacitor/browser";
import { Haptics, ImpactStyle } from "@capacitor/haptics";
import { Share } from "@capacitor/share";
import { SplashScreen } from "@capacitor/splash-screen";
import { StatusBar, Style } from "@capacitor/status-bar";

export const NATIVE_API_BASE = "https://reviewlens.srv2067534.hstgr.cloud";

export const THEME_CHROME = {
  aurora: { statusBar: "#4f46e5", themeColor: "#4f46e5", style: Style.Dark },
  midnight: { statusBar: "#070b14", themeColor: "#0b1220", style: Style.Dark },
  sunset: { statusBar: "#c2410c", themeColor: "#c2410c", style: Style.Dark },
  emerald: { statusBar: "#0f766e", themeColor: "#0f766e", style: Style.Dark },
};

export function isNativeApp() {
  try {
    return Capacitor.isNativePlatform();
  } catch {
    return false;
  }
}

export function apiBaseUrl() {
  const env = String(import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/$/, "");
  if (env) return env;
  if (isNativeApp()) return NATIVE_API_BASE;
  return "";
}

export function apiUrl(path) {
  if (!path) return apiBaseUrl();
  if (/^https?:\/\//i.test(path)) return path;
  return `${apiBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;
}

export async function applyNativeChrome(themeId) {
  const chrome = THEME_CHROME[themeId] || THEME_CHROME.aurora;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", chrome.themeColor);
  const apple = document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]');
  if (apple) apple.setAttribute("content", "black-translucent");
  if (!isNativeApp()) return;
  try {
    await StatusBar.setStyle({ style: chrome.style });
    await StatusBar.setBackgroundColor({ color: chrome.statusBar });
    await StatusBar.setOverlaysWebView({ overlay: true });
  } catch {
    /* plugin unavailable */
  }
}

export async function tapHaptic() {
  if (!isNativeApp()) return;
  try {
    await Haptics.impact({ style: ImpactStyle.Light });
  } catch {
    /* ignore */
  }
}

export async function shareSummary(text, title = "ReviewLens") {
  if (isNativeApp()) {
    try {
      await Share.share({ title, text, dialogTitle: "Share summary" });
      return "shared";
    } catch {
      /* fall through to clipboard */
    }
  }
  try {
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}

export async function openExternal(url) {
  if (!url) return;
  if (isNativeApp()) {
    try {
      await Browser.open({ url, presentationStyle: "popover" });
      return;
    } catch {
      /* fall through */
    }
  }
  window.open(url, "_blank", "noopener,noreferrer");
}

export function onExternalClick(event, url) {
  if (!url) return;
  if (!isNativeApp()) return;
  event.preventDefault();
  openExternal(url);
}

export async function initNativeShell(getTheme) {
  document.documentElement.classList.toggle("native-app", isNativeApp());
  await applyNativeChrome(typeof getTheme === "function" ? getTheme() : getTheme);
  if (!isNativeApp()) return () => {};

  try {
    await SplashScreen.hide();
  } catch {
    /* ignore */
  }

  const handle = await App.addListener("backButton", ({ canGoBack }) => {
    const event = new CustomEvent("reviewlens:back", { cancelable: true });
    const consumed = !window.dispatchEvent(event);
    if (consumed) return;
    if (canGoBack) {
      window.history.back();
      return;
    }
    App.exitApp();
  });

  return () => {
    handle.remove();
  };
}
