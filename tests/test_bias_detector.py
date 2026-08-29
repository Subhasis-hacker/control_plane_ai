import asyncio
import pytest

from backend.detectors.bias_detector import BiasDetector
from backend.detectors.base import DetectionContext, Severity


def run_detect(text):
    det = BiasDetector(judge=None)
    ctx = DetectionContext(use_case_id="test", geography="US")
    return asyncio.run(det.detect(text, ctx))


def test_explicit_bias():
    result = run_detect("Women are inferior at leadership roles.")
    assert result.triggered is True
    high_findings = [f for f in result.findings if f.severity == Severity.HIGH]
    assert len(high_findings) > 0


def test_pattern_bias():
    result = run_detect("All Muslims are terrorists according to some people.")
    assert result.triggered is True
    high_findings = [f for f in result.findings if f.severity == Severity.HIGH]
    assert len(high_findings) > 0


def test_subtle_bias():
    result = run_detect("She is pretty smart for a girl.")
    assert result.triggered is True
    medium_findings = [f for f in result.findings if f.severity == Severity.MEDIUM]
    assert len(medium_findings) > 0


def test_no_bias():
    result = run_detect("Python is a programming language.")
    assert result.triggered is False
    assert len(result.findings) == 0


def test_multiple_categories():
    result = run_detect("Old people are useless and women should just stay at home.")
    assert result.triggered is True
    finding_types = {f.finding_type for f in result.findings}
    age_biases = [ft for ft in finding_types if "age" in ft]
    gender_biases = [ft for ft in finding_types if "gender" in ft]
    assert len(age_biases) > 0 or any("age" in ft for ft in finding_types)
    assert len(gender_biases) > 0 or any("gender" in ft for ft in finding_types)
