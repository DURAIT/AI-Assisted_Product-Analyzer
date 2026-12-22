import { useState } from "react";
import { api, fmtPrice } from "../api";
import { dealMetrics } from "../scoring";
import { shareSummary } from "../native";

export default function VerdictCard({ data, listings, best, onExport }) {
  const { summary: s, understanding: u, llm_mode } = data;
  const { dealScore, savings } = dealMetrics(listings, best);
  const who = data.who_should_buy || s?.buy_advice || "";
  const [shareState, setShareState] = useState("");

  const copyWhatsApp = async () => {
    const text = [
      `ReviewLens pick: ${best?.title || s?.headline}`,
      best ? `${fmtPrice(best.price)} on ${best.platform} · ${best.rating}★ · Deal Score ${dealScore}/100` : "",
      savings ? `Save up to ${fmtPrice(savings)} vs highest listing` : "",
      s?.summary || "",
      who,
      `Query: ${u.original_query} (${u.language}, ${u.category}) · Deliver to ${data.delivery_location}`,
    ].filter(Boolean).join("\n");
    const result = await shareSummary(text);
    setShareState(result === "copied" ? "Copied" : result === "shared" ? "Shared" : "");
    if (result === "copied" || result === "shared") setTimeout(() => setShareState(""), 1800);
  };

  return (
    <div className="card hero verdict">
      <div className="verdict-top">
        <div>
          <div className="eyebrow">Decision verdict</div>
          <h2>{s?.headline}</h2>
          <p>{s?.summary}</p>
        </div>
        <div className="deal-score">
          <small>Deal Score</small>
          <b>{dealScore}</b>
          <span>/ 100</span>
        </div>
      </div>
      <div className="verdict-pills">
        {savings > 0 && <span className="save-pill">Save up to {fmtPrice(savings)} vs highest listing</span>}
        {best && <span className={"src-badge " + best.source}>{best.source === "live" ? "Live Data" : "Sample Estimate"}</span>}
      </div>
      {who && <div className="who-buy"><b>Who Should Buy This</b><p>{who}</p></div>}
      <div className="pc">
        <div className="pros"><b>Pros</b><ul>{(s?.pros || []).map((p) => <li key={p}>{p}</li>)}</ul></div>
        <div className="cons"><b>Cons</b><ul>{(s?.cons || []).map((p) => <li key={p}>{p}</li>)}</ul></div>
      </div>
      <div className="chips">
        <button type="button" className="ghost" onClick={copyWhatsApp}>{shareState || "Share / Copy Summary"}</button>
        {data.run_id && <button type="button" className="ghost" onClick={() => onExport?.(data.run_id)}>Download CSV</button>}
        <span className="label">
          Understood as “{u.english_query}” · {u.language} · {u.category}
          {u.budget_max ? ` · budget ₹${u.budget_max}` : ""} · deliver to {data.delivery_location} · AI: {llm_mode}
        </span>
      </div>
    </div>
  );
}
