import { useEffect, useState } from "react";
import { api } from "../api";

export default function SecurityView({ user, onUser }) {
  const [status, setStatus] = useState(null);
  const [name, setName] = useState(user?.name || "");
  const [location, setLocation] = useState(user?.default_location || "");
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [recovery, setRecovery] = useState("");
  const [otp, setOtp] = useState("");
  const [disablePw, setDisablePw] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const refresh = () => api.security().then(setStatus).catch((e) => setErr(e.message));
  useEffect(() => { refresh(); }, []);

  const wrap = async (fn) => {
    setErr(""); setMsg("");
    try { await fn(); } catch (e) { setErr(e.message); }
  };

  return (
    <div className="security-grid">
      <div className="card">
        <h2>Account &amp; Security</h2>
        <p className="muted">Signed in as {user?.email}</p>
        {status && (
          <div className="chips">
            <span className={"badge " + (status.two_factor_enabled ? "ok" : "warn")}>2FA {status.two_factor_enabled ? "on" : "off"}</span>
            <span className={"badge " + (status.recovery_email_verified ? "ok" : "warn")}>
              Recovery {status.recovery_email_verified ? "verified" : "not verified"}
            </span>
            <span className={"badge " + (status.smtp_configured ? "live" : "warn")}>
              SMTP {status.smtp_configured ? "configured" : "not configured"}
            </span>
          </div>
        )}
        {err && <div className="error">{err}</div>}
        {msg && <div className="notice">{msg}</div>}
      </div>

      <div className="card">
        <h3>Profile</h3>
        <label>Name<input value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Default delivery city<input value={location} onChange={(e) => setLocation(e.target.value)} /></label>
        <button type="button" className="primary" onClick={() => wrap(async () => {
          const u = await api.updateProfile({ name, default_location: location });
          onUser(u); setMsg("Profile saved.");
        })}>Save profile</button>
      </div>

      <div className="card">
        <h3>Change Password</h3>
        <label>Current password<input type="password" value={current} onChange={(e) => setCurrent(e.target.value)} /></label>
        <label>New password<input type="password" minLength={8} value={next} onChange={(e) => setNext(e.target.value)} /></label>
        <button type="button" className="primary" onClick={() => wrap(async () => {
          await api.changePassword({ current_password: current, new_password: next });
          setCurrent(""); setNext(""); setMsg("Password updated.");
        })}>Update password</button>
      </div>

      <div className="card">
        <h3>Recovery Gmail</h3>
        <label>Recovery email<input type="email" value={recovery} onChange={(e) => setRecovery(e.target.value)} placeholder="you@gmail.com" /></label>
        <button type="button" className="ghost" onClick={() => wrap(async () => {
          const r = await api.recoveryStart({ recovery_email: recovery });
          setMsg(r.message);
        })}>Send verification code</button>
        <label>6-digit code<input value={otp} onChange={(e) => setOtp(e.target.value)} maxLength={6} /></label>
        <button type="button" className="primary" onClick={() => wrap(async () => {
          await api.recoveryVerify({ code: otp });
          setMsg("Recovery email verified."); refresh();
        })}>Verify recovery email</button>
      </div>

      <div className="card">
        <h3>Gmail 2FA</h3>
        <p className="muted">A verified recovery Gmail is required. Sign-in then emails a 6-digit code.</p>
        {!status?.two_factor_enabled ? (
          <button type="button" className="primary" onClick={() => wrap(async () => {
            await api.enable2fa(); setMsg("Two-factor authentication enabled."); refresh();
          })}>Enable 2FA</button>
        ) : (
          <>
            <label>Current password<input type="password" value={disablePw} onChange={(e) => setDisablePw(e.target.value)} /></label>
            <button type="button" className="ghost" onClick={() => wrap(async () => {
              await api.disable2fa({ current_password: disablePw }); setMsg("Two-factor authentication disabled."); refresh();
            })}>Disable 2FA</button>
          </>
        )}
      </div>
    </div>
  );
}
