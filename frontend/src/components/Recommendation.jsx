import { fmtPrice } from "../api";
import ProductImage from "./ProductImage";

function Pick({ label, item, tone }) {
  if (!item) return null;
  return (
    <div className={"card pick " + tone}>
      <small>{label}</small>
      <ProductImage className="pickimg" item={item} />
      <div className="name">{item.title}</div>
      <div className="price">{fmtPrice(item.price)}</div>
      <small>
        <span className="plat">{item.platform}</span> · {item.rating}★ · score {item.score}
      </small>
      <small>🏬 {item.vendor_name} — {item.vendor_location}</small>
      <small>🚚 Delivery by <b>{item.delivery_date}</b></small>
      {item.url && (
        <a className="buy" href={item.url} target="_blank" rel="noopener noreferrer">Buy on {item.platform} ↗</a>
      )}
    </div>
  );
}

export default function Recommendation({ data }) {
  const { summary: s, recommendation: r, csv_url, understanding: u, llm_mode } = data;
  return (
    <>
      <div className="card hero">
        <h2>🏆 {s.headline}</h2>
        <p>{s.summary}</p>
        <div className="pc">
          <div className="pros"><b>Pros</b><ul>{s.pros.map((p) => <li key={p}>{p}</li>)}</ul></div>
          <div className="cons"><b>Cons</b><ul>{s.cons.map((p) => <li key={p}>{p}</li>)}</ul></div>
        </div>
        <div className="advice">💡 {s.buy_advice}</div>
        <div className="chips">
          {csv_url && <a className="ghost" href={csv_url}>⬇ Download CSV</a>}
          <span className="label">
            Understood as “{u.english_query}” · {u.language} · {u.category}
            {u.budget_max ? ` · budget ₹${u.budget_max}` : ""} · deliver to {data.delivery_location} · AI: {llm_mode}
          </span>
        </div>
      </div>
      <div className="picks mt">
        <Pick label="🥇 Best overall" tone="t-best" item={r.best_overall} />
        <Pick label="💎 Best value" tone="t-value" item={r.best_value} />
        <Pick label="💸 Cheapest" tone="t-cheap" item={r.cheapest} />
        <Pick label="⭐ Top rated" tone="t-rated" item={r.top_rated} />
      </div>
    </>
  );
}
