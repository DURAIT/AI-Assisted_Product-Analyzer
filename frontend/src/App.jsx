import { useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "./api";
import { applyTheme, loadStoredTheme, THEMES } from "./themes";
import { DEFAULT_WEIGHTS, PRESETS, recommendFrom, rescore } from "./scoring";
import AuthScreen from "./components/AuthScreen";
import SearchPanel from "./components/SearchPanel";
import PriorityBar from "./components/PriorityBar";
import VerdictCard from "./components/VerdictCard";
import ResultsList from "./components/ResultsList";
import Charts from "./components/Charts";
import ReviewsPanel from "./components/ReviewsPanel";
import CompareView from "./components/CompareView";
import HistoryView from "./components/HistoryView";
import ShortlistView from "./components/ShortlistView";
import SecurityView from "./components/SecurityView";
import InstallPrompt from "./components/InstallPrompt";
import { tapHaptic } from "./native";

const NAV = [
  { id: "analyze", label: "Analyze", icon: "🔎" },
  { id: "compare", label: "Compare", icon: "⚖️" },
  { id: "shortlist", label: "Shortlist", icon: "♡" },
  { id: "history", label: "History", icon: "🕘" },
  { id: "security", label: "Security", icon: "🛡️" },
];

const itemKey = (l) => `${l.platform}|${l.title}|${l.price}`;

function compactTrayTitle(title, max = 12) {
  const text = String(title || "").trim();
  if (text.length <= max) return text;
  const last = text.split(/\s+/).pop() || "";
  if (!last || last.length + 2 >= max) return `${text.slice(0, Math.max(1, max - 1))}…`;
  const head = text.slice(0, Math.max(4, max - 1 - last.length)).trimEnd();
  return `${head}…${last}`;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);
  const [view, setView] = useState("analyze");
  const [theme, setTheme] = useState(loadStoredTheme());
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(null);
  const [result, setResult] = useState(null);
  const [preset, setPreset] = useState("balanced");
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS);
  const [customOpen, setCustomOpen] = useState(false);
  const [history, setHistory] = useState([]);
  const [shortlist, setShortlist] = useState([]);
  const [compare, setCompare] = useState([]);

  const refreshLists = async () => {
    try {
      const [h, s] = await Promise.all([api.history(), api.shortlist()]);
      setHistory(h); setShortlist(s);
    } catch { /* ignore */ }
  };

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(false));
    const token = getToken();
    if (!token) { setBooting(false); return; }
    api.me().then((u) => {
      setUser(u);
      setTheme(applyTheme(u.theme_preference || loadStoredTheme()));
      return refreshLists();
    }).catch(() => setToken("")).finally(() => setBooting(false));
  }, []);

  useEffect(() => {
    const onBack = (event) => {
      if (!user || event.defaultPrevented) return;
      if (view !== "analyze") {
        event.preventDefault();
        setView("analyze");
        return;
      }
      if (compare.length) {
        event.preventDefault();
        setCompare([]);
      }
    };
    window.addEventListener("reviewlens:back", onBack);
    return () => window.removeEventListener("reviewlens:back", onBack);
  }, [user, view, compare.length]);

  const listings = useMemo(() => (result?.listings ? rescore(result.listings, weights) : []), [result, weights]);
  const rec = useMemo(() => recommendFrom(listings), [listings]);
  const savedKeys = useMemo(() => new Set(shortlist.map((s) => `${s.platform}|${s.title}|${s.price}`)), [shortlist]);
  const pinnedKeys = useMemo(() => new Set(compare.map((c) => c._key)), [compare]);

  const changeTheme = async (id) => {
    const next = applyTheme(id);
    setTheme(next);
    if (user) {
      try { setUser(await api.updateProfile({ theme_preference: next })); } catch { /* local only */ }
    }
  };

  const run = async (request) => {
    tapHaptic();
    setLoading(true); setError("");
    try {
      const data = await api.analyze(request);
      if (data.status === "needs_clarification") {
        setPending({ request, ...data });
        setResult(null);
      } else {
        setPending(null);
        setResult(data);
        setPreset("balanced");
        setWeights(DEFAULT_WEIGHTS);
        refreshLists();
      }
    } catch (e) {
      setError(e.message);
      if (e.status === 401) setUser(null);
    } finally {
      setLoading(false);
    }
  };

  const saveItem = async (item) => {
    tapHaptic();
    const key = itemKey(item);
    const existing = shortlist.find((s) => `${s.platform}|${s.title}|${s.price}` === key);
    if (existing) {
      await api.deleteShortlist(existing.id);
    } else {
      await api.addShortlist({
        title: item.title, platform: item.platform, price: item.price, rating: item.rating,
        reviews_count: item.review_count || item.reviews_count || 0, url: item.url || "",
        category: item.category || result?.understanding?.category || "product",
        source: item.source || "demo",
      });
    }
    refreshLists();
  };

  const pinItem = (item) => {
    tapHaptic();
    const key = item._key || itemKey(item);
    setCompare((cur) => {
      if (cur.some((c) => c._key === key)) return cur.filter((c) => c._key !== key);
      if (cur.length >= 4) return cur;
      return [...cur, { ...item, _key: key, review_count: item.review_count || item.reviews_count || 0 }];
    });
  };

  if (booting) return <div className="boot">Loading ReviewLens…</div>;
  if (!user) return (
    <>
      <AuthScreen onAuthed={(u) => { setUser(u); applyTheme(u.theme_preference); setTheme(u.theme_preference); refreshLists(); }} />
      <InstallPrompt />
    </>
  );

  return (
    <div className={"shell" + (compare.length ? " has-tray" : "")}>
      <InstallPrompt />
      <aside className="sidebar">
        <div className="logo">Review<span>Lens</span></div>
        <nav>
          {NAV.map((n) => (
            <button key={n.id} className={"navbtn" + (view === n.id ? " on" : "")} onClick={() => setView(n.id)}>
              <span>{n.icon}</span>{n.label}
            </button>
          ))}
        </nav>
        <button className="ghost slim" onClick={() => { setToken(""); setUser(null); }}>Sign out</button>
      </aside>

      <div className="main">
        <header className="topbar">
          <div>
            <div className="hello">Hi {user.name || "there"}</div>
            <div className="label">English · தமிழ் · Tanglish shopping intelligence</div>
          </div>
          <div className="top-actions">
            {health && <span className={"badge " + (health.live_google ? "live" : "warn")}>{health.live_google ? "Google live + demo" : "Sample estimates"}</span>}
            <div className="theme-switch">
              {THEMES.map((t) => (
                <button key={t.id} type="button" title={t.label} className={"swatch" + (theme === t.id ? " on" : "")}
                  onClick={() => changeTheme(t.id)} style={{ background: `linear-gradient(135deg, ${t.swatch[0]}, ${t.swatch[1]})` }} />
              ))}
            </div>
          </div>
        </header>

        {view === "analyze" && (
          <>
            <SearchPanel loading={loading} onSearch={run} needsDetails={!!pending} defaultLocation={user.default_location}
              clarify={pending} onSkipClarify={run} />
            {error && <div className="error">⚠ {error}</div>}
            {result ? (
              <div className="mt">
                {result.listings.some((l) => l.source === "demo") && (
                  <div className="notice">Sample Estimate: some prices, ratings and reviews are modelled market figures. Confirm the live price on the seller page before buying.</div>
                )}
                <PriorityBar preset={preset} weights={weights} customOpen={customOpen} setCustomOpen={setCustomOpen}
                  onPreset={(id) => { setPreset(id); setWeights(PRESETS[id].weights); }}
                  onWeights={(w) => { setPreset("custom"); setWeights(w); }} />
                <VerdictCard data={result} listings={listings} best={rec.best_overall} onExport={(id) => api.exportCsv(id)} />
                <ResultsList listings={listings} savedKeys={savedKeys} pinnedKeys={pinnedKeys} onSave={saveItem} onPin={pinItem} />
                <Charts data={result} />
                <ReviewsPanel listings={listings} />
              </div>
            ) : !pending && (
              <div className="empty">
                <div className="empty-icon">🛒</div>
                <p>Search anything — “best laptop under 60000”, “nalla biryani venum”, or “அரிசி”.<br />
                  ReviewLens compares platforms and tells you what to buy.</p>
              </div>
            )}
          </>
        )}

        {view === "compare" && (
          <CompareView items={compare} onRemove={(key) => setCompare((c) => c.filter((x) => x._key !== key))} onClear={() => setCompare([])} />
        )}
        {view === "shortlist" && (
          <ShortlistView items={shortlist} onPin={pinItem}
            onUpdate={async (id, body) => { await api.updateShortlist(id, body); refreshLists(); }}
            onDelete={async (id) => { await api.deleteShortlist(id); refreshLists(); }} />
        )}
        {view === "history" && (
          <HistoryView runs={history}
            onOpen={async (id) => { const data = await api.historyDetail(id); setResult(data); setView("analyze"); }}
            onRerun={(r) => { setView("analyze"); run({ query: r.query, delivery_location: r.location || user.default_location, skip_clarification: true }); }}
            onExport={(id) => api.exportCsv(id)}
            onDelete={async (id) => { await api.historyDelete(id); refreshLists(); }} />
        )}
        {view === "security" && <SecurityView user={user} onUser={setUser} />}
      </div>

      {compare.length > 0 && view !== "compare" && (
        <div className="compare-tray" role="region" aria-label="Compare tray">
          <b className="tray-title">Compare Tray · {compare.length}/4</b>
          <div className="tray-items">
            {compare.map((c) => (
              <span key={c._key} className="chip on tray-chip" title={c.title}>
                <span className="tray-chip-label tray-chip-label-full">{c.title}</span>
                <span className="tray-chip-label tray-chip-label-short">{compactTrayTitle(c.title)}</span>
                <button
                  type="button"
                  className="tray-chip-x"
                  aria-label={`Remove ${c.title} from compare`}
                  onClick={() => pinItem(c)}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
          <div className="tray-actions">
            <button type="button" className="ghost slim tray-clear" onClick={() => { tapHaptic(); setCompare([]); }}>Clear</button>
            <button type="button" className="primary slim" onClick={() => setView("compare")}>Open VS Mode</button>
          </div>
        </div>
      )}

      <nav className="bottom-nav">
        {NAV.map((n) => (
          <button key={n.id} className={view === n.id ? "on" : ""} onClick={() => setView(n.id)}>
            <span>{n.icon}</span>{n.label}
          </button>
        ))}
      </nav>
    </div>
  );
}
