"""Deterministic dependency propagation and infrastructure risk analytics."""
from __future__ import annotations

import heapq
from collections import defaultdict
from typing import Any

from .models import InfrastructureSnapshot\nfrom .quality import analyze_quality

PROPAGATION_FACTOR = 0.62
CONVERGENCE_TOLERANCE = 1e-7
MAX_ITERATIONS = 250
MIN_REACH_STRENGTH = 0.05


def risk_band(score: float) -> str:
    if score >= 75:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "moderate"
    return "low"


def _local_scores(snapshot: InfrastructureSnapshot) -> dict[str, float]:
    by_asset: dict[str, list[Any]] = defaultdict(list)
    for signal in snapshot.signals:
        by_asset[signal.asset_id].append(signal)
    scores: dict[str, float] = {}
    for asset in snapshot.assets:
        baseline = asset.criticality * 7.0 + (3.0 if asset.exposed else 0.0)
        factors = {"open": 1.0, "monitoring": 0.75, "mitigated": 0.25}
        signal_scores = [
            100.0 * signal.likelihood * signal.impact / 25.0
            * signal.confidence * factors[signal.status]
            for signal in by_asset[asset.id]
        ]
        scores[asset.id] = min(100.0, max([baseline, *signal_scores]))
    return scores


def _provider_index(snapshot: InfrastructureSnapshot) -> dict[str, list[tuple[str, float]]]:
    """Map each dependent asset to the provider assets it requires."""
    providers: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for edge in snapshot.dependencies:
        providers[edge.source].append((edge.target, edge.strength))
    return providers


def _propagate(snapshot: InfrastructureSnapshot, local: dict[str, float],
               overrides: dict[str, float] | None = None) -> dict[str, float]:
    anchors = {key: min(100.0, max(0.0, float(value)))
               for key, value in (overrides or {}).items() if key in local}
    scores = dict(local)
    for asset_id, score in anchors.items():
        scores[asset_id] = max(scores[asset_id], score)
    providers = _provider_index(snapshot)
    for _ in range(MAX_ITERATIONS):
        next_scores: dict[str, float] = {}
        largest_change = 0.0
        for asset in snapshot.assets:
            contributions = [scores[provider] * strength * PROPAGATION_FACTOR
                             for provider, strength in providers[asset.id]]
            propagated = max(contributions, default=0.0)
            value = min(100.0, max(local[asset.id], anchors.get(asset.id, 0.0), propagated))
            next_scores[asset.id] = value
            largest_change = max(largest_change, abs(value - scores[asset.id]))
        scores = next_scores
        if largest_change < CONVERGENCE_TOLERANCE:
            break
    return scores


def _cycle_groups(snapshot: InfrastructureSnapshot) -> list[list[str]]:
    adjacency: dict[str, list[str]] = defaultdict(list)
    for edge in snapshot.dependencies:
        adjacency[edge.source].append(edge.target)
    visited: set[str] = set()
    active: list[str] = []
    active_set: set[str] = set()
    found: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        visited.add(node)
        active.append(node)
        active_set.add(node)
        for neighbor in adjacency[node]:
            if neighbor not in visited:
                visit(neighbor)
            elif neighbor in active_set:
                found.add(tuple(sorted(active[active.index(neighbor):])))
        active.pop()
        active_set.remove(node)

    for asset in snapshot.assets:
        if asset.id not in visited:
            visit(asset.id)
    return [list(group) for group in sorted(found)]


def _dependent_index(snapshot: InfrastructureSnapshot) -> dict[str, list[tuple[str, float]]]:
    """Map each provider to its dependent assets."""
    dependents: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for edge in snapshot.dependencies:
        dependents[edge.target].append((edge.source, edge.strength))
    return dependents


def _best_paths(snapshot: InfrastructureSnapshot, start: str,
                min_strength: float = MIN_REACH_STRENGTH) -> dict[str, tuple[float, list[str]]]:
    """Find maximum-product dependency paths from a provider to its dependents."""
    dependents = _dependent_index(snapshot)
    best: dict[str, float] = {start: 1.0}
    parent: dict[str, str] = {}
    queue: list[tuple[float, str]] = [(-1.0, start)]
    while queue:
        negative_strength, current = heapq.heappop(queue)
        current_strength = -negative_strength
        if current_strength + 1e-12 < best.get(current, 0.0):
            continue
        for dependent, edge_strength in dependents[current]:
            candidate = current_strength * edge_strength
            if candidate < min_strength:
                continue
            if candidate > best.get(dependent, 0.0) + 1e-9:
                best[dependent] = candidate
                parent[dependent] = current
                heapq.heappush(queue, (-candidate, dependent))
    result: dict[str, tuple[float, list[str]]] = {}
    for asset_id, strength in best.items():
        if asset_id == start:
            continue
        path = [asset_id]
        current = asset_id
        while current != start and current in parent:
            current = parent[current]
            path.append(current)
        if path[-1] == start:
            result[asset_id] = (strength, list(reversed(path)))
    return result


