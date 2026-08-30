# File: backend/api/dashboard.py
from __future__ import annotations

from fastapi import APIRouter, Query

from backend import database


router = APIRouter(prefix="/v1/dashboard", tags=["dashboard"])


@router.get("/overview")
async def overview() -> dict[str, object]:
    return await database.get_dashboard_overview()


@router.get("/live-feed")
async def live_feed(limit: int = Query(default=25, ge=1, le=100)) -> dict[str, object]:
    return {"items": await database.get_live_feed(limit=limit)}


@router.get("/use-cases")
async def use_cases() -> dict[str, object]:
    return {"items": await database.list_use_cases()}
