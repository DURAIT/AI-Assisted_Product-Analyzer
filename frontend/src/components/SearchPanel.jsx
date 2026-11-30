import { useEffect, useRef, useState } from "react";
import { RATINGS, filtersToText } from "../filters";
import { getFilters } from "../api";

const EXAMPLES = [
  "best laptop under 60000",
  "enakku nalla biryani venum",
  "மடிக்கணினி 50000 ரூபாய்",
  "milk and rice arisi vilai",
  "iphone 15 vs samsung s24",
];
const PLATFORMS = ["amazon", "flipkart", "google", "zomato", "swiggy", "zepto", "blinkit"];

export default function SearchPanel({ onSearch, loading, needsDetails }) {
  const [query, setQuery] = useState("");
  const [platforms, setPlatforms] = useState([]);
  const [spec, setSpec] = useState(null); // what the backend understood: { product_type, category, groups, placeholder }
  const [notes, setNotes] = useState("");
  const [selected, setSelected] = useState({}); // { groupKey: [values] }
  const [budgetMin, setBudgetMin] = useState("");
  const [budgetMax, setBudgetMax] = useState("");
  const [minRating, setMinRating] = useState(0);
  const [inStock, setInStock] = useState(false);
  const [open, setOpen] = useState(false);
  const [location, setLocation] = useState(() => {
    try { return localStorage.getItem("rl_location") || ""; } catch { return ""; }
  });
  const filterRef = useRef(null);

  // When the AI says the request is too vague, open the filters instead of asking text questions.
  useEffect(() => {
    if (needsDetails) {
      setOpen(true);
      filterRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [needsDetails]);

  // Work out what the user is searching for, then load the questions that fit that item.
  useEffect(() => {
    const q = query.trim();
    if (q.length < 3) { setSpec(null); return; }
    let stale = false;
    const t = setTimeout(() => {
      getFilters(q).then((r) => { if (!stale) { setSpec(r); setSelected({}); } }).catch(() => {});
    }, 600);
    return () => { stale = true; clearTimeout(t); };
  }, [query]);

  const toggle = (p) => setPlatforms((cur) => (cur.includes(p) ? cur.filter((x) => x !== p) : [...cur, p]));
  const toggleOpt = (group, opt) =>
    setSelected((cur) => {
      const vals = cur[group] || [];
      return { ...cur, [group]: vals.includes(opt) ? vals.filter((v) => v !== opt) : [...vals, opt] };
    });

  const activeCount =
    Object.values(selected).reduce((n, v) => n + v.length, 0) +
    (notes.trim() ? 1 : 0) + (budgetMin ? 1 : 0) + (budgetMax ? 1 : 0) + (minRating ? 1 : 0) + (inStock ? 1 : 0);
  const clearAll = () => { setSelected({}); setNotes(""); setBudgetMin(""); setBudgetMax(""); setMinRating(0); setInStock(false); };

  const submit = (e, q = query) => {
    e?.preventDefault();
    if (!q.trim() || !location.trim()) return;
    try { localStorage.setItem("rl_location", location.trim()); } catch { /* ignore */ }
    const extra = [filtersToText(selected), notes.trim()].filter(Boolean).join(". ");
    onSearch({
      query: q.trim(),
      delivery_location: location.trim(),
      platforms: platforms.length ? platforms : null,
      extra_details: extra,
      // Any chosen filter counts as the user's details, so skip the generic follow-up.
      skip_clarification: activeCount > 0,
      budget_min: budgetMin ? Number(budgetMin) : null,
      budget_max: budgetMax ? Number(budgetMax) : null,
      min_rating: minRating || null,
      in_stock_only: inStock,
    });
  };

  const groups = spec?.groups || [];

  return (
    <form className="card search" onSubmit={submit}>
      <div className="search-row">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search a product, food, grocery, medicine or dress — English, தமிழ் or Tanglish"
          aria-label="Search"
        />
        <input
          type="text"
          className="loc"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="📍 Deliver to: city, area or pincode"
          aria-label="Delivery location"
          required
        />
        <button className="primary" disabled={loading || !query.trim() || !location.trim()}>
          {loading && <span className="spinner" />}
          {loading ? "Analyzing…" : "Analyze"}
        </button>
      </div>
      <div className="chips">
        <span className="label">Try:</span>
        {EXAMPLES.map((ex) => (
          <button type="button" key={ex} className="chip" onClick={() => { setQuery(ex); if (!location.trim()) { document.querySelector(".loc")?.focus(); return; } submit(null, ex); }}>
            {ex}
          </button>
        ))}
      </div>
      <div className="chips">
        <span className="label">Platforms (auto if none):</span>
        {PLATFORMS.map((p) => (
          <button type="button" key={p} className={"chip" + (platforms.includes(p) ? " on" : "")} onClick={() => toggle(p)}>
            {p[0].toUpperCase() + p.slice(1)}
          </button>
        ))}
      </div>

      <div ref={filterRef} className="filter-head">
        <button type="button" className={"filter-toggle" + (open ? " open" : "")} onClick={() => setOpen(!open)}>
          <span>🎛 Filters &amp; requirements</span>
          {activeCount > 0 && <b className="count">{activeCount} selected</b>}
          <i>{open ? "▲" : "▼"}</i>
        </button>
        {activeCount > 0 && <button type="button" className="linkbtn" onClick={clearAll}>Clear all</button>}
      </div>

      {needsDetails && (
        <div className="notice">
          Your search is a bit broad. Pick a few filters below (budget, brand, features…) for a sharper comparison, then press Analyze.
        </div>
      )}

      {open && (
        <div className="filters">
          <div className="detected">
            {spec
              ? <>Showing options for: <b>{spec.product_type || spec.category}</b></>
              : "Type what you are looking for and the relevant options appear here."}
          </div>

          {(!spec || spec.show_budget) && <div className="fgroup">
            <div className="flabel">💰 Budget (₹)</div>
            <div className="budget">
              <input type="number" min="0" inputMode="numeric" placeholder="Min" value={budgetMin} onChange={(e) => setBudgetMin(e.target.value)} />
              <span>to</span>
              <input type="number" min="0" inputMode="numeric" placeholder="Max" value={budgetMax} onChange={(e) => setBudgetMax(e.target.value)} />
            </div>
          </div>}

          <div className="fgroup">
            <div className="flabel">⭐ Minimum rating</div>
            <div className="chips tight">
              {RATINGS.map((r) => (
                <button type="button" key={r} className={"chip" + (minRating === r ? " on" : "")} onClick={() => setMinRating(r)}>
                  {r === 0 ? "Any" : `${r}★ & up`}
                </button>
              ))}
              <button type="button" className={"chip" + (inStock ? " on" : "")} onClick={() => setInStock(!inStock)}>
                ✔ In stock only
              </button>
            </div>
          </div>

          {groups.map((g) => (
            <div className="fgroup" key={g.key}>
              <div className="flabel">{g.key}</div>
              <div className="chips tight">
                {g.options.map((o) => (
                  <button type="button" key={o} className={"chip" + ((selected[g.key] || []).includes(o) ? " on" : "")} onClick={() => toggleOpt(g.key, o)}>
                    {o}
                  </button>
                ))}
              </div>
            </div>
          ))}

          {spec && (
            <div className="fgroup">
              <div className="flabel">✍ Anything else?</div>
              <input type="text" className="notes" value={notes} onChange={(e) => setNotes(e.target.value)}
                placeholder={spec.placeholder || "Type any other requirement…"} />
            </div>
          )}
        </div>
      )}
    </form>
  );
}
