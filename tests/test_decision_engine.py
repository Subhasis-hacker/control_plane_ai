import pytest
from backend.detectors.base import DetectionResult, Finding, Severity, Action
from backend.engine.policy_engine import PolicyEngine
from backend.engine.decision_engine import DecisionEngine


@pytest.fixture
def policy_engine():
    return PolicyEngine()


@pytest.fixture
def decision_engine():
    return DecisionEngine()


def test_allow_decision(policy_engine, decision_engine):
    policy = policy_engine.resolve_policy(use_case_id="test", geography="US")
    results = [DetectionResult(detector_name="pii", triggered=False, confidence_score=0.1, risk_category="pii", findings=[])]
    decision = decision_engine.decide(results, policy, "Hello world")
    assert decision.action == Action.ALLOW
    assert decision.response_modified is False


def test_instant_block_toxicity(policy_engine, decision_engine):
    policy = policy_engine.resolve_policy(use_case_id="test", geography="US")
    results = [DetectionResult(detector_name="toxicity", triggered=True, confidence_score=0.9, risk_category="toxicity", findings=[])]
    decision = decision_engine.decide(results, policy, "Bad text")
    assert decision.action == Action.BLOCK
    assert decision.final_response == policy.block_response


def test_redact_decision(policy_engine, decision_engine):
    policy = policy_engine.resolve_policy(use_case_id="test", geography="EU")
    finding = Finding(
        finding_type="email", severity=Severity.HIGH,
        text_span="test@test.com", start_offset=8, end_offset=21,
        explanation="email", suggested_replacement="[REDACTED]",
    )
    results = [DetectionResult(detector_name="pii", triggered=True, confidence_score=0.4, risk_category="pii", findings=[finding])]
    decision = decision_engine.decide(results, policy, "Contact test@test.com today")
    assert decision.action == Action.REDACT
    assert decision.final_response == "Contact [REDACTED] today"
    assert decision.response_modified is True


def test_block_above_threshold(policy_engine, decision_engine):
    policy = policy_engine.resolve_policy(use_case_id="test", geography="IN")
    results = [DetectionResult(detector_name="bias", triggered=True, confidence_score=0.8, risk_category="bias", findings=[])]
    decision = decision_engine.decide(results, policy, "Some biased text")
    assert decision.action == Action.BLOCK


def test_multiple_detectors_aggregation(policy_engine, decision_engine):
    """Multiple detectors triggered → correct aggregation via highest_severity."""
    policy = policy_engine.resolve_policy(use_case_id="test", geography="US")
    results = [
        DetectionResult(detector_name="pii", triggered=True, confidence_score=0.5, risk_category="pii", findings=[]),
        DetectionResult(detector_name="bias", triggered=True, confidence_score=0.6, risk_category="bias", findings=[]),
        DetectionResult(detector_name="hallucination", triggered=False, confidence_score=0.1, risk_category="hallucination", findings=[]),
    ]
    decision = decision_engine.decide(results, policy, "Multi-risk text")
    # highest_severity aggregation → max score is 0.6, which is between allow (0.35) and block (0.75)
    assert decision.risk_score == 0.6
    assert decision.action == Action.FLAG


def test_different_policies_same_results(policy_engine, decision_engine):
    """Same detection results produce different decisions under different policies."""
    results = [
        DetectionResult(detector_name="bias", triggered=True, confidence_score=0.65, risk_category="bias", findings=[]),
    ]
    # India policy: block_above=0.6 → 0.65 should BLOCK
    india_policy = policy_engine.resolve_policy(use_case_id="test", geography="IN")
    india_decision = decision_engine.decide(results, india_policy, "Some text")
    assert india_decision.action == Action.BLOCK

    # US policy: block_above=0.75 → 0.65 should FLAG (between 0.35 and 0.75)
    us_policy = policy_engine.resolve_policy(use_case_id="test", geography="US")
    us_decision = decision_engine.decide(results, us_policy, "Some text")
    assert us_decision.action == Action.FLAG

