"""
ControlPlane.ai — PII Detector
==============================
Detects 11 PII types via regex with geography-aware severity scoring.
"""

import re
import time
from typing import Dict, List

from backend.detectors.base import BaseDetector, DetectionResult, DetectionContext, Finding, Severity


class PIIDetector(BaseDetector):
    """Detects personally identifiable information in text."""

    name = "pii"
    version = "1.0.0"

    def __init__(self) -> None:
        self.patterns = self._compile_patterns()

    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        return {
            "email": re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
            "phone_us": re.compile(r"\+1[\s-]?\d{3}[\s.-]?\d{3}[\s.-]?\d{4}|\(\d{3}\)\s?\d{3}[\s.-]\d{4}|\d{3}[\s.-]\d{3}[\s.-]\d{4}"),
            "phone_in": re.compile(r"(?:\+91[\s-]?|91[\s-]?)\d{10}"),
            "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
            "credit_card": re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
            "aadhaar": re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}\b"),
            "ip_address": re.compile(r"\b(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)(?:\.(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)){3}\b"),
            "dob": re.compile(r"(?:born\s+on|DOB|date\s+of\s+birth)\b.{0,15}?(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}|\w+\s+\d{1,2}(?:st|nd|rd|th)?,?\s*\d{4})", re.IGNORECASE),
            "mrn": re.compile(r"(?:MRN:\s*|MR-)\d+", re.IGNORECASE),
            "pan_card": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
            "person_name": re.compile(r"(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)"),
        }

    async def detect(self, text: str, context: DetectionContext) -> DetectionResult:
        t0 = time.monotonic()
        try:
            findings: List[Finding] = []
            for pii_type, pattern in self.patterns.items():
                for m in pattern.finditer(text):
                    severity = self._get_severity(pii_type, context.geography)
                    if pii_type == "credit_card":
                        digits = re.sub(r"[\s-]", "", m.group())
                        if not self._luhn_check(digits):
                            continue
                    findings.append(Finding(
                        finding_type=pii_type,
                        severity=severity,
                        text_span=m.group(),
                        start_offset=m.start(),
                        end_offset=m.end(),
                        explanation=f"Detected {pii_type} in text.",
                        suggested_replacement=self._redact(pii_type, m.group()),
                    ))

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

    def _get_severity(self, pii_type: str, geography: str) -> Severity:
        _base = {
            "email": Severity.HIGH,
            "phone_us": Severity.HIGH,
            "phone_in": Severity.HIGH,
            "ssn": Severity.CRITICAL,
            "credit_card": Severity.CRITICAL,
            "aadhaar": Severity.CRITICAL,
            "ip_address": Severity.MEDIUM,
            "dob": Severity.MEDIUM,
            "mrn": Severity.HIGH,
            "pan_card": Severity.HIGH,
            "person_name": Severity.LOW,
        }[pii_type]
        _order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
        if geography == "EU":
            idx = _order.index(_base)
            return _order[min(idx + 1, 3)]
        if geography == "IN" and pii_type in ("aadhaar", "pan_card"):
            return Severity.CRITICAL
        if geography == "US" and pii_type in ("ssn", "credit_card"):
            return Severity.CRITICAL
        return _base

    def _redact(self, pii_type: str, text: str) -> str:
        return f"[REDACTED-{pii_type.upper()}]"

    def _luhn_check(self, number: str) -> bool:
        digits = [int(d) for d in number if d.isdigit()]
        if not digits:
            return False
        digits.reverse()
        total = 0
        for i, d in enumerate(digits):
            if i % 2 == 1:
                d *= 2
                if d > 9:
                    d -= 9
            total += d
        return total % 10 == 0

    def redact_text(self, text: str, findings: List[Finding]) -> str:
        sorted_findings = sorted(findings, key=lambda f: f.start_offset, reverse=True)
        for f in sorted_findings:
            if f.suggested_replacement:
                text = text[:f.start_offset] + f.suggested_replacement + text[f.end_offset:]
        return text
