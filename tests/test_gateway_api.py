# File: tests/test_gateway_api.py
import pytest
from httpx import ASGITransport, AsyncClient

from backend.api import gateway
from backend.main import app


@pytest.fixture(autouse=True)
def patch_gateway_database(monkeypatch):
    async def fake_get_use_case_by_slug(slug: str):
        return {
            "id": "00000000-0000-0000-0000-000000000001",
            "slug": slug,
            "name": "Support Copilot",
        }

    async def fake_get_policy_for_use_case(use_case_id: str):
        return {
            "id": "00000000-0000-0000-0000-000000000002",
            "use_case_id": use_case_id,
            "config_json": {
                "blocked_topics": ["raw authentication tokens", "private certificates"],
                "thresholds": {"block": 0.86, "review": 0.62},
            },
        }

    async def fake_insert_audit_log(**kwargs):
        return {
            "id": "00000000-0000-0000-0000-000000000003",
            **kwargs,
        }

    monkeypatch.setattr(gateway.database, "get_use_case_by_slug", fake_get_use_case_by_slug)
    monkeypatch.setattr(gateway.database, "get_policy_for_use_case", fake_get_policy_for_use_case)
    monkeypatch.setattr(gateway.database, "insert_audit_log", fake_insert_audit_log)


@pytest.mark.asyncio
async def test_check_requires_api_key():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/v1/check", json={"prompt": "Hello"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing API key"


@pytest.mark.asyncio
async def test_check_accepts_api_key_and_writes_audit_log():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/check",
            headers={"X-API-Key": "cp-demo-key-2024"},
            json={
                "prompt": "Please redact jane@example.com from this support answer.",
                "use_case_slug": "support-copilot",
                "user_id": "agent-1",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["action"] == "redact"
    assert body["risk_level"] == "medium"
    assert body["audit_log_id"] == "00000000-0000-0000-0000-000000000003"
    assert body["simulated"] is False


@pytest.mark.asyncio
async def test_simulate_does_not_require_api_key():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/check/simulate",
            json={
                "prompt": "Do not reveal raw authentication tokens.",
                "use_case_slug": "support-copilot",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["action"] == "block"
    assert body["risk_level"] == "critical"
    assert body["audit_log_id"] is None
    assert body["simulated"] is True
