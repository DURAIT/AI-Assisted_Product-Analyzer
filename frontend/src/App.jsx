import { useEffect, useState } from "react";
import { analyze, getHealth } from "./api";
import SearchPanel from "./components/SearchPanel";
import Recommendation from "./components/Recommendation";
import ComparisonTable from "./components/ComparisonTable";
import Charts from "./components/Charts";
import ReviewsPanel from "./components/ReviewsPanel";

export default function App() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(null); // { request, questions }
  const [result, setResult] = useState(null);

  useEffect(() => { getHealth().then(setHealth).catch(() => setHealth(false)); }, []);

  const run = async (request) => {
    setLoading(true);
    setError("");
    try {
      const data = await analyze(request);
      if (data.status === "needs_clarification") {
        setPending({ request, questions: data.understanding.questions });
        setResult(null);
      } else {
        setPending(null);
        setResult(data);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="top">
        <div>
          <div className="logo">Review<span>Lens</span> 🔍</div>
          <div className="tagline">AI product, food, grocery, medicine &amp; dress analyzer — Amazon · Flipkart · Google · Myntra · Ajio · PharmEasy · 1mg · Apollo · Zomato · Swiggy · Zepto · Blinkit</div>
        </div>
        <div className="badges">
          {health === false && <span className="badge warn">Backend offline</span>}
          {health && <span className={"badge " + (health.llm === "openai" ? "ok" : "warn")}>
            AI: {health.llm === "openai" ? "OpenAI" : "offline heuristics"}</span>}
          {health && <span className={"badge " + (health.live_google ? "live" : "warn")}>
            Data: {health.live_google ? "Google live + demo" : "demo data"}</span>}
        </div>
      </header>

      <SearchPanel loading={loading} onSearch={run} needsDetails={pending} />
      {error && <div className="error">⚠ {error}</div>}

      {pending && (
        <div className="skiprow">
          <button type="button" className="ghost" disabled={loading}
            onClick={() => run({ ...pending.request, skip_clarification: true })}>
            Skip filters &amp; analyze anyway
          </button>
        </div>
      )}

      {result ? (
        <div className="mt">
          {result.listings.some((l) => l.source === "demo") && (
            <div className="notice">
              ⚠ Sample data: prices, ratings and reviews below are AI-estimated market figures, not live listings, so
              check the real price on the seller page before buying. Add a SERPAPI_KEY on the backend for live prices.
            </div>
          )}
          <Recommendation data={result} />
          <ComparisonTable listings={result.listings} />
          <Charts data={result} />
          <ReviewsPanel listings={result.listings} />
        </div>
      ) : !pending && (
        <div className="empty">
          <div style={{ fontSize: 48 }}>🛒</div>
          <p>Search anything — “best laptop under 60000”, “nalla biryani venum”, or “அரிசி”.<br />
            ReviewLens compares platforms and tells you what to buy.</p>
        </div>
      )}
    </div>
  );
}
