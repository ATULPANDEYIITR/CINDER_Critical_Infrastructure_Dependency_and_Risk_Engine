"""Behavioral tests for risk propagation and dependency analysis."""
import pytest
from pydantic import ValidationError

from src.cinder.demo import build_demo_snapshot
from src.cinder.engine import analyze, analyze_asset, simulate_disruption
from src.cinder.models import Asset, Dependency, InfrastructureSnapshot


def test_demo_contains_synthetic_assets_dependencies_and_signals():
    snapshot = build_demo_snapshot()
    report = analyze(snapshot)
    assert report["summary"]["asset_count"] == 9
    assert report["summary"]["dependency_count"] == 15
    assert report["summary"]["signal_count"] == 6
    assert report["summary"]["overall_risk"] >= 0


def test_provider_disruption_propagates_to_dependent_hospital():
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
    snapshot = build_demo_snapshot()
    result = simulate_disruption(snapshot, "grid-control-west", 0)
    assert result["risk_delta"] == 0
    assert result["resilience_delta"] == 0
