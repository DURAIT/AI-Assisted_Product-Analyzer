import { fmtPrice } from "../api";
import { platformLabel } from "../platforms";
import { onExternalClick } from "../native";
import ProductImage from "./ProductImage";

function Actions({ item, saved, pinned, onSave, onPin }) {
  return (
    <div className="row-actions">
      <button type="button" className={"iconbtn" + (saved ? " on" : "")} onClick={() => onSave(item)} title="Save to shortlist">
        {saved ? "Saved" : "Shortlist"}
      </button>
      <button type="button" className={"iconbtn" + (pinned ? " on" : "")} onClick={() => onPin(item)} title="Pin to compare">
        {pinned ? "Pinned" : "Compare"}
      </button>
      {item.url && <a className="buy" href={item.url} target="_blank" rel="noopener noreferrer" onClick={(e) => onExternalClick(e, item.url)}>Buy ↗</a>}
    </div>
  );
}

export default function ResultsList({ listings, savedKeys, pinnedKeys, onSave, onPin }) {
  const keyOf = (l) => `${l.platform}|${l.title}|${l.price}`;
  return (
    <div className="card mt results">
      <h3>Comparison — price, rating, delivery, value</h3>
      <div className="tablewrap desktop-only">
        <table>
          <thead>
            <tr>
              <th>#</th><th></th><th>Item</th><th>Platform</th><th>Price</th><th>Rating</th>
              <th>Delivery</th><th>Score</th><th></th>
            </tr>
          </thead>
          <tbody>
            {listings.map((l) => (
              <tr key={keyOf(l)} className={l.rank === 1 ? "best" : ""}>
                <td>{l.rank}</td>
                <td><ProductImage className="thumb" item={l} /></td>
                <td>
                  {l.title}
                  {l.rank === 1 && <span className="pill">Best Pick</span>}
                  <div className="label">{l.vendor_name} · {l.vendor_location}</div>
                </td>
                <td>
                  <span className="plat">{platformLabel(l.platform)}</span>
                  <span className={"src-badge " + l.source}>{l.source === "live" ? "Live Data" : "Sample Estimate"}</span>
                </td>
                <td><b>{fmtPrice(l.price)}</b></td>
                <td>{l.rating}★ <span className="label">({Number(l.review_count || 0).toLocaleString("en-IN")})</span></td>
                <td>
                  <b>{l.delivery_date || "—"}</b>
                  <div className="label">{l.delivery_eta}</div>
                </td>
                <td>
                  <b>{l.score}</b>
                  <div className="scorebar"><i style={{ width: `${l.score}%` }} /></div>
                </td>
                <td><Actions item={l} saved={savedKeys.has(keyOf(l))} pinned={pinnedKeys.has(keyOf(l))} onSave={onSave} onPin={onPin} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mobile-cards">
        {listings.map((l) => (
          <article key={keyOf(l)} className={"product-card" + (l.rank === 1 ? " best" : "")}>
            <div className="pcard-top">
              <ProductImage className="thumb lg" item={l} />
              <div>
                <div className="pcard-rank">#{l.rank} {l.rank === 1 && <span className="pill">Best Pick</span>}</div>
                <h4>{l.title}</h4>
                <div className="label">{platformLabel(l.platform)} · {l.rating}★</div>
              </div>
            </div>
            <div className="pcard-meta">
              <b>{fmtPrice(l.price)}</b>
              <span>Score {l.score}</span>
              <span className={"src-badge " + l.source}>{l.source === "live" ? "Live Data" : "Sample Estimate"}</span>
            </div>
            <div className="label">🚚 {l.delivery_date} · {l.vendor_name}</div>
            <Actions item={l} saved={savedKeys.has(keyOf(l))} pinned={pinnedKeys.has(keyOf(l))} onSave={onSave} onPin={onPin} />
          </article>
        ))}
      </div>
    </div>
  );
}