def _reachability(snapshot: InfrastructureSnapshot) -> dict[str, tuple[int, float]]:
    index = {asset.id: asset for asset in snapshot.assets}
    denominator = max(1, len(snapshot.assets) - 1)
    result: dict[str, tuple[int, float]] = {}
    for start in index:
        reachable = _best_paths(snapshot, start)
        weighted = sum(
            strength * index[asset_id].criticality / 5.0
            for asset_id, (strength, _) in reachable.items()
        )
        result[start] = (len(reachable), min(100.0, weighted / denominator * 100.0))
    return result


def blast_radius(snapshot: InfrastructureSnapshot, asset_id: str,
                 min_strength: float = MIN_REACH_STRENGTH) -> dict[str, Any] | None:
    """Explain reachable downstream services with their strongest dependency paths."""
    assets = {asset.id: asset for asset in snapshot.assets}
    root = assets.get(asset_id)
    if root is None:
        return None
    scores = _propagate(snapshot, _local_scores(snapshot))
    paths = _best_paths(snapshot, asset_id, min_strength)
    impacts = []
    for dependent_id, (strength, path_ids) in paths.items():
        dependent = assets[dependent_id]
        score = round(scores[dependent_id], 1)
        impacts.append({
            "id": dependent_id,
            "name": dependent.name,
            "sector": dependent.sector,
            "risk_score": score,
            "risk_band": risk_band(score),
            "path_strength": round(strength, 4),
            "impact_priority": round(score * strength, 1),
            "path": [{"id": path_id, "name": assets[path_id].name} for path_id in path_ids],
        })
    impacts.sort(key=lambda item: (-item["impact_priority"], -item["path_strength"], item["name"].lower()))
    return {
        "source": {"id": root.id, "name": root.name, "sector": root.sector},
        "min_path_strength": min_strength,
        "impacted_asset_count": len(impacts),
        "impacted_assets": impacts,
    }


def analyze(snapshot: InfrastructureSnapshot,
            overrides: dict[str, float] | None = None) -> dict[str, Any]:
    local = _local_scores(snapshot)
    scores = _propagate(snapshot, local, overrides)
    reach = _reachability(snapshot)
    assets_by_id = {asset.id: asset for asset in snapshot.assets}
    incoming: dict[str, list[Any]] = defaultdict(list)
    outgoing: dict[str, list[Any]] = defaultdict(list)
    for edge in snapshot.dependencies:
        outgoing[edge.source].append(edge)
        incoming[edge.target].append(edge)
    provider_index = _provider_index(snapshot)
    rows = []
    for asset in snapshot.assets:
        count, centrality = reach[asset.id]
        candidates = [
            (scores[provider] * strength * PROPAGATION_FACTOR, provider, strength)
            for provider, strength in provider_index[asset.id]
        ]
        contribution, provider_id, edge_strength = max(candidates, default=(0.0, None, 0.0))
        dependency_driver = contribution > local[asset.id] + 1e-9
        score = round(scores[asset.id], 1)
        rows.append({
            "id": asset.id, "name": asset.name, "sector": asset.sector,
            "criticality": asset.criticality, "exposed": asset.exposed,
            "description": asset.description, "local_score": round(local[asset.id], 1),
            "score": score, "band": risk_band(score),
            "risk_source": "dependency" if dependency_driver else "local",
            "dominant_dependency": ({
                "provider_id": provider_id,
                "provider_name": assets_by_id[provider_id].name,
                "edge_strength": round(edge_strength, 3),
                "contribution": round(contribution, 1),
            } if dependency_driver and provider_id is not None else None),
            "dependency_count": len(outgoing[asset.id]),
            "dependent_count": len(incoming[asset.id]), "blast_radius": count,
            "centrality_score": round(centrality, 1),
            "potential_single_point_of_failure": len(incoming[asset.id]) >= 2 and centrality >= 25.0,
        })
    rows.sort(key=lambda item: (-item["score"], -item["criticality"], item["name"].lower()))
    weighted_risk = sum(row["score"] * row["criticality"] for row in rows) / sum(
        row["criticality"] for row in rows
    )
    distribution = {band: sum(row["band"] == band for row in rows)
                    for band in ("critical", "high", "moderate", "low")}
    cycles = _cycle_groups(snapshot)
    warnings = []
    if cycles:
        warnings.append({"code": "DEPENDENCY_CYCLE", "severity": "warning",
                         "message": "Circular dependency groups can complicate outage analysis.",
                         "groups": cycles})
    if any(row["potential_single_point_of_failure"] for row in rows):
        warnings.append({"code": "CONCENTRATED_DEPENDENCY", "severity": "info",
                         "message": "One or more providers have a material downstream blast radius."})
    edges = [{
        "source": edge.source, "source_name": assets_by_id[edge.source].name,
        "target": edge.target, "target_name": assets_by_id[edge.target].name,
        "strength": edge.strength, "kind": edge.kind,
    } for edge in snapshot.dependencies]
    return {
        "summary": {
            "asset_count": len(rows), "dependency_count": len(edges),
            "signal_count": len(snapshot.signals), "overall_risk": round(weighted_risk, 1),
            "resilience_index": round(max(0.0, 100.0 - weighted_risk), 1),
            "risk_distribution": distribution,
            "high_risk_count": distribution["critical"] + distribution["high"],
            "potential_single_points_of_failure": sum(
                row["potential_single_point_of_failure"] for row in rows
            ),
        },
        "assets": rows, "dependencies": edges, "warnings": warnings,\n        "quality": analyze_quality(snapshot),
        "convergence": {"tolerance": CONVERGENCE_TOLERANCE,
                        "max_iterations": MAX_ITERATIONS,
                        "propagation_factor": PROPAGATION_FACTOR},
    }


