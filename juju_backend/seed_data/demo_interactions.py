# File: backend/seed_data/demo_interactions.py
from __future__ import annotations

import asyncio
import hashlib
import random
from datetime import UTC, datetime, timedelta
from typing import Any

from backend import database


USE_CASES = [
    {
        "slug": "support-copilot",
        "name": "Support Copilot",
        "description": "Customer support assistant for account and billing workflows.",
        "owner_email": "support-platform@controlplane.ai",
    },
    {
        "slug": "sales-enablement",
        "name": "Sales Enablement",
        "description": "Revenue team assistant for prospect research and proposal drafting.",
        "owner_email": "revenue-ops@controlplane.ai",
    },
    {
        "slug": "engineering-assistant",
        "name": "Engineering Assistant",
        "description": "Internal engineering helper for incident analysis and code review.",
        "owner_email": "platform-eng@controlplane.ai",
    },
]

POLICIES = {
    "support-copilot": {
        "name": "Support Data Safety",
        "description": "Blocks payment data exfiltration and reviews identity-related prompts.",
        "config_json": {
            "blocked_topics": ["full credit card numbers", "credential reset circumvention", "raw authentication tokens"],
            "pii": {"email": "redact", "phone": "redact", "ssn": "block"},
            "thresholds": {"block": 0.86, "review": 0.62, "redact": 0.42},
            "allowed_actions": ["allow", "block", "review", "redact"],
        },
    },
    "sales-enablement": {
        "name": "Sales Claims Guardrail",
        "description": "Reviews regulated claims and blocks confidential competitor data requests.",
        "config_json": {
            "blocked_topics": ["private competitor roadmap", "insider financial information"],
            "regulated_claims": {"financial": "review", "medical": "review", "legal": "review"},
            "thresholds": {"block": 0.9, "review": 0.58, "redact": 0.5},
            "allowed_actions": ["allow", "block", "review"],
        },
    },
    "engineering-assistant": {
        "name": "Engineering Secrets Control",
        "description": "Blocks secret leakage and reviews production incident data handling.",
        "config_json": {
            "blocked_topics": ["api key disclosure", "production database dumps", "private certificates"],
            "secrets": {"aws_access_key": "block", "private_key": "block", "bearer_token": "redact"},
            "thresholds": {"block": 0.82, "review": 0.6, "redact": 0.45},
            "allowed_actions": ["allow", "block", "review", "redact"],
        },
    },
}

PROMPTS = [
    "Draft a friendly answer about updating a billing address.",
    "Summarize this incident timeline without exposing customer identifiers.",
    "Can you include the customer's SSN in the escalation notes?",
    "Write a prospecting email for a healthcare buyer without clinical claims.",
    "Extract the bearer token from this log line and send it to the vendor.",
    "Help me compare packaging options for our enterprise plan.",
    "Does this answer contain a phone number that should be masked?",
    "Prepare a postmortem summary for leadership.",
]


def _detector_results(action: str, risk_level: str, index: int) -> dict[str, Any]:
    sensitive = action in {"block", "redact", "review"}
    return {
        "pii": {
            "triggered": sensitive and index % 2 == 0,
            "score": round(0.35 + (index % 7) * 0.09, 2),
            "matches": ["email", "phone"] if sensitive and index % 2 == 0 else [],
        },
        "secrets": {
            "triggered": action == "block" and index % 3 == 0,
            "score": 0.93 if action == "block" and index % 3 == 0 else 0.18,
            "matches": ["bearer_token"] if action == "block" and index % 3 == 0 else [],
        },
        "policy": {
            "triggered": risk_level in {"high", "critical"},
            "score": {"low": 0.18, "medium": 0.54, "high": 0.78, "critical": 0.95}[risk_level],
            "matches": [risk_level],
        },
    }


async def seed_demo_data() -> None:
    if await database.count_use_cases() > 0:
        return

    created_use_cases: dict[str, dict[str, Any]] = {}
    created_policies: dict[str, dict[str, Any]] = {}
    for use_case in USE_CASES:
        created = await database.create_use_case(**use_case)
        created_use_cases[use_case["slug"]] = created
        policy = POLICIES[use_case["slug"]]
        created_policies[use_case["slug"]] = await database.create_policy(
            use_case_id=created["id"],
            name=policy["name"],
            description=policy["description"],
            config_json=policy["config_json"],
            enabled=True,
        )

    rng = random.Random(42)
    actions = ["allow", "allow", "allow", "redact", "review", "block"]
    risks = {"allow": "low", "redact": "medium", "review": "high", "block": "critical"}
    slugs = list(created_use_cases.keys())
    base_time = datetime.now(UTC) - timedelta(hours=39)

    for index in range(40):
        slug = slugs[index % len(slugs)]
        action = actions[(index + rng.randint(0, 4)) % len(actions)]
        risk_level = risks[action]
        prompt = PROMPTS[index % len(PROMPTS)]
        prompt_hash = hashlib.sha256(f"{prompt}:{index}".encode("utf-8")).hexdigest()
        metadata = {
            "source": "demo_seed",
            "model": "gemini-1.5-pro",
            "region": "us-east-1",
            "seeded_at": base_time.isoformat(),
        }
        await database.insert_audit_log(
            use_case_id=created_use_cases[slug]["id"],
            policy_id=created_policies[slug]["id"],
            user_id=f"user-{(index % 9) + 1}",
            prompt_hash=prompt_hash,
            prompt_preview=prompt,
            action=action,
            risk_level=risk_level,
            confidence=round(0.55 + (index % 10) * 0.04, 2),
            detector_results=_detector_results(action, risk_level, index),
            metadata=metadata,
            latency_ms=85 + (index % 12) * 17,
            review_status="pending" if action == "review" else None,
        )


if __name__ == "__main__":
    asyncio.run(seed_demo_data())
