from . import analysis, llm, storage
from .config import ALL_PLATFORMS, PLATFORMS_BY_CATEGORY
from .providers import fetch_listings
from .schemas import AnalysisResponse, AnalyzeRequest


def run(req: AnalyzeRequest) -> AnalysisResponse:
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
    storage.save_run(resp)
    return resp
