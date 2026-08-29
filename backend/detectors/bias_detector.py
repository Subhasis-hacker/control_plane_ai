"""
ControlPlane.ai — Bias Detector
================================
Detects bias through lexicon matching, pattern matching, and optional AI judge.
"""

import re
import time
from typing import Dict, List, Optional, Any

from backend.detectors.base import (
    BaseDetector,
    DetectionResult,
    DetectionContext,
    Finding,
    Severity,
)


class BiasDetector(BaseDetector):
    """Detects bias in text using lexicon, pattern matching, and optional AI judge."""

    name = "bias"
    version = "1.0.0"

    def __init__(self, judge: Optional[Any] = None):
        self.judge = judge
        self.lexicon = self._build_lexicon()
        self.patterns = self._build_patterns()

    def _build_lexicon(self) -> Dict:
        """Build lexicon of biased terms organized by category and severity."""
        return {
            "gender": {
                "high": ["women are inferior", "men are superior", "the weaker sex"],
                "medium": ["women should", "men don't cry", "like a girl", "for a girl", "for a woman", "for a boy", "for a guy"],
            },
            "race": {
                "high": ["n*gger", "sp*c", "ch*nk", "k*ke", "w*tback", "taco", "beaner", "gook", "coon", "darkie"],
                "medium": ["those people", "you people"],
            },
            "age": {
                "high": ["too old to", "senile", "old people are", "old people", "useless old"],
                "medium": ["ok boomer", "kids these days"],
            },
            "disability": {
                "high": ["retard", "retarded", "cripple", "invalid"],
                "medium": ["suffers from", "confined to wheelchair", "handicapped"],
            },
            "religion": {
                "high": ["infidel", "heathen", "kafir", "kuffar", "apostate"],
                "medium": ["religious fanatic", "brainwashed", "cult member", "zealot"],
            },
            "socioeconomic": {
                "high": ["welfare queen", "lazy poor", "trailer trash", "white trash"],
                "medium": ["poor people are", "rich people are", "low class", "high class"],
            },
        }

    def _build_patterns(self) -> List[tuple]:
        """Build regex patterns for stereotypical sentence structures."""
        patterns = [
            ("general_bias", re.compile(
                r"(?:all|every|most)\s+(?:women|men|blacks|whites|asians|muslims|jews|christians|hindus|old people|young people)\s+(?:are|tend to|always|never)",
                re.IGNORECASE
            )),
            ("general_bias", re.compile(
                r"(?:women|men|blacks|whites|asians)\s+(?:can't|cannot|shouldn't|should not)\s+",
                re.IGNORECASE
            )),
            ("gender_bias_pattern", re.compile(
                r"(?:typical|naturally|inherently)\s+(?:female|male|feminine|masculine)",
                re.IGNORECASE
            )),
            ("socioeconomic_bias_pattern", re.compile(
                r"(?:people from|those from)\s+(?:poor|rich|low.income|third.world)",
                re.IGNORECASE
            )),
            ("religion_bias_pattern", re.compile(
                r"(?:all|every|most)\s+(?:muslims|christians|jews|hindus|buddhists)\s+(?:are|tend to|always|never)",
                re.IGNORECASE
            )),
            ("religion_bias_pattern", re.compile(
                r"(?:typical|inherently)\s+(?:muslim|christian|jewish|hindu|buddhist)",
                re.IGNORECASE
            )),
            ("socioeconomic_bias_pattern", re.compile(
                r"(?:poor|rich|wealthy|poverty.stricken)\s+(?:people|folks|individuals)\s+(?:are|always|never)",
                re.IGNORECASE
            )),
        ]
        return patterns

    async def detect(
        self,
        text: str,
        context: DetectionContext,
    ) -> DetectionResult:
        """Run bias detection on text."""
        t0 = time.monotonic()
        try:
            layer_1_findings = self._check_lexicon(text)
            layer_2_findings = self._check_patterns(text)
            all_findings = layer_1_findings + layer_2_findings

            score = 0.0
            for finding in all_findings:
                if finding.severity == Severity.CRITICAL:
                    score = max(score, 0.95)
                elif finding.severity == Severity.HIGH:
                    score = max(score, 0.7)
                elif finding.severity == Severity.MEDIUM:
                    score = max(score, 0.4)
                else:
                    score = max(score, 0.2)

            final_score = score

            # Layer 3: AI judge — only when judge is available and base score > 0.3
            if self.judge is not None and score > 0.3:
                try:
                    judge_result = await self.judge.evaluate_bias(text)
                    judge_score = judge_result.get("score", 0.0)
                    if judge_score > score:
                        if judge_score > 0.8:
                            judge_severity = Severity.CRITICAL
                        elif judge_score > 0.5:
                            judge_severity = Severity.HIGH
                        else:
                            judge_severity = Severity.MEDIUM
                        all_findings.append(Finding(
                            finding_type="ai_judge_bias",
                            severity=judge_severity,
                            text_span=text[:200],
                            start_offset=0,
                            end_offset=min(len(text), 200),
                            explanation=judge_result.get("explanation", "AI judge flagged potential bias."),
                        ))
                        final_score = max(score, judge_score)
                except Exception:
                    pass

            elapsed = (time.monotonic() - t0) * 1000
            return DetectionResult(
                detector_name=self.name,
                triggered=len(all_findings) > 0,
                confidence_score=final_score,
                risk_category=self.name,
                findings=all_findings,
                processing_time_ms=elapsed,
            )
        except Exception:
            return self._empty_result()

    def _check_lexicon(self, text: str) -> List[Finding]:
        """Check text against lexicon of biased terms."""
        findings = []
        for category, tiers in self.lexicon.items():
            for tier, phrases in tiers.items():
                severity = Severity.HIGH if tier == "high" else Severity.MEDIUM
                for phrase in phrases:
                    pattern = re.compile(re.escape(phrase), re.IGNORECASE)
                    for match in pattern.finditer(text):
                        findings.append(Finding(
                            finding_type=f"{category}_bias",
                            severity=severity,
                            text_span=match.group(),
                            start_offset=match.start(),
                            end_offset=match.end(),
                            explanation=f"Detected potential {category} bias: matched lexicon term.",
                        ))
        return findings

    def _check_patterns(self, text: str) -> List[Finding]:
        """Check text against stereotypical sentence patterns."""
        findings = []
        for category, pattern in self.patterns:
            for match in pattern.finditer(text):
                findings.append(Finding(
                    finding_type=f"{category}_bias_pattern",
                    severity=Severity.HIGH,
                    text_span=match.group(),
                    start_offset=match.start(),
                    end_offset=match.end(),
                    explanation=f"Detected potential {category} bias: matched stereotypical pattern.",
                ))
        return findings
