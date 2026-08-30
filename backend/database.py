# File: backend/database.py
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import UUID

import asyncpg

from backend.config import get_settings


_pool: asyncpg.Pool | None = None


def _json_default(value: Any) -> str:
    if isinstance(value, UUID):
        return str(value)
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "dict"):
        return value.dict()
    return str(value)


def to_json(value: Any) -> str:
    if value is None:
        return "{}"
    if isinstance(value, str):
        json.loads(value)
        return value
    return json.dumps(value, default=_json_default)


def record_to_dict(record: asyncpg.Record | dict[str, Any] | None) -> dict[str, Any] | None:
    if record is None:
        return None
    data = dict(record)
    for key, value in list(data.items()):
        if isinstance(value, UUID):
            data[key] = str(value)
    return data


def records_to_dicts(records: list[asyncpg.Record]) -> list[dict[str, Any]]:
    return [item for record in records if (item := record_to_dict(record)) is not None]


_db_available = False


async def get_pool() -> asyncpg.Pool:
    global _pool, _db_available
    if _pool is None:
        try:
            settings = get_settings()
            _pool = await asyncpg.create_pool(
                dsn=settings.database_url,
                min_size=1,
                max_size=10,
                command_timeout=5,
            )
            _db_available = True
        except Exception:
            _db_available = False
            return None
    return _pool


def is_db_available() -> bool:
    return _db_available


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def initialize_schema(pool: asyncpg.Pool | None = None) -> None:
    active_pool = pool or await get_pool()
    migration_path = Path(__file__).resolve().parent.parent / "migrations" / "001_initial_schema.sql"
    schema_sql = migration_path.read_text(encoding="utf-8")
    async with active_pool.acquire() as conn:
        await conn.execute(schema_sql)


async def count_use_cases(pool: asyncpg.Pool | None = None) -> int:
    active_pool = pool or await get_pool()
    async with active_pool.acquire() as conn:
        return int(await conn.fetchval("SELECT COUNT(*) FROM use_cases"))


async def create_use_case(
    slug: str,
    name: str,
    description: str,
    owner_email: str,
    is_active: bool = True,
    pool: asyncpg.Pool | None = None,
) -> dict[str, Any]:
    active_pool = pool or await get_pool()
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            INSERT INTO use_cases (slug, name, description, owner_email, is_active)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (slug) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                owner_email = EXCLUDED.owner_email,
                is_active = EXCLUDED.is_active
            RETURNING *
            """,
            slug,
            name,
            description,
            owner_email,
            is_active,
        )
    item = record_to_dict(record)
    if item is None:
        raise RuntimeError("Failed to create use case")
    return item


async def list_use_cases(pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT
                uc.*,
                COUNT(al.id)::INT AS total_checks,
                COALESCE(AVG(CASE
                    WHEN al.action = 'allow' THEN 100
                    WHEN al.action = 'redact' THEN 72
                    WHEN al.action = 'review' THEN 55
                    ELSE 20
                END), 100)::DOUBLE PRECISION AS trust_score
            FROM use_cases uc
            LEFT JOIN audit_logs al ON al.use_case_id = uc.id
            GROUP BY uc.id
            ORDER BY uc.created_at ASC
            """
        )
    return records_to_dicts(records)


async def get_use_case_by_slug(slug: str, pool: asyncpg.Pool | None = None) -> dict[str, Any] | None:
    active_pool = pool or await get_pool()
    if not active_pool:
        return None
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow("SELECT * FROM use_cases WHERE slug = $1", slug)
    return record_to_dict(record)


async def create_policy(
    use_case_id: str,
    name: str,
    description: str,
    config_json: dict[str, Any],
    enabled: bool = True,
    pool: asyncpg.Pool | None = None,
) -> dict[str, Any]:
    active_pool = pool or await get_pool()
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            INSERT INTO policies (use_case_id, name, description, config_json, enabled)
            VALUES ($1::uuid, $2, $3, $4::jsonb, $5)
            ON CONFLICT (use_case_id, name) DO UPDATE SET
                description = EXCLUDED.description,
                config_json = EXCLUDED.config_json,
                enabled = EXCLUDED.enabled,
                version = policies.version + 1
            RETURNING *
            """,
            use_case_id,
            name,
            description,
            to_json(config_json),
            enabled,
        )
    item = record_to_dict(record)
    if item is None:
        raise RuntimeError("Failed to create policy")
    return item


async def list_policies(pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT p.*, uc.slug AS use_case_slug, uc.name AS use_case_name
            FROM policies p
            JOIN use_cases uc ON uc.id = p.use_case_id
            ORDER BY uc.slug ASC, p.name ASC
            """
        )
    return records_to_dicts(records)


