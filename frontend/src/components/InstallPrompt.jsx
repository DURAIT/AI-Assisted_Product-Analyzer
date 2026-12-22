import { useEffect, useState } from "react";
import { isNativeApp } from "../native";

const DISMISS_KEY = "rl_install_dismissed";

function isStandalone() {
  return window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
}

function isIosSafari() {
  const ua = window.navigator.userAgent || "";
  const iOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const webkit = /WebKit/.test(ua);
  const crios = /CriOS|FxiOS|EdgiOS/.test(ua);
  return iOS && webkit && !crios;
}

function isMobileViewport() {
  return window.matchMedia("(max-width: 900px)").matches;
}

function dismissed() {
  try { return localStorage.getItem(DISMISS_KEY) === "1"; } catch { return false; }
}

export default function InstallPrompt() {
  const [deferred, setDeferred] = useState(null);
  const [visible, setVisible] = useState(false);
  const [iosTip, setIosTip] = useState(false);

  useEffect(() => {
    if (isNativeApp() || isStandalone() || dismissed()) return undefined;

    const sync = () => {
      if (dismissed() || isStandalone() || isNativeApp()) {
        setVisible(false);
        return;
      }
      if (isIosSafari()) {
        setIosTip(true);
        setVisible(true);
        return;
      }
      setVisible(Boolean(deferred) || isMobileViewport());
    };

    const onPrompt = (event) => {
      event.preventDefault();
      setDeferred(event);
      setIosTip(false);
      setVisible(true);
    };
    const media = window.matchMedia("(max-width: 900px)");
    window.addEventListener("beforeinstallprompt", onPrompt);
    media.addEventListener?.("change", sync);
    window.addEventListener("resize", sync);
    sync();

    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      media.removeEventListener?.("change", sync);
      window.removeEventListener("resize", sync);
    };
  }, [deferred]);

  useEffect(() => {
    document.body.classList.toggle("has-install", visible);
    return () => document.body.classList.remove("has-install");
  }, [visible]);

  const dismiss = () => {
    setVisible(false);
    try { localStorage.setItem(DISMISS_KEY, "1"); } catch { /* ignore */ }
  };

  const install = async () => {
    if (!deferred) return;
    deferred.prompt();
    try { await deferred.userChoice; } catch { /* ignore */ }
    setDeferred(null);
    dismiss();
  };

  if (!visible) return null;

  return (
    <div className="install-banner" role="dialog" aria-label="Install ReviewLens">
      <div>
        <b>Install App</b>
        {iosTip ? (
          <p>On iPhone: tap <b>Share</b>, then <b>Add to Home Screen</b>.</p>
        ) : deferred ? (
          <p>Add ReviewLens to your home screen for a full-screen shopping app.</p>
        ) : (
          <p>Install ReviewLens from your browser menu for a full-screen app experience.</p>
        )}
      </div>
      <div className="install-actions">
        {deferred && <button type="button" className="primary slim" onClick={install}>Install</button>}
        <button type="button" className="ghost slim" onClick={dismiss}>Not now</button>
      </div>
    </div>
  );
}
