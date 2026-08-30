# File: backend/api/policies.py
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from backend import database


router = APIRouter(prefix="/v1/policies", tags=["policies"])


class PolicyUpdateRequest(BaseModel):
    config_json: dict[str, Any] = Field(default_factory=dict)
    enabled: bool | None = None


@router.get("")
async def list_policy_configs() -> dict[str, object]:
    return {"policies": await database.list_policies()}


@router.get("/{policy_id}")
async def get_policy_config(policy_id: str) -> dict[str, object]:
    policy = await database.get_policy(policy_id)
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    return {"item": policy}


@router.put("/{policy_id}")
async def update_policy(policy_id: str, payload: PolicyUpdateRequest) -> dict[str, object]:
    updated = await database.update_policy_config(
        policy_id=policy_id,
        config_json=payload.config_json,
        enabled=payload.enabled,
    )
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    return {"item": updated}
