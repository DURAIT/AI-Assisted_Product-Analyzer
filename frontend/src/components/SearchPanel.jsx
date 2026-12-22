import { useEffect, useRef, useState } from "react";
import { BUDGET_PRESETS, RATINGS, filtersToText, selectedValues } from "../filters";
import { api } from "../api";
import { platformLabel, platformsFor } from "../platforms";

const EXAMPLES = [
  "best laptop under 60000",
  "enakku nalla biryani venum",
  "மடிக்கணினி 50000 ரூபாய்",
  "milk and rice arisi vilai",
  "dolo 650 tablet",
  "cotton kurta for women",
];

export default function SearchPanel({ onSearch, loading, needsDetails, defaultLocation, clarify, onSkipClarify }) {
  const [query, setQuery] = useState("");
  const [platforms, setPlatforms] = useState([]);
  const [spec, setSpec] = useState(null);
  const [notes, setNotes] = useState("");
  const [selected, setSelected] = useState({});
  const [budgetMin, setBudgetMin] = useState("");
  const [budgetMax, setBudgetMax] = useState("");
  const [minRating, setMinRating] = useState(0);
  const [inStock, setInStock] = useState(false);
  const [open, setOpen] = useState(false);
  const [location, setLocation] = useState(defaultLocation || "Chennai, India");
  const filterRef = useRef(null);

  useEffect(() => { if (defaultLocation) setLocation(defaultLocation); }, [defaultLocation]);

  useEffect(() => {
    if (needsDetails || clarify) {
      setOpen(true);
      filterRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [needsDetails, clarify]);

  useEffect(() => {
    const onBack = (event) => {
      if (open) {
        event.preventDefault();
        event.stopImmediatePropagation();
        setOpen(false);
      }
    };
    window.addEventListener("reviewlens:back", onBack);
    return () => window.removeEventListener("reviewlens:back", onBack);
  }, [open]);

  useEffect(() => {
    const q = query.trim();
    if (q.length < 3) { setSpec(null); return; }
    let stale = false;
    const t = setTimeout(() => {
      api.filters(q).then((r) => { if (!stale) { setSpec(r); setSelected({}); setPlatforms([]); } }).catch(() => {});
    }, 500);
    return () => { stale = true; clearTimeout(t); };
  }, [query]);

  const category = spec?.category || clarify?.understanding?.category || "product";
  const visiblePlatforms = platformsFor(category);

  const toggle = (p) => setPlatforms((cur) => (cur.includes(p) ? cur.filter((x) => x !== p) : [...cur, p]));
  const toggleOpt = (group, opt) =>
    setSelected((cur) => {
      const vals = cur[group] || [];
      return { ...cur, [group]: vals.includes(opt) ? vals.filter((v) => v !== opt) : [...vals, opt] };
    });

  const activeCount =
    Object.values(selected).reduce((n, v) => n + v.length, 0) +
    (notes.trim() ? 1 : 0) + (budgetMin ? 1 : 0) + (budgetMax ? 1 : 0) + (minRating ? 1 : 0) + (inStock ? 1 : 0);

  const buildRequest = (q = query, skip = false) => {
    const extra = [filtersToText(selected), notes.trim()].filter(Boolean).join(". ");
    return {
      query: q.trim(),
      delivery_location: location.trim(),
      platforms: platforms.length ? platforms : null,
      extra_details: extra,
      skip_clarification: skip || activeCount > 0,
      budget_min: budgetMin ? Number(budgetMin) : null,
      budget_max: budgetMax ? Number(budgetMax) : null,
      min_rating: minRating || null,
      in_stock_only: inStock,
      preferred_attributes: selectedValues(selected),
    };
  };

  const submit = (e, q = query, skip = false) => {
    e?.preventDefault();
    if (!q.trim() || !location.trim()) return;
    onSearch(buildRequest(q, skip));
  };

  const groups = spec?.groups || [];

  return (
    <form className="card search" onSubmit={(e) => submit(e)}>
      <div className="search-row">
        <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="Search a product, food, grocery, medicine or dress — English, தமிழ் or Tanglish" aria-label="Search" />
        <input type="text" className="loc" value={location} onChange={(e) => setLocation(e.target.value)}
          placeholder="Deliver to: city, area or pincode" aria-label="Delivery location" required />
        <button className="primary" disabled={loading || !query.trim() || !location.trim()}>
          {loading && <span className="spinner" />}
          {loading ? "Analyzing…" : "Analyze"}
        </button>
      </div>
      <div className="chips">
        <span className="label">Try:</span>
        {EXAMPLES.map((ex) => (
          <button type="button" key={ex} className="chip" onClick={() => { setQuery(ex); }}>{ex}</button>
        ))}
      </div>
      <div className="chips">
        <span className="label">Platforms for {category}:</span>
        {visiblePlatforms.map((p) => (
          <button type="button" key={p} className={"chip" + (platforms.includes(p) ? " on" : "")} onClick={() => toggle(p)}>
            {platformLabel(p)}
          </button>
        ))}
      </div>

      {(needsDetails || clarify) && (
        <div className="clarify-panel" ref={filterRef}>
          <h3>Quick Clarify</h3>
          <p>Your search is a bit broad. Tap a few chips, set a budget, then analyze — or skip and compare anyway.</p>
          {clarify?.understanding?.questions?.length > 0 && (
            <ul className="q-list">{clarify.understanding.questions.map((q) => <li key={q}>{q}</li>)}</ul>
          )}
        </div>
      )}

      <div className="filter-head">
        <button type="button" className={"filter-toggle" + (open ? " open" : "")} onClick={() => setOpen(!open)}>
          <span>Filters &amp; requirements</span>
          {activeCount > 0 && <b className="count">{activeCount} selected</b>}
          <i>{open ? "▲" : "▼"}</i>
        </button>
      </div>

      {open && (
        <div className="filters">
          <div className="detected">
            {spec ? <>Showing options for: <b>{spec.product_type || spec.category}</b></> : "Type what you are looking for and the relevant options appear here."}
          </div>
          {(!spec || spec.show_budget) && (
            <div className="fgroup">
              <div className="flabel">Budget (₹)</div>
              <div className="chips tight">
                {BUDGET_PRESETS.map((n) => (
                  <button type="button" key={n} className={"chip" + (String(budgetMax) === String(n) ? " on" : "")}
                    onClick={() => setBudgetMax(String(n))}>Under ₹{n.toLocaleString("en-IN")}</button>
                ))}
              </div>
              <div className="budget">
                <input type="number" min="0" inputMode="numeric" placeholder="Min" value={budgetMin} onChange={(e) => setBudgetMin(e.target.value)} />
                <span>to</span>
                <input type="number" min="0" inputMode="numeric" placeholder="Max" value={budgetMax} onChange={(e) => setBudgetMax(e.target.value)} />
              </div>
            </div>
          )}
          <div className="fgroup">
            <div className="flabel">Minimum rating</div>
            <div className="chips tight">
              {RATINGS.map((r) => (
                <button type="button" key={r} className={"chip" + (minRating === r ? " on" : "")} onClick={() => setMinRating(r)}>
                  {r === 0 ? "Any" : `${r}★ & up`}
                </button>
              ))}
              <button type="button" className={"chip" + (inStock ? " on" : "")} onClick={() => setInStock(!inStock)}>In stock only</button>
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
              <div className="flabel">Anything else?</div>
              <input type="text" className="notes" value={notes} onChange={(e) => setNotes(e.target.value)}
                placeholder={spec.placeholder || "Type any other requirement…"} />
            </div>
          )}
          {(needsDetails || clarify) && (
            <div className="clarify-actions">
              <button type="button" className="primary" disabled={loading} onClick={() => submit(null, query, false)}>Analyze Now</button>
              <button type="button" className="ghost" disabled={loading} onClick={() => { onSkipClarify?.(buildRequest(query, true)); }}>Skip &amp; Analyze</button>
            </div>
          )}
        </div>
      )}
    </form>
  );
}
