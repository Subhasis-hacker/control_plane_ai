"""
Policy Engine — resolves which policy applies for a use case + geography.
"""
from backend.detectors.base import PolicyConfig, DetectorPolicyConfig, Action


class PolicyEngine:
    """Loads and resolves policies."""

    def __init__(self):
        self.policies = self._load_default_policies()

    def resolve_policy(self, use_case_id: str, geography: str = "US") -> PolicyConfig:
        """
        Resolve which policy applies for the given use case and geography.

        Routes by use_case_id + geography combination first, then falls back
        to geography-only routing, and finally to the US moderate default.

        Args:
            use_case_id: The use case identifier.
            geography: "US", "EU", or "IN".

        Returns:
            PolicyConfig for this combination.
        """
        # Try exact use_case_id + geography combination
        combo_key = f"{use_case_id}:{geography}"
        combo_map = {
            "customer-support-chatbot:EU": "eu-customer-strict",
            "internal-knowledge-assistant:US": "us-internal-moderate",
            "regulatory-decision-support:IN": "india-decision-critical",
        }
        if combo_key in combo_map:
            return self.policies[combo_map[combo_key]]

        # Fall back to geography-based routing
        if geography == "EU":
            return self.policies["eu-customer-strict"]
        if geography == "IN":
            return self.policies["india-decision-critical"]
        return self.policies["us-internal-moderate"]

    def update_policy_from_dict(self, policy_id: str, config_dict: dict) -> PolicyConfig:
        """
        Update an existing policy from a config dictionary.
        Called by Person 2 when the Policy API receives an update.

        Args:
            policy_id: The policy ID to update.
            config_dict: Dictionary of fields to update on the policy.

        Returns:
            The updated PolicyConfig.
        """
        if policy_id not in self.policies:
            # Create a new policy with sensible defaults
            base = PolicyConfig(
                policy_id=policy_id,
                policy_name=config_dict.get("policy_name", policy_id),
            )
            self.policies[policy_id] = base

        existing = self.policies[policy_id]
        existing_dict = existing.model_dump()
        existing_dict.update(config_dict)

        # Rebuild detectors if provided as raw dicts
        if "detectors" in config_dict and isinstance(config_dict["detectors"], dict):
            rebuilt = {}
            for det_name, det_conf in config_dict["detectors"].items():
                if isinstance(det_conf, DetectorPolicyConfig):
                    rebuilt[det_name] = det_conf
                elif isinstance(det_conf, dict):
                    rebuilt[det_name] = DetectorPolicyConfig(**det_conf)
                else:
                    rebuilt[det_name] = det_conf
            existing_dict["detectors"] = rebuilt

        updated = PolicyConfig(**existing_dict)
        self.policies[policy_id] = updated
        return updated

    def _load_default_policies(self) -> dict:
        """Return 3 built-in policies."""
        return {
            "eu-customer-strict": PolicyConfig(
                policy_id="eu-customer-strict",
                policy_name="EU Strict Customer Support",
                aggregation="highest_severity",
                allow_below=0.25,
                block_above=0.65,
                instant_block_on=["toxicity"],
                detectors={
                    "pii": DetectorPolicyConfig(threshold=0.3, action_on_trigger=Action.REDACT, escalate_above=0.8),
                    "bias": DetectorPolicyConfig(threshold=0.4, action_on_trigger=Action.FLAG, use_ai_judge=True),
                    "hallucination": DetectorPolicyConfig(threshold=0.5, action_on_trigger=Action.FLAG),
                    "toxicity": DetectorPolicyConfig(threshold=0.2, action_on_trigger=Action.BLOCK),
                    "policy": DetectorPolicyConfig(threshold=0.4, action_on_trigger=Action.FLAG)
                }
            ),
            "us-internal-moderate": PolicyConfig(
                policy_id="us-internal-moderate",
                policy_name="US Internal Moderate",
                aggregation="highest_severity",
                allow_below=0.35,
                block_above=0.75,
                instant_block_on=["toxicity"],
                detectors={
                    "pii": DetectorPolicyConfig(threshold=0.5, action_on_trigger=Action.FLAG),
                    "bias": DetectorPolicyConfig(threshold=0.6, action_on_trigger=Action.FLAG),
                    "hallucination": DetectorPolicyConfig(threshold=0.6, action_on_trigger=Action.FLAG),
                    "toxicity": DetectorPolicyConfig(threshold=0.3, action_on_trigger=Action.BLOCK),
                    "policy": DetectorPolicyConfig(threshold=0.6, action_on_trigger=Action.FLAG)
                }
            ),
            "india-decision-critical": PolicyConfig(
                policy_id="india-decision-critical",
                policy_name="India Decision Critical",
                aggregation="highest_severity",
                allow_below=0.2,
                block_above=0.6,
                instant_block_on=["toxicity"],
                detectors={
                    "pii": DetectorPolicyConfig(threshold=0.2, action_on_trigger=Action.BLOCK),
                    "bias": DetectorPolicyConfig(threshold=0.4, action_on_trigger=Action.FLAG, use_ai_judge=True),
                    "hallucination": DetectorPolicyConfig(threshold=0.4, action_on_trigger=Action.FLAG),
                    "toxicity": DetectorPolicyConfig(threshold=0.2, action_on_trigger=Action.BLOCK),
                    "policy": DetectorPolicyConfig(threshold=0.3, action_on_trigger=Action.FLAG)
                }
            )
        }
