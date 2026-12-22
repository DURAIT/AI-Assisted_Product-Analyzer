"""CSV persistence plus per-user analysis history in the database."""
from __future__ import annotations

import csv
import json
import uuid
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .models import AnalysisRun
from .schemas import AnalysisResponse


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def save_run(resp: AnalysisResponse, user_id: int | None = None, db: Session | None = None) -> None:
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
                    resp.summary.headline if resp.summary else "", resp.summary.summary if resp.summary else "",
                    resp.summary.buy_advice if resp.summary else ""])

    if user_id is not None and db is not None and resp.run_id:
        db.add(AnalysisRun(
            id=resp.run_id, user_id=user_id, query=resp.understanding.original_query,
            translated_query=resp.understanding.english_query, language=resp.understanding.language,
            category=resp.understanding.category, location=resp.delivery_location,
            payload_json=resp.model_dump_json(),
            best_pick_title=best.title if best else "",
            best_pick_price=best.price if best else None,
            listings_count=len(resp.listings),
        ))
        db.commit()


def export_path(run_id: str):
    safe = "".join(c for c in run_id if c.isalnum() or c == "-")
    p = settings.data_path / "exports" / f"{safe}.csv"
    return p if p.exists() else None


def history_for_user(db: Session, user_id: int, limit: int = 50) -> list[AnalysisRun]:
    return list(db.scalars(
        select(AnalysisRun).where(AnalysisRun.user_id == user_id)
        .order_by(AnalysisRun.created_at.desc()).limit(limit)
    ))


def get_user_run(db: Session, user_id: int, run_id: str) -> AnalysisRun | None:
    run = db.get(AnalysisRun, run_id)
    if not run or run.user_id != user_id:
        return None
    return run


def payload_of(run: AnalysisRun) -> dict:
    return json.loads(run.payload_json)
