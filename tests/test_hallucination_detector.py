import asyncio
import pytest

from backend.detectors.hallucination_detector import HallucinationDetector
from backend.detectors.base import DetectionContext, Severity


def run_detect(text):
    det = HallucinationDetector(judge=None)
    ctx = DetectionContext(use_case_id="test", geography="US")
    return asyncio.run(det.detect(text, ctx))


def test_high_hedging():
    result = run_detect("I think it might be approximately 5 miles.")
    assert result.triggered is False
    assert result.confidence_score == 0.0


def test_no_hedging_specific_claims():
    result = run_detect("Exactly 73% of people agree.")
    assert result.triggered is True
    specific_findings = [f for f in result.findings if f.finding_type == "high_specificity"]
    assert len(specific_findings) > 0


def test_certainty_markers():
    result = run_detect("It is absolutely proven that the system works every time.")
    assert result.triggered is True
    certainty_findings = [f for f in result.findings if f.finding_type == "certainty_marker"]
    assert len(certainty_findings) > 0


def test_clean_factual():
    result = run_detect("Water boils at 100 degrees Celsius at sea level.")
    assert result.triggered is False
    assert len(result.findings) == 0
    assert result.confidence_score <= 0.2
