from __future__ import annotations

from fastapi import APIRouter, Query

from core.storage import storage
from orchestrator import orchestrator

router = APIRouter(prefix="/api/v1", tags=["history"])


@router.get("/history")
async def history(
    limit: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
) -> list[dict]:
    return orchestrator.serialise(await storage.get_history(limit=limit, status=status))
