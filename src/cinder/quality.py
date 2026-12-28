"""Topology and observation quality diagnostics for CINDER snapshots."""
from __future__ import annotations

from collections import defaultdict, deque
from math import ceil
from typing import Any

from .models import InfrastructureSnapshot

LOW_CONFIDENCE_THRESHOLD = 0.5
WEAK_DEPENDENCY_THRESHOLD = 0.25


def analyze_quality(snapshot: InfrastructureSnapshot) -> dict[str, Any]:
    """Describe topology completeness and data-quality signals without changing scores."""
    assets = {asset.id: asset for asset in snapshot.assets}
    asset_ids = sorted(assets)
    adjacency: dict[str, set[str]] = {asset_id: set() for asset_id in asset_ids}
    dependents: dict[str, set[str]] = defaultdict(set)
    signal_counts: dict[str, int] = defaultdict(int)

    for edge in snapshot.dependencies:
        adjacency[edge.source].add(edge.target)
        adjacency[edge.target].add(edge.source)
        dependents[edge.target].add(edge.source)

    for signal in snapshot.signals:
        signal_counts[signal.asset_id] += 1

    components: list[list[str]] = []
    visited: set[str] = set()
    for start in asset_ids:
        if start in visited:
            continue
        queue = deque([start])
        visited.add(start)
        component: list[str] = []
        while queue:
            current = queue.popleft()
            component.append(current)
            for neighbor in sorted(adjacency[current] - visited):
                visited.add(neighbor)
                queue.append(neighbor)
        components.append(sorted(component))

    isolated = [asset_id for asset_id in asset_ids if not adjacency[asset_id]]
    without_signals = [asset_id for asset_id in asset_ids if signal_counts[asset_id] == 0]
    low_confidence = sorted(
        signal.id for signal in snapshot.signals
        if signal.confidence < LOW_CONFIDENCE_THRESHOLD
    )
    weak_edges = [
        {
            "source": edge.source,
            "source_name": assets[edge.source].name,
            "target": edge.target,
            "target_name": assets[edge.target].name,
            "strength": edge.strength,
            "kind": edge.kind,
        }
        for edge in snapshot.dependencies
        if edge.strength < WEAK_DEPENDENCY_THRESHOLD
    ]
    weak_edges.sort(key=lambda item: (item["strength"], item["source"], item["target"]))

    concentration_threshold = max(3, ceil(len(asset_ids) * 0.2))
    concentrated = [
        {
            "provider_id": provider_id,
            "provider_name": assets[provider_id].name,
            "dependent_count": len(dependent_ids),
            "dependent_ids": sorted(dependent_ids),
        }
        for provider_id, dependent_ids in dependents.items()
        if len(dependent_ids) >= concentration_threshold
    ]
    concentrated.sort(key=lambda item: (-item["dependent_count"], item["provider_id"]))

    asset_count = len(asset_ids)
    connected_assets = asset_count - len(isolated)
    signal_covered_assets = asset_count - len(without_signals)
    possible_edges = asset_count * (asset_count - 1)
    findings: list[dict[str, Any]] = []

    def add_finding(code: str, severity: str, message: str,
                    affected_asset_ids: list[str]) -> None:
        findings.append({
            "code": code,
            "severity": severity,
            "message": message,
            "affected_asset_ids": sorted(set(affected_asset_ids)),
        })

    if isolated:
        add_finding(
            "ISOLATED_ASSETS", "warning",
            "Assets have no declared dependency relationships.", isolated,
        )
    if len(components) > 1:
        add_finding(
            "DISCONNECTED_COMPONENTS", "info",
            "The dependency graph contains multiple weakly connected components.",
            [asset_id for component in components for asset_id in component],
        )
    if without_signals:
        add_finding(
            "ASSETS_WITHOUT_SIGNALS", "info",
            "Assets without risk observations rely on their criticality baseline.",
            without_signals,
        )
    if low_confidence:
        low_confidence_set = set(low_confidence)
        low_confidence_assets = [
            signal.asset_id for signal in snapshot.signals
            if signal.id in low_confidence_set
        ]
        add_finding(
            "LOW_CONFIDENCE_SIGNALS", "warning",
            "Some risk observations have confidence below 0.5.",
            low_confidence_assets,
        )
    if weak_edges:
        add_finding(
            "WEAK_DEPENDENCY_EDGES", "info",
            "Some declared dependencies have strength below 0.25.",
            [item["source"] for item in weak_edges]
            + [item["target"] for item in weak_edges],
        )
    if concentrated:
        add_finding(
            "PROVIDER_CONCENTRATION", "warning",
            "One or more providers support several dependent assets.",
            [item["provider_id"] for item in concentrated]
            + [asset_id for item in concentrated for asset_id in item["dependent_ids"]],
        )

    findings.sort(key=lambda item: (item["severity"], item["code"]))
    return {
        "thresholds": {
            "low_confidence": LOW_CONFIDENCE_THRESHOLD,
            "weak_dependency_strength": WEAK_DEPENDENCY_THRESHOLD,
            "provider_concentration_dependents": concentration_threshold,
        },
        "metrics": {
            "asset_count": asset_count,
            "dependency_count": len(snapshot.dependencies),
            "dependency_coverage_pct": round(connected_assets / asset_count * 100, 1),
            "weakly_connected_component_count": len(components),
            "largest_component_size": max((len(item) for item in components), default=0),
            "isolated_asset_count": len(isolated),
            "assets_without_signals_count": len(without_signals),
            "signal_coverage_pct": round(signal_covered_assets / asset_count * 100, 1),
            "low_confidence_signal_count": len(low_confidence),
            "weak_dependency_count": len(weak_edges),
            "concentrated_provider_count": len(concentrated),
            "graph_density_pct": round(
                len(snapshot.dependencies) / possible_edges * 100, 2
            ) if possible_edges else 0.0,
        },
        "components": components,
        "isolated_asset_ids": isolated,
        "assets_without_signals": without_signals,
        "low_confidence_signal_ids": low_confidence,
        "weak_dependencies": weak_edges,
        "concentrated_providers": concentrated,
        "findings": findings,
        "interpretation": (
            "Diagnostics describe declared topology and observation coverage. "
            "They are not reliability ratings, failure probabilities, or proof "
            "that an undeclared dependency does not exist."
        ),
    }
