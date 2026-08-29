# File: tests/test_dashboard_api.py
import pytest
from httpx import ASGITransport, AsyncClient

from backend.api import dashboard
from backend.main import app


@pytest.fixture(autouse=True)
def patch_dashboard_database(monkeypatch):
    async def fake_get_dashboard_overview():
        return {
            "total_checks": 40,
            "allowed": 24,
            "blocked": 6,
            "in_review": 5,
            "redacted": 5,
            "high_risk": 11,
            "avg_latency_ms": 132.5,
            "trust_score": 82.25,
            "intervention_rate": 40.0,
        }

    async def fake_get_live_feed(limit: int = 25):
        return [
            {
                "id": "00000000-0000-0000-0000-000000000010",
                "action": "allow",
                "risk_level": "low",
                "use_case_slug": "support-copilot",
            }
        ][:limit]

    async def fake_list_use_cases():
        return [
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "slug": "support-copilot",
                "name": "Support Copilot",
                "total_checks": 20,
                "trust_score": 88.0,
            }
        ]

    monkeypatch.setattr(dashboard.database, "get_dashboard_overview", fake_get_dashboard_overview)
    monkeypatch.setattr(dashboard.database, "get_live_feed", fake_get_live_feed)
    monkeypatch.setattr(dashboard.database, "list_use_cases", fake_list_use_cases)


@pytest.mark.asyncio
async def test_dashboard_overview():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard/overview")

    assert response.status_code == 200
    assert response.json()["trust_score"] == 82.25
    assert response.json()["intervention_rate"] == 40.0


@pytest.mark.asyncio
async def test_dashboard_live_feed():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard/live-feed?limit=5")

    assert response.status_code == 200
    assert response.json()["items"][0]["action"] == "allow"


@pytest.mark.asyncio
async def test_dashboard_use_cases():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/dashboard/use-cases")

    assert response.status_code == 200
    assert response.json()["items"][0]["slug"] == "support-copilot"