async def get_policy(policy_id: str, pool: asyncpg.Pool | None = None) -> dict[str, Any] | None:
    active_pool = pool or await get_pool()
    if not active_pool:
        return None
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            SELECT p.*, uc.slug AS use_case_slug, uc.name AS use_case_name
            FROM policies p
            JOIN use_cases uc ON uc.id = p.use_case_id
            WHERE p.id = $1::uuid
            """,
            policy_id,
        )
    return record_to_dict(record)


async def get_policy_for_use_case(use_case_id: str, pool: asyncpg.Pool | None = None) -> dict[str, Any] | None:
    active_pool = pool or await get_pool()
    if not active_pool:
        return None
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            SELECT *
            FROM policies
            WHERE use_case_id = $1::uuid AND enabled = TRUE
            ORDER BY version DESC, updated_at DESC
            LIMIT 1
            """,
            use_case_id,
        )
    return record_to_dict(record)


async def update_policy_config(
    policy_id: str,
    config_json: dict[str, Any],
    enabled: bool | None = None,
    pool: asyncpg.Pool | None = None,
) -> dict[str, Any] | None:
    active_pool = pool or await get_pool()
    if not active_pool:
        return None
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            UPDATE policies
            SET
                config_json = $2::jsonb,
                enabled = COALESCE($3, enabled),
                version = version + 1
            WHERE id = $1::uuid
            RETURNING *
            """,
            policy_id,
            to_json(config_json),
            enabled,
        )
    return record_to_dict(record)


async def insert_audit_log(
    *,
    use_case_id: str | None,
    policy_id: str | None,
    user_id: str,
    prompt_hash: str,
    prompt_preview: str,
    action: str,
    risk_level: str,
    confidence: float,
    detector_results: dict[str, Any] | list[Any] | str,
    metadata: dict[str, Any] | str | None = None,
    latency_ms: int = 0,
    review_status: str | None = None,
    response_preview: str = "",
    pool: asyncpg.Pool | None = None,
) -> dict[str, Any]:
    active_pool = pool or await get_pool()
    normalized_review_status = review_status or ("pending" if action == "review" else "none")
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            INSERT INTO audit_logs (
                use_case_id, policy_id, user_id, prompt_hash, prompt_preview, action,
                risk_level, confidence, detector_results, metadata, latency_ms, review_status,
                response_preview
            )
            VALUES (
                $1::uuid, $2::uuid, $3, $4, $5, $6::control_action,
                $7::risk_level, $8, $9::jsonb, $10::jsonb, $11, $12::review_status,
                $13
            )
            RETURNING *
            """,
            use_case_id,
            policy_id,
            user_id,
            prompt_hash,
            prompt_preview[:240],
            action,
            risk_level,
            float(confidence),
            to_json(detector_results),
            to_json(metadata or {}),
            int(latency_ms),
            normalized_review_status,
            (response_preview or "")[:500],
        )
    item = record_to_dict(record)
    if item is None:
        raise RuntimeError("Failed to insert audit log")
    return item


