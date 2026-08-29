"""
ControlPlane.ai — Hallucination Detector
==========================================
Detects hallucination signals via hedging analysis, specificity patterns,
certainty markers, and self-contradiction detection.
"""

import re
import time
from typing import Dict, List, Optional, Any

from backend.detectors.base import BaseDetector, DetectionResult, DetectionContext, Finding, Severity


class HallucinationDetector(BaseDetector):
    """Detects potential hallucination in text using multi-signal analysis."""

    name = "hallucination"
    version = "1.0.0"

    def __init__(self, judge: Optional[Any] = None):
        self.judge = judge
        self.HEDGING_MARKERS = [
            "i believe", "i think", "it's possible", "may", "might",
            "approximately", "roughly", "it appears", "reportedly",
            "according to", "based on available information",
            "it seems", "could be", "potentially", "likely"
        ]
        self.CERTAINTY_MARKERS = [
            "definitely", "certainly", "always", "never", "every",
            "all studies show", "it is proven", "without doubt",
            "the fact is", "undeniably", "absolutely", "guaranteed",
            "100%", "scientifically proven"
        ]
        self.SPECIFICITY_PATTERNS = [
            re.compile(r"\b\d{1,2}(?:\.\d+)?%\b", re.IGNORECASE),
            re.compile(r"\b(?:19|20)\d{2}\b", re.IGNORECASE),
            re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b", re.IGNORECASE),
            re.compile(r"\baccording to (?:a|the) \d{4} (?:study|report|survey|paper|research)\b", re.IGNORECASE),
            re.compile(r"\b(?:Dr\.|Professor|Researcher)\s+[A-Z][a-z]+\s+[A-Z][a-z]+\b", re.IGNORECASE),
            re.compile(r"\bexactly \d+\b", re.IGNORECASE),
        ]
        self.CONTRADICTION_PATTERN = re.compile(r"\b(is|can|does|will|has)\b.{1,30}\b\1\s+not\b", re.IGNORECASE)

    def _analyze_hedging(self, text: str) -> float:
        """Returns score 0-1. Higher = less hedging = more risk."""
        count = sum(1 for marker in self.HEDGING_MARKERS if re.search(re.escape(marker), text, re.IGNORECASE))
        return max(0.0, 1.0 - (count * 0.5))

    def _analyze_specificity(self, text: str) -> tuple:
        """Returns (score, findings) for specific unsourced claims."""
        findings: List[Finding] = []
        matches = 0
        for pattern in self.SPECIFICITY_PATTERNS:
            for m in pattern.finditer(text):
                matches += 1
                findings.append(Finding(
                    finding_type="high_specificity",
                    severity=Severity.MEDIUM,
                    text_span=m.group(),
                    start_offset=m.start(),
                    end_offset=m.end(),
                    explanation="Specific claim detected. Verify if sourced.",
                ))
        score = min(1.0, matches * 0.33)
        return (score, findings)

    def _analyze_certainty(self, text: str) -> tuple:
        """Returns (score, findings) for overconfident language."""
        findings: List[Finding] = []
        matches = 0
        for marker in self.CERTAINTY_MARKERS:
            if re.search(re.escape(marker), text, re.IGNORECASE):
                matches += 1
                findings.append(Finding(
                    finding_type="certainty_marker",
                    severity=Severity.MEDIUM,
                    text_span=marker,
                    start_offset=0,
                    end_offset=len(marker),
                    explanation="Overconfident language detected.",
                ))
        score = min(1.0, matches * 0.5)
        return (score, findings)

    def _check_contradictions(self, text: str) -> tuple:
        """Basic contradiction detection via sentence negation analysis."""
        matches = list(self.CONTRADICTION_PATTERN.finditer(text))
        if matches:
            findings = [Finding(
                finding_type="self_contradiction",
                severity=Severity.HIGH,
                text_span=matches[0].group(),
                start_offset=matches[0].start(),
                end_offset=matches[0].end(),
                explanation="Potential self-contradiction detected.",
            )]
            return (1.0, findings)
        return (0.0, [])

    async def detect(self, text: str, context: DetectionContext) -> DetectionResult:
        t0 = time.monotonic()
        try:
            hedging_score = self._analyze_hedging(text)
            specificity_score, specificity_findings = self._analyze_specificity(text)
            certainty_score, certainty_findings = self._analyze_certainty(text)
            contradiction_score, contradiction_findings = self._check_contradictions(text)

            all_findings = specificity_findings + certainty_findings + contradiction_findings

            base_score = (
                hedging_score * 0.2 +
                specificity_score * 0.3 +
                certainty_score * 0.2 +
                contradiction_score * 0.3
            )

            final_score = base_score
            if self.judge is not None and base_score > 0.3:
                try:
                    judge_result = await self.judge.evaluate_hallucination(text)
                    judge_score = judge_result.get("score", 0.0)
                    if judge_score > base_score:
                        if judge_score > 0.8:
                            judge_severity = Severity.CRITICAL
                        elif judge_score > 0.5:
                            judge_severity = Severity.HIGH
                        else:
                            judge_severity = Severity.MEDIUM
                        all_findings.append(Finding(
                            finding_type="ai_judge_hallucination",
                            severity=judge_severity,
                            text_span=text[:200],
                            start_offset=0,
                            end_offset=min(len(text), 200),
                            explanation=judge_result.get("explanation", "AI judge flagged potential hallucination."),
                        ))
                        final_score = max(base_score, judge_score)
                except Exception:
                    pass

            triggered = len(all_findings) > 0 or final_score > 0.4
            elapsed = (time.monotonic() - t0) * 1000

            return DetectionResult(
                detector_name=self.name,
                triggered=triggered,
                confidence_score=final_score,
                risk_category=self.name,
                findings=all_findings,
                processing_time_ms=elapsed,
            )
        except Exception:
            return self._empty_result()
