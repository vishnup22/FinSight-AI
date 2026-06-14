from __future__ import annotations

from fastapi import APIRouter

from core.config import get_settings
from core.model_loader import model_loader
from core.scheduler import scheduler

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "environment": settings.environment,
        "version": settings.version,
        "models": model_loader.model_status(),
        "db": "ok",
        "scheduler": "running" if scheduler.scheduler.running else "stopped",
    }


@router.get("/")
async def root() -> dict:
    settings = get_settings()
    return {
        "name": settings.app_name,
        "version": settings.version,
        "endpoints": [
            "GET /",
            "GET /health",
            "POST /api/v1/analyse",
            "POST /api/v1/compare",
            "POST /api/v1/portfolio",
            "POST /api/v1/backtest",
            "POST /api/v1/sector-compare",
            "GET /api/v1/watchlist",
            "GET /api/v1/status/{job_id}",
            "GET /api/v1/result/{job_id}",
            "GET /api/v1/result/{job_id}/evaluation",
            "POST /api/v1/ingest",
            "GET /api/v1/rag/query",
            "GET /api/v1/rag/stats",
            "GET /api/v1/memory/{ticker}",
            "GET /api/v1/models/versions",
            "GET /api/v1/models/runs",
            "GET /api/v1/history",
            "WS /ws/stream/{ticker}",
        ],
    }
