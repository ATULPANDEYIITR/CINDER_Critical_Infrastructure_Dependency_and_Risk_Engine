# CINDER delivery plan

## Purpose

Build a defensive infrastructure-dependency analysis workspace that makes interdependencies, systemic exposure and synthetic disruption scenarios easier to inspect. Real-world infrastructure records and operational integrations remain out of scope until an approved security and governance design exists.

## Definition of done

- [x] Strict asset, dependency, signal and scenario input models.
- [x] Referential-integrity, duplicate-ID, duplicate-edge and self-dependency validation.
- [x] Deterministic local risk scoring with confidence and mitigation-status weighting.
- [x] Bounded cascade propagation with persistent scenario shocks.
- [x] Circular dependency warnings, strongest-path blast-radius explanations and risk attribution.
- [x] Non-mutating single-asset and simultaneous multi-asset disruption scenarios.
- [x] Stateless custom snapshot analysis with validated JSON import/export.
- [x] Responsive dashboard with topology, signals, risk register and scenario lab.
- [x] Accessible focus states, labels, keyboard operation and reduced-motion support.
- [x] API health, overview, inventory, custom analysis, blast-radius explanation and scenario endpoints.
- [x] Unit and API contract tests for key behaviours and invalid inputs.
- [x] Topology and observation-quality diagnostics for connectivity, coverage, weak edges and provider concentration.
- [x] Reproducibility manifests and SHA-256 snapshot fingerprints.
- [x] Spreadsheet-safe CSV risk-register exports for demonstration and validated custom snapshots.
- [x] Configurable request-body limits, request IDs, process-local metrics and readiness checks.\n- [x] GitHub Actions container smoke-test job for Compose validation, Docker build and application readiness.
- [x] Runtime/dev dependency separation, GitHub Actions CI and Dependabot.
- [x] Environment example, ignore rules, Docker image and hardened Compose profile.
- [x] README, architecture, model card, data dictionary, security, deployment, changelog and progress documentation.
- [ ] Confirm hosted CI on all Python matrix versions and the new container smoke-test job for the latest branch commit.
- [ ] Re-clone and verify from README instructions in an independent environment.
- [ ] Production gate: approved data adapter, identity/access controls, persistence, audit and monitoring.
- [ ] Production gate: domain validation, threat model, independent security assessment and recovery test.

## Prioritised milestones

1. Core model and API — completed. Explicit schema, bounded analysis and stable JSON contracts.
2. Operator-facing interface — completed. Responsive topology, ranked register, signals and scenario lab.
3. Quality and delivery automation — configured. Tests, lint/static checks, Python matrix, dependency automation and non-root container profile.
4. Advanced analytical workflows — completed. Multi-shock scenarios, custom stateless snapshots, dominant risk drivers and strongest dependency paths.
5. Operational hardening — pending external prerequisites. Storage, access control, ingestion, audit, monitoring and backup require an approved operator and threat model.
6. Release and deployment — pending. Complete after production gates are reviewed and a deployment target is provisioned.

## Design decisions

- Python/FastAPI and Pydantic keep the service typed and testable.
- The sample dataset is synthetic by design; no live target discovery or control-plane actions are included.
- Graph semantics are source requires target, so target disruption propagates to dependent sources.
- Scores are capped at 100, with convergence tolerance and iteration ceiling to bound runtime.
- The dashboard is served from the same origin as the API.
- No database, paid dependency, external telemetry or new license is introduced.
