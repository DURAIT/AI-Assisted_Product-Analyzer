from . import analysis, llm, storage
from .config import ALL_PLATFORMS, PLATFORMS_BY_CATEGORY
from .providers import fetch_listings
from .schemas import AnalysisResponse, AnalyzeRequest, ScoredListing


def _boost(scored: list[ScoredListing], terms: list[str]) -> list[ScoredListing]:
    cleaned = [t.strip().lower() for t in terms if t and t.strip()]
    if not cleaned or not scored:
        return scored
    for s in scored:
        hay = f"{s.title} {s.brand} {' '.join(str(v) for v in s.specs.values())}".lower()
        hits = sum(1 for t in cleaned if t in hay)
        if hits:
            s.score = round(min(100.0, s.score + 4.0 * hits), 1)
    scored.sort(key=lambda s: s.score, reverse=True)
    for i, s in enumerate(scored, start=1):
        s.rank = i
        if s.tag == "Best overall":
            s.tag = ""
    if scored:
        scored[0].tag = "Best overall"
    return scored


def _enrich(resp: AnalysisResponse) -> AnalysisResponse:
    if not resp.listings or not resp.recommendation or not resp.recommendation.best_overall:
        return resp
    best = resp.recommendation.best_overall
    prices = [l.price for l in resp.listings]
    resp.deal_score = round(best.score, 1)
    resp.potential_savings = round(max(prices) - best.price, 0) if prices else 0
    who = resp.summary.buy_advice if resp.summary else ""
    resp.who_should_buy = who or f"Shoppers who want a balanced pick for {resp.understanding.english_query}."
    return resp


def run(req: AnalyzeRequest, user_id: int | None = None, db=None) -> AnalysisResponse:
    q, mode = llm.understand(req.query, req.extra_details)

    if q.needs_clarification and not req.skip_clarification and q.questions:
        return AnalysisResponse(status="needs_clarification", understanding=q, llm_mode=mode)

    wanted = [p for p in (req.platforms or PLATFORMS_BY_CATEGORY[q.category]) if p in ALL_PLATFORMS]
    listings = [l for p in wanted for l in fetch_listings(p, q, req.delivery_location)]
    if req.budget_max:
        q.budget_max = req.budget_max
    if q.budget_max:  # keep a little headroom over the stated budget
        within = [l for l in listings if l.price <= q.budget_max * 1.15]
        listings = within or listings
    # Explicit UI filters; each is relaxed if it would leave nothing to compare.
    if req.budget_min:
        listings = [l for l in listings if l.price >= req.budget_min] or listings
    if req.min_rating:
        listings = [l for l in listings if l.rating >= req.min_rating] or listings
    if req.in_stock_only:
        listings = [l for l in listings if l.in_stock] or listings

    scored = analysis.score(listings)
    scored = _boost(scored, req.preferred_attributes)
    rec = analysis.recommend(scored)
    summary, summary_mode = llm.summarize(q, rec, scored)

    resp = AnalysisResponse(
        status="complete", understanding=q, delivery_location=req.delivery_location, run_id=storage.new_run_id(),
        listings=sorted(scored, key=lambda s: s.rank),
        platform_stats=analysis.platform_stats(scored) if scored else [],
        brand_share=analysis.brand_share(scored) if scored else [],
        rating_distribution=analysis.rating_distribution(scored) if scored else [],
        price_trend=analysis.price_trend(scored), recommendation=rec, summary=summary,
        llm_mode="openai" if "openai" in (mode, summary_mode) else "heuristic",
    )
    resp.csv_url = f"/api/export/{resp.run_id}"
    resp = _enrich(resp)
    storage.save_run(resp, user_id=user_id, db=db)
    return resp