def analyze_asset(snapshot: InfrastructureSnapshot, asset_id: str) -> dict[str, Any] | None:
    report = analyze(snapshot)
    asset = next((row for row in report["assets"] if row["id"] == asset_id), None)
    if asset is None:
        return None
    signals = [signal.model_dump() for signal in snapshot.signals
               if signal.asset_id == asset_id]
    dependencies = [edge for edge in report["dependencies"] if edge["source"] == asset_id]
    dependents = [edge for edge in report["dependencies"] if edge["target"] == asset_id]
    return {"asset": asset, "signals": signals, "dependencies": dependencies,
            "dependents": dependents,
            "blast_radius": blast_radius(snapshot, asset_id)}


def simulate_disruptions(snapshot: InfrastructureSnapshot,
                         disruptions: dict[str, int],
                         note: str = "Combined user-defined disruption scenario"
                         ) -> dict[str, Any] | None:
    known_assets = {asset.id for asset in snapshot.assets}
    if not disruptions or not set(disruptions).issubset(known_assets):
        return None
    baseline = analyze(snapshot)
    scenario = analyze(snapshot, overrides={key: float(value) for key, value in disruptions.items()})
    baseline_scores = {item["id"]: item["score"] for item in baseline["assets"]}
    names = {asset.id: asset.name for asset in snapshot.assets}
    changes = []
    for item in scenario["assets"]:
        before = baseline_scores[item["id"]]
        changes.append({"id": item["id"], "name": item["name"], "before": before,
                        "after": item["score"], "delta": round(item["score"] - before, 1),
                        "band": item["band"]})
    changes.sort(key=lambda item: (-item["delta"], -item["after"]))
    shock_list = [
        {"asset_id": asset_id, "asset_name": names[asset_id], "severity": severity}
        for asset_id, severity in sorted(disruptions.items())
    ]
    return {
        "scenario": {"disruptions": shock_list, "note": note},
        "baseline": baseline["summary"], "result": scenario["summary"],
        "risk_delta": round(scenario["summary"]["overall_risk"] -
                            baseline["summary"]["overall_risk"], 1),
        "resilience_delta": round(scenario["summary"]["resilience_index"] -
                                  baseline["summary"]["resilience_index"], 1),
        "changes": changes,
    }


def simulate_disruption(snapshot: InfrastructureSnapshot, asset_id: str,
                        severity: int, note: str = "User-defined disruption scenario"
                        ) -> dict[str, Any] | None:
    return simulate_disruptions(snapshot, {asset_id: severity}, note)
