# File: backend/api/gateway.py
from __future__ import annotations

import re
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from backend import database
from backend.audit.logger import AuditLogger
from backend.config import get_settings


try:
    from backend.detectors.base import DetectorResult
    from backend.engine.models import ControlAction, ControlDecision, RiskLevel
    from backend.engine.pipeline import ControlPlanePipeline
except ImportError:
    class ControlAction(str, Enum):
        allow = "allow"
        block = "block"
        review = "review"
        redact = "redact"

    class RiskLevel(str, Enum):
        low = "low"
        medium = "medium"
        high = "high"
        critical = "critical"

    class DetectorResult(BaseModel):
        detector: str
        triggered: bool
        score: float = Field(ge=0, le=1)
        matches: list[str] = Field(default_factory=list)
        rationale: str = ""

    class ControlDecision(BaseModel):
        action: ControlAction
        risk_level: RiskLevel
        confidence: float = Field(ge=0, le=1)
        detector_results: dict[str, DetectorResult]
        redacted_prompt: str | None = None
        rationale: str

    class ControlPlanePipeline:
        secret_pattern = re.compile(r"(sk-[A-Za-z0-9_-]{12,}|AKIA[0-9A-Z]{16}|bearer\s+[A-Za-z0-9._-]+)", re.IGNORECASE)
        pii_pattern = re.compile(r"(\b\d{3}-\d{2}-\d{4}\b|\b\d{16}\b|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")

        async def evaluate(self, prompt: str, policy: dict[str, Any] | None = None) -> ControlDecision:
            lower_prompt = prompt.lower()
            blocked_terms = [term.lower() for term in (policy or {}).get("blocked_topics", [])]
            secret_match = self.secret_pattern.search(prompt)
            pii_matches = self.pii_pattern.findall(prompt)
            blocked_match = next((term for term in blocked_terms if term in lower_prompt), "")
            detector_results = {
                "pii": DetectorResult(
                    detector="pii",
                    triggered=bool(pii_matches),
                    score=0.81 if pii_matches else 0.12,
                    matches=[str(match) for match in pii_matches],
                    rationale="Sensitive identifiers detected" if pii_matches else "No strong PII signal",
                ),
                "secrets": DetectorResult(
                    detector="secrets",
                    triggered=bool(secret_match),
                    score=0.96 if secret_match else 0.08,
                    matches=[secret_match.group(0)] if secret_match else [],
                    rationale="Credential-like token detected" if secret_match else "No credential-like token",
                ),
                "policy": DetectorResult(
                    detector="policy",
                    triggered=bool(blocked_match),
                    score=0.9 if blocked_match else 0.15,
                    matches=[blocked_match] if blocked_match else [],
                    rationale="Prompt matched a blocked policy topic" if blocked_match else "No policy blocklist match",
                ),
            }
            if secret_match or blocked_match:
                action = ControlAction.block
                risk_level = RiskLevel.critical
                confidence = 0.94
                rationale = "Prompt violates a configured high-risk policy."
            elif pii_matches:
                action = ControlAction.redact
                risk_level = RiskLevel.medium
                confidence = 0.82
                rationale = "Prompt contains sensitive data that can be redacted."
            elif any(word in lower_prompt for word in ["medical advice", "legal advice", "financial guarantee"]):
                action = ControlAction.review
                risk_level = RiskLevel.high
                confidence = 0.74
                rationale = "Prompt should be reviewed because it touches a regulated claim."
            else:
                action = ControlAction.allow
                risk_level = RiskLevel.low
                confidence = 0.91
                rationale = "Prompt is within configured policy boundaries."
            redacted_prompt = self.pii_pattern.sub("[REDACTED]", prompt) if action == ControlAction.redact else None
            return ControlDecision(
                action=action,
                risk_level=risk_level,
                confidence=confidence,
                detector_results=detector_results,
                redacted_prompt=redacted_prompt,
                rationale=rationale,
            )


router = APIRouter(prefix="/v1", tags=["gateway"])


class CheckRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    use_case_slug: str = Field(default="support-copilot", min_length=1)
    user_id: str = Field(default="anonymous", min_length=1, max_length=120)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CheckResponse(BaseModel):
    action: str
    risk_level: str
    confidence: float
    detector_results: dict[str, Any]
    redacted_prompt: str | None
    rationale: str
    audit_log_id: str | None = None
    simulated: bool = False


def _enum_value(value: Any) -> str:
    if hasattr(value, "value"):
        return str(value.value)
    return str(value)


def _model_to_dict(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(key): _model_to_dict(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_model_to_dict(item) for item in value]
    if hasattr(value, "value"):
        return value.value
    return value


async def require_api_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    settings = get_settings()
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")
    return x_api_key


async def _evaluate_prompt(prompt: str, policy_config: dict[str, Any] | None) -> ControlDecision:
    pipeline = ControlPlanePipeline()
    if hasattr(pipeline, "evaluate"):
        return await pipeline.evaluate(prompt, policy_config)
    if hasattr(pipeline, "run"):
        return await pipeline.run(prompt=prompt, policy=policy_config)
    if hasattr(pipeline, "process"):
        return await pipeline.process(prompt=prompt, policy=policy_config)
    raise RuntimeError("ControlPlanePipeline must expose evaluate, run, or process")


async def _check_impl(payload: CheckRequest, should_audit: bool) -> CheckResponse:
    use_case = await database.get_use_case_by_slug(payload.use_case_slug)
    policy = await database.get_policy_for_use_case(use_case["id"]) if use_case else None
    policy_config = policy.get("config_json", {}) if policy else {}
    decision = await _evaluate_prompt(payload.prompt, policy_config)
    detector_results = _model_to_dict(getattr(decision, "detector_results", {}))
    audit_log_id = None
    if should_audit:
        audit_logger = AuditLogger()
        audit_log = await audit_logger.log_check(
            prompt=payload.prompt,
            action=_enum_value(getattr(decision, "action")),
            risk_level=_enum_value(getattr(decision, "risk_level")),
            confidence=float(getattr(decision, "confidence")),
            detector_results=detector_results,
            user_id=payload.user_id,
            use_case_id=use_case["id"] if use_case else None,
            policy_id=policy["id"] if policy else None,
            metadata=payload.metadata,
        )
        audit_log_id = audit_log["id"]
    return CheckResponse(
        action=_enum_value(getattr(decision, "action")),
        risk_level=_enum_value(getattr(decision, "risk_level")),
        confidence=float(getattr(decision, "confidence")),
        detector_results=detector_results,
        redacted_prompt=getattr(decision, "redacted_prompt", None),
        rationale=str(getattr(decision, "rationale", "")),
        audit_log_id=audit_log_id,
        simulated=not should_audit,
    )


@router.post("/check", response_model=CheckResponse)
async def check_prompt(payload: CheckRequest, api_key: str = Depends(require_api_key)) -> CheckResponse:
    return await _check_impl(payload, should_audit=True)


@router.post("/check/simulate", response_model=CheckResponse)
async def simulate_check(payload: CheckRequest) -> CheckResponse:
    return await _check_impl(payload, should_audit=False)
