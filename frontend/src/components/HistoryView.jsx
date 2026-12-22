import { fmtPrice } from "../api";
import { CATEGORY_META } from "../platforms";

export default function HistoryView({ runs, onOpen, onRerun, onExport, onDelete }) {
  if (!runs.length) {
    return <div className="empty card"><h2>History</h2><p>Your past analyses will land here after the first search.</p></div>;
  }
  return (
    <div className="card">
      <h2>Personal History</h2>
      <div className="history-list">
        {runs.map((r) => (
          <article className="history-item" key={r.id}>
            <div>
              <b>{r.query}</b>
              <div className="chips tight">
                <span className="tag">{CATEGORY_META[r.category]?.icon} {r.category}</span>
                <span className="tag">{r.language}</span>
                <span className="label">{r.location}</span>
              </div>
              <div className="label">Best pick: {r.best_pick_title || "—"} {r.best_pick_price != null ? `· ${fmtPrice(r.best_pick_price)}` : ""} · {r.listings_count} listings</div>
            </div>
            <div className="row-actions">
              <button type="button" className="ghost slim" onClick={() => onOpen(r.id)}>Reopen</button>
              <button type="button" className="ghost slim" onClick={() => onRerun(r)}>Re-run</button>
              <button type="button" className="ghost slim" onClick={() => onExport(r.id)}>CSV</button>
              <button type="button" className="linkbtn" onClick={() => onDelete(r.id)}>Delete</button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
