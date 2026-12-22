import { fmtPrice } from "../api";
import { platformLabel } from "../platforms";
import ProductImage from "./ProductImage";

function winner(items, key, dir = "max") {
  if (!items.length) return null;
  return items.reduce((best, cur) => {
    const a = Number(cur[key]) || 0;
    const b = Number(best[key]) || 0;
    return dir === "min" ? (a < b ? cur : best) : (a > b ? cur : best);
  });
}

export default function CompareView({ items, onRemove, onClear }) {
  if (!items.length) {
    return (
      <div className="empty card">
        <h2>Head-to-Head Compare</h2>
        <p>Pin 2–4 products from Analyze or Shortlist. They stay in the Compare Tray until you open this matrix.</p>
      </div>
    );
  }
  const priceW = winner(items, "price", "min");
  const ratingW = winner(items, "rating");
  const deliveryW = winner(items, "delivery_minutes", "min");
  const scoreW = winner(items, "score");
  const sentW = winner(items, "sentiment");
  const rows = [
    ["Price", (i) => fmtPrice(i.price), priceW],
    ["Rating", (i) => `${i.rating}★`, ratingW],
    ["Delivery", (i) => i.delivery_date || i.delivery_eta || "—", deliveryW],
    ["Value Score", (i) => i.score ?? "—", scoreW],
    ["Sentiment", (i) => `${Math.round((i.sentiment || 0) * 100)}%`, sentW],
    ["Platform", (i) => platformLabel(i.platform), null],
    ["Source", (i) => (i.source === "live" ? "Live Data" : "Sample Estimate"), null],
  ];
  return (
    <div className="card">
      <div className="section-head">
        <h2>VS Mode</h2>
        <button type="button" className="ghost" onClick={onClear}>Clear tray</button>
      </div>
      {items.length < 2 && <div className="notice">Pin at least one more product to compare.</div>}
      <div className="compare-grid" style={{ gridTemplateColumns: `140px repeat(${items.length}, minmax(0, 1fr))` }}>
        <div />
        {items.map((item) => (
          <div className="compare-head" key={item._key}>
            <ProductImage className="thumb lg" item={item} />
            <b>{item.title}</b>
            <button type="button" className="linkbtn" onClick={() => onRemove(item._key)}>Remove</button>
          </div>
        ))}
        {rows.map(([label, render, win]) => (
          <div className="compare-row" key={label} style={{ display: "contents" }}>
            <div className="compare-label">{label}</div>
            {items.map((item) => (
              <div key={item._key + label} className={"compare-cell" + (win && win._key === item._key ? " win" : "")}>
                {render(item)}
                {win && win._key === item._key && items.length > 1 && <span className="pill">Winner</span>}
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
