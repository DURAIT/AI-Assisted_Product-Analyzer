import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { applyTheme, loadStoredTheme } from "./themes";
import { initNativeShell, isNativeApp } from "./native";
import "./styles.css";

applyTheme(loadStoredTheme());
initNativeShell(loadStoredTheme);

if ("serviceWorker" in navigator && !isNativeApp()) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}

createRoot(document.getElementById("root")).render(<App />);
