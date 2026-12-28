"""Topology-quality diagnostic tests."""
from src.cinder.demo import build_demo_snapshot
from src.cinder.models import Asset, Dependency, InfrastructureSnapshot, RiskSignal
from src.cinder.quality import analyze_quality


def test_demo_quality_reports_signal_coverage_and_provider_concentration():
    quality = analyze_quality(build_demo_snapshot())
    assert quality["metrics"]["asset_count"] == 9
    assert quality["metrics"]["dependency_count"] == 15
    assert quality["metrics"]["assets_without_signals_count"] == 3
    assert quality["metrics"]["weakly_connected_component_count"] == 1
    assert quality["metrics"]["concentrated_provider_count"] >= 1
    assert "PROVIDER_CONCENTRATION" in {
        item["code"] for item in quality["findings"]
    }


def test_quality_flags_isolated_assets_weak_edges_and_low_confidence():
    snapshot = InfrastructureSnapshot(
        assets=[
            Asset(id="asset-one", name="Asset One", sector="Energy", criticality=3),
            Asset(id="asset-two", name="Asset Two", sector="Water", criticality=2),
            Asset(id="asset-three", name="Asset Three", sector="Health", criticality=4),
        ],
        dependencies=[
            Dependency(source="asset-one", target="asset-two", strength=0.2),
        ],
        signals=[
            RiskSignal(
                id="signal-one", asset_id="asset-one", title="Low confidence observation",
                likelihood=2, impact=3, confidence=0.2,
            ),
        ],
    )
    quality = analyze_quality(snapshot)
    codes = {item["code"] for item in quality["findings"]}
    assert quality["isolated_asset_ids"] == ["asset-three"]
    assert quality["metrics"]["weakly_connected_component_count"] == 2
    assert quality["metrics"]["weak_dependency_count"] == 1
    assert quality["metrics"]["low_confidence_signal_count"] == 1
    assert {"ISOLATED_ASSETS", "DISCONNECTED_COMPONENTS",
            "WEAK_DEPENDENCY_EDGES", "LOW_CONFIDENCE_SIGNALS"} <= codes


def test_quality_is_deterministic_and_does_not_mutate_snapshot():
    snapshot = build_demo_snapshot()
    before = snapshot.model_dump(mode="json")
    first = analyze_quality(snapshot)
    second = analyze_quality(snapshot)
    assert first == second
    assert snapshot.model_dump(mode="json") == before
