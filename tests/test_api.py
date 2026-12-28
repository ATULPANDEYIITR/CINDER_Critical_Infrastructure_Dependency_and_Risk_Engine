"""API contract and input validation tests."""
from fastapi.testclient import TestClient

from src.cinder.api import app
from src.cinder.demo import build_demo_snapshot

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
    assert response.json()["scenario"]["disruptions"][0]["severity"] == 95
    missing = client.post("/api/v1/scenarios/disruptions", json={
        "asset_id": "not-an-asset", "severity": 95
    })
    assert missing.status_code == 404
    invalid = client.post("/api/v1/scenarios/disruptions", json={
        "asset_id": "grid-control-west", "severity": 101
    })
    assert invalid.status_code == 422


def test_custom_snapshot_analysis_is_stateless():
    snapshot = build_demo_snapshot().model_dump(mode="json")
    response = client.post("/api/v1/analysis/custom", json=snapshot)
    assert response.status_code == 200
    assert response.json()["summary"]["asset_count"] == 9
    assert client.get("/api/v1/snapshot").json()["assets"][0]["id"] == "grid-control-west"


def test_blast_radius_accepts_custom_snapshot_and_returns_explainable_path():
    response = client.post("/api/v1/analysis/blast-radius", json={
        "asset_id": "grid-control-west",
        "snapshot": build_demo_snapshot().model_dump(mode="json"),
        "min_strength": 0.05,
    })
    assert response.status_code == 200
    assert response.json()["source"]["id"] == "grid-control-west"
    assert response.json()["impacted_asset_count"] > 0


def test_combined_scenario_accepts_multiple_custom_disruptions():
    snapshot = build_demo_snapshot().model_dump(mode="json")
    response = client.post("/api/v1/scenarios/combined", json={
        "snapshot": snapshot,
        "disruptions": [
            {"asset_id": "grid-control-west", "severity": 100},
            {"asset_id": "identity-cloud", "severity": 90},
        ],
        "note": "Synthetic simultaneous service disruption",
    })
    assert response.status_code == 200
    assert len(response.json()["scenario"]["disruptions"]) == 2
    assert response.json()["risk_delta"] > 0


def test_combined_scenario_rejects_duplicate_assets_and_out_of_range_severity():
    duplicate = client.post("/api/v1/scenarios/combined", json={
        "disruptions": [
            {"asset_id": "grid-control-west", "severity": 80},
            {"asset_id": "grid-control-west", "severity": 90},
        ]
    })
    assert duplicate.status_code == 422
    invalid = client.post("/api/v1/scenarios/combined", json={
        "disruptions": [{"asset_id": "grid-control-west", "severity": 101}]
    })
    assert invalid.status_code == 422



def test_readiness_metrics_and_request_correlation_headers():
    response = client.get("/api/ready", headers={"X-Request-ID": "cinder-test-123"})
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.headers["x-request-id"] == "cinder-test-123"

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["requests_total"] >= 1
    assert metrics.json()["scope"] == "current_process"


def test_request_body_limit_rejects_oversized_payload():
    response = client.post(
        "/api/v1/analysis/custom",
        content=b"x" * (1024 * 1024 + 1),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers.get("x-request-id")



def test_quality_manifest_and_risk_register_export_routes():
    quality = client.get("/api/v1/analysis/quality")
    assert quality.status_code == 200
    assert quality.json()["metrics"]["asset_count"] == 9
    assert quality.json()["metrics"]["dependency_count"] == 15

    manifest = client.get("/api/v1/analysis/manifest")
    assert manifest.status_code == 200
    manifest_data = manifest.json()
    assert len(manifest_data["snapshot_sha256"]) == 64
    assert manifest_data["input_counts"]["assets"] == 9
    assert manifest_data["scoring_configuration"]["max_iterations"] > 0

    exported = client.get("/api/v1/exports/risk-register.csv")
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    assert 'filename="cinder-risk-register.csv"' in exported.headers["content-disposition"]
    assert "risk_score" in exported.text
    assert "Western Grid Control" in exported.text


def test_custom_snapshot_csv_export_validates_and_neutralises_formula_cells():
    snapshot = build_demo_snapshot().model_dump(mode="json")
    snapshot["assets"][0]["name"] = "=HYPERLINK(\"https://invalid.example\")"
    response = client.post("/api/v1/exports/risk-register.csv", json=snapshot)
    assert response.status_code == 200
    assert "'=HYPERLINK" in response.text

    invalid = client.post("/api/v1/exports/risk-register.csv", json={"assets": []})
    assert invalid.status_code == 422
