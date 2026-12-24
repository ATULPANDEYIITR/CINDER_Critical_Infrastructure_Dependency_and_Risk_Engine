"""Behavioral tests for risk propagation and dependency analysis."""
import pytest
from pydantic import ValidationError

from src.cinder.demo import build_demo_snapshot
from src.cinder.engine import (
    analyze,
    analyze_asset,
    blast_radius,
    simulate_disruption,
    simulate_disruptions,
)
from src.cinder.models import Asset, CombinedScenarioRequest, Dependency, InfrastructureSnapshot


def test_demo_contains_synthetic_assets_dependencies_and_signals():
    report = analyze(build_demo_snapshot())
    assert report["summary"]["asset_count"] == 9
    assert report["summary"]["dependency_count"] == 15
    assert report["summary"]["signal_count"] == 6
    assert report["summary"]["overall_risk"] >= 0


def test_provider_disruption_propagates_in_the_correct_direction():
    snapshot = build_demo_snapshot()
    before = analyze_asset(snapshot, "hospital-network")["asset"]["score"]
    result = simulate_disruption(snapshot, "grid-control-west", 100)
    after = next(row["after"] for row in result["changes"] if row["id"] == "hospital-network")
    assert after > before


def test_scenario_does_not_mutate_baseline_snapshot():
    snapshot = build_demo_snapshot()
    first = analyze(snapshot)
    simulate_disruption(snapshot, "telecom-backbone", 100)
    assert analyze(snapshot) == first


def test_unknown_asset_is_not_found():
    snapshot = build_demo_snapshot()
    assert analyze_asset(snapshot, "unknown-asset") is None
    assert simulate_disruption(snapshot, "unknown-asset", 90) is None
    assert blast_radius(snapshot, "unknown-asset") is None


def test_unknown_dependency_reference_is_rejected():
    asset = Asset(id="asset-one", name="Asset One", sector="Energy", criticality=3)
    with pytest.raises(ValidationError):
        InfrastructureSnapshot(assets=[asset], dependencies=[
            Dependency(source="asset-one", target="missing-asset", strength=.5)
        ])


def test_duplicate_asset_identifiers_and_edges_are_rejected():
    asset = Asset(id="asset-one", name="Asset One", sector="Energy", criticality=3)
    with pytest.raises(ValidationError):
        InfrastructureSnapshot(assets=[asset, asset])
    second = Asset(id="asset-two", name="Asset Two", sector="Water", criticality=2)
    with pytest.raises(ValidationError):
        InfrastructureSnapshot(assets=[asset, second], dependencies=[
            Dependency(source="asset-two", target="asset-one", strength=.5),
            Dependency(source="asset-two", target="asset-one", strength=.7),
        ])


def test_cycles_are_reported_and_scores_stay_bounded():
    snapshot = InfrastructureSnapshot(
        assets=[
            Asset(id="asset-one", name="Asset One", sector="Energy", criticality=4),
            Asset(id="asset-two", name="Asset Two", sector="Water", criticality=3),
        ],
        dependencies=[
            Dependency(source="asset-one", target="asset-two", strength=.8),
            Dependency(source="asset-two", target="asset-one", strength=.7),
        ],
    )
    report = analyze(snapshot)
    assert any(item["code"] == "DEPENDENCY_CYCLE" for item in report["warnings"])
    assert all(0 <= item["score"] <= 100 for item in report["assets"])


def test_zero_severity_has_no_impact():
    result = simulate_disruption(build_demo_snapshot(), "grid-control-west", 0)
    assert result["risk_delta"] == 0
    assert result["resilience_delta"] == 0


def test_combined_scenario_applies_multiple_simultaneous_shocks():
    result = simulate_disruptions(build_demo_snapshot(), {
        "grid-control-west": 100,
        "identity-cloud": 90,
    })
    assert len(result["scenario"]["disruptions"]) == 2
    assert result["risk_delta"] > 0
    assert any(item["delta"] > 0 for item in result["changes"])


def test_combined_scenario_rejects_unknown_assets():
    assert simulate_disruptions(build_demo_snapshot(), {"unknown-asset": 100}) is None


def test_blast_radius_explains_provider_to_dependent_paths():
    result = blast_radius(build_demo_snapshot(), "grid-control-west")
    hospital = next(item for item in result["impacted_assets"]
                    if item["id"] == "hospital-network")
    assert result["impacted_asset_count"] > 0
    assert hospital["path"][0]["id"] == "grid-control-west"
    assert hospital["path"][-1]["id"] == "hospital-network"
    assert 0 < hospital["path_strength"] <= 1


def test_asset_risk_explains_when_a_dependency_is_the_dominant_driver():
    report = analyze(build_demo_snapshot())
    hospital = next(item for item in report["assets"] if item["id"] == "hospital-network")
    assert hospital["risk_source"] in {"local", "dependency"}
    if hospital["risk_source"] == "dependency":
        assert hospital["dominant_dependency"]["provider_id"]
        assert hospital["dominant_dependency"]["contribution"] > 0


def test_combined_request_rejects_duplicate_and_unknown_disruptions():
    with pytest.raises(ValidationError):
        CombinedScenarioRequest(disruptions=[
            {"asset_id": "grid-control-west", "severity": 80},
            {"asset_id": "grid-control-west", "severity": 90},
        ])
    with pytest.raises(ValidationError):
        CombinedScenarioRequest(
            snapshot=build_demo_snapshot(),
            disruptions=[{"asset_id": "unknown-asset", "severity": 80}],
        )
