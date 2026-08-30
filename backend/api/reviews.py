# File: backend/api/reviews.py
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend import database


router = APIRouter(prefix="/v1/reviews", tags=["reviews"])


class ReviewDecisionRequest(BaseModel):
    decision: str
    reviewer: str | None = None
    reviewer_id: str | None = None
    notes: str | None = None


@router.get("/pending")
async def pending_reviews(limit: int = Query(default=50, ge=1, le=100)) -> dict[str, object]:
    items = await database.get_review_queue(limit=limit)
    return {"items": items}


@router.get("/queue")
async def review_queue(limit: int = Query(default=50, ge=1, le=100)) -> dict[str, object]:
    items = await database.get_review_queue(limit=limit)
    return {"items": items}


@router.post("/{audit_log_id}/decision")
async def submit_decision(audit_log_id: str, payload: ReviewDecisionRequest) -> dict[str, object]:
    reviewer_name = payload.reviewer or payload.reviewer_id or "admin"
    try:
        updated = await database.submit_review_decision(
            audit_log_id=audit_log_id,
            decision=payload.decision,
            reviewer=reviewer_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending review not found")
    return {"item": updated}
