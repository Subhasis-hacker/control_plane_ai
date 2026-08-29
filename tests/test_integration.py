# File: tests/test_integration.py
import pytest
from httpx import ASGITransport, AsyncClient

from backend.api import analytics, policies, reviews
from backend.main import app


@pytest.fixture(autouse=True)
def patch_read_apis(monkeypatch):
    async def fake_get_time_series_metrics(hours: int = 24):
        return [{"bucket": "2026-08-29T10:00:00Z", "total": 3, "allowed": 2, "blocked": 1}]

    async def fake_get_detector_breakdown():
        return [{"detector": "pii", "hits": 7, "avg_score": 0.82}]

    async def fake_get_review_queue(limit: int = 50):
        return [{"id": "00000000-0000-0000-0000-000000000020", "review_status": "pending"}]

    async def fake_submit_review_decision(audit_log_id: str, decision: str, reviewer: str):
        return {"id": audit_log_id, "review_status": decision, "reviewer": reviewer}

    async def fake_list_policies():
        return [{"id": "00000000-0000-0000-0000-000000000030", "name": "Support Data Safety"}]

    async def fake_get_policy(policy_id: str):
        return {"id": policy_id, "config_json": {"thresholds": {"block": 0.9}}}

    async def fake_update_policy_config(policy_id: str, config_json: dict, enabled: bool | None = None):
        return {"id": policy_id, "config_json": config_json, "enabled": enabled}

    monkeypatch.setattr(analytics.database, "get_time_series_metrics", fake_get_time_series_metrics)
    monkeypatch.setattr(analytics.database, "get_detector_breakdown", fake_get_detector_breakdown)
    monkeypatch.setattr(reviews.database, "get_review_queue", fake_get_review_queue)
    monkeypatch.setattr(reviews.database, "submit_review_decision", fake_submit_review_decision)
    monkeypatch.setattr(policies.database, "list_policies", fake_list_policies)
    monkeypatch.setattr(policies.database, "get_policy", fake_get_policy)
    monkeypatch.setattr(policies.database, "update_policy_config", fake_update_policy_config)


@pytest.mark.asyncio
async def test_health_and_analytics_routes():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        series = await client.get("/analytics/time-series?hours=12")
        detectors = await client.get("/analytics/detectors")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert series.status_code == 200
    assert series.json()["items"][0]["total"] == 3
    assert detectors.status_code == 200
    assert detectors.json()["items"][0]["detector"] == "pii"


@pytest.mark.asyncio
async def test_review_decision_route():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        queue = await client.get("/reviews/queue")
        decision = await client.post(
            "/reviews/00000000-0000-0000-0000-000000000020/decision",
            json={"decision": "approved", "reviewer": "lead-reviewer"},
        )

    assert queue.status_code == 200
    assert queue.json()["items"][0]["review_status"] == "pending"
    assert decision.status_code == 200
    assert decision.json()["item"]["review_status"] == "approved"


@pytest.mark.asyncio
async def test_policy_routes():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        listed = await client.get("/policies")
        fetched = await client.get("/policies/00000000-0000-0000-0000-000000000030")
        updated = await client.put(
            "/policies/00000000-0000-0000-0000-000000000030",
            json={"config_json": {"thresholds": {"block": 0.95}}, "enabled": True},
        )

    assert listed.status_code == 200
    assert listed.json()["items"][0]["name"] == "Support Data Safety"
    assert fetched.status_code == 200
    assert fetched.json()["item"]["config_json"]["thresholds"]["block"] == 0.9
    assert updated.status_code == 200
    assert updated.json()["item"]["config_json"]["thresholds"]["block"] == 0.95
