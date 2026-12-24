"""Validated domain models for CINDER snapshots and scenarios."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Asset(StrictModel):
    id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    sector: str = Field(min_length=2, max_length=80)
    criticality: int = Field(ge=1, le=5)
    description: str = Field(default="", max_length=500)
    exposed: bool = False


class Dependency(StrictModel):
    """A directed dependency: source requires target to operate."""

    source: str = Field(min_length=2, max_length=64)
    target: str = Field(min_length=2, max_length=64)
    strength: float = Field(gt=0, le=1)
    kind: Literal["operational", "digital", "supply_chain", "shared_service", "geographic"] = "operational"

    @model_validator(mode="after")
    def no_self_dependency(self) -> "Dependency":
        if self.source == self.target:
            raise ValueError("An asset cannot depend on itself")
        return self


class RiskSignal(StrictModel):
    id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]+$")
    asset_id: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=3, max_length=160)
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0, le=1)
    status: Literal["open", "monitoring", "mitigated"] = "open"


class InfrastructureSnapshot(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    assets: list[Asset] = Field(min_length=1, max_length=500)
    dependencies: list[Dependency] = Field(default_factory=list, max_length=5000)
    signals: list[RiskSignal] = Field(default_factory=list, max_length=2000)

    @model_validator(mode="after")
    def validate_references_and_uniqueness(self) -> "InfrastructureSnapshot":
        asset_ids = [asset.id for asset in self.assets]
        if len(asset_ids) != len(set(asset_ids)):
            raise ValueError("Asset identifiers must be unique")

        signal_ids = [signal.id for signal in self.signals]
        if len(signal_ids) != len(set(signal_ids)):
            raise ValueError("Risk signal identifiers must be unique")

        known_assets = set(asset_ids)
        seen_edges: set[tuple[str, str]] = set()
        for dependency in self.dependencies:
            if dependency.source not in known_assets or dependency.target not in known_assets:
                raise ValueError("Every dependency must reference two assets in the snapshot")
            edge = (dependency.source, dependency.target)
            if edge in seen_edges:
                raise ValueError("Duplicate directed dependencies are not allowed")
            seen_edges.add(edge)

        for signal in self.signals:
            if signal.asset_id not in known_assets:
                raise ValueError("Every risk signal must reference an asset in the snapshot")
        return self


class ScenarioRequest(StrictModel):
    asset_id: str = Field(min_length=2, max_length=64)
    severity: int = Field(ge=0, le=100)
    note: str = Field(default="User-defined disruption scenario", max_length=240)


class ScenarioShock(StrictModel):
    asset_id: str = Field(min_length=2, max_length=64)
    severity: int = Field(ge=0, le=100)


class CombinedScenarioRequest(StrictModel):
    """Multiple simultaneous shocks evaluated against one optional snapshot."""

    disruptions: list[ScenarioShock] = Field(min_length=1, max_length=20)
    note: str = Field(default="Combined user-defined disruption scenario", max_length=240)
    snapshot: InfrastructureSnapshot | None = None

    @model_validator(mode="after")
    def validate_unique_known_assets(self) -> "CombinedScenarioRequest":
        asset_ids = [item.asset_id for item in self.disruptions]
        if len(asset_ids) != len(set(asset_ids)):
            raise ValueError("A combined scenario may contain each asset only once")
        if self.snapshot is not None:
            known_assets = {asset.id for asset in self.snapshot.assets}
            if not set(asset_ids).issubset(known_assets):
                raise ValueError("Every disruption must reference an asset in the supplied snapshot")
        return self


class BlastRadiusRequest(StrictModel):
    asset_id: str = Field(min_length=2, max_length=64)
    snapshot: InfrastructureSnapshot | None = None
    min_strength: float = Field(default=0.05, ge=0.01, le=1.0)
