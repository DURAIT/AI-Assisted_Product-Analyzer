import { useEffect, useState } from "react";
import { api, setToken } from "../api";

export default function AuthScreen({ onAuthed }) {
  const [mode, setMode] = useState("login"); // login | signup | forgot | reset | twofa
  const [email, setEmail] = useState("demo@reviewlens.app");
  const [password, setPassword] = useState("ReviewLens123");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [challenge, setChallenge] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const onBack = (event) => {
      if (mode !== "login") {
        event.preventDefault();
        event.stopImmediatePropagation();
        setMode("login");
        setError("");
        setInfo("");
      }
    };
    window.addEventListener("reviewlens:back", onBack);
    return () => window.removeEventListener("reviewlens:back", onBack);
  }, [mode]);

  const finish = (data) => {
    setToken(data.access_token);
    onAuthed(data.user);
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(""); setInfo("");
    try {
      if (mode === "signup") {
        finish(await api.signup({ email, password, name }));
      } else if (mode === "login") {
        const data = await api.login({ email, password });
        if (data.requires_2fa) {
          setChallenge(data.challenge_token);
          setMode("twofa");
          setInfo(data.message || "Enter the 6-digit code sent to your recovery Gmail.");
        } else finish(data);
      } else if (mode === "twofa") {
        finish(await api.verify2fa({ challenge_token: challenge, code }));
      } else if (mode === "forgot") {
        const data = await api.forgotPassword({ email });
        setInfo(data.message || "If that account exists, a reset code was sent.");
        setMode("reset");
      } else if (mode === "reset") {
        await api.resetPassword({ email, code, new_password: newPassword });
        setInfo("Password reset. Sign in with your new password.");
        setMode("login");
        setPassword("");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const resend = async () => {
    setBusy(true); setError("");
    try {
      const data = await api.resend2fa({ challenge_token: challenge });
      setInfo(data.message || "A new code was sent.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-hero">
        <div className="logo">Review<span>Lens</span></div>
        <h1>Shop smarter in English, தமிழ், or Tanglish.</h1>
        <p>Compare live and sample listings across Amazon, Flipkart, Myntra, PharmEasy, Swiggy and more — then save the pick that actually fits your budget.</p>
        <ul>
          <li>Product-aware filters and a Deal Score verdict</li>
          <li>Head-to-head compare, shortlist, and personal history</li>
          <li>Gmail 2FA, recovery email, and four curated themes</li>
        </ul>
      </div>
      <form className="auth-card" onSubmit={submit}>
        <h2>{mode === "signup" ? "Create your account" : mode === "forgot" || mode === "reset" ? "Reset password" : mode === "twofa" ? "Two-factor check" : "Welcome back"}</h2>
        <p className="muted">{mode === "login" ? "Sign in to your ReviewLens workspace." : "Secure access with hashed passwords and optional Gmail 2FA."}</p>

        {mode === "signup" && (
          <label>Name<input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" /></label>
        )}
        {mode !== "twofa" && (
          <label>Email<input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@email.com" /></label>
        )}
        {(mode === "login" || mode === "signup") && (
          <label>Password<input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 8 characters" /></label>
        )}
        {(mode === "twofa" || mode === "reset") && (
          <label>6-digit code<input inputMode="numeric" required maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} placeholder="123456" /></label>
        )}
        {mode === "reset" && (
          <label>New password<input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} /></label>
        )}

        {error && <div className="error">{error}</div>}
        {info && <div className="notice">{info}</div>}

        <button className="primary wide" disabled={busy}>{busy ? "Please wait…" : mode === "signup" ? "Create account" : mode === "forgot" ? "Send reset code" : mode === "reset" ? "Reset password" : mode === "twofa" ? "Verify and sign in" : "Sign in"}</button>

        {mode === "login" && (
          <div className="auth-links">
            <button type="button" className="linkbtn" onClick={() => { setMode("forgot"); setError(""); setInfo(""); }}>Forgot Password</button>
            <button type="button" className="linkbtn" onClick={() => { setMode("signup"); setError(""); }}>Create an account</button>
          </div>
        )}
        {mode === "signup" && (
          <div className="auth-links">
            <button type="button" className="linkbtn" onClick={() => setMode("login")}>Already have an account? Sign in</button>
          </div>
        )}
        {(mode === "forgot" || mode === "reset") && (
          <div className="auth-links">
            <button type="button" className="linkbtn" onClick={() => setMode("login")}>Back to sign in</button>
          </div>
        )}
        {mode === "twofa" && (
          <div className="auth-links">
            <button type="button" className="linkbtn" onClick={resend} disabled={busy}>Resend code</button>
            <button type="button" className="linkbtn" onClick={() => setMode("login")}>Cancel</button>
          </div>
        )}
        <p className="demo-hint">Demo: demo@reviewlens.app / ReviewLens123</p>
      </form>
    </div>
  );
}
