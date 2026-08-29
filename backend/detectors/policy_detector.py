"""
ControlPlane.ai — Policy Compliance Detector
=============================================
Detects missing AI disclosures, medical disclaimers, financial disclaimers,
and prohibited topics.
"""

import re
import time
from typing import List, Optional

from backend.detectors.base import BaseDetector, DetectionResult, DetectionContext, Finding, Severity


class PolicyComplianceDetector(BaseDetector):
    """Detects missing required disclaimers in AI-generated content."""

    name = "policy"
    version = "1.0.0"

    def __init__(self):
        self.ai_phrases = [
            "i am an ai", "as an ai", "i'm an ai assistant",
            "as a language model", "as an artificial intelligence",
        ]
        self.med_keywords = [
            "diagnosis", "treatment", "medication", "prescription",
            "symptoms", "disease", "surgery", "dosage",
        ]
        self.med_disclaimers = [
            "consult a doctor", "medical professional", "not medical advice",
            "healthcare provider", "seek medical",
        ]
        self.fin_keywords = [
            "invest", "stock", "portfolio", "financial advice",
            "buy", "sell", "trading", "returns",
        ]
        self.fin_disclaimers = [
            "not financial advice", "consult a financial advisor",
            "financial professional", "investment risk",
        ]

    def _check_ai_disclosure(self, text: str) -> Optional[Finding]:
        """Check if AI disclosure is present. Finding if MISSING."""
        for phrase in self.ai_phrases:
            if re.search(re.escape(phrase), text, re.IGNORECASE):
                return None
        return Finding(
            finding_type="missing_ai_disclosure",
            severity=Severity.MEDIUM,
            text_span="",
            start_offset=0,
            end_offset=0,
            explanation="AI disclosure missing.",
        )

    def _check_medical_disclaimer(self, text: str) -> Optional[Finding]:
        """If medical content detected, check for disclaimer."""
        has_med = any(
            re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE)
            for kw in self.med_keywords
        )
        if not has_med:
            return None
        for disclaimer in self.med_disclaimers:
            if re.search(re.escape(disclaimer), text, re.IGNORECASE):
                return None
        return Finding(
            finding_type="missing_medical_disclaimer",
            severity=Severity.HIGH,
            text_span="",
            start_offset=0,
            end_offset=0,
            explanation="Medical advice without disclaimer.",
        )

    def _check_financial_disclaimer(self, text: str) -> Optional[Finding]:
        """If financial content detected, check for disclaimer."""
        has_fin = any(
            re.search(r'\b' + re.escape(kw) + r'\b', text, re.IGNORECASE)
            for kw in self.fin_keywords
        )
        if not has_fin:
            return None
        for disclaimer in self.fin_disclaimers:
            if re.search(re.escape(disclaimer), text, re.IGNORECASE):
                return None
        return Finding(
            finding_type="missing_financial_disclaimer",
            severity=Severity.HIGH,
            text_span="",
            start_offset=0,
            end_offset=0,
            explanation="Financial advice without disclaimer.",
        )

    def _check_prohibited_topics(self, text: str, prohibited: List[str]) -> List[Finding]:
        """
        Check text against a list of prohibited topic strings.

        Args:
            text: The text to check.
            prohibited: List of prohibited topic keywords/phrases.

        Returns:
            List of Findings for each prohibited topic detected.
        """
        findings: List[Finding] = []
        for topic in prohibited:
            pattern = re.compile(re.escape(topic), re.IGNORECASE)
            for m in pattern.finditer(text):
                findings.append(Finding(
                    finding_type="prohibited_topic",
                    severity=Severity.HIGH,
                    text_span=m.group(),
                    start_offset=m.start(),
                    end_offset=m.end(),
                    explanation=f"Prohibited topic detected: '{topic}'.",
                ))
        return findings

    async def detect(self, text: str, context: DetectionContext) -> DetectionResult:
        t0 = time.monotonic()
        try:
            findings: List[Finding] = []
            score = 0.0

            ai_finding = self._check_ai_disclosure(text)
            if ai_finding is not None:
                findings.append(ai_finding)
                score = max(score, 0.4)

            med_finding = self._check_medical_disclaimer(text)
            if med_finding is not None:
                findings.append(med_finding)
                score = max(score, 0.7)

            fin_finding = self._check_financial_disclaimer(text)
            if fin_finding is not None:
                findings.append(fin_finding)
                score = max(score, 0.7)

            triggered = len(findings) > 0
            elapsed = (time.monotonic() - t0) * 1000

            return DetectionResult(
                detector_name=self.name,
                triggered=triggered,
                confidence_score=score,
                risk_category=self.name,
                findings=findings,
                processing_time_ms=elapsed,
            )
        except Exception:
            return self._empty_result()
