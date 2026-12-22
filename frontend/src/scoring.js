export const DEFAULT_WEIGHTS = { price: 30, rating: 30, popularity: 15, sentiment: 15, delivery: 10 };

export const PRESETS = {
  balanced: { label: "Balanced", weights: { price: 30, rating: 30, popularity: 15, sentiment: 15, delivery: 10 } },
  price: { label: "Lowest Price", weights: { price: 55, rating: 15, popularity: 10, sentiment: 10, delivery: 10 } },
  rating: { label: "Highest Rated", weights: { price: 15, rating: 50, popularity: 15, sentiment: 15, delivery: 5 } },
  delivery: { label: "Fastest Delivery", weights: { price: 15, rating: 15, popularity: 10, sentiment: 10, delivery: 50 } },
};

function minmax(values) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min;
  return values.map((v) => (span === 0 ? 0.5 : (v - min) / span));
}

function normalizeWeights(weights) {
  const keys = ["price", "rating", "popularity", "sentiment", "delivery"];
  const raw = keys.map((k) => Math.max(0, Number(weights[k]) || 0));
  const sum = raw.reduce((a, b) => a + b, 0) || 1;
  return Object.fromEntries(keys.map((k, i) => [k, raw[i] / sum]));
}

export function rescore(listings, weights = DEFAULT_WEIGHTS) {
  if (!listings?.length) return [];
  const w = normalizeWeights(weights);
  const prices = listings.map((l) => Number(l.price) || 0);
  const pops = listings.map((l) => Math.log1p(Number(l.review_count) || 0));
  const speeds = listings.map((l) => Number(l.delivery_minutes) || 0);
  const priceS = minmax(prices).map((v) => 1 - v);
  const popS = minmax(pops);
  const speedS = minmax(speeds).map((v) => 1 - v * 0.5);

  const scored = listings.map((l, i) => {
    const avail = l.in_stock ? speedS[i] : 0;
    const sentiment = l.sentiment == null ? (Number(l.rating) || 0) / 5 : Number(l.sentiment);
    const score = 100 * (
      w.rating * (Number(l.rating) || 0) / 5
      + w.price * priceS[i]
      + w.popularity * popS[i]
      + w.sentiment * sentiment
      + w.delivery * avail
    );
    return { ...l, score: Math.round(score * 10) / 10, sentiment };
  });

  scored.sort((a, b) => b.score - a.score);
  return scored.map((l, i) => ({ ...l, rank: i + 1, tag: i === 0 ? "Best overall" : l.tag === "Best overall" ? "" : l.tag }));
}

export function recommendFrom(listings) {
  const avail = listings.filter((s) => s.in_stock);
  const pool = avail.length ? avail : listings;
  if (!pool.length) return { best_overall: null, best_value: null, cheapest: null, top_rated: null };
  const best = [...pool].sort((a, b) => b.score - a.score)[0];
  const cheapest = [...pool].sort((a, b) => a.price - b.price)[0];
  const top_rated = [...pool].sort((a, b) => b.rating - a.rating || b.review_count - a.review_count)[0];
  const best_value = [...pool].sort((a, b) => (b.score / Math.max(b.price, 1)) - (a.score / Math.max(a.price, 1)))[0];
  return { best_overall: best, best_value, cheapest, top_rated };
}

export function dealMetrics(listings, best) {
  if (!listings?.length || !best) return { dealScore: 0, savings: 0 };
  const highest = Math.max(...listings.map((l) => Number(l.price) || 0));
  return {
    dealScore: Math.round(best.score || 0),
    savings: Math.max(0, Math.round(highest - best.price)),
  };
}
