export default function ReviewsPanel({ listings }) {
  const top = listings.slice(0, 3);
  return (
    <div className="card mt">
      <h3>💬 Customer reviews & feedback (top {top.length} items)</h3>
      <div className="grid g3">
        {top.map((l) => (
          <div key={l.platform + l.title}>
            <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 8 }}>
              {l.title} <span className="label">· {l.platform} · sentiment {Math.round(l.sentiment * 100)}%</span>
            </div>
            <div className="reviews">
              {l.reviews.length === 0 && <div className="label">No review text available.</div>}
              {l.reviews.map((r, i) => (
                <div className="review" key={i}>
                  <span className="stars">{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</span>
                  <div>{r.text}</div>
                  <div className="meta">— {r.author}</div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
