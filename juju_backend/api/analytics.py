# File: backend/api/analytics.py
from __future__ import annotations

from fastapi import APIRouter, Query

from backend import database


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/time-series")
async def time_series(hours: int = Query(default=24, ge=1, le=168)) -> dict[str, object]:
    return {"items": await database.get_time_series_metrics(hours=hours)}


@router.get("/detectors")
async def detector_breakdown() -> dict[str, object]:
    return {"items": await database.get_detector_breakdown()}