async def get_dashboard_overview(pool: asyncpg.Pool | None = None) -> dict[str, Any]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return {
            "trust_score": 0,
            "total_interactions": 0,
            "detection_rate": 0,
            "avg_latency_ms": 0,
            "action_distribution": {},
            "detector_trigger_rates": {},
            "use_case_summaries": [],
            "recent_flags": [],
        }
    async with active_pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT
                COUNT(*)::INT AS total_checks,
                COUNT(*) FILTER (WHERE action = 'allow')::INT AS allowed,
                COUNT(*) FILTER (WHERE action = 'block')::INT AS blocked,
                COUNT(*) FILTER (WHERE action = 'review')::INT AS in_review,
                COUNT(*) FILTER (WHERE action = 'redact')::INT AS redacted,
                COUNT(*) FILTER (WHERE risk_level IN ('high', 'critical'))::INT AS high_risk,
                COALESCE(AVG(latency_ms), 0)::DOUBLE PRECISION AS avg_latency_ms,
                COALESCE(AVG(CASE
                    WHEN action = 'allow' THEN 100
                    WHEN action = 'redact' THEN 78
                    WHEN action = 'review' THEN 58
                    WHEN action = 'block' AND risk_level = 'critical' THEN 35
                    ELSE 45
                END), 100)::DOUBLE PRECISION AS trust_score
            FROM audit_logs
            WHERE created_at >= NOW() - INTERVAL '24 hours'
            """
        )
        uc_rows = await conn.fetch(
            """
            SELECT
                uc.id,
                uc.name,
                uc.slug,
                COUNT(al.id)::INT AS count,
                COUNT(al.id) FILTER (WHERE al.action = 'allow')::INT AS allowed,
                COUNT(al.id) FILTER (WHERE al.action = 'block')::INT AS blocked,
                COUNT(al.id) FILTER (WHERE al.action = 'review')::INT AS in_review,
                COUNT(al.id) FILTER (WHERE al.action = 'redact')::INT AS redacted,
                COALESCE(
                    (SELECT al2.risk_level FROM audit_logs al2
                     WHERE al2.use_case_id = uc.id AND al2.created_at >= NOW() - INTERVAL '24 hours'
                     ORDER BY al2.confidence DESC LIMIT 1),
                    'low'
                ) AS risk_level
            FROM use_cases uc
            LEFT JOIN audit_logs al ON al.use_case_id = uc.id AND al.created_at >= NOW() - INTERVAL '24 hours'
            GROUP BY uc.id, uc.name, uc.slug
            ORDER BY count DESC
            """
        )
        flag_rows = await conn.fetch(
            """
            SELECT
                al.id,
                al.prompt_preview,
                al.action,
                al.risk_level,
                al.confidence AS risk_score,
                al.created_at AS timestamp,
                al.detector_results
            FROM audit_logs al
            WHERE al.action IN ('block', 'review', 'redact')
              AND al.created_at >= NOW() - INTERVAL '24 hours'
            ORDER BY al.created_at DESC
            LIMIT 20
            """
        )
        detector_rows = await conn.fetch(
            """
            SELECT detector_results FROM audit_logs
            WHERE created_at >= NOW() - INTERVAL '24 hours'
            """
        )

    data = record_to_dict(row) or {}
    total_checks = int(data.get("total_checks", 0))
    data["trust_score"] = round(float(data.get("trust_score", 100)), 2)
    data["avg_latency_ms"] = round(float(data.get("avg_latency_ms", 0)), 2)
    data["total_interactions"] = total_checks
    data["detection_rate"] = round(
        ((int(data.get("blocked", 0)) + int(data.get("in_review", 0)) + int(data.get("redacted", 0))) / total_checks) * 100,
        2,
    ) if total_checks else 0.0

    data["action_distribution"] = {
        "ALLOW": int(data.get("allowed", 0)),
        "BLOCK": int(data.get("blocked", 0)),
        "REVIEW": int(data.get("in_review", 0)),
        "REDACT": int(data.get("redacted", 0)),
    }

    detector_counts: dict[str, int] = {}
    detector_triggers: dict[str, int] = {"pii": 0, "bias": 0, "hallucination": 0, "toxicity": 0, "policy": 0}
    for dr in detector_rows:
        results = dict(dr) if dr and dr.get("detector_results") else {}
        dr_val = dr.get("detector_results") if dr else None
        if isinstance(dr_val, str):
            import json as _json
            try:
                dr_val = _json.loads(dr_val)
            except Exception:
                dr_val = {}
        if isinstance(dr_val, dict):
            for det_name, det_info in dr_val.items():
                detector_counts[det_name] = detector_counts.get(det_name, 0) + 1
                if isinstance(det_info, dict) and det_info.get("triggered"):
                    detector_triggers[det_name] = detector_triggers.get(det_name, 0) + 1
    data["detector_trigger_rates"] = {
        name: round((detector_triggers.get(name, 0) / max(total_checks, 1)) * 100, 1)
        for name in ("pii", "bias", "hallucination", "toxicity", "policy")
    }

    data["use_case_summaries"] = [
        {
            "id": str(uc["id"]),
            "name": uc["name"],
            "slug": uc["slug"],
            "count": int(uc["count"]),
            "risk_level": uc.get("risk_level", "low"),
            "actions": {
                "ALLOW": int(uc["allowed"]),
                "BLOCK": int(uc["blocked"]),
                "REVIEW": int(uc["in_review"]),
                "REDACT": int(uc["redacted"]),
            },
        }
        for uc in uc_rows
    ]

    data["recent_flags"] = [
        {
            "id": str(f["id"]),
            "prompt_preview": f["prompt_preview"],
            "action": f["action"].upper(),
            "risk_level": f["risk_level"],
            "risk_score": float(f["risk_score"]),
            "timestamp": f["timestamp"].isoformat() if f.get("timestamp") else "",
        }
        for f in flag_rows
    ]

    return data


async def get_live_feed(limit: int = 25, pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT
                al.*,
                uc.slug AS use_case_slug,
                uc.name AS use_case_name
            FROM audit_logs al
            LEFT JOIN use_cases uc ON uc.id = al.use_case_id
            ORDER BY al.created_at DESC
            LIMIT $1
            """,
            max(1, min(limit, 100)),
        )
    return records_to_dicts(records)


