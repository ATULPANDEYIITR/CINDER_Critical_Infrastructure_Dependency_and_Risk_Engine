"""Reproducible analysis manifests and spreadsheet-safe risk-register exports."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any

from . import __version__
from .engine import (
    CONVERGENCE_TOLERANCE,
    MAX_ITERATIONS,
    PROPAGATION_FACTOR,
    analyze,
)
from .models import InfrastructureSnapshot


def snapshot_fingerprint(snapshot: InfrastructureSnapshot) -> str:
    """Return a SHA-256 digest of the validated, canonical JSON snapshot."""
    canonical = json.dumps(
        snapshot.model_dump(mode="json"),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def build_analysis_manifest(snapshot: InfrastructureSnapshot) -> dict[str, Any]:
    """Describe the input and scoring configuration used for an analysis."""
    return {
        "service": "CINDER",
        "model_version": __version__,
        "schema_version": snapshot.schema_version,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "snapshot_sha256": snapshot_fingerprint(snapshot),
        "input_counts": {
            "assets": len(snapshot.assets),
            "dependencies": len(snapshot.dependencies),
            "risk_signals": len(snapshot.signals),
        },
        "scoring_configuration": {
            "propagation_factor": PROPAGATION_FACTOR,
            "convergence_tolerance": CONVERGENCE_TOLERANCE,
            "max_iterations": MAX_ITERATIONS,
        },
        "data_boundary": (
            "Synthetic or caller-supplied data only. The digest identifies the "
            "validated input; it does not attest to provenance or truth."
        ),
    }


def _spreadsheet_safe(value: str) -> str:
    """Neutralise formula markers after any leading spreadsheet whitespace."""
    candidate = value.lstrip(" \t\r\n")
    if candidate.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def build_risk_register_csv(snapshot: InfrastructureSnapshot) -> str:
    """Render a compact CSV risk register with untrusted text safely neutralised."""
    report = analyze(snapshot)
    signal_counts: dict[str, int] = {}
    for signal in snapshot.signals:
        signal_counts[signal.asset_id] = signal_counts.get(signal.asset_id, 0) + 1

    fields = [
        "asset_id", "asset_name", "sector", "criticality", "exposed",
        "local_score", "risk_score", "risk_band", "risk_source",
        "dependency_count", "dependent_count", "blast_radius",
        "centrality_score", "risk_signal_count",
    ]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for asset in report["assets"]:
        writer.writerow({
            "asset_id": _spreadsheet_safe(asset["id"]),
            "asset_name": _spreadsheet_safe(asset["name"]),
            "sector": _spreadsheet_safe(asset["sector"]),
            "criticality": asset["criticality"],
            "exposed": asset["exposed"],
            "local_score": asset["local_score"],
            "risk_score": asset["score"],
            "risk_band": asset["band"],
            "risk_source": asset["risk_source"],
            "dependency_count": asset["dependency_count"],
            "dependent_count": asset["dependent_count"],
            "blast_radius": asset["blast_radius"],
            "centrality_score": asset["centrality_score"],
            "risk_signal_count": signal_counts.get(asset["id"], 0),
        })
    return output.getvalue()
