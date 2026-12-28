"""Manifest and CSV reporting tests."""
import csv
import io

from src.cinder.models import Asset, InfrastructureSnapshot
from src.cinder.reporting import (
    build_analysis_manifest,
    build_risk_register_csv,
    snapshot_fingerprint,
)


def test_manifest_fingerprint_is_stable_and_records_model_parameters():
    snapshot = InfrastructureSnapshot(
        assets=[Asset(
            id="asset-one", name="Asset One", sector="Energy", criticality=3,
        )],
    )
    manifest = build_analysis_manifest(snapshot)
    assert manifest["snapshot_sha256"] == snapshot_fingerprint(snapshot)
    assert len(manifest["snapshot_sha256"]) == 64
    assert manifest["input_counts"]["assets"] == 1
    assert manifest["scoring_configuration"]["max_iterations"] > 0


def test_csv_register_neutralises_formula_like_text_cells():
    snapshot = InfrastructureSnapshot(
        assets=[Asset(
            id="asset-one", name='=HYPERLINK("https://invalid.example")',
            sector="+Untrusted", criticality=3,
        )],
    )
    content = build_risk_register_csv(snapshot)
    rows = list(csv.DictReader(io.StringIO(content)))
    assert len(rows) == 1
    assert rows[0]["asset_name"].startswith("'=")
    assert rows[0]["sector"].startswith("'+")
    assert rows[0]["risk_band"] in {"low", "moderate", "high", "critical"}


def test_csv_register_neutralises_formula_markers_after_leading_whitespace():
    risky_values = [
        " =HYPERLINK(\"https://invalid.example\")",
        "\t+SUM(1,1)",
        "\r-1+1",
        "\n@SUM(1,1)",
    ]
    for index, value in enumerate(risky_values):
        snapshot = InfrastructureSnapshot(
            assets=[Asset(
                id="asset-one", name=f"Asset {index}", sector=value, criticality=3,
            )],
        )
        rows = list(csv.DictReader(io.StringIO(build_risk_register_csv(snapshot))))
        assert rows[0]["sector"].startswith("'")
