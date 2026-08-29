<<<<<<< HEAD
# ControlPlane.ai

A content moderation and detection pipeline for identifying PII, bias, and policy violations in text.

## Architecture

```
backend/
├── __init__.py
├── detectors/
│   ├── __init__.py
│   ├── base.py              # Shared models: Severity, Finding, DetectionResult, DetectionContext, PolicyConfig, BaseDetector, etc.
│   ├── pii_detector.py      # PIIDetector — detects 11 PII types via regex + Luhn check
│   └── bias_detector.py     # BiasDetector — detects bias via lexicon + pattern matching + optional AI judge
├── engine/
│   └── __init__.py
└── llm/
    └── __init__.py
```

## Quick Start

```python
from backend.detectors.pii_detector import PIIDetector
from backend.detectors.base import DetectionContext
import asyncio

det = PIIDetector()
ctx = DetectionContext(use_case_id="test", geography="US")
result = asyncio.run(det.detect("Call +1-555-123-4567", ctx))
print(result.findings)
```

## Running Tests

```bash
python -m pytest tests/ -v
```

## Detector Coverage

### PIIDetector (`pii`)
Detects 11 PII types: email, phone_us, phone_in, ssn, credit_card (with Luhn), aadhaar, ip_address, dob, mrn, pan_card, person_name.

### BiasDetector (`bias`)
Three-layer detection:
- **Layer 1 — Lexicon**: Category-based term matching (gender, race, age, disability, religion, socioeconomic)
- **Layer 2 — Patterns**: Stereotypical sentence structure regex patterns
- **Layer 3 — AI Judge** (optional): Duck-typed judge object with `evaluate_bias(text)` method

## Models

All detectors share these Pydantic models from `backend.detectors.base`:

| Model | Purpose |
|---|---|
| `Finding` | Single detection match with type, severity, offsets |
| `DetectionResult` | Output from a single detector run |
| `DetectionContext` | Geography/use-case context passed to detectors |
| `PolicyConfig` | Full policy configuration for a use case |
| `CheckDecision` | Final decision from DecisionEngine |
=======
# control_plane_ai
>>>>>>> juju_backend
