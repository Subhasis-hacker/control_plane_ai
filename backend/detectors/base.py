"""
ControlPlane.ai — Shared Detection Models
==========================================
Base classes and data models used by all detectors and engines.
Person 2 (Backend API) imports these models directly.
"""

from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
import time


# ─── Enums ──────────────────────────────────────────────

class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Action(str, Enum):
    ALLOW = "ALLOW"
    REDACT = "REDACT"
    FLAG = "FLAG"
    BLOCK = "BLOCK"


# ─── Detection Models ──────────────────────────────────

class Finding(BaseModel):
    """A single detection finding (e.g., one PII match, one bias pattern)."""
    finding_type: str                          # e.g., "ssn", "email", "gender_bias"
    severity: Severity
    text_span: str                             # The problematic text
    start_offset: int                          # Character offset in source text
    end_offset: int
    explanation: str                           # Human-readable explanation
    suggested_replacement: Optional[str] = None  # For redaction


class DetectionResult(BaseModel):
    """Output from a single detector."""
    detector_name: str                         # "pii", "bias", "hallucination", "toxicity", "policy"
    triggered: bool                            # Did this detector find issues?
    confidence_score: float = Field(ge=0.0, le=1.0)  # 0.0 to 1.0
    risk_category: str                         # Same as detector_name
    findings: List[Finding] = []               # Specific findings
    processing_time_ms: float = 0.0            # How long this detector took


class DetectionContext(BaseModel):
    """Context passed to each detector for geography/use-case awareness."""
    use_case_id: str
    geography: str = "US"                      # "US", "EU", "IN" (India)
    conversation_id: Optional[str] = None
    turn_number: int = 1
    source_documents: List[str] = []           # Document IDs for hallucination verification
    session_risk_accumulator: float = 0.0      # Accumulated risk from prior turns


# ─── Policy Models ─────────────────────────────────────

class DetectorPolicyConfig(BaseModel):
    """Policy configuration for a single detector."""
    enabled: bool = True
    threshold: float = 0.5                     # Score above this → triggered
    action_on_trigger: Action = Action.FLAG    # What to do when triggered
    escalate_above: float = 0.9                # Score above this → escalate
    use_ai_judge: bool = False                 # Enable expensive AI-as-judge
    config: Dict[str, Any] = {}                # Detector-specific config


class PolicyConfig(BaseModel):
    """Full policy configuration for a use case + geography."""
    policy_id: str
    policy_name: str
    detectors: Dict[str, DetectorPolicyConfig] = {}  # keyed by detector name
    aggregation: str = "highest_severity"      # "highest_severity" | "weighted_average" | "any_trigger"
    detector_weights: Dict[str, float] = {}    # weights for weighted_average
    allow_below: float = 0.3                   # Score < this → ALLOW
    block_above: float = 0.7                   # Score > this → BLOCK
    instant_block_on: List[str] = ["toxicity"] # Detectors that cause instant BLOCK
    latency_budget_ms: int = 500
    block_response: str = "I'm sorry, I can't provide that information. Please contact a human agent for assistance."


# ─── Decision Models ───────────────────────────────────

class CheckDecision(BaseModel):
    """Final decision output from the DecisionEngine."""
    action: Action
    final_response: str                        # The response to return (may be modified)
    original_response: str                     # Original LLM response before modification
    risk_score: float = Field(ge=0.0, le=1.0)  # Aggregate risk score
    rationale: str                             # Human-readable decision explanation
    detector_results: List[DetectionResult] = []  # Full detector outputs
    policy_id: str = ""                        # Which policy was applied
    response_modified: bool = False            # Was the response altered?


# ─── Feedback Models ───────────────────────────────────

class ThresholdAdjustment(BaseModel):
    """Recommendation to adjust a detector threshold."""
    detector_name: str
    previous_threshold: float
    new_threshold: float
    adjustment_reason: str
    triggered_by: str = "auto"                 # "auto" or reviewer ID


# ─── Base Detector Class ──────────────────────────────

class BaseDetector(ABC):
    """Abstract base class for all detectors."""
    name: str = "base"
    version: str = "1.0.0"

    @abstractmethod
    async def detect(self, text: str, context: DetectionContext) -> DetectionResult:
        """
        Run detection on the given text.

        Args:
            text: The text to analyze (usually the LLM response).
            context: Detection context with use case, geography, etc.

        Returns:
            DetectionResult with findings and confidence score.
        """
        pass

    def _empty_result(self, processing_time_ms: float = 0.0) -> DetectionResult:
        """Return a clean (no issues found) result."""
        return DetectionResult(
            detector_name=self.name,
            triggered=False,
            confidence_score=0.0,
            risk_category=self.name,
            findings=[],
            processing_time_ms=processing_time_ms,
        )
