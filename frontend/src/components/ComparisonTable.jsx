import { fmtPrice } from "../api";
import ProductImage from "./ProductImage";

export default function ComparisonTable({ listings }) {
  return (
    <div className="card mt">
      <h3>📊 Comparison — price, rating, popularity, availability</h3>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              <th>#</th><th>Image</th><th>Item</th><th>Platform</th><th>Price</th><th>Rating</th><th>Reviews</th>
              <th>Vendor &amp; location</th><th>Stock</th><th>Delivery by</th><th>Key specs</th><th>Score</th><th>Buy</th>
            </tr>
          </thead>
          <tbody>
            {listings.map((l) => (
              <tr key={l.platform + l.title + l.price} className={l.rank === 1 ? "best" : ""}>
                <td>{l.rank}</td>
                <td>
                  <ProductImage className="thumb" item={l} />
                </td>
                <td>
                  {l.title}
                  {l.tag && <span className="pill">{l.tag}</span>}
                </td>
                <td>
                  <span className="plat">{l.platform}</span>
                  <span className={"src " + l.source}>{l.source}</span>
                </td>
                <td><b>{fmtPrice(l.price)}</b></td>
                <td>{l.rating}★</td>
                <td>{l.review_count.toLocaleString("en-IN")}</td>
                <td>
                  <b>{l.vendor_name || "—"}</b>
                  <div className="label">📍 {l.vendor_location}</div>
                </td>
                <td className={l.in_stock ? "ok" : "no"}>{l.in_stock ? "In stock" : "Out"}</td>
                <td>
                  <b>{l.delivery_date || "—"}</b>
                  <div className="label">{l.delivery_eta}</div>
                </td>
                <td style={{ fontSize: 12, color: "var(--muted)" }}>
                  {Object.entries(l.specs).slice(0, 3).map(([k, v]) => `${k}: ${v}`).join(" · ")}
                </td>
                <td>
                  <b>{l.score}</b>
                  <div className="scorebar"><i style={{ width: `${l.score}%` }} /></div>
                </td>
                <td>
                  {l.url && (
                    <a className="buy" href={l.url} target="_blank" rel="noopener noreferrer">
                      Buy on {l.platform} ↗
                    </a>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
