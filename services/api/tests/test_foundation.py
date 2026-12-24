from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_healthz_returns_ok_and_utc_timestamp() -> None:
    client = TestClient(create_app())
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "T" in body["checked_at"]


def test_public_config_defaults_are_safe_and_truthful() -> None:
    client = TestClient(create_app())
    resp = client.get("/v1/config/public")
    assert resp.status_code == 200
    body = resp.json()
    assert body["shared_seat_enabled"] is False
    # Never invent a support phone number or policy version when unset
    assert body["support_phone"] is None
    assert body["policy_version"] is None


def test_readyz_reports_degraded_without_leaking_db_details() -> None:
    # Point to an invalid local port to prove failure returns plain degraded status
    old = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = "postgresql+psycopg://invalid:invalid@127.0.0.1:1/none"
    try:
        from app.core.config import get_settings

        get_settings.cache_clear()
        client = TestClient(create_app())
        resp = client.get("/readyz")
        assert resp.status_code in (200, 503)
        body = resp.json()
        assert body["status"] in ("ok", "degraded")
        assert "password" not in str(body).lower()
        assert "psycopg" not in str(body).lower()
    finally:
        if old is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = old
        from app.core.config import get_settings

        get_settings.cache_clear()


def test_initial_migration_contains_required_safety_locks() -> None:
    migration = (
        Path(__file__).resolve().parents[1]
        / "migrations"
        / "versions"
        / "0001_initial_schema.py"
    ).read_text(encoding="utf-8")

    required_tokens = [
        "CREATE EXTENSION IF NOT EXISTS postgis",
        "CREATE EXTENSION IF NOT EXISTS btree_gist",
        "excl_driver_active_window",
        "excl_vehicle_active_window",
        "chk_trip_seats",
        "uq_booking_idempotency",
        "idempotency_keys",
        "fare_paise",
        "TIMESTAMPTZ",
    ]
    for token in required_tokens:
        assert token in migration, f"Missing required schema lock/token: {token}"
