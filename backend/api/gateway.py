# File: backend/api/gateway.py
from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from backend import database
from backend.audit.logger import AuditLogger
from backend.config import get_settings
from backend.detectors.base import (
    Action, DetectionContext, DetectionResult, PolicyConfig,
    DetectorPolicyConfig, CheckDecision, Severity,
)
from backend.engine.pipeline import DetectionPipeline
from backend.engine.decision_engine import DecisionEngine
from backend.engine.policy_engine import PolicyEngine
from backend.llm.proxy import LLMProxy

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["gateway"])

# Singletons (initialized lazily)
_policy_engine: PolicyEngine | None = None
_detection_pipeline: DetectionPipeline | None = None
_decision_engine: DecisionEngine | None = None
_llm_proxy: LLMProxy | None = None


def _get_policy_engine() -> PolicyEngine:
    global _policy_engine
    if _policy_engine is None:
        _policy_engine = PolicyEngine()
    return _policy_engine


def _get_detection_pipeline() -> DetectionPipeline:
    global _detection_pipeline
    if _detection_pipeline is None:
        from backend.config import get_settings
        settings = get_settings()
        _detection_pipeline = DetectionPipeline(demo_mode=settings.demo_mode)
    return _detection_pipeline


def _get_decision_engine() -> DecisionEngine:
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = DecisionEngine()
    return _decision_engine


def _get_llm_proxy() -> LLMProxy:
    global _llm_proxy
    if _llm_proxy is None:
        from backend.config import get_settings
        settings = get_settings()
        _llm_proxy = LLMProxy(demo_mode=settings.demo_mode, api_key=settings.groq_api_key if hasattr(settings, 'groq_api_key') else None)
    return _llm_proxy


# ─── Request / Response Models ───────────────────────────

class CheckRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    use_case_slug: str = Field(default="support-copilot", min_length=1)
    user_id: str = Field(default="anonymous", min_length=1, max_length=120)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CheckResponse(BaseModel):
    response: str = ""
    action: str
    risk_level: str = ""
    confidence: float = 0
    detector_results: dict[str, Any] = Field(default_factory=dict)
    redacted_prompt: str | None = None
    rationale: str = ""
    audit_log_id: str | None = None
    simulated: bool = False
    safety_metadata: dict[str, Any] = Field(default_factory=dict)


# ─── Helpers ─────────────────────────────────────────────

_ACTION_TO_DB = {
    "ALLOW": "allow", "REDACT": "redact", "FLAG": "review", "BLOCK": "block",
    "allow": "allow", "redact": "redact", "review": "review", "block": "block",
}
_RISK_TO_DB = {
    "LOW": "low", "MEDIUM": "medium", "HIGH": "high", "CRITICAL": "critical",
    "low": "low", "medium": "medium", "high": "high", "critical": "critical",
}


def _to_db_action(action: Any) -> str:
    val = action.value if hasattr(action, "value") else str(action)
    return _ACTION_TO_DB.get(val.upper().strip(), val.lower())


def _to_db_risk(score: float) -> str:
    if score >= 0.8:
        return "critical"
    if score >= 0.6:
        return "high"
    if score >= 0.35:
        return "medium"
    return "low"


def _finding_to_dict(f) -> dict:
    return {
        "type": f.finding_type,
        "severity": f.severity.value if hasattr(f.severity, "value") else str(f.severity),
        "text_span": f.text_span,
        "start_offset": f.start_offset,
        "end_offset": f.end_offset,
        "explanation": f.explanation,
        "suggested_replacement": f.suggested_replacement,
    }


def _result_to_dict(r: DetectionResult) -> dict:
    return {
        "detector": r.detector_name,
        "triggered": r.triggered,
        "score": r.confidence_score,
        "risk_category": r.risk_category,
        "findings": [_finding_to_dict(f) for f in r.findings],
        "processing_time_ms": r.processing_time_ms,
    }


def _build_policy_config_from_db(config_json: dict | str, policy_name: str = "default") -> PolicyConfig:
    """Convert a DB policy config_json into a PolicyConfig for the DecisionEngine."""
    import json as _json
    if isinstance(config_json, str):
        try:
            config_json = _json.loads(config_json)
        except (_json.JSONDecodeError, TypeError):
            config_json = {}
    detectors = {}
    raw_detectors = config_json.get("detectors", {})
    for name, det_conf in raw_detectors.items():
        if isinstance(det_conf, dict):
            action_str = det_conf.get("action_on_trigger", "FLAG").upper()
            action_map = {"ALLOW": Action.ALLOW, "REDACT": Action.REDACT, "FLAG": Action.FLAG, "BLOCK": Action.BLOCK}
            detectors[name] = DetectorPolicyConfig(
                enabled=det_conf.get("enabled", True),
                threshold=det_conf.get("threshold", 0.5),
                action_on_trigger=action_map.get(action_str, Action.FLAG),
                escalate_above=det_conf.get("escalate_above", 0.9),
                use_ai_judge=det_conf.get("use_ai_judge", False),
            )

    thresholds = config_json.get("thresholds", {})
    return PolicyConfig(
        policy_id=config_json.get("policy_id", policy_name),
        policy_name=policy_name,
        detectors=detectors,
        aggregation=config_json.get("aggregation", "highest_severity"),
        allow_below=config_json.get("allow_below", thresholds.get("review", 0.3)),
        block_above=config_json.get("block_above", thresholds.get("block", 0.7)),
        instant_block_on=config_json.get("instant_block_on", ["toxicity"]),
        block_response=config_json.get("block_response", "I'm sorry, I can't provide that information. Please contact a human agent for assistance."),
    )


