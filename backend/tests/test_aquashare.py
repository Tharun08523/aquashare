"""Automated tests covering SRS Section 18.1 key test cases (TC-01 to TC-12)."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import login_rate_limiter, report_rate_limiter
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.entities import User
from app.services.calculations import (
    calculate_fair_allocation,
    calculate_meteorological_indicator,
    evaluate_groundwater_trend,
)


@pytest.fixture()
def client():
    login_rate_limiter.reset()
    report_rate_limiter.reset()
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    # Seed test admin & analyst users (no sample data so TC-01 verifies empty DB)
    with TestingSession() as db:
        db.add_all(
            [
                User(username="test_admin", full_name="Test Admin", password_hash=hash_password("TestAdmin!23"), role="admin", active=True),
                User(username="test_analyst", full_name="Test Analyst", password_hash=hash_password("TestAnalyst!23"), role="analyst", active=True),
            ]
        )
        db.commit()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _login(client: TestClient, username: str, password: str) -> dict:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_tc01_empty_dashboard(client):
    """TC-01: Open dashboard with an empty database -> no errors, zero counts."""
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["waterbodies"]["total"] == 0
    assert data["rainfall"]["observation_count"] == 0
    assert data["groundwater"]["observation_count"] == 0
    assert data["reports"]["pending_count"] == 0


def test_tc02_tc03_tc04_tc05_tc06_tc07_report_lifecycle(client):
    """Covers TC-02, TC-03, TC-04, TC-05, TC-06, TC-07."""
    # TC-03: future date rejected
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    bad_resp = client.post(
        "/api/v1/reports",
        json={
            "area_text": "Sample Ward",
            "category": "Water scarcity",
            "description": "Future dated shortage report should fail validation.",
            "shortage_date": tomorrow,
        },
    )
    assert bad_resp.status_code == 422

    # TC-02: valid report saved as pending with tracking code
    good_resp = client.post(
        "/api/v1/reports",
        json={
            "area_text": "Sample Ward",
            "category": "Water scarcity",
            "description": "Sample: no piped water for two days in ward.",
            "shortage_date": date.today().isoformat(),
            "latitude": 11.941234,
            "longitude": 79.486789,
            "contact_info": "9999999999",
        },
    )
    assert good_resp.status_code == 201
    created = good_resp.json()
    assert created["status"] == "pending"
    assert created["tracking_code"].startswith("AQS-")

    # Track report works with tracking code
    track_resp = client.post("/api/v1/reports/track", json={"tracking_code": created["tracking_code"]})
    assert track_resp.status_code == 200
    assert track_resp.json()["status"] == "pending"

    # TC-04: pending report absent from public reports
    pub_before = client.get("/api/v1/reports")
    assert pub_before.status_code == 200
    assert len(pub_before.json()) == 0

    # TC-05: verify without login returns 401
    unauth = client.patch(f"/api/v1/admin/reports/{created['id']}", json={"status": "verified", "note": "No token"})
    assert unauth.status_code == 401

    # Analyst cannot verify reports (admin only)
    analyst_headers = _login(client, "test_analyst", "TestAnalyst!23")
    forbidden = client.patch(
        f"/api/v1/admin/reports/{created['id']}",
        headers=analyst_headers,
        json={"status": "verified", "note": "Trying as analyst"},
    )
    assert forbidden.status_code == 403

    # TC-06: verify as administrator changes status and logs audit entry
    admin_headers = _login(client, "test_admin", "TestAdmin!23")
    verify_resp = client.patch(
        f"/api/v1/admin/reports/{created['id']}",
        headers=admin_headers,
        json={"status": "verified", "note": "Checked by local office"},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["status"] == "verified"

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers).json()
    assert any(l["action"] == "report_verified" for l in logs)

    # TC-07: public report contains NO tracking_hash, NO contact_info, and only approximate coords
    pub_after = client.get("/api/v1/reports").json()
    assert len(pub_after) == 1
    r = pub_after[0]
    assert "tracking_hash" not in r
    assert "tracking_code" not in r
    assert "contact_info" not in r
    assert r["approx_latitude"] == 11.94
    assert r["approx_longitude"] == 79.49


def test_tc08_invalid_import_leaves_db_unchanged(client):
    """TC-08: Import a CSV file with one invalid row -> errors listed, DB unchanged."""
    admin_headers = _login(client, "test_admin", "TestAdmin!23")
    csv_bytes = (
        "station_code,station_name,latitude,longitude,observed_on,rainfall_mm,normal_mm\n"
        "ST1,Good Station,11.94,79.48,2026-12-01,45.2,50.0\n"
        "ST2,Bad Rain,11.95,79.49,2026-12-02,-10.0,50.0\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/admin/imports",
        headers=admin_headers,
        data={
            "dataset_kind": "rainfall",
            "title": "Test Bad Rainfall CSV",
            "publisher": "Pytest",
            "licence": "Test",
            "data_type": "sample",
        },
        files={"file": ("bad_rainfall.csv", csv_bytes, "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is False
    assert body["imported_count"] == 0
    assert len(body["errors"]) == 1
    assert body["errors"][0]["row"] == 3

    # Verify DB unchanged
    assert client.get("/api/v1/rainfall").json()["count"] == 0
    assert len(client.get("/api/v1/sources").json()) == 0


def test_tc09_tc10_drought_departure_calculations():
    """TC-09: actual 80, normal 100 -> -20%, Deficient. TC-10: no normal -> Insufficient data."""
    res_deficient = calculate_meteorological_indicator(80.0, 100.0)
    assert res_deficient["value"] == -20.0
    assert res_deficient["category"] == "Deficient"

    res_missing = calculate_meteorological_indicator(80.0, None)
    assert res_missing["value"] is None
    assert res_missing["category"] == "Insufficient data"


def test_br04_groundwater_trend_requires_five_years():
    """BR-04: Trend shown only with >= 5 distinct years in same season."""
    short_series = [
        (date(2024, 11, 1), 5.0),
        (date(2025, 11, 1), 5.5),
        (date(2026, 11, 1), 6.0),
    ]
    assert evaluate_groundwater_trend(short_series)["eligible"] is False

    long_series = [
        (date(2021, 11, 1), 5.0),
        (date(2022, 11, 1), 5.5),
        (date(2023, 11, 1), 6.0),
        (date(2024, 11, 1), 6.5),
        (date(2025, 11, 1), 7.0),
    ]
    res = evaluate_groundwater_trend(long_series)
    assert res["eligible"] is True
    assert res["trend"] == "declining"


def test_tc11_fair_allocation_deficit_mode():
    """TC-11: Supply below total minimum need -> proportional shares, total not above supply."""
    res = calculate_fair_allocation(
        available_supply_litres=110000,
        losses_litres=10000,
        lpcd=55.0,
        days=1,
        areas=[
            {"name": "Area A", "population": 1000, "other_demand_litres": 0},  # min = 55000
            {"name": "Area B", "population": 3000, "other_demand_litres": 0},  # min = 165000
        ],
    )
    assert res["net_distributable_litres"] == 100000
    assert res["total_allocated_litres"] <= 100000
    assert res["allocations"][0]["recommended_allocation_litres"] == pytest.approx(25000.0, abs=0.1)
    assert res["allocations"][1]["recommended_allocation_litres"] == pytest.approx(75000.0, abs=0.1)
