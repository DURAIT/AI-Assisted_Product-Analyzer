async function request(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`Server error (${res.status}). Is the backend running on port 8000?`);
  return res.json();
}

export const analyze = (body) =>
  request("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const getFilters = (q) => request("/api/filters?q=" + encodeURIComponent(q));
export const getHealth = () => request("/api/health");
export const getHistory = () => request("/api/history");

export const fmtPrice = (n) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 0 });
