"""CSV persistence: one detailed export per run + an append-only summaries log."""
import csv
import uuid
from datetime import datetime, timezone

import pandas as pd

from .config import settings
from .schemas import AnalysisResponse


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def save_run(resp: AnalysisResponse) -> None:
    rows = [{
        "run_id": resp.run_id, "query": resp.understanding.original_query,
        "english_query": resp.understanding.english_query, "rank": s.rank, "platform": s.platform,
        "title": s.title, "brand": s.brand, "price_inr": s.price, "rating": s.rating, "reviews": s.review_count,
        "sentiment": s.sentiment, "in_stock": s.in_stock, "vendor": s.vendor_name, "vendor_location": s.vendor_location,
        "deliver_to": resp.delivery_location, "delivery": s.delivery_eta, "delivery_date": s.delivery_date, "score": s.score,
        "tag": s.tag, "source": s.source,
    } for s in resp.listings]
    pd.DataFrame(rows).to_csv(settings.data_path / "exports" / f"{resp.run_id}.csv", index=False)

    path = settings.data_path / "summaries.csv"
    best = resp.recommendation.best_overall if resp.recommendation else None
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_id", "timestamp", "query", "language", "category", "best_title", "best_platform",
                        "best_price", "headline", "summary", "buy_advice"])
        w.writerow([resp.run_id, datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    resp.understanding.original_query, resp.understanding.language, resp.understanding.category,
                    best.title if best else "", best.platform if best else "", best.price if best else "",
                    resp.summary.headline, resp.summary.summary, resp.summary.buy_advice])


def export_path(run_id: str):
    safe = "".join(c for c in run_id if c.isalnum() or c == "-")
    p = settings.data_path / "exports" / f"{safe}.csv"
    return p if p.exists() else None


def history(limit: int = 20) -> list[dict]:
    path = settings.data_path / "summaries.csv"
    if not path.exists():
        return []
    return pd.read_csv(path).fillna("").tail(limit).iloc[::-1].to_dict(orient="records")
