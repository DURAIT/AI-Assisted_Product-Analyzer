import { useState } from "react";
import { fmtPrice } from "../api";
import { platformLabel } from "../platforms";
import { onExternalClick } from "../native";

export default function ShortlistView({ items, onUpdate, onDelete, onPin }) {
  const [drafts, setDrafts] = useState({});
  if (!items.length) {
    return <div className="empty card"><h2>Shortlist</h2><p>Bookmark any listing to track a target price and notes.</p></div>;
  }
  return (
    <div className="card">
      <h2>Saved Shortlist</h2>
      <div className="history-list">
        {items.map((item) => {
          const draft = drafts[item.id] || { target_price: item.target_price ?? "", notes: item.notes || "" };
          return (
            <article className="history-item" key={item.id}>
              <div>
                <b>{item.title}</b>
                <div className="label">{platformLabel(item.platform)} · {fmtPrice(item.price)} · {item.rating}★ · {item.source === "live" ? "Live Data" : "Sample Estimate"}</div>
                <div className="short-edit">
                  <input type="number" placeholder="Target ₹" value={draft.target_price}
                    onChange={(e) => setDrafts({ ...drafts, [item.id]: { ...draft, target_price: e.target.value } })} />
                  <input type="text" placeholder="Notes" value={draft.notes}
                    onChange={(e) => setDrafts({ ...drafts, [item.id]: { ...draft, notes: e.target.value } })} />
                  <button type="button" className="ghost slim" onClick={() => onUpdate(item.id, {
                    target_price: draft.target_price === "" ? null : Number(draft.target_price),
                    notes: draft.notes,
                  })}>Save</button>
                </div>
              </div>
              <div className="row-actions">
                {item.url && <a className="buy" href={item.url} target="_blank" rel="noopener noreferrer" onClick={(e) => onExternalClick(e, item.url)}>Open ↗</a>}
                <button type="button" className="ghost slim" onClick={() => onPin(item)}>Compare</button>
                <button type="button" className="linkbtn" onClick={() => onDelete(item.id)}>Remove</button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