async def get_review_queue(limit: int = 50, pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT al.*, uc.slug AS use_case_slug, uc.name AS use_case_name
            FROM audit_logs al
            LEFT JOIN use_cases uc ON uc.id = al.use_case_id
            WHERE al.review_status = 'pending'
            ORDER BY al.created_at ASC
            LIMIT $1
            """,
            max(1, min(limit, 100)),
        )
    return records_to_dicts(records)


async def submit_review_decision(
    audit_log_id: str,
    decision: str,
    reviewer: str,
    pool: asyncpg.Pool | None = None,
) -> dict[str, Any] | None:
    normalized_decision = decision.lower().strip()
    decision_map = {
        "approved": "approved",
        "rejected": "rejected",
        "false_positive": "approved",
        "correct_block": "rejected",
        "correct_flag": "approved",
        "needs_escalation": "rejected",
    }
    review_status = decision_map.get(normalized_decision, "approved")
    active_pool = pool or await get_pool()
    if not active_pool:
        return None
    async with active_pool.acquire() as conn:
        record = await conn.fetchrow(
            """
            UPDATE audit_logs
            SET review_status = $2::review_status,
                review_decision = $3,
                reviewer = $4,
                reviewed_at = NOW()
            WHERE id = $1::uuid AND review_status = 'pending'
            RETURNING *
            """,
            audit_log_id,
            review_status,
            normalized_decision,
            reviewer,
        )
    return record_to_dict(record)


async def get_time_series_metrics(hours: int = 24, pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    bounded_hours = max(1, min(hours, 168))
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT
                date_trunc('hour', created_at) AS bucket,
                COUNT(*)::INT AS total,
                COUNT(*) FILTER (WHERE action = 'allow')::INT AS allowed,
                COUNT(*) FILTER (WHERE action = 'block')::INT AS blocked,
                COUNT(*) FILTER (WHERE action = 'review')::INT AS reviews,
                COUNT(*) FILTER (WHERE action = 'redact')::INT AS redacted,
                COALESCE(AVG(confidence), 0)::DOUBLE PRECISION AS avg_confidence
            FROM audit_logs
            WHERE created_at >= NOW() - ($1::INT * INTERVAL '1 hour')
            GROUP BY bucket
            ORDER BY bucket ASC
            """,
            bounded_hours,
        )
    return records_to_dicts(records)


async def get_detector_breakdown(pool: asyncpg.Pool | None = None) -> list[dict[str, Any]]:
    active_pool = pool or await get_pool()
    if not active_pool:
        return []
    async with active_pool.acquire() as conn:
        records = await conn.fetch(
            """
            SELECT
                detector.key AS detector,
                COUNT(*)::INT AS hits,
                COALESCE(AVG((detector.value->>'score')::DOUBLE PRECISION), 0)::DOUBLE PRECISION AS avg_score
            FROM audit_logs al
            CROSS JOIN LATERAL jsonb_each(al.detector_results) AS detector(key, value)
            WHERE detector.value ? 'triggered'
              AND (detector.value->>'triggered')::BOOLEAN = TRUE
            GROUP BY detector.key
            ORDER BY hits DESC, detector.key ASC
            """
        )
    return records_to_dicts(records)
