"""
Decision Engine — makes ALLOW/REDACT/FLAG/BLOCK decisions.
"""
from typing import List
from backend.detectors.base import (
    DetectionResult, PolicyConfig, CheckDecision, Action, Severity
)


class DecisionEngine:
    """Makes final decisions based on detection results and policy."""

    def decide(
        self,
        detection_results: List[DetectionResult],
        policy: PolicyConfig,
        original_response: str,
    ) -> CheckDecision:
        """
        Make a decision based on detection results and policy.

        Args:
            detection_results: List of results from all detectors.
            policy: The resolved policy config.
            original_response: The raw LLM response text.

        Returns:
            CheckDecision with action, final_response, risk_score, rationale.
        """
        # Step 1: Check instant blocks (e.g. toxicity)
        if self._check_instant_blocks(detection_results, policy):
            blocked_detectors = [
                r.detector_name for r in detection_results
                if r.triggered and r.detector_name in policy.instant_block_on
            ]
            return CheckDecision(
                action=Action.BLOCK,
                final_response=policy.block_response,
                original_response=original_response,
                risk_score=1.0,
                rationale=self._build_rationale(
                    Action.BLOCK, detection_results, 1.0,
                    reason=f"Instant block triggered by: {', '.join(blocked_detectors)}."
                ),
                detector_results=detection_results,
                policy_id=policy.policy_id,
                response_modified=True,
            )

        # Step 2: Calculate aggregate risk score
        score = self._calculate_aggregate_score(detection_results, policy)

        # Step 3: Score above block threshold → BLOCK
        if score > policy.block_above:
            return CheckDecision(
                action=Action.BLOCK,
                final_response=policy.block_response,
                original_response=original_response,
                risk_score=score,
                rationale=self._build_rationale(
                    Action.BLOCK, detection_results, score,
                    reason=f"Risk score {score:.2f} exceeds block threshold {policy.block_above}."
                ),
                detector_results=detection_results,
                policy_id=policy.policy_id,
                response_modified=True,
            )

        # Step 4: Score below allow threshold → ALLOW
        if score < policy.allow_below:
            return CheckDecision(
                action=Action.ALLOW,
                final_response=original_response,
                original_response=original_response,
                risk_score=score,
                rationale=self._build_rationale(
                    Action.ALLOW, detection_results, score,
                    reason="All clear. Score below allow threshold."
                ),
                detector_results=detection_results,
                policy_id=policy.policy_id,
                response_modified=False,
            )

        # Step 5: Middle range — check if any detector's policy action is REDACT
        needs_redact = False
        for r in detection_results:
            if r.triggered and r.detector_name in policy.detectors:
                if policy.detectors[r.detector_name].action_on_trigger == Action.REDACT:
                    needs_redact = True
                    break

        if needs_redact:
            redacted_text = self._apply_redactions(original_response, detection_results)
            return CheckDecision(
                action=Action.REDACT,
                final_response=redacted_text,
                original_response=original_response,
                risk_score=score,
                rationale=self._build_rationale(
                    Action.REDACT, detection_results, score,
                    reason="Content redacted per policy."
                ),
                detector_results=detection_results,
                policy_id=policy.policy_id,
                response_modified=True,
            )

        # Step 6: Default → FLAG for human review
        return CheckDecision(
            action=Action.FLAG,
            final_response=original_response,
            original_response=original_response,
            risk_score=score,
            rationale=self._build_rationale(
                Action.FLAG, detection_results, score,
                reason="Flagged for human review."
            ),
            detector_results=detection_results,
            policy_id=policy.policy_id,
            response_modified=False,
        )

    def _check_instant_blocks(
        self, results: List[DetectionResult], policy: PolicyConfig
    ) -> bool:
        """Check if any instant-block detector triggered."""
        for r in results:
            if r.triggered and r.detector_name in policy.instant_block_on:
                return True
        return False

    def _calculate_aggregate_score(
        self, results: List[DetectionResult], policy: PolicyConfig
    ) -> float:
        """
        Calculate aggregate risk score using policy aggregation method.

        Supports: "highest_severity", "weighted_average", "any_trigger".
        """
        if not results:
            return 0.0

        method = policy.aggregation

        if method == "weighted_average":
            total_weight = 0.0
            weighted_sum = 0.0
            for r in results:
                weight = policy.detector_weights.get(r.detector_name, 1.0)
                weighted_sum += r.confidence_score * weight
                total_weight += weight
            if total_weight == 0.0:
                return 0.0
            return weighted_sum / total_weight

        if method == "any_trigger":
            # If ANY detector triggered, return the max score; else 0.0
            triggered = [r for r in results if r.triggered]
            if triggered:
                return max(r.confidence_score for r in triggered)
            return 0.0

        # Default: "highest_severity"
        return max(r.confidence_score for r in results)

    def _apply_redactions(
        self, text: str, results: List[DetectionResult]
    ) -> str:
        """Apply PII redactions to text using Finding.suggested_replacement."""
        all_findings = []
        for r in results:
            all_findings.extend(
                [f for f in r.findings if f.suggested_replacement is not None]
            )
        # Sort by start_offset descending to avoid offset shifts
        all_findings.sort(key=lambda x: x.start_offset, reverse=True)
        for f in all_findings:
            text = text[:f.start_offset] + f.suggested_replacement + text[f.end_offset:]
        return text

    def _build_rationale(
        self,
        action: Action,
        results: List[DetectionResult],
        score: float,
        reason: str = "",
    ) -> str:
        """Build human-readable decision rationale."""
        parts = [f"Action: {action.value}. Risk score: {score:.2f}."]

        if reason:
            parts.append(reason)

        triggered_detectors = [r for r in results if r.triggered]
        if triggered_detectors:
            detector_summaries = []
            for r in triggered_detectors:
                finding_types = list({f.finding_type for f in r.findings})
                if finding_types:
                    detector_summaries.append(
                        f"{r.detector_name} ({', '.join(finding_types[:5])})"
                    )
                else:
                    detector_summaries.append(r.detector_name)
            parts.append(f"Triggered detectors: {'; '.join(detector_summaries)}.")
        else:
            parts.append("No detectors triggered.")

        return " ".join(parts)
