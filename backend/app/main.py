from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import llm, pipeline, storage
from .config import ALL_PLATFORMS, settings
from .filters import FilterSpec, build_filters
from .schemas import AnalysisResponse, AnalyzeRequest

app = FastAPI(title="ReviewLens API", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_methods=["*"], allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"ok": True, "llm": "openai" if llm.llm_available() else "heuristic",
            "live_google": bool(settings.serpapi_key), "platforms": ALL_PLATFORMS}


@app.post("/api/analyze", response_model=AnalysisResponse)
def analyze(req: AnalyzeRequest):
    return pipeline.run(req)


@app.get("/api/filters", response_model=FilterSpec)
def filters(q: str = Query(min_length=1, max_length=300)):
    """Identify the product in the query and return the filters that apply to it."""
    return build_filters(q)


@app.get("/api/history")
def history():
    return storage.history()


@app.get("/api/export/{run_id}")
def export(run_id: str):
    path = storage.export_path(run_id)
    if not path:
        raise HTTPException(404, "Export not found")
    return FileResponse(path, media_type="text/csv", filename=f"reviewlens-{run_id}.csv")