async def require_api_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    settings = get_settings()
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")
    return x_api_key


# ─── Core Check Implementation ───────────────────────────

async def _check_impl(payload: CheckRequest, should_audit: bool) -> CheckResponse:
    start_time = time.perf_counter()

    # 1. Resolve use case and policy from DB
    use_case = await database.get_use_case_by_slug(payload.use_case_slug)
    db_policy = await database.get_policy_for_use_case(use_case["id"]) if use_case else None
    policy_config_json = db_policy.get("config_json", {}) if db_policy else {}
    policy_name = db_policy.get("name", "default") if db_policy else "default"

    # 2. Get LLM response (demo mode returns canned responses)
    llm_proxy = _get_llm_proxy()
    llm_response = await llm_proxy.get_response(payload.prompt)

    # 3. Build PolicyConfig for DecisionEngine
    policy_config = _build_policy_config_from_db(policy_config_json, policy_name)

    # 4. Run detection pipeline (all 5 detectors in parallel)
    geography = payload.metadata.get("user_geography", "US") if payload.metadata else "US"
    context = DetectionContext(
        use_case_id=use_case["slug"] if use_case else payload.use_case_slug,
        geography=geography,
    )
    pipeline = _get_detection_pipeline()
    detection_results = await pipeline.run(
        text=llm_response,
        context=context,
        timeout_ms=policy_config.latency_budget_ms,
    )

    # 5. Run decision engine
    decision_engine = _get_decision_engine()
    decision = decision_engine.decide(
        detection_results=detection_results,
        policy=policy_config,
        original_response=llm_response,
    )

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    # 6. Map to DB values
    db_action = _to_db_action(decision.action)
    db_risk = _to_db_risk(decision.risk_score)
    confidence = decision.risk_score

    # 7. Build detector results dict for response and audit
    detector_results_dict = {}
    for r in detection_results:
        detector_results_dict[r.detector_name] = _result_to_dict(r)

    # 8. Audit log
    audit_log_id = None
    if should_audit:
        audit_logger = AuditLogger()
        audit_log = await audit_logger.log_check(
            prompt=payload.prompt,
            action=db_action,
            risk_level=db_risk,
            confidence=confidence,
            detector_results=detector_results_dict,
            user_id=payload.user_id,
            use_case_id=use_case["id"] if use_case else None,
            policy_id=db_policy["id"] if db_policy else None,
            metadata=payload.metadata,
            response_preview=llm_response[:500] if llm_response else "",
        )
        audit_log_id = audit_log["id"]

    # 9. Build findings summary
    findings = []
    for r in detection_results:
        if r.triggered:
            for f in r.findings:
                findings.append({
                    "detector": r.detector_name,
                    "type": f.finding_type,
                    "severity": f.severity.value,
                    "text_span": f.text_span,
                })

    # 10. Build response
    final_response = decision.final_response
    redacted_prompt = None
    if decision.action == Action.REDACT:
        # Find PII redactions
        for r in detection_results:
            if r.detector_name == "pii" and r.triggered:
                for f in r.findings:
                    if f.suggested_replacement:
                        redacted_prompt = payload.prompt.replace(f.text_span, f.suggested_replacement)
                break

    return CheckResponse(
        response=final_response,
        action=db_action,
        risk_level=db_risk,
        confidence=confidence,
        detector_results=detector_results_dict,
        redacted_prompt=redacted_prompt,
        rationale=decision.rationale,
        audit_log_id=audit_log_id,
        simulated=not should_audit,
        safety_metadata={
            "overall_risk_score": decision.risk_score,
            "detectors": {
                name: {
                    "triggered": det.get("triggered", False),
                    "score": det.get("score", 0),
                    "findings": det.get("findings", []),
                }
                for name, det in detector_results_dict.items()
            },
            "policy_applied": policy_name,
            "decision_rationale": decision.rationale,
            "audit_id": audit_log_id or f"sim-{payload.prompt[:8]}",
            "latency_ms": round(elapsed_ms, 1),
            "findings": findings,
            "response_modified": decision.response_modified,
        },
    )


# ─── API Endpoints ───────────────────────────────────────

@router.post("/check", response_model=CheckResponse)
async def check_prompt(payload: CheckRequest, api_key: str = Depends(require_api_key)) -> CheckResponse:
    return await _check_impl(payload, should_audit=True)


@router.post("/check/simulate", response_model=CheckResponse)
async def simulate_check(payload: CheckRequest) -> CheckResponse:
    return await _check_impl(payload, should_audit=False)
