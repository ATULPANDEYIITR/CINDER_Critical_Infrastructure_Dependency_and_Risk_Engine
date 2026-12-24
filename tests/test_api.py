"""API contract and input validation tests."""
from fastapi.testclient import TestClient

from src.cinder.api import app

client = TestClient(app)


def test_health_and_dashboard_routes():
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert client.get("/").status_code == 200
    assert client.get("/api/v1/overview").json()["asset_count"] == 9


def test_inventory_and_asset_detail_routes():
    report = client.get("/api/v1/analysis")
    assert report.status_code == 200
    assert len(report.json()["assets"]) == 9
    assert len(client.get("/api/v1/dependencies").json()) == 15
    assert client.get("/api/v1/analysis/hospital-network").status_code == 200
    assert client.get("/api/v1/analysis/unknown-asset").status_code == 404


def test_disruption_scenario_and_input_validation():
    response = client.post("/api/v1/scenarios/disruptions", json={
        "asset_id": "grid-control-west", "severity": 95
    })
    assert response.status_code == 200
    assert response.json()["scenario"]["severity"] == 95
    missing = client.post("/api/v1/scenarios/disruptions", json={
        "asset_id": "not-an-asset", "severity": 95
    })
    assert missing.status_code == 404
    invalid = client.post("/api/v1/scenarios/disruptions", json={
        "asset_id": "grid-control-west", "severity": 101
    })
    assert invalid.status_code == 422
