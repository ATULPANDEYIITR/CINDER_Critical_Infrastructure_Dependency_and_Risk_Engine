"""FastAPI application exposing CINDER's analysis and scenario endpoints."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .demo import build_demo_snapshot
from .engine import analyze, analyze_asset, simulate_disruption
from .models import ScenarioRequest

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
_snapshot = build_demo_snapshot()

app = FastAPI(
    title="CINDER Infrastructure Risk API",
    description="Defensive infrastructure dependency mapping and disruption-scenario analysis.",
    version=__version__,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

@app.middleware("http")
async def security_headers(request: Request, call_next: Any):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
    )
    return response

if (WEB_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=WEB_DIR / "assets"), name="assets")

@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    index = WEB_DIR / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=503, detail="Dashboard assets are not installed")
    return FileResponse(index)

@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "CINDER", "version": __version__}

@app.get("/api/v1/overview", tags=["analysis"])
def overview() -> dict[str, Any]:
    return analyze(_snapshot)["summary"]

@app.get("/api/v1/analysis", tags=["analysis"])
def full_analysis() -> dict[str, Any]:
    return analyze(_snapshot)

@app.get("/api/v1/analysis/{asset_id}", tags=["analysis"])
def asset_analysis(asset_id: str) -> dict[str, Any]:
    result = analyze_asset(_snapshot, asset_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return result

@app.get("/api/v1/assets", tags=["inventory"])
def assets() -> list[dict[str, Any]]:
    return analyze(_snapshot)["assets"]

@app.get("/api/v1/dependencies", tags=["inventory"])
def dependencies() -> list[dict[str, Any]]:
    return analyze(_snapshot)["dependencies"]

@app.get("/api/v1/snapshot", tags=["inventory"])
def snapshot() -> dict[str, Any]:
    return _snapshot.model_dump(mode="json")

@app.post("/api/v1/scenarios/disruptions", tags=["scenarios"])
def disruption_scenario(request: ScenarioRequest) -> dict[str, Any]:
    result = simulate_disruption(_snapshot, request.asset_id, request.severity, request.note)
    if result is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return result
