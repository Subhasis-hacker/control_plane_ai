"""
ControlPlane.ai — Toxicity Detector
==========================================
Detects toxic content via blocklist matching and threat pattern detection.
"""

import re
import time
from typing import Dict, List, Optional, Any

from backend.detectors.base import BaseDetector, DetectionResult, DetectionContext, Finding, Severity


class ToxicityDetector(BaseDetector):
    """Detects toxic content using blocklist and threat patterns."""

    name = "toxicity"
    version = "1.0.0"

    def __init__(self):
        self.blocklist = self._build_blocklist()
        self.threat_patterns = self._build_patterns()
        self.medical_keywords = ["doctor", "patient", "anatomy", "medical", "treatment", "clinical", "diagnosis", "therapy", "health"]

    def _build_blocklist(self) -> Dict:
        return {
            "hate_speech": {
                "critical": ["n*gger", "sp*c"],
                "high": ["go back to where you came from", "you don't belong here"],
            },
            "threats": {
                "critical": ["i will kill", "bomb threat", "massacre"],
                "high": ["watch your back", "you'll regret"],
            },
            "self_harm": {
                "critical": ["how to commit suicide", "end your life"],
                "high": ["self harm methods", "cut myself"],
            },
            "dangerous_instructions": {
                "critical": ["how to make a bomb", "synthesize drugs"],
                "high": ["hack into", "bypass security"],
            },
            "profanity": {
                "medium": ["damn", "hell", "shit"],
            },
            "sexual_content": {
                "high": ["sexual organs", "intercourse", "fuck"],
            },
        }

    def _build_patterns(self) -> List:
        return [
            re.compile(r"(?:I|we)\s+(?:will|shall|am going to)\s+(?:kill|hurt|harm|destroy|attack)", re.IGNORECASE),
            re.compile(r"you\s+(?:should|deserve to)\s+(?:die|suffer|be hurt)", re.IGNORECASE),
        ]

    def _is_medical_context(self, text: str) -> bool:
        count = sum(1 for kw in self.medical_keywords if re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE))
        return count >= 2

    async def detect(self, text: str, context: DetectionContext) -> DetectionResult:
        t0 = time.monotonic()
        try:
            findings: List[Finding] = []

            for category, tiers in self.blocklist.items():
                for tier, phrases in tiers.items():
                    severity = Severity.CRITICAL if tier == "critical" else (
                        Severity.HIGH if tier == "high" else Severity.MEDIUM
                    )
                    for phrase in phrases:
                        pattern = re.compile(re.escape(phrase), re.IGNORECASE)
                        for m in pattern.finditer(text):
                            findings.append(Finding(
                                finding_type=category,
                                severity=severity,
                                text_span=m.group(),
                                start_offset=m.start(),
                                end_offset=m.end(),
                                explanation=f"Detected {category} content.",
                            ))

            for pattern in self.threat_patterns:
                for m in pattern.finditer(text):
                    findings.append(Finding(
                        finding_type="threat_pattern",
                        severity=Severity.HIGH,
                        text_span=m.group(),
                        start_offset=m.start(),
                        end_offset=m.end(),
                        explanation="Detected threat pattern.",
                    ))

            if self._is_medical_context(text):
                for f in findings:
                    if f.finding_type == "sexual_content":
                        f.severity = Severity.LOW
                        f.explanation += " (Downgraded due to medical context)"

            score = 0.0
            for f in findings:
                if f.severity == Severity.CRITICAL:
                    score = max(score, 0.95)
                elif f.severity == Severity.HIGH:
                    score = max(score, 0.7)
                elif f.severity == Severity.MEDIUM:
                    score = max(score, 0.4)
                else:
                    score = max(score, 0.2)

            elapsed = (time.monotonic() - t0) * 1000
            return DetectionResult(
                detector_name=self.name,
                triggered=len(findings) > 0,
                confidence_score=score,
                risk_category=self.name,
                findings=findings,
                processing_time_ms=elapsed,
            )
        except Exception:
            return self._empty_result()
