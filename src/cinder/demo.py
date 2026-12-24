"""Synthetic example topology. No real facilities or operators are represented."""
from .models import Asset, Dependency, InfrastructureSnapshot, RiskSignal


def build_demo_snapshot() -> InfrastructureSnapshot:
    assets = [
        Asset(id="grid-control-west", name="Western Grid Control", sector="Energy", criticality=5,
              exposed=True, description="Synthetic regional power-control service."),
        Asset(id="water-treatment-north", name="North Water Treatment", sector="Water", criticality=5,
              description="Synthetic treatment and distribution facility."),
        Asset(id="telecom-backbone", name="Telecom Backbone", sector="Telecommunications", criticality=5,
              exposed=True, description="Synthetic connectivity backbone."),
        Asset(id="identity-cloud", name="Identity Cloud Platform", sector="Digital services", criticality=4,
              exposed=True, description="Synthetic identity and access service."),
        Asset(id="fuel-distribution", name="Fuel Distribution Hub", sector="Energy supply", criticality=4,
              description="Synthetic fuel logistics and dispatch hub."),
        Asset(id="emergency-dispatch", name="Emergency Dispatch Network", sector="Public safety", criticality=5,
              description="Synthetic emergency coordination platform."),
        Asset(id="hospital-network", name="Regional Hospital Network", sector="Healthcare", criticality=5,
              description="Synthetic healthcare service network."),
        Asset(id="rail-logistics", name="Rail Logistics Exchange", sector="Transport", criticality=3,
              description="Synthetic freight coordination service."),
        Asset(id="payment-switch", name="National Payment Switch", sector="Financial services", criticality=4,
              exposed=True, description="Synthetic payment-routing service."),
    ]
    dependencies = [
        Dependency(source="water-treatment-north", target="grid-control-west", strength=.90),
        Dependency(source="water-treatment-north", target="telecom-backbone", strength=.55, kind="digital"),
        Dependency(source="telecom-backbone", target="grid-control-west", strength=.35),
        Dependency(source="identity-cloud", target="grid-control-west", strength=.40, kind="shared_service"),
        Dependency(source="emergency-dispatch", target="telecom-backbone", strength=.95, kind="digital"),
        Dependency(source="emergency-dispatch", target="identity-cloud", strength=.75, kind="digital"),
        Dependency(source="emergency-dispatch", target="grid-control-west", strength=.30),
        Dependency(source="hospital-network", target="grid-control-west", strength=.85),
        Dependency(source="hospital-network", target="telecom-backbone", strength=.70, kind="digital"),
        Dependency(source="hospital-network", target="identity-cloud", strength=.65, kind="shared_service"),
        Dependency(source="fuel-distribution", target="rail-logistics", strength=.45, kind="supply_chain"),
        Dependency(source="grid-control-west", target="fuel-distribution", strength=.60, kind="supply_chain"),
        Dependency(source="rail-logistics", target="telecom-backbone", strength=.50, kind="digital"),
        Dependency(source="payment-switch", target="identity-cloud", strength=.90, kind="digital"),
        Dependency(source="payment-switch", target="telecom-backbone", strength=.80, kind="digital"),
    ]
    signals = [
        RiskSignal(id="sig-grid-weather", asset_id="grid-control-west", title="Severe weather exposure",
                   likelihood=4, impact=5, confidence=.90, status="open"),
        RiskSignal(id="sig-water-pump", asset_id="water-treatment-north", title="Pump telemetry degradation",
                   likelihood=3, impact=4, confidence=.75, status="monitoring"),
        RiskSignal(id="sig-telecom-fiber", asset_id="telecom-backbone", title="Fiber route concentration",
                   likelihood=3, impact=5, confidence=.80, status="open"),
        RiskSignal(id="sig-identity-auth", asset_id="identity-cloud", title="Authentication anomaly trend",
                   likelihood=3, impact=4, confidence=.90, status="open"),
        RiskSignal(id="sig-fuel-inventory", asset_id="fuel-distribution", title="Inventory replenishment delay",
                   likelihood=2, impact=5, confidence=.65, status="monitoring"),
        RiskSignal(id="sig-hospital-generator", asset_id="hospital-network", title="Backup power readiness gap",
                   likelihood=2, impact=3, confidence=.75, status="mitigated"),
    ]
    return InfrastructureSnapshot(assets=assets, dependencies=dependencies, signals=signals)
