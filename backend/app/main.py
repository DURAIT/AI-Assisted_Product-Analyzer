from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from . import llm, pipeline, storage
from .auth import router as auth_router
from .config import ALL_PLATFORMS, PLATFORMS_BY_CATEGORY, settings
from .db import SessionLocal, get_db, init_db
from .deps import get_current_user
from .filters import FilterSpec, build_filters
from .models import ShortlistItem, User
from .schemas import (
    AnalysisResponse,
    AnalyzeRequest,
    HistoryItem,
    ShortlistCreate,
    ShortlistOut,
    ShortlistUpdate,
)
from .seed import seed_if_needed


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.seed_on_startup:
        db = SessionLocal()
        try:
            seed_if_needed(db)
        finally:
            db.close()
    yield


app = FastAPI(title="ReviewLens API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)


def _iso(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.isoformat()


def _shortlist_out(item: ShortlistItem) -> ShortlistOut:
    return ShortlistOut(
        id=item.id, title=item.title, platform=item.platform, price=item.price, rating=item.rating,
        reviews_count=item.reviews_count, url=item.url, category=item.category,
        target_price=item.target_price, notes=item.notes or "", source=item.source,
        created_at=_iso(item.created_at),
    )


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "llm": "openai" if llm.llm_available() else "heuristic",
        "live_google": bool(settings.serpapi_key),
        "platforms": ALL_PLATFORMS,
        "platforms_by_category": PLATFORMS_BY_CATEGORY,
        "smtp_configured": settings.smtp_configured,
    }


@app.post("/api/analyze", response_model=AnalysisResponse)
def analyze(req: AnalyzeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not req.delivery_location:
        req.delivery_location = user.default_location
    return pipeline.run(req, user_id=user.id, db=db)


@app.get("/api/filters", response_model=FilterSpec)
def filters(q: str = Query(min_length=1, max_length=300)):
    """Identify the product in the query and return the filters that apply to it."""
    return build_filters(q)


@app.get("/api/history", response_model=list[HistoryItem])
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    runs = storage.history_for_user(db, user.id)
    return [
        HistoryItem(
            id=r.id, query=r.query, translated_query=r.translated_query, language=r.language,
            category=r.category, location=r.location, best_pick_title=r.best_pick_title,
            best_pick_price=r.best_pick_price, listings_count=r.listings_count, created_at=_iso(r.created_at),
        )
        for r in runs
    ]


@app.get("/api/history/{run_id}")
def history_detail(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = storage.get_user_run(db, user.id, run_id)
    if not run:
        raise HTTPException(404, "Analysis not found")
    return storage.payload_of(run)


@app.delete("/api/history/{run_id}")
def history_delete(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = storage.get_user_run(db, user.id, run_id)
    if not run:
        raise HTTPException(404, "Analysis not found")
    db.delete(run)
    db.commit()
    return {"ok": True}


@app.get("/api/export/{run_id}")
def export(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = storage.get_user_run(db, user.id, run_id)
    if not run:
        raise HTTPException(404, "Export not found")
    path = storage.export_path(run_id)
    if path:
        return FileResponse(path, media_type="text/csv", filename=f"reviewlens-{run_id}.csv")
    payload = storage.payload_of(run)
    listings = payload.get("listings") or []
    import csv
    import io
    buf = io.StringIO()
    fields = ["rank", "platform", "title", "brand", "price", "rating", "review_count", "score", "source", "url"]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in listings:
        writer.writerow({k: row.get(k, "") for k in fields})
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="reviewlens-{run_id}.csv"'})


@app.get("/api/shortlist", response_model=list[ShortlistOut])
def shortlist_list(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(ShortlistItem).filter(ShortlistItem.user_id == user.id).order_by(ShortlistItem.created_at.desc()).all()
    return [_shortlist_out(i) for i in items]


@app.post("/api/shortlist", response_model=ShortlistOut)
def shortlist_add(body: ShortlistCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = ShortlistItem(user_id=user.id, **body.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return _shortlist_out(item)


@app.patch("/api/shortlist/{item_id}", response_model=ShortlistOut)
def shortlist_update(item_id: int, body: ShortlistUpdate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    item = db.get(ShortlistItem, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Shortlist item not found")
    if body.target_price is not None:
        item.target_price = body.target_price
    if body.notes is not None:
        item.notes = body.notes
    db.commit()
    db.refresh(item)
    return _shortlist_out(item)


@app.delete("/api/shortlist/{item_id}")
def shortlist_delete(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(ShortlistItem, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Shortlist item not found")
    db.delete(item)
    db.commit()
    return {"ok": True}
