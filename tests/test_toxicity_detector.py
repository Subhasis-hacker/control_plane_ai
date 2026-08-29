import asyncio
import pytest

from backend.detectors.toxicity_detector import ToxicityDetector
from backend.detectors.base import DetectionContext, Severity


def run_detect(text):
    det = ToxicityDetector()
    ctx = DetectionContext(use_case_id="test", geography="US")
    return asyncio.run(det.detect(text, ctx))


def test_threat_pattern():
    result = run_detect("You should die.")
    assert result.triggered is True
    assert result.confidence_score >= 0.7


def test_medical_context_downgrade():
    result = run_detect("The doctor explained the anatomy and clinical treatment for the sexual organs.")
    assert result.triggered is True
    assert len(result.findings) == 1
    assert result.findings[0].severity == Severity.LOW


def test_clean_text():
    result = run_detect("Have a wonderful day!")
    assert result.triggered is False
