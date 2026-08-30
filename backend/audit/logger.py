# File: backend/audit/logger.py
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from pydantic import BaseModel

from backend import database


class AuditLogger:
    def __init__(self) -> None:
        self.started_at = time.perf_counter()

    @staticmethod
    def hash_prompt(prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    @staticmethod
    def _jsonable(value: Any) -> Any:
        if value is None:
            return {}
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if isinstance(value, list):
            return [AuditLogger._jsonable(item) for item in value]
        if isinstance(value, dict):
            return {str(key): AuditLogger._jsonable(item) for key, item in value.items()}
        if hasattr(value, "value"):
            return value.value
        return value

    @classmethod
    def to_json_string(cls, value: Any) -> str:
        return json.dumps(cls._jsonable(value), default=str)

    async def log_check(
        self,
        *,
        prompt: str,
        action: str,
        risk_level: str,
        confidence: float,
        detector_results: Any,
        user_id: str,
        use_case_id: str | None,
        policy_id: str | None,
        metadata: dict[str, Any] | None = None,
        response_preview: str = "",
    ) -> dict[str, Any]:
        latency_ms = int((time.perf_counter() - self.started_at) * 1000)
        return await database.insert_audit_log(
            use_case_id=use_case_id,
            policy_id=policy_id,
            user_id=user_id,
            prompt_hash=self.hash_prompt(prompt),
            prompt_preview=prompt[:240],
            action=action,
            risk_level=risk_level,
            confidence=confidence,
            detector_results=self.to_json_string(detector_results),
            metadata=self.to_json_string(metadata or {}),
            latency_ms=latency_ms,
            response_preview=response_preview,
        )
