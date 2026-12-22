import { apiUrl } from "./native";

const TOKEN_KEY = "rl_token";

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) || ""; } catch { return ""; }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch { /* ignore */ }
}

async function request(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const res = await fetch(apiUrl(url), { ...options, headers });
  if (res.status === 401) {
    setToken("");
    const err = new Error("Please sign in again.");
    err.status = 401;
    throw err;
  }
  if (!res.ok) {
    let detail = `Server error (${res.status}).`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
      if (Array.isArray(detail)) detail = detail.map((d) => d.msg || d).join(" ");
    } catch { /* ignore */ }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  if (res.status === 204) return null;
  const type = res.headers.get("content-type") || "";
  if (type.includes("application/json")) return res.json();
  return res;
}

export const api = {
  health: () => request("/api/health"),
  signup: (body) => request("/api/auth/signup", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => request("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
  verify2fa: (body) => request("/api/auth/login/verify-2fa", { method: "POST", body: JSON.stringify(body) }),
  resend2fa: (body) => request("/api/auth/login/resend-2fa", { method: "POST", body: JSON.stringify(body) }),
  me: () => request("/api/auth/me"),
  updateProfile: (body) => request("/api/auth/profile", { method: "PATCH", body: JSON.stringify(body) }),
  security: () => request("/api/auth/security"),
  changePassword: (body) => request("/api/auth/password/change", { method: "POST", body: JSON.stringify(body) }),
  forgotPassword: (body) => request("/api/auth/password/forgot", { method: "POST", body: JSON.stringify(body) }),
  resetPassword: (body) => request("/api/auth/password/reset", { method: "POST", body: JSON.stringify(body) }),
  recoveryStart: (body) => request("/api/auth/recovery-email/start", { method: "POST", body: JSON.stringify(body) }),
  recoveryVerify: (body) => request("/api/auth/recovery-email/verify", { method: "POST", body: JSON.stringify(body) }),
  enable2fa: () => request("/api/auth/2fa/enable", { method: "POST" }),
  disable2fa: (body) => request("/api/auth/2fa/disable", { method: "POST", body: JSON.stringify(body) }),
  analyze: (body) => request("/api/analyze", { method: "POST", body: JSON.stringify(body) }),
  filters: (q) => request("/api/filters?q=" + encodeURIComponent(q)),
  history: () => request("/api/history"),
  historyDetail: (id) => request("/api/history/" + encodeURIComponent(id)),
  historyDelete: (id) => request("/api/history/" + encodeURIComponent(id), { method: "DELETE" }),
  shortlist: () => request("/api/shortlist"),
  addShortlist: (body) => request("/api/shortlist", { method: "POST", body: JSON.stringify(body) }),
  updateShortlist: (id, body) => request("/api/shortlist/" + id, { method: "PATCH", body: JSON.stringify(body) }),
  deleteShortlist: (id) => request("/api/shortlist/" + id, { method: "DELETE" }),
  exportCsv: async (runId) => {
    const res = await request("/api/export/" + encodeURIComponent(runId));
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `reviewlens-${runId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  },
};

export const fmtPrice = (n) => "₹" + Number(n || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 });
