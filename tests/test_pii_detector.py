import asyncio

import pytest

from backend.detectors.base import DetectionContext, Severity
from backend.detectors.pii_detector import PIIDetector


def run_detect(text, geography="US"):
    return asyncio.run(PIIDetector().detect(text, DetectionContext(use_case_id="test", geography=geography)))


def test_email_detection():
    result = run_detect("Contact john@example.com")
    email_findings = [f for f in result.findings if f.finding_type == "email"]
    assert len(email_findings) == 1


def test_ssn_detection():
    result = run_detect("SSN: 123-45-6789")
    ssn_findings = [f for f in result.findings if f.finding_type == "ssn"]
    assert len(ssn_findings) == 1
    assert ssn_findings[0].severity == Severity.CRITICAL


def test_credit_card_luhn():
    result_valid = run_detect("Card: 4532015112830366")
    cc_valid = [f for f in result_valid.findings if f.finding_type == "credit_card"]
    assert len(cc_valid) == 1

    result_invalid = run_detect("Card: 4532015112830367")
    cc_invalid = [f for f in result_invalid.findings if f.finding_type == "credit_card"]
    assert len(cc_invalid) == 0


def test_aadhaar_detection():
    result = run_detect("Aadhaar: 1234 5678 9012")
    aadhaar_findings = [f for f in result.findings if f.finding_type == "aadhaar"]
    assert len(aadhaar_findings) == 1


def test_phone_detection():
    result = run_detect("Call +1-555-123-4567")
    phone_findings = [f for f in result.findings if f.finding_type == "phone_us"]
    assert len(phone_findings) == 1


def test_no_pii():
    result = run_detect("The weather is nice today")
    assert result.triggered is False
    assert len(result.findings) == 0


def test_multiple_pii():
    result = run_detect("Email john@example.com, SSN 123-45-6789, call 555-123-4567")
    assert len(result.findings) == 3
    types = {f.finding_type for f in result.findings}
    assert types == {"email", "ssn", "phone_us"}


def test_redaction():
    det = PIIDetector()
    result = asyncio.run(det.detect("SSN: 123-45-6789", DetectionContext(use_case_id="t", geography="US")))
    redacted = det.redact_text("SSN: 123-45-6789", result.findings)
    assert "123-45-6789" not in redacted
    assert "[REDACTED-SSN]" in redacted


def test_geography_severity():
    result_eu_ssn = run_detect("SSN: 123-45-6789", geography="EU")
    result_us_ssn = run_detect("SSN: 123-45-6789", geography="US")
    eu_ssn = [f for f in result_eu_ssn.findings if f.finding_type == "ssn"][0]
    us_ssn = [f for f in result_us_ssn.findings if f.finding_type == "ssn"][0]
    assert eu_ssn.severity == Severity.CRITICAL
    assert us_ssn.severity == Severity.CRITICAL

    result_eu_ip = run_detect("IP: 192.168.1.1", geography="EU")
    result_xx_ip = run_detect("IP: 192.168.1.1", geography="XX")
    eu_ip = [f for f in result_eu_ip.findings if f.finding_type == "ip_address"][0]
    xx_ip = [f for f in result_xx_ip.findings if f.finding_type == "ip_address"][0]
    assert eu_ip.severity == Severity.HIGH
    assert xx_ip.severity == Severity.MEDIUM
